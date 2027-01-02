// SEO-01·02: 사이트맵에는 공개 학습 페이지만, 개인 기록·안내 화면은 noindex. SEO-05: og:locale.
import { expect, test } from '@playwright/test';
import { dailyPaths, glossaryPaths, publicStudyPaths } from './pages';

const hidden = ['/print/ai/ch04/', '/auth/callback/', '/offline/', '/review/', '/settings/'];

test('사이트맵은 처음 화면·과목 홈·장·오늘의 학습·용어집·개인정보 안내만 담는다', async ({ request }) => {
	const xml = await (await request.get('/sitemap-0.xml')).text();
	const paths = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => new URL(m[1]).pathname).sort();
	expect(paths).toEqual(['/', '/privacy/', ...dailyPaths, ...glossaryPaths, ...publicStudyPaths].sort());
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

test('og:locale은 ko_KR 하나', async ({ page }) => {
	for (const url of ['/', '/ai/ch04/']) {
		await page.goto(url);
		const locales = await page.locator('meta[property="og:locale"]').evaluateAll((els) => els.map((e) => e.getAttribute('content')));
		expect(locales, url).toEqual(['ko_KR']);
	}
});

// SEO-04: 공유 미리보기 이미지는 절대 주소, 실제 1200×630 PNG
test('og:image는 절대 주소의 1200×630 PNG', async ({ page, request }) => {
	await page.goto('/ai/ch04/');
	const src = await page.locator('meta[property="og:image"]').getAttribute('content');
	// 빌드에 쓴 site와 같은 출처여야 한다(SITE_URL로 빌드했으면 그 주소, 아니면 미리보기 주소)
	expect(src).toBe(new URL('/og.png', process.env.SITE_URL || page.url()).href);
	expect(await page.locator('meta[name="twitter:card"]').getAttribute('content')).toBe('summary_large_image');
	const res = await request.get(new URL(src!).pathname);
	expect(res.headers()['content-type']).toContain('image/png');
	const png = await res.body();
	expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([1200, 630]); // IHDR 폭·높이
});

// SEO-06·S3: 사이트 이름, 처음 화면에만 WebSite 구조화 데이터(개인 이름 없음)
test('사이트 이름과 처음 화면의 WebSite 구조화 데이터', async ({ page }) => {
	await page.goto('/');
	const ld = JSON.parse((await page.locator('script[type="application/ld+json"]').textContent())!);
	expect(ld).toMatchObject({ '@context': 'https://schema.org', '@type': 'WebSite', name: '복습 노트', inLanguage: 'ko-KR' });
	expect(ld.url).toBe(new URL('/', process.env.SITE_URL || page.url()).href);
	expect(ld).not.toHaveProperty('author');
	await page.goto('/ai/ch04/');
	expect(await page.locator('script[type="application/ld+json"]').count()).toBe(0);
	await expect(page).toHaveTitle(/\| 복습 노트$/);
});

// 질문 4·5·8: 모든 페이지 바닥에 개인정보 안내·문의·권리 표시
test('바닥에 개인정보 안내·문의·권리 표시', async ({ page }) => {
	for (const url of ['/', '/ai/ch04/', '/settings/']) {
		await page.goto(url);
		const legal = page.locator('.site-legal');
		await expect(legal.getByRole('link', { name: '개인정보 처리 안내' }), url).toHaveAttribute('href', '/privacy/');
		await expect(legal.getByRole('link', { name: /문의/ }), url).toHaveAttribute('href', 'https://github.com/JSeongH/edu-app/issues');
		await expect(legal, url).toContainText('무단 전재 금지');
	}
	await page.goto('/privacy/');
	await expect(page.locator('h1')).toHaveText('개인정보 처리 안내');
	await expect(page.locator('main')).toContainText('만 14세 미만');
});
