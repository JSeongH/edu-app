// G8-2 manifest·서비스 워커, G8-3 저장한 장은 오프라인에서 열림, 저장 안 한 장은 안내 페이지.
import { expect, test } from '@playwright/test';

test('manifest 필수 항목', async ({ request }) => {
	const m = await (await request.get('/manifest.webmanifest')).json();
	expect(m).toMatchObject({ lang: 'ko', display: 'standalone', start_url: '/' });
	expect(m.icons.map((i: { sizes: string }) => i.sizes)).toEqual(expect.arrayContaining(['192x192', '512x512']));
	expect(m.icons.some((i: { purpose?: string }) => i.purpose === 'maskable')).toBe(true);
});

test('저장한 장은 오프라인에서 그림까지 열린다', async ({ page, context }) => {
	await page.goto('/ai/ch04/');
	await expect(page.locator('.save-badge')).toHaveText('오프라인 저장됨', { timeout: 20_000 });
	expect(await page.evaluate(() => !!navigator.serviceWorker.controller)).toBe(true);
	await context.setOffline(true);
	await page.reload();
	await expect(page.locator('h1')).toContainText('선형 회귀');
	const img = page.locator('.edu-figure img:visible').first();
	await img.scrollIntoViewIfNeeded();
	await expect.poll(() => img.evaluate((i: HTMLImageElement) => i.complete && i.naturalWidth > 0)).toBe(true);
	await page.goto('/ai/ch00/').catch(() => {}); // 저장하지 않은 장
	await expect(page.locator('h1')).toContainText('오프라인');
	await context.setOffline(false);
});
