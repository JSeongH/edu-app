// 디자인 비평에서 고친 것: 보기 설정, 메뉴의 부 묶음, 과목 홈 순서, 참고 자료 링크, 읽는 중 표시, 설정 화면, 좁은 표.
import { expect, test } from '@playwright/test';

test('보기 설정: 열고, 글자를 키우고, Esc와 바깥 누르기로 닫는다', async ({ page }) => {
	await page.setViewportSize({ width: 1440, height: 900 });
	await page.goto('/ai/ch04/');
	const btn = page.getByRole('button', { name: '보기 설정' });
	const bigger = page.locator('.header').getByRole('button', { name: /글자 크게/ });
	await expect(bigger).toBeHidden();
	await btn.click();
	await bigger.click();
	await expect(page.locator('html')).toHaveAttribute('data-font', '1');
	await page.keyboard.press('Escape');
	await expect(bigger).toBeHidden();
	await expect(btn).toBeFocused();
	await btn.click();
	await expect(bigger).toBeVisible();
	await page.locator('h1').click();
	await expect(bigger).toBeHidden();
});

test('휴대폰: 보기 설정은 메뉴 안에 펼쳐져 있고, 가장 큰 글자에서도 복습으로 바로 간다', async ({ page }) => {
	await page.setViewportSize({ width: 360, height: 800 });
	await page.goto('/ai/ch04/');
	await page.locator('button.sl-menu-button').click();
	const bigger = page.getByRole('button', { name: /글자 크게/ });
	for (let i = 0; i < 3; i++) await bigger.click();
	await page.reload();
	const review = page.getByRole('link', { name: '오늘의 복습' }).first();
	await expect(review).toBeVisible();
	expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
	await review.click();
	await expect(page).toHaveURL('/review/');
});

test('전체 메뉴: AI 장은 부로 묶이고 읽는 장이 든 부만 펼쳐진다', async ({ page }) => {
	await page.setViewportSize({ width: 1440, height: 900 });
	await page.goto('/ai/ch30/');
	await page.getByRole('button', { name: /전체 메뉴/ }).click();
	const open = page.locator('.sidebar-content details details[open] > summary');
	await expect(open).toHaveText([/6부 이미지 생성과 이해/]);
	expect(await page.locator('.sidebar-content a[href^="/ai/ch"]').count()).toBe(51);
	// 묶어도 이전·다음 장 순서는 그대로다(부가 바뀌는 자리)
	await page.goto('/ai/ch05/');
	await expect(page.locator('.pagination-links a[rel="next"]')).toHaveAttribute('href', '/ai/ch06/');
	await expect(page.locator('.pagination-links a[rel="prev"]')).toHaveAttribute('href', '/ai/ch04/');
});

test('과목 홈은 이어볼 장이 소개보다 먼저, 첫 화면은 읽는 중인 장을 보인다', async ({ page }) => {
	await page.goto('/ai/ch04/');
	await expect(page.locator('.save-badge')).toHaveText('오프라인 저장됨', { timeout: 20_000 });
	await page.goto('/ai/');
	const y = (s: string) => page.locator(s).evaluate((e) => e.getBoundingClientRect().top);
	expect(await y('.course-next')).toBeLessThan(await y('.course-intro'));
	await expect(page.locator('.course-intro')).toContainText('파이썬 문법을 읽을 수 있으면');
	await page.goto('/');
	await expect(page.locator('[data-subject="ai"] .subject-count')).toContainText('4장 읽는 중');
	await expect(page.locator('.subject-count', { hasText: '읽는 중' })).toHaveCount(1);
	await expect(page.locator('.subject-cells .is-reading')).toHaveCount(1);
});

test('참고 자료는 이름에 링크가 걸리고, 인쇄용에는 주소가 남는다', async ({ page }) => {
	await page.goto('/ai/ch04/');
	const link = page.getByRole('link', { name: 'numpy.errstate' });
	await expect(link).toHaveAttribute('href', 'https://numpy.org/doc/stable/reference/generated/numpy.errstate.html');
	expect(await page.locator('.sl-markdown-content li a').evaluateAll((as) => as.filter((a) => /^https?:/.test(a.textContent!)).length)).toBe(0);
	await page.goto('/print/ai/ch04/');
	const after = await page.getByRole('link', { name: 'numpy.errstate' }).evaluate((a) => getComputedStyle(a, '::after').content);
	expect(after).toContain('https://numpy.org/doc/stable/reference/generated/numpy.errstate.html');
});

test('휴대폰: 목표 표의 첫 칸이 낱말 중간에서 잘리지 않는다', async ({ page }) => {
	await page.setViewportSize({ width: 390, height: 844 });
	await page.goto('/ai/ch04/');
	const cell = page.locator('.sl-markdown-content table').first().locator('tbody td').first();
	// 띄어쓰기와 가운뎃점 사이의 낱말이 저마다 한 줄에 있다
	const lines = await cell.evaluate((td) => {
		const t = td.firstChild!;
		return Math.max(
			...[...t.textContent!.matchAll(/[^\s·]+/g)].map((m) => {
				const r = document.createRange();
				r.setStart(t, m.index);
				r.setEnd(t, m.index + m[0].length);
				return r.getClientRects().length;
			}),
		);
	});
	expect(lines).toBe(1);
	expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
});

test('설정: 제목 크기가 모두 같고 기록 지우기 설명이 한곳에 있다', async ({ page }) => {
	await page.goto('/settings/');
	const sizes = await page.locator('main h2').evaluateAll((hs) => hs.map((h) => getComputedStyle(h).fontSize));
	expect(sizes.length).toBeGreaterThan(3);
	expect(new Set(sizes).size).toBe(1);
	await expect(page.getByRole('region', { name: '이 기기 기록 지우기' })).toContainText('계정 삭제 요청');
});
