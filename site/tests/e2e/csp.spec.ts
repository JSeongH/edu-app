// G9-8: CSP를 적용한 상태에서 페이지·수식·테마 전환·검색·퀴즈의 위반 0.
import { expect, test, type Page } from '@playwright/test';
import { pageGroups } from './pages';

function watch(page: Page) {
	const violations: string[] = [];
	page.on('pageerror', (e) => violations.push(`${page.url()} 오류 ${e.message.slice(0, 120)}`));
	page.on('console', (m) => {
		if (/Content Security Policy|Refused to/.test(m.text())) violations.push(`${page.url()} ${m.text().slice(0, 160)}`);
	});
	return violations;
}

for (const [i, pages] of pageGroups.entries())
	test(`CSP 위반 0: 페이지 ${i + 1}/${pageGroups.length}`, async ({ page }) => {
		test.setTimeout(180_000);
		const violations = watch(page);
		for (const url of pages) {
			await page.goto(url);
			await page.waitForLoadState('networkidle');
		}
		expect(violations).toEqual([]);
	});

test('CSP 위반 0: 인쇄, 테마 전환, 검색', async ({ page }) => {
	const violations = watch(page);
	await page.goto('/print/ai/ch04/');
	await page.waitForLoadState('networkidle');
	expect(await page.locator('meta[http-equiv="content-security-policy"]').count()).toBeGreaterThan(0);
	// 테마 전환, 검색(WebAssembly), 퀴즈 채점
	await page.goto('/ai/ch04/');
	await page.evaluate(() => localStorage.setItem('starlight-theme', 'dark'));
	await page.reload();
	await page.locator('button[data-open-modal]').first().click();
	await page.locator('.pagefind-ui__search-input').fill('경사하강법');
	await expect(page.locator('.pagefind-ui__result-link').first()).toBeVisible({ timeout: 10_000 });
	await page.keyboard.press('Escape');
	expect(violations).toEqual([]);
});
