// G8-4: 검색 시험 세트에서 기대 장이 상위 3위 안에 드는 비율 90% 이상. 장이 늘면 세트를 늘린다(목표 20개).
import { expect, test } from '@playwright/test';
import { searchTerm } from '../../src/lib/search-term';

const SET: [string, string][] = [
	['가상환경', 'ch00'],
	['가상환경을', 'ch00'],
	['커널', 'ch00'],
	['시드 고정', 'ch00'],
	['perf_counter', 'ch00'],
	['No module named sklearn', 'ch00'], // 설치 이름과 import 이름이 다른 오류
	['sklearn', 'ch08'], // sklearn을 가장 많이 쓰는 장(0장은 설치 오류로 두 번만 나온다)
	['경사하강법', 'ch04'],
	['경사하강법으로', 'ch04'],
	['학습률', 'ch04'],
	['학습률이', 'ch04'],
	['최소제곱', 'ch04'],
	['lstsq', 'ch04'],
	['StandardScaler', 'ch04'],
	['평균제곱오차', 'ch04'],
	['잔차', 'ch04'],
	['선형 회귀', 'ch04'],
];

test('검색 시험 세트', async ({ page }) => {
	await page.goto('/');
	const hits = await page.evaluate(async (set) => {
		const pf = await import(/* @vite-ignore */ '/pagefind/pagefind.js');
		await pf.init();
		const out: [string, boolean][] = [];
		for (const [q, ch] of set) {
			const r = await pf.search(q);
			const top = await Promise.all(r.results.slice(0, 3).map((x: { data: () => Promise<{ url: string }> }) => x.data()));
			out.push([q, top.some((d: { url: string }) => d.url.includes(`/ai/${ch}/`))]);
		}
		return out;
	}, SET.map(([q, ch]) => [searchTerm(q), ch] as [string, string])); // 검색창과 같은 처리
	const miss = hits.filter(([, ok]) => !ok).map(([q]) => q);
	console.log(`검색 ${hits.length - miss.length}/${hits.length} 통과`, miss.length ? `실패: ${miss.join(', ')}` : '');
	expect((hits.length - miss.length) / hits.length).toBeGreaterThanOrEqual(0.9);
});

test('검색창: 조사가 붙은 검색어도 뗀 검색어와 같은 결과', async ({ page }) => {
	await page.goto('/');
	await page.locator('button[data-open-modal]').first().click();
	await page.locator('.pagefind-ui__search-input').fill('학습률이');
	await expect(page.locator('.pagefind-ui__result-link').first()).toHaveAttribute('href', /\/ai\/ch04\//);
});

test('검색창: 한국어 안내, 같은 제목은 과목으로 구분', async ({ page }) => {
	await page.goto('/');
	await page.locator('button[data-open-modal]').first().click();
	const input = page.locator('.pagefind-ui__search-input');
	const message = page.locator('.pagefind-ui__message');
	await input.fill('배열');
	await expect(message).toHaveText(/^“배열” 검색 결과 \d+개$/);
	await expect(page.locator('.pagefind-ui__button')).toHaveText('결과 더 보기');
	const place = (href: string) => page.locator('.pagefind-ui__result', { has: page.locator(`a[href="${href}"]`) }).locator('.pagefind-ui__result-tag');
	await expect(place('/c/ch05/')).toHaveText('과목: C 언어 5장');
	await expect(place('/js/ch04/')).toHaveText('과목: JavaScript 4장');
	await input.fill('뷁뷁');
	await expect(message).toHaveText('“뷁뷁” 검색 결과가 없다. 낱말을 줄이거나 영어로 찾아본다.');
});

test('탭 제목에 과목과 장이 있어 같은 제목이 구분된다', async ({ page }) => {
	await page.goto('/c/ch05/');
	await expect(page).toHaveTitle('배열 - C 언어 5장 | 복습 노트');
	await page.goto('/js/ch04/');
	await expect(page).toHaveTitle('배열 - JavaScript 4장 | 복습 노트');
});

test('검색창: 한글로 적은 영어 이름도 찾는다', async ({ page }) => {
	await page.goto('/');
	await page.locator('button[data-open-modal]').first().click();
	await page.locator('.pagefind-ui__search-input').fill('프로미스');
	await expect(page.locator('.pagefind-ui__message')).toHaveText(/^“프로미스” 검색 결과 \d+개$/);
	await expect(page.locator('.pagefind-ui__result-link').first()).toHaveAttribute('href', /\/js\//);
});
