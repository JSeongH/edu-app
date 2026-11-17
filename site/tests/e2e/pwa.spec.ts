// G8-2 manifest·서비스 워커, G8-3 저장한 장은 오프라인에서 열림, 저장 안 한 장은 안내 페이지.
import { expect, test, type Page } from '@playwright/test';

test('manifest 필수 항목', async ({ request }) => {
	const m = await (await request.get('/manifest.webmanifest')).json();
	expect(m).toMatchObject({ name: '복습 노트 — AI 기초', short_name: '복습 노트', lang: 'ko', display: 'standalone', start_url: '/' });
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

// SEC-04: 지나가며 연 페이지 캐시(pages-v2)는 최근 50개·30일까지만. 장별 저장본은 그대로.
async function controlled(page: Page, url = '/ai/') {
	await page.goto(url);
	await page.waitForFunction(() => !!navigator.serviceWorker.controller);
}
const cacheSize = (page: Page, name: string) => page.evaluate(async (n) => ((await caches.has(n)) ? (await (await caches.open(n)).keys()).length : -1), name);

test('pages 캐시는 50개를 넘지 않는다', async ({ page }) => {
	test.setTimeout(180_000);
	await controlled(page);
	for (let i = 0; i < 55; i++) await page.goto(`/ai/?n=${i}`); // 서비스 워커를 거친 이동 55번(쿼리마다 다른 항목)
	await expect.poll(() => cacheSize(page, 'pages-v2'), { timeout: 10_000 }).toBeLessThanOrEqual(50);
	expect(await cacheSize(page, 'pages-v2')).toBeGreaterThanOrEqual(40);
});

test('옛 pages 캐시는 새 서비스 워커가 지운다', async ({ page }) => {
	// 서비스 워커를 등록하지 않는 파일에서 옛 캐시를 만든 뒤 앱 페이지를 연다(설치·활성화)
	await page.goto('/favicon.svg');
	await page.evaluate(async () => (await caches.open('pages')).put('/old/', new Response('old')));
	await controlled(page);
	await expect.poll(() => page.evaluate(() => caches.has('pages'))).toBe(false);
});

test('30일 지난 페이지는 오프라인에서도 내주지 않는다', async ({ page, context }) => {
	await controlled(page);
	await page.goto('/settings/'); // pages-v2에 들어간다
	// 저장본의 Date를 31일 전으로 바꾼다(만료 판정은 응답 Date로 한다)
	await page.evaluate(async () => {
		const cache = await caches.open('pages-v2');
		const key = (await cache.keys()).find((r) => new URL(r.url).pathname === '/settings/')!;
		const old = await cache.match(key);
		const headers = new Headers(old!.headers);
		headers.set('Date', new Date(Date.now() - 31 * 864e5).toUTCString());
		await cache.put(key, new Response(await old!.text(), { headers }));
	});
	await context.setOffline(true);
	await page.goto('/settings/').catch(() => {});
	await expect(page.locator('h1')).toContainText('오프라인');
	await context.setOffline(false);
});
