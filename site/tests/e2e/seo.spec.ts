// SEO-01·02: 사이트맵에는 공개 학습 페이지만, 개인 기록·안내 화면은 noindex.
import { expect, test } from '@playwright/test';
import { chapters } from './pages';

const hidden = ['/print/ai/ch04/', '/auth/callback/', '/offline/', '/review/', '/settings/'];

test('사이트맵은 처음 화면·과목 홈·장만 담는다', async ({ request }) => {
	const xml = await (await request.get('/sitemap-0.xml')).text();
	const paths = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => new URL(m[1]).pathname).sort();
	expect(paths).toEqual(['/', '/ai/', ...chapters.map((c) => `/ai/${c}/`)].sort());
});

test('사이트맵에서 뺀 페이지는 noindex', async ({ page }) => {
	for (const url of hidden) {
		await page.goto(url);
		await expect(page.locator('meta[name="robots"]'), url).toHaveAttribute('content', 'noindex');
	}
	for (const url of ['/', '/ai/', '/ai/ch04/']) {
		await page.goto(url);
		expect(await page.locator('meta[name="robots"]').count(), url).toBe(0);
	}
});
