// 복습 화면의 빈 상태 안내(U08), 오늘 진행 표시(U10), 장 문항의 이전 기록 표시(U12).
import { expect, test, type Page } from '@playwright/test';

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

test('장을 다시 열면 이미 푼 문항에 이전 결과가 보인다', async ({ page }) => {
	await seed(page, [row('ch01-i01', false, daysAgo(1))]);
	await page.goto('/ai/ch01/');
	const q = page.locator('[data-qid="ch01-i01"]');
	await q.scrollIntoViewIfNeeded();
	await expect(q.locator('.quiz-last')).toContainText('이전에 풂: 오답');
	await expect(page.locator('[data-qid="ch01-i02"] .quiz-last')).toHaveCount(0);
});
