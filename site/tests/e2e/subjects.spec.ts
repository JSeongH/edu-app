// 과목 여러 개(J3): 장 번호가 겹치는 두 과목의 기록이 섞이지 않고, 과목 홈·복습·대시보드가 과목별로 나온다.
// AI 말고 다른 과목이 함께 빌드됐을 때만 돈다(예: EDU_SUBJECT=ai,zz npm run build). AI만 빌드하면 건너뛴다.
// 다른 과목 S는 AI와 장 번호(CH)가 겹치고 그 장에 확인 문제가 있는 첫 과목이다(생성된 퀴즈 JSON에서 찾는다).
import fs from 'node:fs';
import path from 'node:path';
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

type Q = { id: string; rev: number; placement: string; type: string; answer: unknown; choicesHtml: string[] };
const QUIZ = path.resolve('src/generated/quiz');
const read = (s: string, ch: string): Q[] => {
	const f = path.join(QUIZ, s, `${ch}.json`);
	return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : [];
};
const builtChapters = (s: string) => (fs.existsSync(`dist/${s}`) ? fs.readdirSync(`dist/${s}`).filter((d) => /^ch\d\d$/.test(d)) : []);
const pick = (() => {
	const ai = new Set(builtChapters('ai'));
	const others = fs.existsSync(QUIZ) ? fs.readdirSync(QUIZ).filter((s) => s !== 'ai' && fs.existsSync(`dist/${s}`)) : [];
	const preferred = process.env.EDU_SUBJECT || 'js';
	const candidates = others.includes(preferred) ? [preferred, ...others.filter((s) => s !== preferred)] : others;
	for (const s of candidates) for (const ch of builtChapters(s).sort()) if (ai.has(ch) && read(s, ch).length && read('ai', ch).length) return { S: s, CH: ch };
	return null;
})();
const S = pick?.S ?? '';
const CH = pick?.CH ?? '';
test.skip(!pick, 'AI와 장 번호가 겹치는 다른 과목이 빌드되지 않았다');

const sq = () => read(S, CH);
const aq = () => read('ai', CH);
const AXE = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

async function seed(page: Page, rows: Record<string, unknown>) {
	await page.goto('/favicon.svg');
	await page.evaluate(
		(r) =>
			new Promise<void>((resolve, reject) => {
				const req = indexedDB.open('keyval-store');
				req.onupgradeneeded = () => req.result.createObjectStore('keyval');
				req.onsuccess = () => {
					const tx = req.result.transaction('keyval', 'readwrite');
					for (const [k, v] of Object.entries(r)) tx.objectStore('keyval').put(v, k);
					tx.oncomplete = () => resolve();
					tx.onerror = () => reject(tx.error);
				};
			}),
		rows,
	);
}
async function readDb(page: Page, key: string): Promise<any> {
	return page.evaluate(
		(k) =>
			new Promise((resolve) => {
				const req = indexedDB.open('keyval-store');
				req.onsuccess = () => {
					const g = req.result.transaction('keyval').objectStore('keyval').get(k);
					g.onsuccess = () => resolve(g.result);
				};
			}),
		key,
	);
}
async function axe(page: Page, label: string) {
	await page.evaluate(() => document.querySelectorAll('details').forEach((d) => (d.open = true)));
	const res = await new AxeBuilder({ page }).withTags(AXE).analyze();
	expect(res.violations.map((x) => `${x.id}: ${x.nodes.length}곳 (${x.nodes[0]?.target.join(' ')})`), label).toEqual([]);
}
// 문항 하나를 맞게 푼다
async function solve(page: Page, q: Q, key: string) {
	const form = page.locator(`[data-qid="${key}"]`);
	await form.scrollIntoViewIfNeeded();
	await expect(form.getByRole('button', { name: '채점' })).toBeVisible(); // 아일랜드가 붙을 때까지
	if (q.type === 'ox') await form.getByRole('radio').nth(q.answer ? 0 : 1).check();
	else if (q.type === 'blank') await form.getByRole('textbox').fill((q.answer as string[])[0]);
	else await form.getByRole('radio').nth(q.answer as number).check();
	await form.getByRole('button', { name: '채점' }).click();
	await expect(form.locator('.quiz-verdict')).toHaveText('정답이다.');
}

const day = (n: number) => new Date(Date.now() - n * 86_400_000).toISOString();
const att = (questionId: string, correct: boolean, answeredAt = day(1)) => ({ id: crypto.randomUUID(), owner: 'guest', questionId, rev: 1, correct, answer: 0, answeredAt });

test('과목 홈: 과목마다 학습 지도와 진도 키가 따로다', async ({ page }) => {
	await page.goto(`/${S}/`);
	const li = page.locator(`.course-map [data-chapter="${S}:${CH}"]`);
	await expect(li.locator('a')).toHaveAttribute('href', `/${S}/${CH}/`);
	await expect(page.locator(`.course-map [data-chapter="${CH}"]`)).toHaveCount(0);
	await axe(page, `/${S}/`);
	await page.goto('/ai/');
	await expect(page.locator(`.course-map [data-chapter="${CH}"] a`)).toHaveAttribute('href', `/ai/${CH}/`);
	// 사이드바에 두 과목의 과목 홈이 있다
	await expect(page.locator(`nav a[href="/${S}/"]`).first()).toBeAttached();
	await expect(page.locator('nav a[href="/ai/"]').first()).toBeAttached();
});

test('장 페이지: 같은 문항 id를 다른 과목에서 풀어도 기록·완료가 섞이지 않는다', async ({ page }) => {
	await page.goto(`/${S}/${CH}/`);
	await expect(page.locator('.chapter-crumb a')).toHaveAttribute('href', `/${S}/`);
	await expect(page.locator('.chapter-meta a')).toHaveAttribute('href', `/print/${S}/${CH}/`);
	// 이 과목 장 끝 문항을 모두 맞힌다 → 이 장 완료
	const ends = sq().filter((q) => q.placement === 'end');
	for (const q of ends) await solve(page, q, `${S}:${q.id}`);
	await expect(page.locator('.chapter-score')).toContainText('이 장 완료');
	const attempts = (await readDb(page, 'attempts:guest')) as { questionId: string }[];
	expect(attempts.map((a) => a.questionId).sort()).toEqual(ends.map((q) => `${S}:${q.id}`).sort());
	const prog = (await readDb(page, 'progress:guest')) as { pageId: string; completed: boolean }[];
	expect(prog.find((p) => p.pageId === `${S}:${CH}`)?.completed).toBe(true);
	expect(prog.find((p) => p.pageId === CH)).toBeUndefined();

	// AI의 같은 장: 같은 id 문항에 이전 기록이 없고, 장도 완료가 아니다
	await page.goto(`/ai/${CH}/`);
	const same = aq().find((q) => ends.some((e) => e.id === q.id)) ?? aq()[0];
	const f = page.locator(`[data-qid="${same.id}"]`);
	await f.scrollIntoViewIfNeeded();
	await expect(f.getByRole('button', { name: '채점' })).toBeVisible();
	await expect(f.locator('.quiz-last')).toHaveCount(0);
	await page.locator('.chapter-score').scrollIntoViewIfNeeded();
	await expect(page.locator('.chapter-score')).not.toContainText('이 장 완료');

	// 과목 홈 표시도 따로
	await page.goto(`/${S}/`);
	await expect(page.locator(`[data-chapter="${S}:${CH}"] .ch-mark`)).toHaveText('완료');
	await page.goto('/ai/');
	await expect(page.locator(`[data-chapter="${CH}"] .ch-mark`)).not.toHaveText('완료');

	// 다시 열면 이 과목 문항에만 이전 기록이 보인다
	await page.goto(`/${S}/${CH}/`);
	const mine = page.locator(`[data-qid="${S}:${ends[0].id}"]`);
	await mine.scrollIntoViewIfNeeded(); // 화면에 보일 때 붙는 아일랜드다
	await expect(mine.locator('.quiz-last')).toContainText('이전에 풂: 정답');
});

test('복습: 같은 id의 두 과목 문항이 따로 나오고 과목으로 고를 수 있다', async ({ page }) => {
	const id = sq().find((q) => aq().some((a) => a.id === q.id))?.id ?? sq()[0].id;
	await seed(page, { 'attempts:guest': [att(id, false), att(`${S}:${id}`, true)] }); // 어제 풂 → 오늘 복습
	await page.goto('/review/');
	await expect(page.getByRole('button', { name: '오늘 복습 2' })).toBeVisible();
	await expect(page.locator(`[data-qid="${id}"]`)).toBeVisible();
	await expect(page.locator(`[data-qid="${S}:${id}"]`)).toBeVisible();
	await expect(page.locator(`[data-qid="${S}:${id}"]`).locator('xpath=..').locator('.review-chapter')).toHaveAttribute('href', `/${S}/${CH}/`);
	// 오답노트에는 AI 문항만(다른 과목 것은 맞혔다)
	await expect(page.getByRole('button', { name: '오답노트 1' })).toBeVisible();
	await axe(page, '/review/ 전체');
	const select = page.getByRole('combobox', { name: '과목' });
	await select.selectOption(S);
	await expect(page.getByRole('button', { name: '오늘 복습 1' })).toBeVisible();
	await expect(page.locator(`[data-qid="${id}"]`)).toHaveCount(0);
	await expect(page.getByRole('button', { name: '오답노트 0' })).toBeVisible();
	await select.selectOption('ai');
	await expect(page.locator(`[data-qid="${S}:${id}"]`)).toHaveCount(0);
	await expect(page.locator(`[data-qid="${id}"]`).locator('xpath=..').locator('.review-chapter')).toHaveAttribute('href', `/ai/${CH}/`);
	await axe(page, '/review/ ai');
});

test('대시보드: 과목별 진도와 복습 수', async ({ page }) => {
	const id = sq()[0].id;
	await seed(page, {
		'attempts:guest': [att(`${S}:${id}`, true)],
		'progress:guest': [{ pageId: `${S}:${CH}`, completed: true, lastPosition: null, updatedAt: day(0) }],
	});
	await page.goto('/');
	const s = page.locator(`.dash-card[data-subject="${S}"]`);
	const a = page.locator('.dash-card[data-subject="ai"]');
	await expect(s.locator('.dash-value')).toHaveText(`1 / ${builtChapters(S).length}장 완료`);
	await expect(s).toContainText('오늘 복습 1문항');
	await expect(a.locator('.dash-value')).toHaveText(`0 / ${builtChapters('ai').length}장 완료`);
	await expect(a).toContainText('오늘 복습 0문항');
	await expect(page.locator(`.subject-card[href="/${S}/"]`)).toBeVisible();
	await axe(page, '/ 대시보드');
});

test('인쇄용 페이지: 과목 주소로 나온다', async ({ page }) => {
	await page.goto(`/print/${S}/${CH}/`);
	await expect(page.locator('.print-help a')).toHaveAttribute('href', `/${S}/${CH}/`);
	expect(await page.locator('[data-qid]').count()).toBeGreaterThan(0);
});
