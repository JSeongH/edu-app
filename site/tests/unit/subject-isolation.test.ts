// 같은 장 번호(ch01)가 두 과목(ai, zz)에 있을 때 진도·풀이·복습 상태가 섞이지 않는지(J3).
// 기록 저장소는 owner-pin·wipe-freeze 시험처럼 idb-keyval을 메모리 Map으로 바꿔 실제 store.ts를 거친다.
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { computeStates, dueIds } from '../../src/lib/srs';
import { chapterKeyOf, pageKey, questionKey } from '../../src/lib/subject';

const db = new Map<string, unknown>();
vi.mock('idb-keyval', () => ({
	get: async (k: string) => db.get(k),
	set: async (k: string, v: unknown) => void db.set(k, v),
	update: async (k: string, f: (old: unknown) => unknown) => void db.set(k, f(db.get(k))),
	clear: async () => db.clear(),
}));

let store: typeof import('../../src/lib/store');
beforeAll(async () => {
	vi.stubGlobal('window', { dispatchEvent: () => true });
	vi.stubGlobal('location', { pathname: '/zz/ch01/', reload: () => {} });
	store = await import('../../src/lib/store');
});
beforeEach(() => db.clear());

const AI_Q = questionKey('ai', 'ch01-i01');
const ZZ_Q = questionKey('zz', 'ch01-i01');
const revs = new Map([
	[AI_Q, 1],
	[ZZ_Q, 1],
]);

describe('과목 사이 기록 분리', () => {
	it('같은 문항 id를 두 과목에서 풀면 풀이·복습 상태가 따로다', async () => {
		await store.record(AI_Q, 1, false, 0); // AI는 틀림
		await store.record(ZZ_Q, 1, true, 1); // zz는 맞힘
		const all = await store.attempts();
		expect(all.map((a) => a.questionId).sort()).toEqual(['ch01-i01', 'zz:ch01-i01']);
		const states = computeStates(all, revs);
		expect(states.size).toBe(2);
		expect(states.get(AI_Q)?.wrongNote).toBe(true);
		expect(states.get(ZZ_Q)?.wrongNote).toBe(false);
		// 내일 복습 대상은 둘 다지만 키가 달라 과목별로 나눌 수 있다
		const tomorrow = Date.now() + 86_400_000;
		expect(dueIds(states, tomorrow).sort()).toEqual([AI_Q, ZZ_Q].sort());
		// 올릴 대기열에도 둘 다 따로 들어간다
		expect(await store.queued('guest')).toHaveLength(2);
	});

	it('한 과목의 장을 완료해도 다른 과목의 같은 장은 완료가 아니다', async () => {
		await store.saveProgress(pageKey('zz', 'ch01'), { completed: true });
		await store.saveProgress(pageKey('ai', 'ch01'), {});
		const p = await store.progress();
		expect(p).toHaveLength(2);
		expect(p.find((x) => x.pageId === 'zz:ch01')?.completed).toBe(true);
		expect(p.find((x) => x.pageId === 'ch01')?.completed).toBe(false);
	});

	it('장 끝 점수(ChapterScore와 같은 계산)는 그 과목 문항만 센다', async () => {
		await store.record(AI_Q, 1, true, 0);
		const zzIds = [ZZ_Q];
		const latest = new Map<string, boolean>();
		for (const a of await store.attempts()) if (zzIds.includes(a.questionId) && revs.get(a.questionId) === a.rev) latest.set(a.questionId, a.correct);
		expect(latest.size).toBe(0); // AI ch01-i01을 풀었어도 zz ch01은 0문항 풂
		expect(chapterKeyOf(AI_Q)).not.toBe(chapterKeyOf(ZZ_Q));
	});

	it('서버에서 받은 기록과 합쳐도 두 과목의 같은 장이 하나로 합쳐지지 않는다', () => {
		const t = '2026-11-01T00:00:00Z';
		const local = [{ pageId: pageKey('ai', 'ch01'), completed: true, lastPosition: null, updatedAt: t }];
		const remote = [{ pageId: pageKey('zz', 'ch01'), completed: false, lastPosition: null, updatedAt: '2026-11-02T00:00:00Z' }];
		const m = store.mergeProgress(local, remote);
		expect(m).toHaveLength(2);
		expect(m.find((p) => p.pageId === 'ch01')?.completed).toBe(true);
		expect(m.find((p) => p.pageId === 'zz:ch01')?.completed).toBe(false);
	});
});
