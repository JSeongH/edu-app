// 기록 갱신·동기화가 스스로 다시 일어나지 않는지(배포 검수 SEC-01).
// 동기화가 끝날 때 내는 변경 알림이 다시 동기화를 예약하거나, 완료한 장이 진도를 계속 다시 쓰면 요청이 끝없이 반복된다.
import fs from 'node:fs';
import { expect, test, type Page } from '@playwright/test';
import { parse } from 'yaml';

// 서비스 워커를 거친 요청은 page.route가 가로채지 못하므로 끈다(가짜 세션이 실제 Supabase에 닿지 않게)
test.use({ serviceWorkers: 'block' });

const CH = 'ch01';
const quiz = parse(fs.readFileSync(`../content/ai/quiz/${CH}.yaml`, 'utf8')) as { id: string; rev: number; placement: string }[];
const ends = quiz.filter((q) => q.placement === 'end');

// 앱 스크립트가 없는 같은 출처 파일에서 기록을 심는다. 앱 페이지에서 심으면 늦게 붙는 동기화(client:idle)가 준비 중에 돌 수 있다.
async function seed(page: Page, entries: Record<string, unknown>) {
	await page.goto('/favicon.svg');
	await page.evaluate(
		(rows) =>
			new Promise<void>((resolve, reject) => {
				const req = indexedDB.open('keyval-store');
				req.onupgradeneeded = () => req.result.createObjectStore('keyval');
				req.onsuccess = () => {
					const tx = req.result.transaction('keyval', 'readwrite');
					for (const [k, v] of Object.entries(rows)) tx.objectStore('keyval').put(v, k);
					tx.oncomplete = () => resolve();
					tx.onerror = () => reject(tx.error);
				};
			}),
		entries,
	);
}

const attemptsOf = (owner: string) =>
	ends.map((q) => ({ id: crypto.randomUUID(), owner, questionId: q.id, rev: q.rev, correct: true, answer: 0, answeredAt: new Date().toISOString() }));

async function countChanges(page: Page) {
	await page.addInitScript(() => {
		(window as any).__changes = 0;
		window.addEventListener('edu:changed', () => (window as any).__changes++);
	});
}

test('장 끝 문항을 다 푼 장을 열어도 변경 알림이 반복되지 않는다', async ({ page }) => {
	await seed(page, { 'attempts:guest': attemptsOf('guest') });
	await countChanges(page);
	await page.goto(`/ai/${CH}/`);
	await page.locator('.chapter-score').scrollIntoViewIfNeeded(); // 화면에 보일 때 붙는 아일랜드다
	await expect(page.locator('.chapter-score')).toContainText('이 장 완료');
	await page.waitForTimeout(500);
	const settled = await page.evaluate(() => (window as any).__changes);
	await page.waitForTimeout(2000);
	expect(await page.evaluate(() => (window as any).__changes)).toBe(settled);
});

// 로그인 상태: site/.env의 Supabase 주소로 가짜 세션을 넣고 Supabase 요청은 모두 가로챈다(실제 DB 요청 없음)
const supabaseUrl = /^PUBLIC_SUPABASE_URL=(.+)$/m.exec(fs.existsSync('.env') ? fs.readFileSync('.env', 'utf8') : '')?.[1]?.trim();
const user = '00000000-0000-4000-8000-000000000001';

// delayMs만큼 늦게 답하는 가짜 Supabase. 요청 기록(메서드 경로 본문)을 돌려준다.
// respond가 응답을 돌려주면 그것으로 답한다(없으면 빈 성공, search는 '?' 뒤 조회 조건). extra는 함께 심을 기기 기록이다.
type Reply = { status: number; body: string };
async function signedIn(page: Page, delayMs = 0, extra: Record<string, unknown> = {}, respond?: (method: string, path: string, search: string) => Reply | undefined) {
	const ref = new URL(supabaseUrl!).hostname.split('.')[0];
	const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString('base64url');
	const exp = Math.floor(Date.now() / 1000) + 3600;
	const token = `${b64({ alg: 'HS256', typ: 'JWT' })}.${b64({ sub: user, role: 'authenticated', exp })}.sig`;
	const session = { access_token: token, token_type: 'bearer', expires_in: 3600, expires_at: exp, refresh_token: 'r', user: { id: user, aud: 'authenticated', role: 'authenticated' } };

	const rest: string[] = [];
	await page.route(`${supabaseUrl}/**`, async (route) => {
		const req = route.request();
		if (req.url().includes('/rest/v1/')) rest.push(`${req.method()} ${new URL(req.url()).pathname} ${req.postData() ?? ''}`.trim());
		if (delayMs) await new Promise((r) => setTimeout(r, delayMs));
		const r = respond?.(req.method(), new URL(req.url()).pathname, decodeURIComponent(new URL(req.url()).search)) ?? { status: req.method() === 'GET' ? 200 : 201, body: '[]' };
		return route.fulfill({ ...r, contentType: 'application/json' }).catch(() => {});
	});
	await seed(page, { boundUser: user, sessionUser: user, [`attempts:${user}`]: attemptsOf(user), ...extra });
	await page.evaluate(([k, v]) => localStorage.setItem(k, v), [`sb-${ref}-auth-token`, JSON.stringify(session)]);
	return rest;
}

test('동기화 중에 푼 문항도 끝난 뒤 올라간다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 동기화가 꺼져 있다');
	const rest = await signedIn(page, 4000);
	await page.goto(`/ai/${CH}/`);
	await expect.poll(() => rest.length).toBeGreaterThan(0); // 첫 동기화가 진행 중(응답 4초 지연)
	const q = page.locator(`[data-qid="${CH}-i01"]`);
	await q.scrollIntoViewIfNeeded();
	await expect(q.locator('button[type=submit]')).toBeVisible(); // 아일랜드가 붙은 뒤에 고른다
	await q.locator('label', { hasText: 'AI이지만 머신러닝은 아니다' }).click();
	await q.locator('button[type=submit]').click();
	await expect
		.poll(() => rest.some((r) => r.startsWith('POST /rest/v1/attempts') && r.includes(`${CH}-i01`)), { timeout: 30_000 })
		.toBe(true);
});

test('로그인 상태에서 페이지를 열어 두어도 동기화가 반복되지 않는다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 동기화가 꺼져 있다');
	const rest = await signedIn(page);
	await page.goto(`/ai/${CH}/`);
	await expect.poll(() => rest.length).toBeGreaterThan(0);
	// 첫 방문 진도 기록처럼 정당한 동기화가 한두 번 더 있을 수 있다. 예약 간격(1.5초)보다 길게 조용해질 때까지 기다린다.
	let settled = -1;
	for (let i = 0; i < 10 && settled !== rest.length; i++) {
		settled = rest.length;
		await page.waitForTimeout(2500);
	}
	expect(settled, '요청이 멈추지 않는다').toBe(rest.length);
	await page.waitForTimeout(5000);
	expect(rest.slice(settled)).toEqual([]);
});

// SEC-02: 서버 하루 한도에 걸리면 남은 풀이는 대기열에 남고, 진도·조회는 계속한다. 100개씩 나눠 보낸다.
test('하루 한도에 걸려도 보낸 묶음만 지우고 동기화를 이어 간다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 동기화가 꺼져 있다');
	const many = Array.from({ length: 250 }, (_, i) => ({
		id: crypto.randomUUID(), owner: user, questionId: ends[i % ends.length].id, rev: 1, correct: true, answer: 0, answeredAt: new Date().toISOString(),
	}));
	let posts = 0;
	const limit = { status: 400, body: JSON.stringify({ code: 'P0001', message: 'attempts daily limit exceeded', details: null, hint: null }) };
	const rest = await signedIn(
		page,
		0,
		{
			[`attempts:${user}`]: many,
			[`queue:${user}`]: many.map((a) => a.id),
			[`progress:${user}`]: [{ pageId: 'ch02', completed: true, lastPosition: null, updatedAt: new Date().toISOString() }],
		},
		(method, path) => (method === 'POST' && path === '/rest/v1/attempts' && ++posts >= 2 ? limit : undefined),
	);
	// 첫 동기화 순서: 풀이 POST(성공) → 풀이 POST(한도) → 진도 GET → 진도 POST → 풀이 GET → 진도 GET. 마지막 응답까지 기다린다.
	let progressPosted = false;
	page.on('request', (r) => {
		if (r.method() === 'POST' && r.url().includes('/rest/v1/progress')) progressPosted = true;
	});
	const lastGet = page.waitForResponse((r) => progressPosted && r.request().method() === 'GET' && r.url().includes('/rest/v1/progress'), { timeout: 30_000 });
	await page.goto(`/ai/${CH}/`);
	await lastGet;
	const sent = rest.filter((r) => r.startsWith('POST /rest/v1/attempts')).map((r) => JSON.parse(r.slice('POST /rest/v1/attempts '.length)));
	expect(sent.length).toBeGreaterThanOrEqual(2);
	expect(sent[0]).toHaveLength(100);
	expect(sent[0][0].id).toBe(many[0].id);
	// 한도 뒤로는 셋째 묶음을 보내지 않는다. 뒤이은 동기화도 남은 150개의 첫 묶음부터 다시 보낸다.
	expect(sent.slice(1).every((b) => b[0].id === many[100].id)).toBe(true);
	expect(rest.some((r) => r.startsWith('POST /rest/v1/progress') && r.includes('ch02'))).toBe(true);
	const left = await page.evaluate(
		(k) =>
			new Promise<string[]>((resolve) => {
				const req = indexedDB.open('keyval-store');
				req.onsuccess = () => {
					const get = req.result.transaction('keyval').objectStore('keyval').get(k);
					get.onsuccess = () => resolve(get.result);
				};
			}),
		`queue:${user}`,
	);
	expect(left.sort()).toEqual(many.slice(100).map((a) => a.id).sort());
});

// SEC-03: 서버는 한 번에 1,000행까지만 준다. 마지막 id 다음부터 이어 받아 전부 기기에 합친다.
test('1,000행을 넘는 서버 기록도 나눠 받아 전부 합친다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 동기화가 꺼져 있다');
	const at = new Date().toISOString();
	const server = Array.from({ length: 1200 }, (_, i) => ({
		id: `00000000-0000-4000-8000-${String(i).padStart(12, '0')}`, user_id: user, question_id: ends[i % ends.length].id,
		question_rev: 1, correct: true, answer: 0, answered_at: at, received_at: at,
	}));
	const gets: string[] = [];
	await signedIn(page, 0, { [`attempts:${user}`]: [] }, (method, path, search) => {
		if (method !== 'GET' || path !== '/rest/v1/attempts') return undefined;
		gets.push(search);
		const after = /[?&]id=gt\.([^&]+)/.exec(search)?.[1];
		const rows = server.filter((r) => !after || r.id > after).slice(0, Number(/[?&]limit=(\d+)/.exec(search)?.[1] ?? 1000));
		return { status: 200, body: JSON.stringify(rows) };
	});
	await page.goto(`/ai/${CH}/`);
	const stored = () =>
		page.evaluate(
			(k) =>
				new Promise<number>((resolve) => {
					const req = indexedDB.open('keyval-store');
					req.onsuccess = () => {
						const get = req.result.transaction('keyval').objectStore('keyval').get(k);
						get.onsuccess = () => resolve(get.result?.length ?? 0);
					};
				}),
			`attempts:${user}`,
		);
	await expect.poll(stored, { timeout: 30_000 }).toBe(1200);
	expect(gets[0]).toContain('order=id.asc');
	expect(gets[0]).toContain('limit=1000');
	expect(gets[0]).not.toContain('id=gt.');
	expect(gets[1]).toContain(`id=gt.${server[999].id}`);
});
