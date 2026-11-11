// 원고 변환 회귀 검사: 의도하지 않은 취소선이 없고, 실습 파일 링크는 내려받기로 동작한다.
import { expect, test } from '@playwright/test';
import { chapters } from './pages';

for (const ch of chapters) {
	test(`${ch} 취소선 없음, 노트북은 내려받기`, async ({ page }) => {
		await page.goto(`/ai/${ch}/`);
		await expect(page.locator('main del, main s')).toHaveCount(0);
		const links = page.locator('main a[href$=".ipynb"]');
		expect(await links.count()).toBeGreaterThan(0);
		for (const a of await links.all()) await expect(a).toHaveAttribute('download', /\.ipynb$/);
		const [download] = await Promise.all([page.waitForEvent('download'), links.first().click()]);
		expect(download.suggestedFilename()).toMatch(/^ch\d\d_.*\.ipynb$/);
	});
}
