// 설정의 동기화 상태 줄("마지막 동기화 · 안 올라간 기록")과 "다시 시도", 동기화 결과 알림(토스트).
import fs from 'node:fs';
import { expect, test, type Page } from '@playwright/test';

// 서비스 워커를 거친 요청은 page.route가 가로채지 못하므로 끈다(가짜 세션이 실제 Supabase에 닿지 않게)
test.use({ serviceWorkers: 'block' });

const supabaseUrl = /^PUBLIC_SUPABASE_URL=(.+)$/m.exec(fs.existsSync('.env') ? fs.readFileSync('.env', 'utf8') : '')?.[1]?.trim();
const user = '00000000-0000-4000-8000-000000000004';

const attempt = (owner: string) => ({ id: crypto.randomUUID(), owner, questionId: 'ch01-i01', rev: 1, correct: true, answer: 0, answeredAt: new Date().toISOString() });

// 로그인한 기기. Supabase 요청은 모두 가로챈다. postStatus()가 돌려주는 상태(또는 상태와 본문)로 동기화 POST에 답한다.
type Reply = number | { status: number; body: string };
async function signedIn(page: Page, rows: Record<string, unknown>, postStatus: (path: string) => Reply = () => 201) {
	const ref = new URL(supabaseUrl!).hostname.split('.')[0];
	const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString('base64url');
	const exp = Math.floor(Date.now() / 1000) + 3600;
	const token = `${b64({ alg: 'HS256', typ: 'JWT' })}.${b64({ sub: user, role: 'authenticated', exp })}.sig`;
	const session = { access_token: token, token_type: 'bearer', expires_in: 3600, expires_at: exp, refresh_token: 'r', user: { id: user, aud: 'authenticated', role: 'authenticated' } };
	const posts: string[] = [];
	await page.route(`${supabaseUrl}/**`, (route) => {
		const req = route.request();
		const post = req.method() === 'POST' && req.url().includes('/rest/v1/');
		if (post) posts.push(`${new URL(req.url()).pathname} ${req.postData() ?? ''}`);
		const r = post ? postStatus(new URL(req.url()).pathname) : 200;
		const reply = typeof r === 'number' ? { status: r, body: '[]' } : r;
		return route.fulfill({ ...reply, contentType: 'application/json' }).catch(() => {});
	});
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
		{ boundUser: user, sessionUser: user, ...rows },
	);
	await page.evaluate(([k, v]) => localStorage.setItem(k, v), [`sb-${ref}-auth-token`, JSON.stringify(session)]);
	return posts;
}

test('안 올라간 기록이 없으면 마지막 동기화 시각만 보이고 다시 시도는 없다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 동기화가 꺼져 있다');
	await signedIn(page, { [`attempts:${user}`]: [attempt(user)] });
	await page.goto('/settings/');
	await expect(page.locator('.account-sync')).toHaveText('마지막 동기화: 방금 · 안 올라간 기록 0건');
	await expect(page.getByRole('button', { name: '지금 동기화' })).toHaveCount(0);
	await expect(page.getByRole('button', { name: '다시 시도' })).toHaveCount(0);
	await expect(page.getByRole('button', { name: '로그아웃' })).toBeVisible();
	await expect(page.locator('.edu-toast')).toBeHidden(); // 배경 동기화는 알리지 않는다
});

test('올리지 못하면 다시 시도가 보이고, 성공하면 알림과 함께 사라진다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 동기화가 꺼져 있다');
	const mine = [attempt(user), attempt(user)];
	let status = 503;
	const posts = await signedIn(page, { [`attempts:${user}`]: mine, [`queue:${user}`]: mine.map((a) => a.id) }, () => status);
	await page.goto('/settings/');
	const retry = page.getByRole('button', { name: '다시 시도' });
	await expect(page.locator('.account-sync')).toContainText('안 올라간 기록 2건');
	await expect(page.locator('.account-sync')).toContainText('실패:');
	await expect(retry).toBeVisible();
	await expect(page.locator('.edu-toast')).toBeHidden(); // 배경 동기화 실패도 알리지 않는다
	const failed = posts.length;
	status = 201;
	await retry.click();
	await expect(page.locator('.edu-toast')).toContainText('동기화했다.');
	expect(posts.length).toBeGreaterThan(failed);
	await expect(page.locator('.account-sync')).toHaveText('마지막 동기화: 방금 · 안 올라간 기록 0건');
	await expect(retry).toHaveCount(0);
	// 성공 알림은 잠시 뒤 사라진다
	await expect(page.locator('.edu-toast')).toBeHidden({ timeout: 10_000 });
});

test('다시 시도도 실패하면 알림이 남고, 알림의 다시 시도로 올린다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 동기화가 꺼져 있다');
	const mine = [attempt(user)];
	let status = 503;
	await signedIn(page, { [`attempts:${user}`]: mine, [`queue:${user}`]: mine.map((a) => a.id) }, () => status);
	await page.goto('/settings/');
	const retry = page.getByRole('button', { name: '다시 시도' });
	await expect(retry).toBeVisible();
	await retry.click();
	const toast = page.locator('.edu-toast');
	await expect(toast).toContainText('올리지 못했다.');
	await page.waitForTimeout(4500);
	await expect(toast).toBeVisible(); // 실패 알림은 저절로 사라지지 않는다
	status = 201;
	await toast.getByRole('button', { name: '다시 시도' }).click();
	await expect(toast).toContainText('동기화했다.');
	await expect(page.locator('.account-sync')).toContainText('안 올라간 기록 0건');
	await toast.getByRole('button', { name: '닫기' }).click();
	await expect(toast).toBeHidden();
});

// 서버 한도(하루 1,000개·계정 전체 50,000개)에 걸리면 남은 풀이는 대기열에 두고 진도는 올리며, 이유를 상태 줄에 보인다
for (const [kind, message, shown] of [
	['하루', 'attempts daily limit exceeded', '하루에 올릴 수 있는 풀이 수(1,000개)를 넘었다'],
	['전체', 'attempts total limit exceeded', '이 계정에 저장할 수 있는 풀이 수(50,000개)를 넘었다'],
] as const) {
	test(`${kind} 한도에 걸리면 이유를 보이고 진도는 올린다`, async ({ page }) => {
		test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 동기화가 꺼져 있다');
		const mine = [attempt(user), attempt(user)];
		const limit = { status: 400, body: JSON.stringify({ code: 'P0001', message, details: null, hint: null }) };
		const posts = await signedIn(
			page,
			{
				[`attempts:${user}`]: mine,
				[`queue:${user}`]: mine.map((a) => a.id),
				[`progress:${user}`]: [{ pageId: 'ch02', completed: true, lastPosition: null, updatedAt: new Date().toISOString() }],
			},
			(path) => (path === '/rest/v1/attempts' ? limit : 201),
		);
		await page.goto('/settings/');
		await expect(page.locator('.account-sync')).toContainText('안 올라간 기록 2건');
		await expect(page.locator('.account-sync')).toContainText(`실패: ${shown}`);
		await expect(page.getByRole('button', { name: '다시 시도' })).toBeVisible();
		expect(posts.some((b) => b.startsWith('/rest/v1/progress') && b.includes('ch02'))).toBe(true); // 한도와 상관없이 진도는 올린다
	});
}

// 실패 알림을 닫으면 그 알림은 끝이다. 뒤이은 배경 동기화가 또 실패해도 다시 뜨지 않는다(QA-01).
// 알림 글은 늘 있는 낭독 영역에도 들어간다(A11Y-01).
test('닫은 실패 알림은 배경 동기화 실패로 다시 뜨지 않는다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 동기화가 꺼져 있다');
	const mine = [attempt(user)];
	await signedIn(page, { [`attempts:${user}`]: mine, [`queue:${user}`]: mine.map((a) => a.id) }, () => 503);
	await page.goto('/settings/');
	const live = page.locator('.edu-toast-live');
	await expect(live).toHaveAttribute('role', 'status');
	await expect(live).toHaveText('');
	await page.getByRole('button', { name: '다시 시도' }).click();
	const toast = page.locator('.edu-toast');
	await expect(toast).toContainText('올리지 못했다.');
	await expect(live).toHaveText('올리지 못했다.');
	await toast.getByRole('button', { name: '닫기' }).click();
	await expect(toast).toBeHidden();
	// 배경 동기화를 한 번 더 일으킨다(다시 온라인이 될 때와 같은 경로)
	const failedAgain = page.waitForResponse((r) => r.request().method() === 'POST' && r.url().includes('/rest/v1/attempts'));
	await page.evaluate(() => window.dispatchEvent(new Event('online')));
	await failedAgain;
	await page.waitForTimeout(1000);
	await expect(toast).toBeHidden();
});

