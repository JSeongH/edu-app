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

async function seed(page: Page, entries: Record<string, unknown>) {
	await page.goto('/');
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
async function signedIn(page: Page, delayMs = 0) {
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
		return route.fulfill({ status: req.method() === 'GET' ? 200 : 201, contentType: 'application/json', body: '[]' }).catch(() => {});
	});
	await seed(page, { boundUser: user, sessionUser: user, [`attempts:${user}`]: attemptsOf(user) });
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
