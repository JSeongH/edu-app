import { existsSync, readdirSync, readFileSync } from 'node:fs';
import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

const chapters = existsSync('dist/c')
	? readdirSync('dist/c').filter((name) => /^ch\d{2}$/.test(name) && existsSync(`dist/c/${name}/index.html`))
	: [];
test.skip(chapters.length === 0, 'C 과목이 빌드되지 않았다');

for (const javaScriptEnabled of [true, false]) {
	test.describe(`C 출력 보기 줄바꿈 (JavaScript ${javaScriptEnabled})`, () => {
		test.use({ javaScriptEnabled });
		test('웹과 인쇄 보기에 실제 출력의 두 줄이 유지된다', async ({ page }) => {
			for (const [chapter, id, output] of [
				['ch05', 'ch05-i03', '3 9\n6'],
				['ch06', 'ch06-i06', '2\n[Hi]'],
			]) {
				await page.goto(`/c/${chapter}/`);
				const choice = page.locator(`[data-qid="c:${id}"] .quiz-choice pre code`).first();
				await expect(choice).toBeVisible();
				expect(await choice.textContent()).toBe(output);
				await page.goto(`/print/c/${chapter}/`);
				const printed = page.locator(`[data-qid="${id}"] li pre code`).first();
				await expect(printed).toBeVisible();
				expect(await printed.textContent()).toBe(output);
			}
		});
	});
}

for (const chapter of chapters) {
	test(`${chapter}의 소스 파일과 반응형 화면`, async ({ page, request }) => {
		await page.goto(`/c/${chapter}/`);
		for (const width of [360, 390, 768, 1440]) {
			await page.setViewportSize({ width, height: 900 });
			expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
		}
		for (const theme of ['light', 'dark']) {
			await page.evaluate((value) => document.documentElement.setAttribute('data-theme', value), theme);
			const result = await new AxeBuilder({ page })
				.withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
			expect(result.violations.map(({ id }) => id), theme).toEqual([]);
		}
		const folder = `public/exercises/c/${chapter}`;
		const files = readdirSync(folder).filter((name) => /^(문제|해설)\d+\.c$/.test(name));
		expect(files.length).toBeGreaterThan(0);
		const links = await page.locator(`main a[href^="/exercises/c/${chapter}/"]`).evaluateAll(
			(anchors) => anchors.map((a) => a.getAttribute('href')!).map((href) => decodeURI(href)),
		);
		expect(links.slice().sort()).toEqual(files.map((name) => `/exercises/c/${chapter}/${name}`).sort());
		for (const href of links) {
			const response = await request.get(href);
			expect(response.ok(), href).toBe(true);
			expect(await response.text()).toBe(readFileSync(`public${href}`, 'utf8'));
		}
	});

	test.describe(`${chapter}의 스크립트 비활성 화면`, () => {
		test.use({ javaScriptEnabled: false });
		test('각 문항과 정답을 읽을 수 있다', async ({ page }) => {
			await page.goto(`/c/${chapter}/`);
			const questions = JSON.parse(readFileSync(`src/generated/quiz/c/${chapter}.json`, 'utf8')) as { id: string }[];
			for (const { id } of questions) {
				const question = page.locator(`[data-qid="c:${id}"]`);
				await expect(question).toHaveCount(1);
				await expect(question).toBeVisible();
				await expect(question.locator('summary')).toBeVisible();
			}
		});
	});
}
