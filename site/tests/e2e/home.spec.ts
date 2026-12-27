// 첫 화면의 이어서 읽기, 과목 홈의 이어서 볼 장, 머리글의 복습 링크, 빨간 펜 채점 표시.
import { expect, test } from '@playwright/test';

test('첫 화면: 처음에는 첫 장, 장을 연 뒤에는 그 장 이름과 함께 이어서 읽기', async ({ page }) => {
	await page.goto('/');
	await expect(page.locator('h1')).toHaveCount(1);
	await expect(page.getByRole('link', { name: '첫 장 열기' })).toHaveAttribute('href', '/ai/ch00/');
	await expect(page.locator('main').getByRole('link', { name: '오늘의 학습', exact: true })).toHaveAttribute('href', '/daily/');
	await page.goto('/ai/ch04/');
	await expect(page.locator('.save-badge')).toHaveText('오프라인 저장됨', { timeout: 20_000 }); // 진도 기록은 이 표시보다 먼저 시작한다
	await page.goto('/');
	await expect(page.locator('.today-title')).toHaveText('학습이란: 선형 회귀를 직접');
	await expect(page.getByRole('link', { name: '이어서 읽기' })).toHaveAttribute('href', '/ai/ch04/');
	await page.goto('/ai/');
	await expect(page.locator('.course-next')).toContainText('4장 학습이란: 선형 회귀를 직접');
	await expect(page.getByRole('link', { name: '이어서 읽기' })).toHaveAttribute('href', '/ai/ch04/');
});

test('머리글에서 오늘의 복습으로 바로 간다', async ({ page }) => {
	for (const width of [390, 1440]) {
		await page.setViewportSize({ width, height: 900 });
		await page.goto('/ai/ch04/');
		await page.locator('header .header-review').click();
		await expect(page).toHaveURL(/\/review\/$/);
		await expect(page.locator('header .header-review')).toHaveAttribute('aria-current', 'page');
	}
});

test('틀리면 정답 보기를 알리고 빗금, 다시 풀면 지워진다', async ({ page }) => {
	await page.goto('/ai/ch04/');
	const q = page.locator('[data-qid="ch04-i04"]');
	await q.scrollIntoViewIfNeeded();
	await expect(q.locator('button[type=submit]')).toBeVisible();
	const right = q.locator('label', { hasText: '늘린다' });
	await q.locator('label').filter({ hasNotText: '늘린다' }).first().click();
	await q.getByRole('button', { name: '채점하기' }).click();
	await expect(q.locator('.quiz-mark')).toHaveCount(1);
	await expect(q.locator('.quiz-verdict')).toContainText('틀렸다');
	await expect(right).toHaveClass(/is-answer/);
	await expect(q.locator('.is-wrong')).toHaveCount(1);
	await q.getByRole('button', { name: '다시 풀기' }).click();
	await expect(q.locator('.quiz-mark')).toHaveCount(0);
});
