// 오늘의 학습: 채용 트래커의 기록(이 기기에만 저장), 날짜 계산, 좁은 화면의 탭.
import { expect, test, type Page } from '@playwright/test';
import { dailyPaths } from './pages';
import { tracker } from '../../src/lib/daily';
import { deadlineOf, nowKst } from '../../src/lib/jobs';

const saved = (page: Page) => page.evaluate(() => localStorage.getItem('edu-jobs-track'));
const card = (page: Page) => page.locator('.tracker-card').first();

test('메모는 칸을 벗어나지 않고 다른 페이지로 가도 남고, 비워도 칸이 닫히지 않는다', async ({ page }) => {
	await page.goto('/daily/jobs/');
	await card(page).locator('.tracker-memo summary').click();
	const memo = card(page).locator('textarea');
	await memo.pressSequentially('서류 준비');
	await page.goto('/daily/');
	await page.goto('/daily/jobs/');
	await expect(memo).toHaveValue('서류 준비');
	await expect(memo).toBeVisible(); // 메모가 있으면 펼쳐져 있다
	await memo.fill('');
	await expect(memo).toBeVisible();
	expect(await saved(page)).toBe('{}');
});

test('이 기기 기록 지우기는 채용 기록도 지우고, 열려 있던 다른 탭이 되살리지 않는다', async ({ page, context }) => {
	await page.goto('/daily/jobs/');
	await card(page).locator('.tracker-fav').click();
	await expect(card(page).locator('.tracker-fav')).toHaveAttribute('aria-pressed', 'true');
	const other = await context.newPage();
	await other.goto('/settings/');
	other.once('dialog', (d) => d.accept());
	await other.getByRole('button', { name: '이 기기 기록 지우기' }).click();
	await expect(other.locator('.account-msg')).toHaveText('이 기기의 기록을 지웠다.', { timeout: 10_000 });
	expect(await saved(other)).toBeNull();
	await expect(card(page).locator('.tracker-fav')).toHaveAttribute('aria-pressed', 'false');
	await card(page).getByRole('button', { name: '지원', exact: true }).click();
	expect(await saved(page)).not.toContain('"fav":true');
});

test('마감 임박은 빌드한 날이 아니라 화면을 연 날로 센다', async ({ page }) => {
	await page.goto('/daily/jobs/');
	// 트래커에서 마감일이 있는 공고 하나를 골라, 그 마감 이틀 전에 여는 것처럼 시계를 옮긴다
	const sub = await page.locator('.tracker-dday', { hasText: /D-\d+/ }).last().locator('span').innerText();
	const [m, d] = /(\d+)\/(\d+)/.exec(sub)!.slice(1).map(Number);
	const now = new Date();
	const year = now.getFullYear() + (m < now.getMonth() + 1 ? 1 : 0);
	await page.clock.setFixedTime(new Date(Date.UTC(year, m - 1, d - 2, 3)));
	await page.reload();
	await expect(page.locator('.daily-soon li', { hasText: `(${sub})` }).first()).toContainText('D-2');
	const n = await page.locator('.daily-soon li').count();
	await page.goto('/daily/');
	await expect(page.locator('.daily-overview')).toContainText(`사흘 안 마감 ${n}건`);
});

test('좁은 화면에서도 지금 탭이 보인다', async ({ page }) => {
	await page.setViewportSize({ width: 360, height: 800 });
	for (const url of dailyPaths) {
		await page.goto(url);
		await expect(page.locator('.daily-tabs [aria-current="page"]'), url).toBeInViewport({ ratio: 0.95 });
	}
});

test('당일 마감 시각을 넘기면 열린 목록과 마감 임박에서 함께 빠진다', async ({ page }) => {
	const today = nowKst().slice(0, 10);
	const timed = tracker().jobs.map(job => ({ job, dl: deadlineOf(job) }))
		.filter(({ job, dl }) => !job.closed && dl?.time && dl.date >= today)
		.sort((a, b) => a.dl!.date.localeCompare(b.dl!.date))[0];
	test.skip(!timed, '시각까지 공개한 예정 공고가 없다.');
	const { date, time } = timed.dl!;
	await page.clock.install({ time: new Date(date + 'T' + time + ':10+09:00') });
	await page.goto('/daily/jobs/');
	const item = page.locator('.tracker-card').filter({ hasText: timed.job.company }).filter({ hasText: timed.job.title });
	const near = page.locator('.daily-soon li').filter({ hasText: timed.job.company }).filter({ hasText: timed.job.title });
	await expect(item).toContainText('D-DAY');
	await expect(near).toContainText(time);
	await page.clock.fastForward(120000);
	await expect(item).toHaveCount(0);
	await expect(near).toHaveCount(0);
	await page.getByLabel('마감 지난 공고 숨기기').uncheck();
	await expect(item.locator('.tracker-dday')).toContainText('마감');
});

test('당일 자료가 없으면 예정 시각 전과 후를 구별한다', async ({ page }) => {
	await page.clock.install({ time: new Date('2099-01-02T07:43:10+09:00') });
	await page.goto('/daily/');
	const status = page.locator('[data-due="07:44"]');
	await expect(status).toHaveText('오늘 자료 대기 중');
	await page.clock.fastForward(61000);
	await expect(status).toContainText('아직 반영되지 않았다');
});
