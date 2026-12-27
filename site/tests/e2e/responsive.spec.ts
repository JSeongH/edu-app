// G6-1·G6-2: 폭 4가지 × 글자 크기 기본·최대에서 가로 스크롤 0, 본문 글자·버튼이 잘리지 않음.
import { expect, test } from '@playwright/test';
import { pageGroups, widths } from './pages';

for (const width of widths) {
	for (const font of ['0', '3']) {
		for (const [i, pages] of pageGroups.entries()) test(`반응형 ${width}px 글자 ${font} ${i + 1}/${pageGroups.length}`, async ({ page }) => {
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

// 줄 폭보다 넓은 인라인 수식은 그 수식만 가로 스크롤하고 키보드로도 스크롤된다(SEC-06).
// 창 크기는 그대로 두고 글자 크기(가− / 가+)만 바꿔도 다시 판정한다(본문 ResizeObserver).
test('넓은 인라인 수식만 가로 스크롤', async ({ page }) => {
	await page.setViewportSize({ width: 360, height: 900 });
	await page.addInitScript(() => localStorage.setItem('edu-font', '3'));
	await page.goto('/ai/ch05/');
	// 넓은 인라인 수식은 퀴즈 해설에만 있고, 퀴즈는 화면에 보이면 다시 그려진다. 같은 수식을 본문 첫머리의 좁은 문단에 복제해 쓴다.
	const quizMath = page.locator('.sl-markdown-content p .katex', { hasText: '(1+1+1+1)/4' }).first();
	await expect(quizMath).toHaveClass(/katex-wide/);
	expect(await page.locator('.katex-display .katex-wide').count()).toBe(0);
	await quizMath.evaluate((k) => {
		const p = document.createElement('p');
		p.id = 'wide-math';
		// 폭은 px로 고정: 최대 글자(140%)에서는 수식이 넘치고, 기본 글자(약 0.71배)에서는 들어간다
		p.style.width = `${k.getBoundingClientRect().width * 0.85}px`;
		p.append('식 ', k.cloneNode(true) as HTMLElement);
		(p.lastChild as HTMLElement).classList.remove('katex-wide');
		(p.lastChild as HTMLElement).removeAttribute('tabindex');
		document.querySelector('.sl-markdown-content')!.prepend(p);
	});
	const root = page.locator('#wide-math .katex');
	// 본문이 커지면 다시 판정한다
	await expect(root).toHaveClass(/katex-wide/);
	await expect(root).toHaveAttribute('tabindex', '0');

	// 키보드: 포커스한 뒤 오른쪽 방향키로 가로 스크롤
	await root.scrollIntoViewIfNeeded();
	await root.focus();
	await expect(root).toBeFocused();
	for (let i = 0; i < 5; i++) await page.keyboard.press('ArrowRight');
	await expect.poll(() => root.evaluate((e) => e.scrollLeft)).toBeGreaterThan(0);

	// 글자 크기 버튼(휴대폰은 메뉴 안이라 페이지에서 누른다). 가장 작게 → 들어가면 해제, 다시 가장 크게 → 다시 표시
	const step = (d: number) => page.evaluate((x) => document.querySelector<HTMLButtonElement>(`.font-size button[data-step="${x}"]`)!.click(), d);
	for (let i = 0; i < 4; i++) await step(-1);
	await expect(root).not.toHaveClass(/katex-wide/);
	await expect(root).not.toHaveAttribute('tabindex', '0');
	for (let i = 0; i < 4; i++) await step(1);
	await expect(root).toHaveClass(/katex-wide/);
	await expect(root).toHaveAttribute('tabindex', '0');
});
