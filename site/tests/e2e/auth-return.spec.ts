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

async function fakeLogin(page: Page) {
	const ref = new URL(supabaseUrl!).hostname.split('.')[0];
	const b64 = (o: object) => Buffer.from(JSON.stringify(o)).toString('base64url');
	const exp = Math.floor(Date.now() / 1000) + 3600;
	const token = `${b64({ alg: 'HS256', typ: 'JWT' })}.${b64({ sub: user, role: 'authenticated', exp })}.sig`;
	const session = { access_token: token, token_type: 'bearer', expires_in: 3600, expires_at: exp, refresh_token: 'r', user: { id: user, aud: 'authenticated', role: 'authenticated' } };
	await page.route(`${supabaseUrl}/**`, (route) => {
		const u = new URL(route.request().url());
		const body = u.pathname === '/auth/v1/token' ? JSON.stringify(session) : '[]';
		return route.fulfill({ status: 200, contentType: 'application/json', body }).catch(() => {});
	});
	// signInWithOAuth가 남기는 PKCE 검증값(저장 형식: JSON 문자열 "검증값/복귀종류")
	await page.evaluate((k) => localStorage.setItem(k, JSON.stringify('v'.repeat(43) + '/')), `sb-${ref}-auth-token-code-verifier`);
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

// 로그인 전에 만 14세 이상인지 묻는다. 취소하면 GitHub 인증으로 가지 않는다(개인정보 처리 안내 OPS-06).
test('로그인은 연령 확인 뒤에만 시작한다', async ({ page }) => {
	test.skip(!supabaseUrl, 'site/.env에 Supabase 주소가 없으면 로그인이 꺼져 있다');
	const authorize: string[] = [];
	await page.route(`${supabaseUrl}/auth/v1/authorize**`, (route) => (authorize.push(route.request().url()), route.abort()));
	await page.goto('/settings/');
	await expect(page.locator('.account-help', { hasText: '만 14세 미만은 로그인하지 않는다' })).toContainText('이 기기에 있던 풀이 기록과 진도도 계정으로 올라간다');
	let text = '';
	page.once('dialog', (d) => ((text = d.message()), d.dismiss()));
	await page.getByRole('button', { name: 'GitHub으로 로그인' }).click();
	await expect.poll(() => text).toContain('만 14세 이상');
	await page.waitForTimeout(500);
	expect(authorize).toEqual([]);
	page.once('dialog', (d) => d.accept());
	await page.getByRole('button', { name: 'GitHub으로 로그인' }).click();
	await expect.poll(() => authorize.length).toBe(1);
	expect(authorize[0]).toContain('provider=github');
});
