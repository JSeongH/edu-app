// SEC-05: 로그인 복귀 페이지는 저장된 주소가 다른 사이트면 따르지 않고, 읽은 주소는 지운다.
import fs from 'node:fs';
import { expect, test, type Page } from '@playwright/test';

// 서비스 워커를 거친 요청은 page.route가 가로채지 못하므로 끈다(가짜 세션이 실제 Supabase에 닿지 않게)
test.use({ serviceWorkers: 'block' });

const cases: [string, string][] = [
	['//evil.com/', '/settings/'],
	['/\\evil.com', '/settings/'],
	['/.//evil.com', '/settings/'],
	['/ai/ch04/#quiz', '/ai/ch04/#quiz'],
];

async function saveReturn(page: Page, v: string) {
	await page.goto('/favicon.svg');
	await page.evaluate((s) => sessionStorage.setItem('returnTo', s), v);
}

for (const [saved, expected] of cases) {
	test(`실패: returnTo ${saved} → ${expected}`, async ({ page }) => {
		await saveReturn(page, saved);
		// code 없이 들어오면 실패 화면에 "돌아가기" 링크가 생긴다
		await page.goto('/auth/callback/');
		const back = page.getByRole('link', { name: '돌아가기' });
		await expect(back).toHaveAttribute('href', expected);
		expect(await page.evaluate(() => sessionStorage.getItem('returnTo'))).toBeNull();
		const origin = new URL(page.url()).origin;
		await back.click();
		await expect(page).toHaveURL(origin + expected);
	});
}

// 성공: site/.env의 Supabase 주소로 code 교환을 가짜로 성공시킨다(실제 Supabase 요청 없음)
const supabaseUrl = /^PUBLIC_SUPABASE_URL=(.+)$/m.exec(fs.existsSync('.env') ? fs.readFileSync('.env', 'utf8') : '')?.[1]?.trim();
const user = '00000000-0000-4000-8000-000000000002';

// 반환값: 서버로 보낸 기록(POST /rest/v1/… 본문). 동의 없이 로그인 전 기록이 올라가지 않는지 본다.
async function fakeLogin(page: Page, withSession = false) {
	const ref = new URL(supabaseUrl!).hostname.split('.')[0];
	const posts: string[] = [];
	const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString('base64url');
	const exp = Math.floor(Date.now() / 1000) + 3600;
	const token = `${b64({ alg: 'HS256', typ: 'JWT' })}.${b64({ sub: user, role: 'authenticated', exp })}.sig`;
	const session = { access_token: token, token_type: 'bearer', expires_in: 3600, expires_at: exp, refresh_token: 'r', user: { id: user, aud: 'authenticated', role: 'authenticated' } };
	await page.route(`${supabaseUrl}/**`, (route) => {
		const u = new URL(route.request().url());
		if (route.request().method() === 'POST' && u.pathname.startsWith('/rest/v1/')) posts.push(`${u.pathname} ${route.request().postData() ?? ''}`);
		const body = u.pathname === '/auth/v1/token' ? JSON.stringify(session) : '[]';
		return route.fulfill({ status: 200, contentType: 'application/json', body }).catch(() => {});
	});
	// 이미 로그인된 상태(로그인 복귀 페이지를 거치지 않는 경로: 다른 탭이 먼저 세션을 확인)
	if (withSession) await page.evaluate(([k, v]) => localStorage.setItem(k, v), [`sb-${ref}-auth-token`, JSON.stringify(session)]);
	// signInWithOAuth가 남기는 PKCE 검증값(저장 형식: JSON 문자열 "검증값/복귀종류")
	await page.evaluate((k) => localStorage.setItem(k, JSON.stringify('v'.repeat(43) + '/')), `sb-${ref}-auth-token-code-verifier`);
	return posts;
}

for (const [saved, expected] of cases) {
	test(`성공: returnTo ${saved} → ${expected}`, async ({ page }) => {
		test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
		await saveReturn(page, saved);
		await fakeLogin(page);
		const origin = new URL(page.url()).origin;
		await page.goto('/auth/callback/?code=fake');
		await expect(page).toHaveURL(origin + expected);
		expect(await page.evaluate(() => sessionStorage.getItem('returnTo'))).toBeNull();
	});
}

// 로그인 버튼은 확인 창 없이 바로 GitHub 인증으로 간다(사용자 결정 2026-11-17: 나이 확인 창 없앰)
test('로그인 버튼은 바로 GitHub 인증으로 간다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	const authorize: string[] = [];
	await page.route(`${supabaseUrl}/auth/v1/authorize**`, (route) => (authorize.push(route.request().url()), route.abort()));
	let dialogs = 0;
	page.on('dialog', (d) => (dialogs++, d.dismiss()));
	await page.goto('/settings/');
	await expect(page.locator('.account-help', { hasText: '로그인하면 기록이 서버에 저장' })).toContainText('계정에 올릴지 묻는다');
	await page.getByRole('button', { name: 'GitHub으로 로그인' }).click();
	await expect.poll(() => authorize.length).toBe(1);
	expect(authorize[0]).toContain('provider=github');
	expect(dialogs).toBe(0);
});

test('스크립트가 늦게 와도 로그인 첫 클릭이 사라지지 않는다', async ({ browser }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	const page = await (await browser.newContext({ serviceWorkers: 'block' })).newPage();
	let authorize = 0;
	await page.route(`${supabaseUrl}/auth/v1/authorize**`, (route) => (authorize++, route.abort()));
	await page.route('**/_astro/Account*.js', async (route) => {
		await new Promise((r) => setTimeout(r, 1500));
		await route.continue();
	});
	await page.goto('/settings/', { waitUntil: 'commit' });
	const login = page.getByRole('button', { name: 'GitHub으로 로그인' });
	await expect(login).toBeDisabled();
	await login.click(); // 눌릴 수 있을 때까지 기다렸다가 한 번만 누른다
	await expect.poll(() => authorize).toBe(1);
	await page.context().close();
});

// 로그인할 때 로그인 전(guest) 기록이 있으면 계정에 올릴지 묻는다. 동의 없이는 올리지 않는다.
async function idb(page: Page, op: 'get' | 'put', key: string, value?: unknown) {
	return page.evaluate(
		([o, k, v]) =>
			new Promise<unknown>((resolve, reject) => {
				const req = indexedDB.open('keyval-store');
				req.onupgradeneeded = () => req.result.createObjectStore('keyval');
				req.onsuccess = () => {
					const tx = req.result.transaction('keyval', o === 'put' ? 'readwrite' : 'readonly');
					const r = o === 'put' ? tx.objectStore('keyval').put(v, k as string) : tx.objectStore('keyval').get(k as string);
					r.onsuccess = () => resolve(r.result);
					r.onerror = () => reject(r.error);
				};
			}),
		[op, key, value] as const,
	);
}
const guestAttempt = { id: '00000000-0000-4000-8000-0000000000aa', owner: 'guest', questionId: 'ch01-i01', rev: 1, correct: true, answer: 0, answeredAt: '2026-11-17T00:00:00.000Z' };

const guestProgress = { pageId: 'ch01', completed: true, lastPosition: null, updatedAt: '2026-11-17T00:00:00.000Z' };
// 동기화가 진도 조회까지 끝날 때까지 기다린다(첫 동기화 순서: 풀이 POST → 진도 GET → 진도 POST → 풀이 GET → 진도 GET)
const synced = (page: Page) => page.waitForResponse((r) => r.request().method() === 'GET' && r.url().includes('/rest/v1/attempts'), { timeout: 20_000 });

// 로그인 복귀 페이지의 묻는 창(페이지 안의 dialog)을 지켜본다. 창이 열리면 그 글을 남긴다(페이지가 바뀌어도 남게 sessionStorage에).
// 창이 열리지 않았으면 빈 문자열이다(묻지 않아야 하는 경로 검사용).
async function watchAsk(page: Page) {
	await page.addInitScript(() => {
		const open = HTMLDialogElement.prototype.showModal;
		HTMLDialogElement.prototype.showModal = function () {
			sessionStorage.setItem('test:asked', this.textContent?.replace(/\s+/g, ' ') ?? '');
			return open.call(this);
		};
	});
}
const asked = (page: Page) => page.evaluate(() => sessionStorage.getItem('test:asked') ?? '');
// 묻는 창에서 "계정에 올리기"(accept) 또는 "이 기기에만 두기"(dismiss)를 누른다
async function answerAsk(page: Page, choice: 'accept' | 'dismiss') {
	const dialog = page.getByRole('dialog');
	await expect(dialog).toBeVisible();
	await expect(dialog).toContainText('이 기기에 로그인 전에 푼 기록이 있다');
	await dialog.getByRole('button', { name: choice === 'accept' ? '계정에 올리기' : '이 기기에만 두기' }).click();
}

for (const choice of ['accept', 'dismiss', 'none'] as const) {
	test(`로그인 때 기기 기록 올리기: ${choice}`, async ({ page }) => {
		test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
		await saveReturn(page, '/settings/');
		if (choice !== 'none') {
			await idb(page, 'put', 'attempts:guest', [guestAttempt]);
			await idb(page, 'put', 'progress:guest', [guestProgress]);
		}
		const posts = await fakeLogin(page);
		await watchAsk(page);
		const done = synced(page);
		await page.goto('/auth/callback/?code=fake');
		if (choice !== 'none') await answerAsk(page, choice);
		await expect(page).toHaveURL(/\/settings\/$/);
		await done;
		// 올리기로 했으면 돌아온 페이지에서 동기화가 끝날 때 알림이 뜬다(풀이 1건 + 진도 1장)
		if (choice === 'accept') await expect(page.locator('.edu-toast')).toContainText('로그인 전 기록 2건을 계정에 올렸다.');
		expect(await idb(page, 'get', 'boundUser')).toBe(user);
		const mine = ((await idb(page, 'get', `attempts:${user}`)) as { id: string }[] | undefined) ?? [];
		const guest = ((await idb(page, 'get', 'attempts:guest')) as unknown[] | undefined) ?? [];
		const sentGuest = posts.some((b) => b.includes(guestAttempt.id));
		const sentCh01 = posts.some((b) => b.startsWith('/rest/v1/progress') && b.includes('ch01'));
		if (choice === 'none') {
			expect(await asked(page)).toBe('');
			expect(mine).toEqual([]);
		} else {
			expect(await asked(page)).toContain('풀이 1건, 진도 1장');
		}
		if (choice === 'accept') {
			expect(mine.map((a) => a.id)).toEqual([guestAttempt.id]);
			expect(guest).toEqual([]);
			expect(sentGuest && sentCh01).toBe(true); // 동의했으니 올라간다
		} else {
			await expect(page.locator('.edu-toast')).toBeHidden(); // 올리지 않았으니 알림도 없다
			if (choice === 'dismiss') expect(guest).toHaveLength(1);
			expect(mine).toEqual([]);
			expect(sentGuest || sentCh01).toBe(false); // 동의 없이는 풀이도 진도도 보내지 않는다
		}
	});
}

// 로그인 복귀 페이지를 거치지 않고 다른 화면이 먼저 세션을 확인해 기기를 연결해도(MRG-02) 묻지 않고, 올리지도 않는다
test('묻지 않는 경로에서는 로그인 전 기록을 올리지 않는다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	await page.goto('/favicon.svg');
	await idb(page, 'put', 'attempts:guest', [guestAttempt]);
	await idb(page, 'put', 'progress:guest', [guestProgress]);
	const posts = await fakeLogin(page, true);
	await watchAsk(page);
	const done = synced(page);
	await page.goto('/ai/ch01/'); // 장 끝 점수(진도 계산)와 동기화가 함께 돈다
	await done;
	await page.waitForTimeout(2000); // 장 점수·진도 기록이 붙고 다음 동기화까지
	expect(await asked(page)).toBe('');
	await expect(page.locator('.edu-toast')).toBeHidden(); // 배경 동기화는 알리지 않는다
	expect(await idb(page, 'get', 'boundUser')).toBe(user);
	expect(((await idb(page, 'get', 'attempts:guest')) as unknown[]).length).toBe(1);
	expect(posts.some((b) => b.includes(guestAttempt.id))).toBe(false);
	expect(posts.some((b) => b.startsWith('/rest/v1/progress') && b.includes('"completed":true'))).toBe(false);
});

// 이미 이 계정에 연결된 기기에서 다시 로그인해도 로그인 전 기록이 있으면 묻는다(첫 로그인만이 아님)
test('연결된 기기에서 다시 로그인해도 묻는다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	await saveReturn(page, '/settings/');
	await idb(page, 'put', 'boundUser', user);
	await idb(page, 'put', 'attempts:guest', [guestAttempt]);
	const posts = await fakeLogin(page);
	await watchAsk(page);
	const done = synced(page);
	await page.goto('/auth/callback/?code=fake');
	await answerAsk(page, 'accept');
	await expect(page).toHaveURL(/\/settings\/$/);
	await done;
	expect(await asked(page)).toContain('풀이 1건');
	expect(((await idb(page, 'get', `attempts:${user}`)) as { id: string }[]).map((a) => a.id)).toEqual([guestAttempt.id]);
	expect(posts.some((b) => b.includes(guestAttempt.id))).toBe(true);
});

// 설정의 "계정에 올리기": 묻는 창에서 "이 기기에만 두기"를 골랐거나 놓친 기록을 나중에 올린다
test('설정에서 로그인 전 기록을 올린다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	await page.goto('/favicon.svg');
	await idb(page, 'put', 'boundUser', user);
	await idb(page, 'put', 'sessionUser', user);
	await idb(page, 'put', 'attempts:guest', [guestAttempt]);
	const posts = await fakeLogin(page, true);
	await page.goto('/settings/');
	const button = page.getByRole('button', { name: '계정에 올리기' });
	await expect(page.locator('.account .guest-upload')).toContainText('로그인 전 기록 1건(풀이 1건, 진도 0장)');
	await expect(page.locator('.account-sync')).toContainText('마지막 동기화: 방금 · 안 올라간 기록 0건'); // 첫 동기화가 끝난 뒤
	expect(posts.some((b) => b.includes(guestAttempt.id))).toBe(false); // 누르기 전에는 안 올라간다
	await button.click();
	await expect(page.locator('.edu-toast')).toContainText('로그인 전 기록 1건을 계정에 올렸다.');
	expect(posts.some((b) => b.includes(guestAttempt.id))).toBe(true);
	await expect(button).toHaveCount(0);
	expect(((await idb(page, 'get', 'attempts:guest')) as unknown[]).length).toBe(0);
});

// 첫 화면에도 같은 알림이 있다. 누르기 전에는 올리지 않는다.
test('첫 화면에서 로그인 전 기록을 올린다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	await page.goto('/favicon.svg');
	await idb(page, 'put', 'boundUser', user);
	await idb(page, 'put', 'sessionUser', user);
	await idb(page, 'put', 'attempts:guest', [guestAttempt]);
	const posts = await fakeLogin(page, true);
	const done = synced(page);
	await page.goto('/');
	await done;
	await page.waitForTimeout(500);
	const box = page.locator('.guest-upload');
	await expect(box).toContainText('아직 계정에 안 올린 로그인 전 기록 1건');
	await expect(page.locator('.edu-toast')).toBeHidden(); // 배경 동기화는 알리지 않는다
	expect(posts.some((b) => b.includes(guestAttempt.id))).toBe(false);
	await box.getByRole('button', { name: '계정에 올리기' }).click();
	await expect(page.locator('.edu-toast')).toContainText('로그인 전 기록 1건을 계정에 올렸다.');
	expect(posts.some((b) => b.includes(guestAttempt.id))).toBe(true);
	await expect(box).toHaveCount(0);
	expect(((await idb(page, 'get', 'attempts:guest')) as unknown[]).length).toBe(0);
});

// 재로그인 때 취소하면 guest 풀이·진도는 그대로 남고 올라가지 않는다
test('연결된 기기에서 다시 로그인해 취소하면 올리지 않는다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	await saveReturn(page, '/settings/');
	await idb(page, 'put', 'boundUser', user);
	await idb(page, 'put', 'attempts:guest', [guestAttempt]);
	await idb(page, 'put', 'progress:guest', [guestProgress]);
	const posts = await fakeLogin(page);
	await watchAsk(page);
	const done = synced(page);
	await page.goto('/auth/callback/?code=fake');
	await answerAsk(page, 'dismiss');
	await expect(page).toHaveURL(/\/settings\/$/);
	await done;
	expect(await asked(page)).toContain('풀이 1건, 진도 1장');
	await expect(page.locator('.guest-upload')).toContainText('로그인 전 기록 2건'); // 설정에서 나중에 올릴 수 있게 알린다
	expect(((await idb(page, 'get', 'attempts:guest')) as unknown[]).length).toBe(1);
	expect(((await idb(page, 'get', 'progress:guest')) as unknown[]).length).toBe(1);
	expect(posts.some((b) => b.includes(guestAttempt.id) || (b.startsWith('/rest/v1/progress') && b.includes('ch01')))).toBe(false);
});

// 묻는 창을 Esc로 닫아도 거절과 같다: 로그인 전 풀이·진도는 그대로 남고 올라가지 않는다
test('묻는 창을 Esc로 닫으면 올리지 않는다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	await saveReturn(page, '/settings/');
	await idb(page, 'put', 'attempts:guest', [guestAttempt]);
	await idb(page, 'put', 'progress:guest', [guestProgress]);
	const posts = await fakeLogin(page);
	const done = synced(page);
	await page.goto('/auth/callback/?code=fake');
	await expect(page.getByRole('dialog')).toBeVisible();
	await page.keyboard.press('Escape');
	await expect(page).toHaveURL(/\/settings\/$/);
	await done;
	expect(((await idb(page, 'get', 'attempts:guest')) as unknown[]).length).toBe(1);
	expect(((await idb(page, 'get', 'progress:guest')) as unknown[]).length).toBe(1);
	expect(((await idb(page, 'get', `attempts:${user}`)) as unknown[] | undefined) ?? []).toEqual([]);
	expect(posts.some((b) => b.includes(guestAttempt.id) || (b.startsWith('/rest/v1/progress') && b.includes('ch01')))).toBe(false);
});

// 다른 계정에 묶인 기기: 묻지 않고, 합치지도 보내지도 않고 로그인을 거부한다
test('다른 계정에 묶인 기기는 묻지 않고 거부한다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	await saveReturn(page, '/settings/');
	await idb(page, 'put', 'boundUser', '00000000-0000-4000-8000-0000000000ff');
	await idb(page, 'put', 'attempts:guest', [guestAttempt]);
	const posts = await fakeLogin(page);
	await watchAsk(page);
	await page.goto('/auth/callback/?code=fake');
	await expect(page.locator('#msg')).toContainText('다른 계정에 연결되어 있습니다');
	expect(await asked(page)).toBe('');
	await expect(page.getByRole('dialog')).toHaveCount(0);
	expect(await idb(page, 'get', `attempts:${user}`)).toBeUndefined();
	expect(((await idb(page, 'get', 'attempts:guest')) as unknown[]).length).toBe(1);
	expect(posts).toEqual([]);
});

