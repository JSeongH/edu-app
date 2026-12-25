// 동기화 병합 규칙: 풀이 기록은 id로 합치고, 진도는 완료 OR·위치는 최신.
import { describe, expect, it } from 'vitest';
import { mergeAttempts, mergeProgress } from '../../src/lib/store';

describe('병합', () => {
	it('같은 풀이를 두 번 받아도 하나', () => {
		const a = { id: 'x', owner: 'u', questionId: 'q', rev: 1, correct: true, answer: 1, answeredAt: '2026-11-01T00:00:00Z' };
		expect(mergeAttempts([a], [a, { ...a, receivedAt: '2026-11-01T00:00:01Z' }])).toHaveLength(1);
	});
	it('완료는 OR, 위치는 늦게 바뀐 쪽', () => {
		const local = [{ pageId: 'ch04', completed: true, lastPosition: 'a', updatedAt: '2026-11-01T00:00:00Z' }];
		const remote = [{ pageId: 'ch04', completed: false, lastPosition: 'b', updatedAt: '2026-11-02T00:00:00Z' }];
		expect(mergeProgress(local, remote)[0]).toMatchObject({ completed: true, lastPosition: 'b' });
	});
	it('늦은 쪽에 위치가 없으면 읽던 위치를 남긴다', () => {
		const read = [{ pageId: 'ch04', completed: false, lastPosition: 'a', updatedAt: '2026-11-01T00:00:00Z' }];
		const opened = [{ pageId: 'ch04', completed: false, lastPosition: null, updatedAt: '2026-11-02T00:00:00Z' }];
		expect(mergeProgress(read, opened)[0].lastPosition).toBe('a');
		expect(mergeProgress(opened, read)[0].lastPosition).toBe('a');
	});
});
