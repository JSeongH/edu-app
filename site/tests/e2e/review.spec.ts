// 복습 화면의 빈 상태 안내(U08), 오늘 진행 표시(U10), 장 문항의 이전 기록 표시(U12).
import { expect, test, type Page } from '@playwright/test';
import { builtSubjects } from './pages';

// idb-keyval 기본 저장소(keyval-store/keyval)에 손님 기록을 넣는다
async function seed(page: Page, attempts: unknown[]) {
	await page.goto('/');
	await page.evaluate(
		(rows) =>
			new Promise<void>((resolve, reject) => {
				const req = indexedDB.open('keyval-store');
				req.onupgradeneeded = () => req.result.createObjectStore('keyval');
				req.onsuccess = () => {
					const tx = req.result.transaction('keyval', 'readwrite');
					tx.objectStore('keyval').put(rows, 'attempts:guest');
					tx.oncomplete = () => resolve();
					tx.onerror = () => reject(tx.error);
				};
			}),
		attempts,
	);
}

const daysAgo = (n: number) => new Date(Date.now() - n * 86_400_000).toISOString();
const row = (questionId: string, correct: boolean, answeredAt: string) => ({
	id: crypto.randomUUID(),
	owner: 'guest',
	questionId,
	rev: 1,
	correct,
	answer: 0,
	answeredAt,
});

test('처음 방문: 푼 문항이 없다는 안내와 시작 링크', async ({ page }) => {
	await page.goto('/review/');
	await expect(page.getByText('아직 푼 문항이 없다')).toBeVisible();
	await expect(page.getByRole('link', { name: '0장부터 시작하기' })).toBeVisible();
});

test('오늘 복습 진행 표시와 다 푼 뒤 다음 복습일', async ({ page }) => {
	// 이틀 전에 맞힌 문항 → 다음 날이 복습일이므로 오늘 복습 대상
	await seed(page, [row('ch01-i01', true, daysAgo(2)), row('ch01-i02', true, daysAgo(0))]);
	await page.goto('/review/');
	const progress = page.locator('.review-progress');
	await expect(progress).toContainText('오늘 1문항 중 0문항 완료');
	const q = page.locator('[data-qid="ch01-i01"]');
	await expect(q.locator('button[type=submit]')).toBeVisible();
	await q.locator('label', { hasText: 'AI이지만 머신러닝은 아니다' }).click();
	await q.locator('button[type=submit]').click();
	await expect(progress).toContainText('오늘 1문항 중 1문항 완료');
	await expect(progress).toContainText('오늘 복습을 마쳤다. 다음 복습은');
});

// 서울 날짜(YYYY-MM-DD)와 "M월 D일" 표기(src/lib/srs.ts와 같은 규칙)
const seoulDay = (t: number) => new Date(t + 9 * 3_600_000).toISOString().slice(0, 10);
const koDay = (day: string) => {
	const [, m, d] = day.split('-').map(Number);
	return `${m}월 ${d}일`;
};

test('오늘 푼 문제 탭: 결과·다음 복습일·장 링크', async ({ page }) => {
	// ch01-i01은 오늘 틀렸다가 다시 맞혔다(마지막 결과만 보인다). ch01-i02는 어제 풀어 오늘 목록에 없다.
	const now = Date.now();
	// ch01-i03은 오늘 풀었지만 지금과 다른 판(rev 2)이라 세지 않는다(QA-02: 고친 문항에 옛 판 결과를 보이지 않는다)
	await seed(page, [
		row('ch01-i01', false, new Date(now - 60_000).toISOString()),
		row('ch01-i01', true, new Date(now).toISOString()),
		row('ch01-i02', true, daysAgo(1)),
		{ ...row('ch01-i03', true, new Date(now).toISOString()), rev: 2 },
	]);
	await page.goto('/review/');
	const tab = page.getByRole('button', { name: '오늘 푼 문제 1' });
	await expect(tab).toHaveAttribute('aria-pressed', 'false');
	await tab.click();
	await expect(tab).toHaveAttribute('aria-pressed', 'true');
	await expect(page.locator('[data-qid="ch01-i01"]')).toBeVisible();
	await expect(page.locator('[data-qid="ch01-i02"]')).toHaveCount(0);
	await expect(page.locator('[data-qid="ch01-i03"]')).toHaveCount(0);
	// 첫 풀이가 오늘이면 다음 복습은 내일이다(간격 반복 규칙 그대로)
	const tomorrow = koDay(seoulDay(now + 86_400_000));
	await expect(page.locator('.review-done')).toHaveText(`맞힘 · 다음 복습 ${tomorrow}`);
	const chapter = page.locator('.review-chapter');
	const chapterTitle = builtSubjects.length > 1 ? 'AI 기초 · 1장 · AI의 흐름' : '1장 · AI의 흐름';
	await expect(chapter).toHaveText(chapterTitle);
	await expect(chapter).toHaveAttribute('href', '/ai/ch01/');
	// 장 표시는 다른 탭에도 있다
	await page.getByRole('button', { name: /^오답노트/ }).click();
	await expect(page.locator('.review-chapter').first()).toHaveText(chapterTitle);
});

test('장을 다시 열면 이미 푼 문항에 이전 결과가 보인다', async ({ page }) => {
	await seed(page, [row('ch01-i01', false, daysAgo(1))]);
	await page.goto('/ai/ch01/');
	const q = page.locator('[data-qid="ch01-i01"]');
	await q.scrollIntoViewIfNeeded();
	await expect(q.locator('.quiz-last')).toContainText('이전에 풂: 오답');
	await expect(page.locator('[data-qid="ch01-i02"] .quiz-last')).toHaveCount(0);
});

test('오늘 푼 문제: 내 답과 해설이 먼저 보이고, 다시 풀기로 비운다', async ({ page }) => {
	// ch01-i01의 1번 보기를 골라 틀린 것으로 넣는다
	await seed(page, [row('ch01-i01', false, new Date().toISOString())]);
	await page.goto('/review/');
	await page.getByRole('button', { name: '오늘 푼 문제 1' }).click();
	const q = page.locator('[data-qid="ch01-i01"]');
	await expect(q.locator('.quiz-verdict')).toContainText('틀렸다. 정답:');
	await expect(q.locator('input').first()).toBeChecked();
	await expect(q.locator('.quiz-last')).toHaveCount(0); // 위의 "틀림 · 다음 복습"과 겹치지 않는다
	await q.getByRole('button', { name: '다시 풀기' }).click();
	await expect(q.locator('.quiz-verdict')).toHaveCount(0);
	await expect(q.locator('input:checked')).toHaveCount(0);
	await expect(q.locator('.quiz-last')).toHaveCount(0);
	// 오답노트는 다시 풀도록 비어 있다
	await page.getByRole('button', { name: /^오답노트/ }).click();
	await expect(q.locator('button[type=submit]')).toBeVisible();
	await expect(q.locator('.quiz-verdict')).toHaveCount(0);
});
