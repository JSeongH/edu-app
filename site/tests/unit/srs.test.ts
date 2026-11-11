// 간격 반복 규칙(docs/01_설계.md 8절 표)을 고정 시각으로 확인한다.
import { describe, expect, it } from 'vitest';
import { computeStates, dueIds, effectiveTime, type Attempt } from '../../src/lib/srs';

let n = 0;
const at = (day: string, correct: boolean, extra: Partial<Attempt> = {}): Attempt => ({
	id: `a${String(++n).padStart(3, '0')}`,
	owner: 'u',
	questionId: 'q',
	rev: 1,
	correct,
	answer: null,
	answeredAt: `${day}T03:00:00Z`, // 서울 12시
	...extra,
});
const revs = new Map([['q', 1]]);
const NOW = Date.parse('2026-12-31T00:00:00Z');
const state = (list: Attempt[]) => computeStates(list, revs, NOW).get('q')!;

describe('간격 반복', () => {
	it('처음 맞히면 1단계, 다음 날', () => {
		expect(state([at('2026-11-01', true)])).toMatchObject({ box: 1, due: '2026-11-02', wrongNote: false });
	});
	it('처음 틀리면 1단계, 다음 날, 오답노트', () => {
		expect(state([at('2026-11-01', false)])).toMatchObject({ box: 1, due: '2026-11-02', wrongNote: true });
	});
	it('복습에서 맞히면 단계가 오르고 간격이 1·3·7·14·30일', () => {
		const days = ['2026-11-01', '2026-11-02', '2026-11-05', '2026-11-12', '2026-11-26', '2026-12-26'];
		const s = state(days.map((d) => at(d, true)));
		expect(s.box).toBe(5);
		expect(s.due).toBe('2027-01-25');
	});
	it('5단계에서 맞혀도 5단계, 30일', () => {
		const days = ['2026-11-01', '2026-11-02', '2026-11-05', '2026-11-12', '2026-11-26'];
		const s = state(days.map((d) => at(d, true)));
		expect(s).toMatchObject({ box: 5, due: '2026-12-26' });
	});
	it('복습에서 틀리면 1단계로, 연속 정답 초기화', () => {
		const s = state([at('2026-11-01', true), at('2026-11-02', true), at('2026-11-05', false)]);
		expect(s).toMatchObject({ box: 1, due: '2026-11-06', wrongNote: true, streak: 0 });
	});
	it('같은 날 다시 푼 결과는 일정에 반영하지 않는다', () => {
		const s = state([at('2026-11-01', false), { ...at('2026-11-01', true), answeredAt: '2026-11-01T05:00:00Z' }]);
		expect(s).toMatchObject({ box: 1, wrongNote: true });
	});
	it('오답노트는 서로 다른 날 2회 연속 맞히면 빠진다', () => {
		const one = state([at('2026-11-01', false), at('2026-11-02', true)]);
		expect(one.wrongNote).toBe(true);
		const two = state([at('2026-11-01', false), at('2026-11-02', true), at('2026-11-05', true)]);
		expect(two.wrongNote).toBe(false);
	});
	it('날짜 경계는 서울 자정', () => {
		// UTC 11/01 15:30 = 서울 11/02 00:30
		const s = state([{ ...at('2026-11-01', true), answeredAt: '2026-11-01T15:30:00Z' }]);
		expect(s.due).toBe('2026-11-03');
	});
	it('rev가 바뀐 문항의 옛 기록은 무시한다', () => {
		const st = computeStates([at('2026-11-01', false, { rev: 0 })], revs, NOW);
		expect(st.has('q')).toBe(false);
	});
	it('미래 시각 기록은 서버 수신 시각으로 대체', () => {
		const a = at('2027-05-01', true, { receivedAt: '2026-11-01T03:00:00Z' });
		expect(effectiveTime(a, NOW)).toBe(Date.parse('2026-11-01T03:00:00Z'));
	});
	it('오늘 복습 대상은 due가 오늘 이전', () => {
		const st = computeStates([at('2026-11-01', true)], revs, NOW);
		expect(dueIds(st, Date.parse('2026-11-01T20:00:00Z'))).toEqual(['q']); // 서울 11/02 05시
		expect(dueIds(st, Date.parse('2026-11-01T10:00:00Z'))).toEqual([]); // 서울 11/01 19시
	});
});
