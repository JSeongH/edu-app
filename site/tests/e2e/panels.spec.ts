// 양옆 패널(왼쪽 메뉴, 오른쪽 목차): 메뉴는 기본 닫힘, 목차는 기본 펼침, 버튼(마우스·키보드)으로 열고 닫으며, 바꾼 상태는 새로고침 뒤에도 남는다.
// 그림은 화면보다 좁아지면 줄이지 않고 그림 안에서 옆으로 스크롤한다.
import { expect, test } from '@playwright/test';

test('패널 기본 상태·열기·닫기·유지', async ({ page }) => {
	await page.setViewportSize({ width: 1440, height: 900 });
	await page.goto('/ai/ch04/');
	const menu = page.getByRole('button', { name: /메뉴/ });
	const toc = page.getByRole('button', { name: '목차' });
	await expect(page.locator('.sidebar-pane')).toBeHidden();
	await expect(page.locator('.right-sidebar-container')).toBeVisible();
	await expect(menu).toHaveAttribute('aria-expanded', 'false');
	await expect(toc).toHaveAttribute('aria-expanded', 'true');

	await menu.click();
	await toc.focus();
	await page.keyboard.press('Enter');
	await expect(page.locator('.sidebar-pane')).toBeVisible();
	await expect(page.locator('.right-sidebar-container')).toBeHidden();
	await expect(menu).toHaveAttribute('aria-expanded', 'true');
	await expect(toc).toHaveAttribute('aria-expanded', 'false');

	await page.reload();
	await expect(page.locator('.sidebar-pane')).toBeVisible();
	await expect(page.locator('.right-sidebar-container')).toBeHidden();
	await menu.click();
	await expect(page.locator('.sidebar-pane')).toBeHidden();
	// 메뉴를 닫으면 본문이 왼쪽 빈자리를 쓴다
	const left = await page.locator('main').evaluate((m) => m.getBoundingClientRect().left);
	expect(left).toBeLessThan(10);
});

test('좁은 화면: 패널 버튼 대신 기본 메뉴, 그림은 옆으로 스크롤', async ({ page }) => {
	await page.setViewportSize({ width: 360, height: 800 });
	await page.goto('/ai/ch04/');
	// ThemeSelect가 머리글과 모바일 메뉴에 한 번씩 그려지므로 목차 버튼은 두 개다. 모두 숨어 있어야 한다
	for (const b of await page.locator('.panel-toggle').all()) await expect(b).toBeHidden();
	const box = page.locator('.edu-figure-scroll').first();
	await box.scrollIntoViewIfNeeded();
	await expect(box).toHaveAttribute('tabindex', '0');
	const r = await box.evaluate((b) => ({ sw: b.scrollWidth, cw: b.clientWidth }));
	expect(r.sw).toBeGreaterThan(r.cw);
	await expect(page.locator('.fig-hint').first()).toBeVisible();
});

test('창 반쪽(50~72rem): 메뉴는 본문을 밀지 않는 서랍, Esc로 닫고 저장하지 않는다', async ({ page }) => {
	await page.setViewportSize({ width: 960, height: 900 });
	await page.goto('/ai/ch04/');
	const before = await page.locator('main').evaluate((m) => m.getBoundingClientRect().left);
	await page.getByRole('button', { name: /전체 메뉴/ }).click();
	await expect(page.locator('.sidebar-pane')).toBeVisible();
	const after = await page.locator('main').evaluate((m) => m.getBoundingClientRect().left);
	expect(after).toBe(before);
	await page.keyboard.press('Escape');
	await expect(page.locator('.sidebar-pane')).toBeHidden();
	await page.getByRole('button', { name: /전체 메뉴/ }).click();
	await page.reload();
	await expect(page.locator('.sidebar-pane')).toBeHidden();
});
