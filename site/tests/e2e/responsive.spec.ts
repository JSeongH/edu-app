// G6-1·G6-2: 폭 4가지 × 글자 크기 기본·최대에서 가로 스크롤 0, 본문 글자·버튼이 잘리지 않음.
import { expect, test } from '@playwright/test';
import { pages, widths } from './pages';

for (const width of widths) {
	for (const font of ['0', '3']) {
		test(`반응형 ${width}px 글자 ${font}`, async ({ page }) => {
			await page.setViewportSize({ width, height: 900 });
			await page.addInitScript((f) => localStorage.setItem('edu-font', f), font);
			for (const url of pages) {
				await page.goto(url);
				// 퀴즈 정답·해설, 접힌 표를 펼친 상태까지 본다
				await page.evaluate(() => document.querySelectorAll('details').forEach((d) => (d.open = true)));
				const r = await page.evaluate(() => {
					const doc = document.documentElement;
					const clipped: string[] = [];
					const sel = 'main p, main li, main h1, main h2, main h3, main button, main label, main summary, main figcaption';
					for (const el of document.querySelectorAll<HTMLElement>(sel)) {
						if (!el.offsetParent) continue;
						// 코드·수식·표처럼 스스로 스크롤하는 영역 안은 제외
						if (el.closest('pre, .katex-display, table, .expressive-code, .quiz-code')) continue;
						for (let a: HTMLElement | null = el.parentElement; a && a !== document.body; a = a.parentElement) {
							const s = getComputedStyle(a);
							if ((s.overflowX === 'hidden' || s.overflowX === 'clip') && el.getBoundingClientRect().right > a.getBoundingClientRect().right + 1) {
								clipped.push(`잘림: ${el.textContent!.trim().slice(0, 40)}`);
								break;
							}
						}
						// 3px까지는 허용: KaTeX가 위첨자 정렬용으로 넣는 보이지 않는 2px 요소(.vlist-s)가 줄 끝에서 문단 폭을 2px 넘는다
						if (el.scrollWidth > el.clientWidth + 3 && getComputedStyle(el).overflowX === 'visible')
							clipped.push(`넘침: ${el.textContent!.trim().slice(0, 40)}`);
					}
					return { over: doc.scrollWidth - doc.clientWidth, clipped: clipped.slice(0, 5) };
				});
				expect(r.over, `${url} 가로 스크롤`).toBeLessThanOrEqual(0);
				expect(r.clipped, `${url} 잘린 글자`).toEqual([]);
			}
		});
	}
}
