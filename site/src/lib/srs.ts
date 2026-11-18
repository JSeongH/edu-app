// 간격 반복(Leitner 5단계). 상태는 저장하지 않고 풀이 기록에서 매번 계산한다(docs/01_설계.md 8절).
export interface Attempt {
	id: string;
	owner: string;
	questionId: string; // 문항 기록 키(src/lib/subject.ts의 questionKey: ai는 ch04-i01, 다른 과목은 js:ch06-i01)
	rev: number;
	correct: boolean;
	answer: unknown;
	answeredAt: string; // 클라이언트 시각 ISO
	receivedAt?: string; // 서버가 받은 시각(동기화된 기록만)
}

export interface QState {
	box: number; // 1~5
	due: string; // YYYY-MM-DD (서울 날짜)
	wrongNote: boolean;
	streak: number; // 오답노트에서 빼기 위한, 서로 다른 날 연속 정답 수
	lastDay: string;
	lastCorrect: boolean;
}

export const INTERVAL = [0, 1, 3, 7, 14, 30];
const DAY = 86_400_000;
const KST = 9 * 3_600_000;

export function seoulDay(t: number): string {
	return new Date(t + KST).toISOString().slice(0, 10);
}

export function addDays(day: string, n: number): string {
	return new Date(Date.parse(day + 'T00:00:00Z') + n * DAY).toISOString().slice(0, 10);
}

// 미래 시각이 찍힌 기록은 서버가 받은 시각(없으면 지금)으로 바꾼다
export function effectiveTime(a: Attempt, now: number): number {
	const t = Date.parse(a.answeredAt);
	const cap = a.receivedAt ? Date.parse(a.receivedAt) : now;
	return t > cap ? cap : t;
}

export function computeStates(attempts: Attempt[], revs: Map<string, number>, now = Date.now()): Map<string, QState> {
	const sorted = attempts
		.filter((a) => revs.get(a.questionId) === a.rev) // rev가 바뀐 문항의 옛 기록은 이력에만 남긴다
		.map((a) => ({ a, t: effectiveTime(a, now) }))
		.sort((x, y) => x.t - y.t || (x.a.id < y.a.id ? -1 : x.a.id > y.a.id ? 1 : 0));
	const states = new Map<string, QState>();
	for (const { a, t } of sorted) {
		const day = seoulDay(t);
		const s = states.get(a.questionId);
		if (!s) {
			states.set(a.questionId, { box: 1, due: addDays(day, 1), wrongNote: !a.correct, streak: 0, lastDay: day, lastCorrect: a.correct });
			continue;
		}
		if (day === s.lastDay) continue; // 같은 날 다시 푼 것은 기록만 남긴다
		if (a.correct) {
			s.box = Math.min(s.box + 1, 5);
			s.due = addDays(day, INTERVAL[s.box]);
			if (s.wrongNote && ++s.streak >= 2) {
				s.wrongNote = false;
				s.streak = 0;
			}
		} else {
			s.box = 1;
			s.due = addDays(day, 1);
			s.wrongNote = true;
			s.streak = 0;
		}
		s.lastDay = day;
		s.lastCorrect = a.correct;
	}
	return states;
}

// 오늘 이후 가장 가까운 복습일과 그날의 문항 수(없으면 null)
export function nextDue(states: Map<string, QState>, now = Date.now()): { day: string; count: number } | null {
	const today = seoulDay(now);
	const later = [...states.values()].map((s) => s.due).filter((d) => d > today).sort();
	if (!later.length) return null;
	return { day: later[0], count: later.filter((d) => d === later[0]).length };
}

// 2026-11-14 → 11월 14일
export function koDay(day: string): string {
	const [, m, d] = day.split('-').map(Number);
	return `${m}월 ${d}일`;
}

export function dueIds(states: Map<string, QState>, now = Date.now()): string[] {
	const today = seoulDay(now);
	return [...states].filter(([, s]) => s.due <= today).map(([id]) => id);
}
