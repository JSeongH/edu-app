import { existsSync } from 'node:fs';
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

test.skip(!existsSync('dist/js/index.html'), 'JavaScript 과목이 빌드되지 않았다');

const modes = [
	{ name: 'call-stack', path: '/js/ch11/', result: '파일 끝' },
	{ name: 'event-loop', path: '/js/ch11/', result: '타이머' },
	{ name: 'event-propagation', path: '/js/ch10/', result: '부모 버블링' },
];

for (const { name, path, result } of modes) {
	test(`${name}은 키보드로 조작할 수 있다`, async ({ page }) => {
		await page.goto(path);
		const figure = page.locator(`[data-interactive="${name}"]`);
		const next = figure.getByRole('button', { name: '다음 단계' });
		await expect(next).toBeVisible();
		await next.focus();
		for (let step = 0; step < 4; step++) await next.press('Enter');
		await expect(figure.locator('dd').last()).toContainText(result);
		await figure.getByRole('button', { name: '처음부터' }).press('Enter');
		await expect(figure.getByRole('status')).toContainText('1/');
	});
}

test('중단 옵션에서 부모 버블링을 건너뛴다', async ({ page }) => {
	await page.goto('/js/ch10/');
	const figure = page.locator('[data-interactive="event-propagation"]');
	await figure.getByRole('checkbox').check();
	const next = figure.getByRole('button', { name: '다음 단계' });
	await next.press('Enter');
	await next.press('Enter');
	await expect(figure.getByRole('status')).toContainText('부모 버블링을 건너뛴다');
	const visible = figure.locator('dd').last().getByRole('listitem');
	const actual = await page.evaluate(() => {
		const parent = document.createElement('div');
		const button = document.createElement('button');
		parent.append(button);
		const output: string[] = [];
		parent.addEventListener('click', () => output.push('부모 캡처'), { capture: true });
		button.addEventListener('click', (event) => {
			output.push('버튼 대상');
			event.stopPropagation();
		});
		parent.addEventListener('click', () => output.push('부모 버블링'));
		button.click();
		return output;
	});
	await expect(visible).toHaveText(actual);
});

test('this 그림에서 함수 정의와 호출 모양을 변경한다', async ({ page }) => {
	await page.goto('/js/ch06/');
	const figure = page.locator('[data-interactive="this-rules"]');
	await expect(figure.getByRole('combobox', { name: '함수 정의', exact: true }).locator('option')).toHaveCount(3);
	await expect(figure.getByRole('combobox', { name: '호출 방식', exact: true }).locator('option')).toHaveCount(6);
	await figure.getByRole('combobox', { name: '함수 정의', exact: true }).selectOption('2');
	await figure.getByRole('combobox', { name: '호출 방식', exact: true }).selectOption('4');
	await expect(figure.getByRole('status')).toContainText('TypeError');
	await figure.getByRole('combobox', { name: '함수 정의', exact: true }).selectOption('0');
	await expect(figure.getByRole('status')).toContainText('새 객체');
});

test('인쇄용 보기와 스크립트를 끈 브라우저에서도 설명을 읽을 수 있다', async ({ browser, page }) => {
	const context = await browser.newContext({ javaScriptEnabled: false });
	try {
		const staticPage = await context.newPage();
		await staticPage.goto('/js/ch11/');
		await expect(staticPage.locator('img[src$="/ch11_queues.light.svg"]')).toBeAttached();
		await expect(staticPage.getByRole('button', { name: '다음 단계' })).toHaveCount(0);
	} finally {
		await context.close();
	}
	await page.goto('/print/js/ch06/');
	await expect(page.locator('[data-interactive="this-rules"]')).toHaveCount(0);
	await expect(page.locator('img[src$="/ch06_calls.light.svg"]')).toBeAttached();
	await expect(page.getByRole('cell', { name: 'new cat.hello()', exact: true })).toBeVisible();
});

test('중첩 예약을 추가하면 두 번째 마이크로태스크가 타이머 전에 실행된다', async ({ page }) => {
	await page.goto('/js/ch11/');
	const figure = page.locator('[data-interactive="event-loop"]');
	await figure.getByRole('checkbox').check();
	const next = figure.getByRole('button', { name: '다음 단계' });
	for (let step = 0; step < 4; step++) await next.press('Enter');
	await expect(figure.locator('dd').last().getByRole('listitem')).toHaveText(['동기', '첫 Promise', '다음 Promise', '타이머']);
});


for (const theme of ['light', 'dark'] as const) {
	test(`조작형 그림은 ${theme} 테마의 좁은 화면에서 읽을 수 있다`, async ({ page }) => {
		await page.setViewportSize({ width: 360, height: 780 });
		await page.emulateMedia({ colorScheme: theme });
		for (const path of ['/js/ch06/', '/js/ch10/', '/js/ch11/']) {
			await page.goto(path);
			await page.locator('html').evaluate((root, preference) => root.dataset.theme = preference, theme);
			const figures = page.locator('[data-interactive] .js-trace');
			await expect(figures.first()).toBeVisible();
			const wide = await figures.evaluateAll((items) => items.some((item) => item.scrollWidth > item.clientWidth + 1));
			expect(wide, path).toBe(false);
			const result = await new AxeBuilder({ page })
				.include('[data-interactive]')
				.withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
				.analyze();
			expect(result.violations.map(({ id }) => id), path).toEqual([]);
		}
	});
}
