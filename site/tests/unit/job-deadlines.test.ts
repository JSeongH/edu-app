import { expect, it } from 'vitest';
import { byDeadline, deadlineOf, dinfo, isOver, nowKst, soonJobs, type TrackerJob } from '../../src/lib/jobs';

const job: TrackerJob = { id: 'a', title: '인턴', company: '회사', cat: 'ai', deadline: '2026-12-27', loc: '마감 2026-12-27 11:59' };

it('같은 날의 마감 시각을 보완하고 명시한 시각을 우선한다', () => {
	expect(deadlineOf(job)?.time).toBe('11:59');
	expect(deadlineOf({ ...job, deadline: '2026-12-27 09:00' })?.time).toBe('09:00');
	expect(deadlineOf({ ...job, deadline: '2026-12-28' })?.time).toBe('');
	expect(deadlineOf({ ...job, deadline: undefined })?.time).toBe('11:59');
});

it('마지막 분이 지나면 D-DAY, 목록, 임박 집계에서 동시에 빠진다', () => {
	const before = nowKst(Date.parse('2026-12-27T02:59:59Z'));
	const after = nowKst(Date.parse('2026-12-27T03:00:00Z'));
	expect(isOver(job, before)).toBe(false);
	expect(dinfo(job, before).label).toBe('D-DAY');
	expect(isOver(job, after)).toBe(true);
	expect(dinfo(job, after).label).toBe('마감');
	expect(soonJobs([job], after)).toHaveLength(0);
});

it('시각이 없는 공고는 한국 자정까지 보이고 당일 마감순으로 정렬한다', () => {
	const allDay = { ...job, id: 'b', loc: '' };
	expect(isOver(allDay, '2026-12-27 23:59')).toBe(false);
	expect(isOver(allDay, '2026-12-28 00:00')).toBe(true);
	expect(soonJobs([allDay, job], '2026-12-27 08:00')[0].j).toBe(job);
	expect(byDeadline('2026-12-27 12:00')([job, 0], [allDay, 1])).toBeGreaterThan(0);
	expect(isOver({ ...allDay, closed: '2026-12-27' }, '2026-12-27 08:00')).toBe(true);
});
