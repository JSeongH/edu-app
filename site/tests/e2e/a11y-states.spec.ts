// 낭독 영역의 역할·본문, 알림의 표시·자동 숨김·실패 유지, 키보드 선택과 세 버튼의 aria-pressed를 직접 단언한다.
// 낭독 글 누락·선택 상태 불일치·잘못된 알림 수명은 해당 단언이, 각 화면의 WCAG 위반은 axe 위반 0 단언이 잡는다.
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

async function checkA11y(page: Page) {
	const result = await new AxeBuilder({ page })
		.withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
		.analyze();
	const violations = result.violations.map((v) => `${v.id}: ${v.nodes.length}곳 (${v.nodes[0]?.target.join(' ')})`);
	expect(violations, '현재 화면의 접근성 위반').toEqual([]);
}

async function showToast(page: Page, text: string, retry: boolean) {
	await page.evaluate((detail) => window.dispatchEvent(new CustomEvent('edu:toast', { detail })), { text, retry });
	await expect(page.locator('.edu-toast')).toBeVisible();
	await expect(page.locator('.edu-toast-text')).toHaveText(text);
	const live = page.locator('.edu-toast-live');
	await expect(live).toHaveAttribute('role', 'status');
	// 다음 그리기 프레임에서 들어오는 낭독 글을 자동 재시도로 기다린다.
	await expect(live).toHaveText(text);
}

for (const theme of ['light', 'dark']) {
	test.describe(`${theme} 화면 상태 접근성`, () => {
		test.beforeEach(async ({ page }) => {
			await page.addInitScript((t) => localStorage.setItem('starlight-theme', t), theme);
		});

		test('성공 알림: 낭독·접근성·약 4초 뒤 숨김', async ({ page }) => {
			await page.goto('/settings/');
			await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
			await expect(page.locator('.edu-toast')).toBeHidden();
			await showToast(page, '로그인 전 기록 2건을 계정에 올렸다.', false);
			await checkA11y(page);
			await expect(page.locator('.edu-toast')).toBeVisible();
			await expect(page.locator('.edu-toast')).toBeHidden({ timeout: 6_000 });
		});

		test('실패 알림: 낭독·두 버튼·접근성·4초 이후에도 유지', async ({ page }) => {
			await page.goto('/settings/');
			await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
			await showToast(page, '올리지 못했다.', true);
			const toast = page.locator('.edu-toast');
			await expect(toast.getByRole('button', { name: '다시 시도', exact: true })).toBeVisible();
			await expect(toast.getByRole('button', { name: '닫기', exact: true })).toBeVisible();
			await checkA11y(page);
			// 성공 알림의 자동 숨김 시간보다 오래 기다려 실패 알림의 유지 여부를 검사한다.
			await page.waitForTimeout(4_500);
			await expect(toast).toBeVisible();
			await expect(page.locator('.edu-toast-live')).toHaveText('올리지 못했다.');
		});

		test('빈 복습 목록: Tab 이동과 키보드 선택', async ({ page }) => {
			await page.goto('/review/');
			await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
			await expect(page.getByText('아직 푼 문항이 없다.', { exact: false })).toBeVisible();
			const group = page.getByRole('group', { name: '복습 목록', exact: true });
			const today = group.getByRole('button', { name: '오늘 복습 0', exact: true });
			const done = group.getByRole('button', { name: '오늘 푼 문제 0', exact: true });
			const wrong = group.getByRole('button', { name: '오답노트 0', exact: true });
			await expect(group.getByRole('button')).toHaveCount(3);
			await expect(today).toHaveAttribute('aria-pressed', 'true');
			await expect(done).toHaveAttribute('aria-pressed', 'false');
			await expect(wrong).toHaveAttribute('aria-pressed', 'false');
			// 포커스를 강제로 주지 않고 실제 Tab 순서로 목표 버튼까지 이동한다.
			for (let i = 0; i < 100; i++) {
				await page.keyboard.press('Tab');
				if (await done.evaluate((button) => button === document.activeElement)) break;
			}
			await expect(done).toBeFocused();
			await page.keyboard.press(theme === 'light' ? 'Enter' : 'Space');
			await expect(done).toHaveAttribute('aria-pressed', 'true');
			await expect(today).toHaveAttribute('aria-pressed', 'false');
			await expect(wrong).toHaveAttribute('aria-pressed', 'false');
			await expect(page.getByText('오늘 푼 문제가 없다.', { exact: false })).toBeVisible();
			await checkA11y(page);
		});

		test('로그인하지 않은 설정 화면', async ({ page }) => {
			await page.goto('/settings/');
			await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
			await expect(page.locator('.account-status')).toContainText(/로그인하지 않음|동기화 설정이 없어 이 기기에만 저장한다\./);
			await expect(page.getByRole('button', { name: '로그아웃', exact: true })).toHaveCount(0);
			await checkA11y(page);
		});
	});
}
