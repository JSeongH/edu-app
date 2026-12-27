// 공개 글만 읽고, 요약에 쓸 본문은 표준 출력으로만 전달한다.
import { chromium } from 'playwright';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { homedir } from 'node:os';
import { sources } from '../src/lib/arca.mjs';

const dir = fileURLToPath(new URL('../../daily/arca/', import.meta.url));
const now = Date.now();
const date = new Date(now + 9 * 3600000).toISOString().slice(0, 10);
const history = (existsSync(dir) ? readdirSync(dir) : [])
	.filter(f => /^\d{4}-\d\d-\d\d\.json$/.test(f) && f <= date + '.json')
	.sort().reverse().map(f => JSON.parse(readFileSync(join(dir, f), 'utf8')));

export function windowFor(days, category, end) {
	const runs = days.flatMap(d => d.boards.filter(b => b.category === category));
	const last = runs.find(b => !b.error && !b.note);
	return {
		start: last ? Date.parse(last.checkedAt) : (runs.length ? Date.parse(runs.at(-1).checkedAt) : end) - 86400000,
		seen: new Set(runs.flatMap(b => b.items.map(i => i.source))),
	};
}

async function visit(page, url, selector) {
	const response = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 25000 });
	if (response?.status() === 403 || response?.ok()) {
		await page.locator(selector).first().waitFor({ state: 'attached', timeout: 10000 }).catch(() => {});
	}
	const current = new URL(page.url());
	const expected = new URL(url);
	if (current.origin !== expected.origin || current.pathname !== expected.pathname ||
		['category', 'p'].some(key => current.searchParams.get(key) !== expected.searchParams.get(key))) {
		throw Error('게시판 또는 글 주소가 변경됨');
	}
	if (!await page.locator(selector).count()) {
		throw Error(response?.status() === 403 ? '사이트 보안 확인 필요(403)' : '목록 또는 본문 확인 실패(HTTP ' + response?.status() + ')');
	}
}

export async function collect(page, { category, channel, url, tag }, days, end) {
	const { start, seen } = windowFor(days, category, end);
	const board = { category, checkedAt: new Date(end).toISOString(), items: [] };
	const posts = new Map();
	const errors = new Set();
	try {
		if (!Number.isFinite(start)) throw Error('이전 수집 시각 오류');
		for (let n = 1; ; n++) {
			const address = url + (n === 1 ? '' : '&p=' + n);
			await visit(page, address, '.vrow');
			const rows = await page.locator('.vrow').evaluateAll(nodes => nodes
				.filter(el => !el.matches('.notice, .head, .vrow-head, .vrow-notice'))
				.map(el => ({
					href: (el.matches('a') ? el : el.querySelector('a[href*="/b/"]'))?.href,
					time: el.querySelector('time[datetime]')?.dateTime,
					tag: el.querySelector('.badge, .category')?.textContent.trim(),
				})));
			let reached = false, matched = 0;
			for (const row of rows) {
				const link = row.href && new URL(row.href);
				if (!link || link.origin !== 'https://arca.live' || !new RegExp('^/b/' + channel + '/[0-9]+$').test(link.pathname)) continue;
				if (row.tag && row.tag !== category && row.tag !== tag) continue;
				const time = Date.parse(row.time);
				if (!Number.isFinite(time)) { errors.add('게시 시각 미확인'); continue; }
				matched++;
				if (time < start) { reached = true; continue; }
				const source = link.origin + link.pathname;
				if (time <= end && !seen.has(source)) posts.set(source, row.time);
			}
			if (!matched) {
				const active = await page.locator('a.active[href*="category="]').evaluateAll(
					(links, expected) => links.some(a => a.href === expected), url);
				if (n === 1 && active && !rows.length && await page.locator('.vrow.head').count()) {
					board.note = '공개 목록에 일반 글이 표시되지 않음';
					break;
				}
				throw Error('분류 또는 글 목록 확인 실패');
			}
			if (reached) break;
			const next = await page.locator('.pagination a').evaluateAll((links, num) =>
				links.some(a => new URL(a.href).searchParams.get('p') === String(num)), n + 1);
			if (!next) break;
			if (n >= 10) throw Error('남은 페이지 확인 필요');
			await page.waitForTimeout(1200);
		}
	} catch (e) { errors.add(e.message.split('\n')[0]); }
	for (const [source, publishedAt] of posts) {
		try {
			await page.waitForTimeout(1200);
			await visit(page, source, '.article-content');
			const heading = page.locator('.article-head .title, .article-title').first();
			const title = (await heading.count() ? await heading.innerText() :
				await page.locator('meta[property="og:title"]').first().getAttribute('content', { timeout: 2000 }))?.trim();
			const body = (await page.locator('.article-content').first().innerText()).trim();
			if (!title || !body) throw Error('제목 또는 본문이 비어 있음');
			board.items.push({ source, publishedAt, title, body: body.slice(0, 8000), truncated: body.length > 8000 });
		} catch (e) {
			errors.add(source + ' ' + e.message.split('\n')[0]);
			if (e.message.includes('403')) break;
		}
	}
	if (errors.size) board.error = [...errors].join(' / ');
	return board;
}

async function main() {
	const verify = process.argv.includes('--verify');
	const interactive = verify || process.argv.includes('--interactive');
	const profile = join(process.env.LOCALAPPDATA || homedir(), 'edu-app-arca');
	const context = await chromium.launchPersistentContext(profile, {
		channel: process.platform === 'win32' ? 'msedge' : undefined,
		headless: !interactive, locale: 'ko-KR', timezoneId: 'Asia/Seoul',
	});
	try {
		const page = context.pages()[0] ?? await context.newPage();
		if (verify) {
			await page.goto(sources[0].url, { waitUntil: 'domcontentloaded' });
			await page.locator('.vrow').first().waitFor({ timeout: 180000 });
			console.log('목록 확인 완료');
			return;
		}
		const boards = [];
		for (const source of sources) boards.push(await collect(page, source, history, now));
		console.log(JSON.stringify({ date, boards }, null, 2));
		if (boards.some(b => b.error)) process.exitCode = 2;
	} finally {
		await context.close();
	}
}

if (import.meta.main) await main();
