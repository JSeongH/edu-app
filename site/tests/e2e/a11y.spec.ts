// G7-1: axe WCAG 2.2 A·AA 위반 0 (라이트·다크). G6-4(터치 대상 24px)는 wcag22aa의 target-size 규칙.
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';
import { pageGroups } from './pages';

for (const theme of ['light', 'dark']) {
	for (const [i, pages] of pageGroups.entries()) test(`접근성 ${theme} ${i + 1}/${pageGroups.length}`, async ({ page }) => {
		test.setTimeout(300_000); // axe는 긴 장에서 오래 걸린다
		await page.addInitScript((t) => localStorage.setItem('starlight-theme', t), theme);
		for (const url of pages) {
			await page.goto(url);
			await page.evaluate(() => document.querySelectorAll('details').forEach((d) => (d.open = true)));
			const res = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
			const v = res.violations.map((x) => `${x.id}: ${x.nodes.length}곳 (${x.nodes[0]?.target.join(' ')})`);
			expect(v, `${url} ${theme}`).toEqual([]);
		}
	});
}
