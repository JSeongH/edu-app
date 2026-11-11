// G8-4: 검색 시험 세트에서 기대 장이 상위 3위 안에 드는 비율 90% 이상. 장이 늘면 세트를 늘린다(목표 20개).
import { expect, test } from '@playwright/test';

const SET: [string, string][] = [
	['가상환경', 'ch00'],
	['가상환경을', 'ch00'],
	['커널', 'ch00'],
	['시드 고정', 'ch00'],
	['perf_counter', 'ch00'],
	['sklearn', 'ch00'],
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
	}, SET);
	const miss = hits.filter(([, ok]) => !ok).map(([q]) => q);
	console.log(`검색 ${hits.length - miss.length}/${hits.length} 통과`, miss.length ? `실패: ${miss.join(', ')}` : '');
	expect((hits.length - miss.length) / hits.length).toBeGreaterThanOrEqual(0.9);
});
