// G4-7 문항이 장 HTML에 정확히 한 번, G4-8 JS 없이도 문항·정답 보임, G7-2 키보드만으로 풀이·그림 조작.
import { expect, test } from '@playwright/test';
import { archChapters, builtSubjects, chapters, claudeChapters, csChapters, dockerChapters, linuxChapters, netsecChapters, quizIds, terminalGitChapters } from './pages';

const quizPages = [
	...(builtSubjects.includes('ai') ? chapters.map((ch) => ['ai', ch] as const) : []),
	...(builtSubjects.includes('terminal-git') ? terminalGitChapters.map((ch) => ['terminal-git', ch] as const) : []),
	...(builtSubjects.includes('linux') ? linuxChapters.map((ch) => ['linux', ch] as const) : []),
	...(builtSubjects.includes('docker') ? dockerChapters.map((ch) => ['docker', ch] as const) : []),
	...(builtSubjects.includes('netsec') ? netsecChapters.map((ch) => ['netsec', ch] as const) : []),
	...(builtSubjects.includes('cs') ? csChapters.map((ch) => ['cs', ch] as const) : []),
	...(builtSubjects.includes('arch') ? archChapters.map((ch) => ['arch', ch] as const) : []),
	...(builtSubjects.includes('claude') ? claudeChapters.map((ch) => ['claude', ch] as const) : []),
];

for (const [subject, ch] of quizPages) {
	test(`${subject}/${ch} 문항이 모두 한 번씩`, async ({ page }) => {
		await page.goto(`/${subject}/${ch}/`);
		const ids = quizIds(ch, subject);
		expect(ids.length).toBeGreaterThan(0);
		for (const id of ids) await expect(page.locator(`[data-qid="${id}"]`), id).toHaveCount(1);
	});
}

test.describe('JS 없이', () => {
	test.use({ javaScriptEnabled: false });
	for (const [subject, ch] of quizPages) {
		test(`${subject}/${ch} 문항과 정답 펼치기`, async ({ page }) => {
			await page.goto(`/${subject}/${ch}/`);
			const first = page.locator('.quiz').first();
			await expect(first.locator('.quiz-prompt')).toBeVisible();
			await first.locator('.quiz-static summary').click();
			await expect(first.locator('.quiz-static .quiz-verdict')).toContainText('정답');
		});
	}
});

test('키보드로 퀴즈 풀기', async ({ page }) => {
	await page.goto('/ai/ch04/');
	const q = page.locator('[data-qid="ch04-i04"]');
	await q.scrollIntoViewIfNeeded();
	await expect(q.locator('button[type=submit]')).toBeVisible(); // 서버 렌더에는 채점 버튼이 없다 = 하이드레이션 완료
	await q.locator('label', { hasText: '늘린다' }).locator('input').focus(); // 정답 보기
	await page.keyboard.press('Space');
	await page.keyboard.press('Tab'); // 라디오 묶음 밖 → 채점 버튼
	await expect(q.locator('button[type=submit]')).toBeFocused();
	await page.keyboard.press('Enter');
	await expect(q.locator('.quiz-feedback')).toContainText('정답이다');
});

test('터미널·Git 퀴즈는 브라우저에서 표시된다', async ({ page }) => {
	await page.goto('/terminal-git/ch00/');
	const q = page.locator('[data-qid="terminal-git:ch00-i01"]');
	await q.scrollIntoViewIfNeeded(); // 화면에 보일 때 붙는 아일랜드다
	await expect(q.locator('.quiz-prompt')).toBeVisible();
	await expect(q.locator('label')).toHaveCount(3);
	await expect(q.locator('button[type=submit]')).toBeVisible(); // 클라이언트 퀴즈가 활성화될 때까지
	await q.locator('label', { hasText: '터미널' }).locator('input').check();
	await expect(q.locator('button[type=submit]')).toBeEnabled();
	await q.locator('button[type=submit]').click();
	await expect(q.locator('.quiz-feedback')).toContainText('정답이다');
});

test('키보드로 인터랙티브 그림 조작', async ({ page }) => {
	await page.goto('/ai/ch04/');
	const fig = page.locator('.lr-steps');
	await fig.scrollIntoViewIfNeeded();
	await expect(page.locator('astro-island:has(.lr-steps)')).not.toHaveAttribute('ssr', ''); // 하이드레이션 완료
	const range = fig.locator('input[type=range]').first();
	await range.focus();
	for (let i = 0; i < 22; i++) await page.keyboard.press('ArrowRight'); // 0.005 → 0.027
	await expect(fig.locator('figcaption')).toContainText('발산');
});
