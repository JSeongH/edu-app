// 읽던 절에서 이어 읽기와 장 마무리(점수, 틀린 문제, 다음 복습, 다음 장).
import { expect, test, type Page } from '@playwright/test';

async function answerAll(page: Page) {
	const all = page.locator('.chapter-quiz .quiz');
	const n = await all.count();
	for (let i = 0; i < n; i++) {
		const q = all.nth(i);
		await q.scrollIntoViewIfNeeded();
		await q.locator('button[type=submit]').waitFor();
		const blank = q.locator('.quiz-blank input');
		if (await blank.count()) await blank.fill('틀린 답');
		else await q.locator('label').first().click();
		await q.locator('button[type=submit]').click();
		await expect(q.locator('.quiz-verdict')).toBeVisible();
	}
	return n;
}

test('읽던 절에서 이어 읽고, 장을 열기만 해서는 위치가 지워지지 않는다', async ({ page }) => {
	await page.goto('/ai/ch04/');
	await expect(page.locator('.save-badge')).toHaveText('오프라인 저장됨', { timeout: 20_000 });
	const heading = page.locator('.sl-markdown-content h2').nth(5);
	const id = (await heading.getAttribute('id'))!;
	await heading.evaluate((h) => scrollTo(0, h.getBoundingClientRect().top + scrollY - 90));
	await page.waitForTimeout(900);
	await page.goto('/ai/ch04/'); // 메뉴로 다시 열면 맨 위다. 스크롤하지 않고 나간다
	await expect(page.locator('.save-badge')).toHaveText('오프라인 저장됨', { timeout: 20_000 });
	for (const from of ['/', '/ai/']) {
		await page.goto(from);
		const link = page.getByRole('link', { name: '이어서 읽기' });
		await expect(link).toHaveAttribute('href', `/ai/ch04/#${encodeURIComponent(id)}`);
		await link.click();
		await expect(heading).toBeInViewport();
		expect(await page.evaluate(() => scrollY)).toBeGreaterThan(1000);
	}
});

test('장을 다 풀면 마지막 문제 아래에 결과가 나오고 첫 화면도 다음 장을 권한다', async ({ page }) => {
	await page.goto('/c/ch06/');
	const n = await answerAll(page);
	const end = page.locator('.chapter-end');
	await end.scrollIntoViewIfNeeded(); // 화면에 들어올 때 켜진다(client:visible)
	await expect(end).toContainText(`이 장을 마쳤다. ${n}문항 중`);
	await expect(end).toContainText('부터 오늘의 복습에 다시 나온다');
	await expect(end.getByRole('link', { name: '다음 장 읽기' })).toHaveAttribute('href', '/c/ch07/');
	// 틀린 문항의 번호를 누르면 그 문제로 간다(어느 문항이 틀리는지는 퀴즈 내용에 따라 다르다)
	const wrong = end.getByRole('link', { name: /^\d+번$/ }).last();
	const no = parseInt(await wrong.innerText(), 10);
	await wrong.click();
	await expect(page.locator('.chapter-quiz .quiz').nth(no - 1)).toBeInViewport();
	await page.goto('/');
	await expect(page.locator('.today-card')).toContainText('C 언어 6장을 마쳤다 · 다음은 7장');
	await expect(page.locator('.today-card').getByRole('link', { name: '다음 장 읽기' })).toHaveAttribute('href', '/c/ch07/');
	await expect(page.locator('.today-review')).toContainText(`, ${n}문항이다`);
	await page.goto('/c/');
	await expect(page.getByRole('link', { name: '다음 장 읽기' })).toHaveAttribute('href', '/c/ch07/');
});
