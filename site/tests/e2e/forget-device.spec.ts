// SEC-07: 설정의 "이 기기 기록 지우기"는 이 기기의 기록·기기 묶임·로그인 세션을 지운다(공용 PC용).
import fs from 'node:fs';
import { expect, test, type Page } from '@playwright/test';

// 서비스 워커를 거친 요청은 page.route가 가로채지 못하므로 끈다(가짜 세션이 실제 Supabase에 닿지 않게)
test.use({ serviceWorkers: 'block' });

const supabaseUrl = /^PUBLIC_SUPABASE_URL=(.+)$/m.exec(fs.existsSync('.env') ? fs.readFileSync('.env', 'utf8') : '')?.[1]?.trim();
const user = '00000000-0000-4000-8000-000000000003';
const tokenKey = () => `sb-${new URL(supabaseUrl!).hostname.split('.')[0]}-auth-token`;

const attempt = (owner: string) => ({ id: crypto.randomUUID(), owner, questionId: 'ch01-i01', rev: 1, correct: true, answer: 0, answeredAt: new Date().toISOString() });

// 로그인한 기기: 올린 풀이 1건, 아직 안 올린 풀이 2건, 로그인 전 guest 풀이 1건(안 올림). Supabase 요청은 모두 가로챈다.
// hold가 참을 돌려주는 요청은 release()를 부를 때까지 답하지 않는다. postOk가 아니면 동기화 POST는 실패(503)한다.
type Hold = (method: string, path: string) => boolean;
async function signedInDevice(page: Page, hold: Hold = () => false, postOk = false) {
	let release!: () => void;
	const released = new Promise<void>((r) => (release = r));
	const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString('base64url');
	const exp = Math.floor(Date.now() / 1000) + 3600;
	const token = `${b64({ alg: 'HS256', typ: 'JWT' })}.${b64({ sub: user, role: 'authenticated', exp })}.sig`;
	const session = { access_token: token, token_type: 'bearer', expires_in: 3600, expires_at: exp, refresh_token: 'r', user: { id: user, aud: 'authenticated', role: 'authenticated' } };
	const auth: string[] = [];
	// 탭 모두에 적용한다(같은 시험에서 연 다른 탭의 요청도 실제 Supabase에 닿지 않게)
	await page.context().route(`${supabaseUrl}/**`, (route) => {
		const u = new URL(route.request().url());
		const method = route.request().method();
		if (u.pathname.startsWith('/auth/')) auth.push(`${method} ${u.pathname}${u.search}`);
		return (hold(method, u.pathname) ? released : Promise.resolve()).then(() => {
			// 기본은 동기화 POST를 막아 둔다(안 올린 풀이가 그대로 남게). 늦게 풀린 GET은 지운 기록을 되살리려는 서버 응답이다.
			// 첫 쪽에만 서버 풀이 1건을 주고 다음 쪽(id=gt.…)은 비워 조회가 끝나 병합(absorb)까지 가게 한다
			const first = method === 'GET' && u.pathname === '/rest/v1/attempts' && !u.searchParams.has('id');
			const body = first ? JSON.stringify([remote]) : '[]';
			return route.fulfill({ status: method === 'GET' ? 200 : postOk && !u.pathname.startsWith('/auth/') ? 201 : 503, contentType: 'application/json', body }).catch(() => {});
		});
	});
	const mine = [attempt(user), attempt(user), attempt(user)];
	const remote = { id: mine[0].id, owner: user, question_id: 'ch01-i01', rev: 1, correct: true, answer: 0, answered_at: mine[0].answeredAt };
	const guest = attempt('guest');
	const rows = {
		boundUser: user,
		sessionUser: user,
		[`attempts:${user}`]: mine,
		[`queue:${user}`]: [mine[1].id, mine[2].id],
		[`progress:${user}`]: [{ pageId: 'ch01', completed: true, lastPosition: null, updatedAt: new Date().toISOString() }],
		'attempts:guest': [guest],
		'queue:guest': [guest.id],
	};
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
	await page.evaluate(([k, v]) => localStorage.setItem(k, v), [tokenKey(), JSON.stringify(session)]);
	return { auth, release };
}

const sbKeys = (page: Page) => page.evaluate((p) => Object.keys(localStorage).filter((k) => k.startsWith(p)), tokenKey().replace('auth-token', ''));

// 지운 뒤 새로 연 화면이 로그인 전(guest) 상태로 진도를 쓰는 것은 새 사용이다. 이전 사용자의 흔적만 없어야 한다.
const oldUserKeys = async (page: Page) => (await keys(page)).filter((k) => !k.endsWith(':guest'));

async function wipe(page: Page) {
	page.once('dialog', (d) => d.accept());
	await page.getByRole('button', { name: '이 기기 기록 지우기' }).click();
	await expect(page.locator('.account-msg')).toHaveText('이 기기의 기록을 지웠다.', { timeout: 10_000 });
}

async function expectWiped(page: Page) {
	await expect(page.locator('.account-status')).toContainText('로그인하지 않음');
	await expect(page.locator('.account-status')).toContainText('풀이 기록 0건');
	expect(await oldUserKeys(page)).toEqual([]);
	expect(await sbKeys(page)).toEqual([]);
}

const keys = (page: Page) =>
	page.evaluate(
		() =>
			new Promise<string[]>((resolve) => {
				const req = indexedDB.open('keyval-store');
				req.onsuccess = () => {
					const r = req.result.transaction('keyval').objectStore('keyval').getAllKeys();
					r.onsuccess = () => resolve((r.result as string[]).sort());
				};
			}),
	);

test('취소하면 아무것도 지우지 않는다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	await signedInDevice(page);
	await page.goto('/settings/');
	await expect(page.locator('.account-status')).toContainText('로그인됨');
	const before = await keys(page);
	let text = '';
	page.once('dialog', (d) => ((text = d.message()), d.dismiss()));
	await page.getByRole('button', { name: '이 기기 기록 지우기' }).click();
	await expect.poll(() => text).toContain('올리지 않은 풀이 3건'); // 계정 2건 + guest 1건
	expect(await keys(page)).toEqual(before);
	expect(await page.evaluate((k) => localStorage.getItem(k), tokenKey())).not.toBeNull();
});

test('확인하면 이 기기의 기록·묶임·로그인을 지운다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	const { auth } = await signedInDevice(page);
	await page.goto('/settings/');
	await expect(page.locator('.account-status')).toContainText('로그인됨');
	await page.evaluate(() => sessionStorage.setItem('returnTo', '/ai/ch01/'));
	await wipe(page);
	await expectWiped(page);
	expect(await page.evaluate(() => sessionStorage.getItem('returnTo'))).toBeNull();
	// 이 세션만 끝낸다(scope=local, 다른 기기 로그인은 그대로). 서버가 실패(503)해도 기기 세션은 지워진다.
	expect(auth.filter((a) => a.includes('/logout'))).toEqual(['POST /auth/v1/logout?scope=local']);
	// 다시 열어도 로그인·기록이 되살아나지 않는다
	await page.reload();
	await expectWiped(page);
});

test('로그아웃 응답이 오지 않아도 기록을 지운다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	await signedInDevice(page, (_m, path) => path === '/auth/v1/logout');
	await page.goto('/settings/');
	await expect(page.locator('.account-status')).toContainText('로그인됨');
	await wipe(page);
	await expectWiped(page);
});

test('지운 뒤 늦게 온 동기화 응답이 기록을 되살리지 않는다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	let held = 0;
	const { release } = await signedInDevice(page, (m, path) => m === 'GET' && path.startsWith('/rest/v1/') && ++held > 0, true);
	await page.goto('/settings/');
	await expect.poll(() => held).toBeGreaterThan(0); // 동기화가 서버 응답을 기다리는 중
	await wipe(page);
	release();
	await page.waitForTimeout(1500);
	await expectWiped(page);
});

// 받는 탭은 지우기가 끝난 뒤에 새로고침해야 한다. 먼저 새로고침하면 옛 기록을 다시 읽는다.
test('다른 탭은 쓰기를 멈추고 다 지운 뒤에 새로고침한다', async ({ page, context }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	let held = 0;
	const { release } = await signedInDevice(page, (m, path) => m === 'GET' && path.startsWith('/rest/v1/') && ++held > 0, true);
	await page.goto('/ai/ch01/');
	await expect.poll(() => held).toBeGreaterThan(0); // 이 탭의 동기화가 응답을 기다리는 중
	// 이 탭이 열릴 때마다 그 순간의 이전 사용자 기록 키 수를 남긴다(새로고침해도 남게 sessionStorage에)
	await page.addInitScript(() => {
		const req = indexedDB.open('keyval-store');
		req.onsuccess = () => {
			const r = req.result.transaction('keyval').objectStore('keyval').getAllKeys();
			r.onsuccess = () => {
				const n = (r.result as string[]).filter((k) => !k.endsWith(':guest')).length;
				sessionStorage.setItem('keysAtLoad', JSON.stringify([...JSON.parse(sessionStorage.getItem('keysAtLoad') ?? '[]'), n]));
			};
		};
	});
	const other = await context.newPage();
	await other.goto('/settings/');
	await expect(other.locator('.account-status')).toContainText('로그인됨');
	const reloaded = page.waitForEvent('load');
	await wipe(other);
	await reloaded;
	release();
	await page.waitForTimeout(1500);
	// 새로고침은 다 지운 뒤 한 번이어야 한다(먼저 새로고침하면 옛 기록이 있는 채로 열린다)
	expect(await page.evaluate(() => JSON.parse(sessionStorage.getItem('keysAtLoad') ?? '[]'))).toEqual([0]);
	expect(await oldUserKeys(page)).toEqual([]);
	expect(await sbKeys(page)).toEqual([]);
	await expectWiped(other);
	await other.reload();
	await expectWiped(other);
});

// 지우는 중에 새로 연 탭은 공유 표시를 보고 쓰지 않는다
test('지우는 중에 연 탭도 쓰지 않는다', async ({ page, context }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	// 로그아웃 응답을 붙잡아 지우기를 3초 남짓 끌게 한다
	await signedInDevice(page, (_m, path) => path === '/auth/v1/logout', true);
	await page.goto('/settings/');
	await expect(page.locator('.account-status')).toContainText('로그인됨');
	page.once('dialog', (d) => d.accept());
	await page.getByRole('button', { name: '이 기기 기록 지우기' }).click();
	await expect(page.locator('.account-msg')).toHaveText('지우는 중…');
	const late = await context.newPage();
	await late.goto('/ai/ch02/'); // 진도 기록을 쓰려는 장
	await expect(page.locator('.account-msg')).toHaveText('이 기기의 기록을 지웠다.', { timeout: 10_000 });
	await late.waitForTimeout(1500);
	expect(await oldUserKeys(page)).toEqual([]);
	expect(await sbKeys(page)).toEqual([]);
	await expect(page.locator('.account-status')).toContainText('로그인하지 않음');
});
