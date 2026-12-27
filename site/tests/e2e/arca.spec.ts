import { test, expect } from '@playwright/test';
import { collect, windowFor } from '../../scripts/collect-arca.mjs';
import { sources } from '../../src/lib/arca.mjs';
import { readFileSync, readdirSync } from 'node:fs';

const end = Date.parse('2026-12-27T08:00:00+09:00');
const source = 'https://arca.live/b/alpaca/';
const info = sources[1];

test('스터디 분류 이름과 실제 다음 페이지 매개변수 p를 읽는다', async ({ page }) => {
	const study = sources[2];
	const post = source + '123';
	const row = (id: number, hours: number) =>
		`<a class="vrow" href="${source}${id}"><span class="badge">스터디</span><time datetime="${new Date(end - hours * 3600000).toISOString()}"></time></a>`;
	await page.route('**/*', route => {
		const url = route.request().url();
		const body = url === study.url ? row(123, 2) + '<div class="pagination"><a href="?category=study&p=2">2</a></div>' :
			url === study.url + '&p=2' ? row(124, 30) : '<div class="article-title">자료</div><div class="article-content">본문</div>';
		return route.fulfill({ contentType: 'text/html; charset=utf-8', body });
	});
	const nextPage = page.waitForRequest(study.url + '&p=2', { timeout: 8000 });
	const [board] = await Promise.all([collect(page, study, [], end), nextPage]);
	expect(board.error).toBeUndefined();
	expect(board.items.map(i => i.source)).toEqual([post]);
});

test('공지만 노출되면 일반 글 없음으로 단정하지 않고 다음 확인 범위를 유지한다', async ({ page }) => {
	const tips = sources[0];
	await page.route('**/*', route => route.fulfill({ contentType: 'text/html; charset=utf-8',
		body: `<a class="active" href="${tips.url}">팁/정보</a><div class="vrow head"></div><a class="vrow notice">공지</a>` }));
	const board = await collect(page, tips, [], end);
	expect(board.note).toContain('일반 글');
	expect(windowFor([{ boards: [board] }], tips.category, end + 86400000).start).toBe(end - 86400000);
});

test('실패한 날은 건너뛰고 직전 성공부터 확인한다', () => {
	const days = [
		{ boards: [{ category: '정보', checkedAt: new Date(end).toISOString(), error: '403', items: [] }] },
		{ boards: [{ category: '정보', checkedAt: new Date(end - 86400000).toISOString(), items: [{ source: source + '1' }] }] },
	];
	const { start, seen } = windowFor(days, '정보', end);
	expect(start).toBe(end - 86400000);
	expect(seen.has(source + '1')).toBe(true);
});

test('공개 글 중 공지, 중복, 다른 분류, 오래된 글을 뺀다', async ({ page }) => {
	const row = (id: number, tag = '정보', cls = '', hours = 1) =>
		`<a class="vrow ${cls}" href="${source}${id}?category=info"><span class="badge">${tag}</span>
		<time datetime="${new Date(end - hours * 3600000).toISOString()}"></time></a>`;
	await page.route('**/*', route => route.fulfill({ contentType: 'text/html; charset=utf-8', body:
		route.request().url() === info.url
			? row(1) + row(1) + row(2, '정보', 'notice') + row(3, '자료') + row(4, '정보', '', 25)
			: '<div class="article-title">제목</div><div class="article-content">본문</div>' }));
	const board = await collect(page, info, [], end);
	expect(board.error).toBeUndefined();
	expect(board.items).toEqual([expect.objectContaining({ source: source + '1', title: '제목', body: '본문' })]);
});

test('본문을 읽지 못하면 빈 목록과 구분한다', async ({ page }) => {
	await page.route('**/*', route => route.fulfill({ contentType: 'text/html; charset=utf-8', body:
		route.request().url() === info.url
			? `<a class="vrow" href="${source}1"><time datetime="${new Date(end).toISOString()}"></time></a>`
			: '<div class="article-title">제목</div><div class="article-content"></div>' }));
	const board = await collect(page, info, [], end);
	expect(board.items).toHaveLength(0);
	expect(board.error).toContain('본문');
});

test('AI 커뮤니티 탭에 게시판 네 곳의 링크가 있다', async ({ page }) => {
	await page.goto('/daily/arca/');
	for (const { url } of sources) await expect(page.locator(`main a[href="${url}"]`).first()).toBeVisible();
});

test('수집 미완료와 새 글 없음을 구별한다', async ({ page }) => {
	const dir = new URL('../../../daily/arca/', import.meta.url);
	const latest = readdirSync(dir).filter(f => /^\d{4}-\d\d-\d\d\.json$/.test(f)).sort().at(-1)!;
	const day = JSON.parse(readFileSync(new URL(latest, dir), 'utf8'));
	await page.goto('/daily/arca/');
	const card = page.locator('main .daily-card').first();
	await expect(card).toContainText(day.lead);
	for (const { category, label } of sources) {
		const board = day.boards.find((b: { category: string }) => b.category === category);
		const section = card.locator('section').filter({ hasText: label });
		if (board.error) {
			await expect(section).toContainText('수집 미완료');
			await expect(section).not.toContainText('새 글 없음');
		} else if (!board.items.length) await expect(section).toContainText(board.note || '새 글 없음');
		await expect(section.locator('li')).toHaveCount(board.items.length);
	}
});
