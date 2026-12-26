// 2026-12-26 QA에서 고친 것이 되돌아가지 않는지 본다.
import { expect, test } from '@playwright/test';

test('메뉴를 열면 지금 보는 뒤쪽 장이 화면 안에 있다', async ({ page }) => {
	for (const [width, button] of [[390, 'button.sl-menu-button'], [1440, '.panel-toggle[data-panel="left"]']] as const) {
		await page.setViewportSize({ width, height: 844 });
		await page.goto('/ai/ch45/');
		await page.locator(button).click();
		await expect(page.locator('#starlight__sidebar a[aria-current="page"]')).toBeInViewport({ ratio: 1 });
		expect(await page.evaluate(() => scrollY)).toBe(0);
	}
});

test('없는 주소: 홈과 복습으로 갈 수 있다', async ({ page }) => {
	await page.goto('/404.html');
	const main = page.locator('main');
	await expect(main.getByRole('link', { name: '학습 홈' })).toHaveAttribute('href', '/');
	await expect(main.getByRole('link', { name: '오늘의 복습' })).toHaveAttribute('href', '/review/');
	await expect(page.locator('h1')).toHaveCount(1);
});

test('그림은 받기 전에 자리를 잡는다', async ({ page }) => {
	await page.goto('/c/ch06/');
	const missing = await page.locator('.edu-figure img').evaluateAll((a) => a.filter((i) => !i.getAttribute('width') || !i.getAttribute('height')).length);
	expect(missing).toBe(0);
	const ratio = await page.locator('.edu-figure img:visible').first().evaluate((i) => i.clientWidth / i.clientHeight);
	expect(ratio).toBeCloseTo(680 / 250, 1);
});

test('채점 표시가 유형 이름을 가리지 않는다', async ({ page }) => {
	await page.goto('/ai/ch04/');
	const q = page.locator('[data-qid="ch04-i04"]');
	await q.scrollIntoViewIfNeeded();
	await q.locator('button[type="submit"]').waitFor();
	await q.locator('label').first().click();
	await q.locator('button[type="submit"]').click();
	const gap = await q.locator('.quiz-no').evaluate((el) => {
		const text = document.createRange();
		text.selectNode(el.firstChild!);
		return el.querySelector('.quiz-mark')!.getBoundingClientRect().left - text.getBoundingClientRect().right;
	});
	expect(gap).toBeGreaterThan(0);
});

test('본문 중간 문제 상자의 이름이 서로 다르다', async ({ page }) => {
	await page.goto('/ai/ch04/');
	const names = await page.locator('.inline-quiz').evaluateAll((a) => a.map((e) => e.getAttribute('aria-label')));
	expect(names.length).toBeGreaterThan(1);
	expect(new Set(names).size).toBe(names.length);
});

test('테마 이름이 잘리지 않는다', async ({ page }) => {
	await page.setViewportSize({ width: 1440, height: 900 });
	await page.goto('/ai/ch04/');
	await page.locator('.header .view-toggle').click();
	const room = await page.locator('.header starlight-theme-select select').first().evaluate((s: HTMLSelectElement) => {
		const c = getComputedStyle(s);
		const ctx = document.createElement('canvas').getContext('2d')!;
		ctx.font = c.font;
		return [...s.options].map((o) => {
			s.value = o.value;
			return s.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight) - ctx.measureText(o.text).width;
		});
	});
	// 어느 이름을 골라도 잘리지 않고, 이름과 화살표 사이가 벌어지지도 않는다
	for (const r of room) {
		expect(r).toBeGreaterThanOrEqual(-1);
		expect(r).toBeLessThan(12);
	}
});
