// 이 기기 기록 지우기(SEC-07): 동결한 뒤에는 늦게 끝난 동기화(absorb)·풀이 기록이 저장소에 쓰지 않는다.
import { beforeAll, describe, expect, it, vi } from 'vitest';

const db = new Map<string, unknown>();
vi.mock('idb-keyval', () => ({
	get: async (k: string) => db.get(k),
	set: async (k: string, v: unknown) => void db.set(k, v),
	update: async (k: string, f: (old: unknown) => unknown) => void db.set(k, f(db.get(k))),
	clear: async () => db.clear(),
}));

let store: typeof import('../../src/lib/store');
const ls = new Map<string, string>();
beforeAll(async () => {
	vi.stubGlobal('window', { dispatchEvent: () => true });
	vi.stubGlobal('localStorage', { getItem: (k: string) => ls.get(k) ?? null, setItem: (k: string, v: string) => ls.set(k, v), removeItem: (k: string) => ls.delete(k) });
	vi.stubGlobal('location', { reload: () => {} });
	store = await import('../../src/lib/store');
});

describe('지우기 동결', () => {
	it('동결 뒤 늦은 병합·기록은 쓰지 않고, 지우기는 공유 표시까지 치운다', async () => {
		const a = { id: 'x', owner: 'u', questionId: 'q', rev: 1, correct: true, answer: 0, answeredAt: '2026-11-17T00:00:00Z' };
		await store.absorb('u', [a], []);
		expect(db.get('attempts:u')).toEqual([a]);

		store.freezeDevice();
		expect(ls.has('edu-wiping')).toBe(true);
		await store.clearDevice();
		await store.absorb('u', [a], []);
		await store.setSessionUser('u');
		expect([...db.keys()]).toEqual([]);
		expect(ls.has('edu-wiping')).toBe(false);
	});

	it('다른 탭이 지우는 중에 연 화면도 쓰지 않는다', async () => {
		vi.resetModules();
		db.clear();
		ls.set('edu-wiping', String(Date.now()));
		vi.stubGlobal('BroadcastChannel', class { onmessage = null; postMessage() {} });
		vi.stubGlobal('window', { dispatchEvent: () => true, BroadcastChannel: true });
		const late = await import('../../src/lib/store');
		await late.setSessionUser('u');
		await late.absorb('u', [{ id: 'y', owner: 'u', questionId: 'q', rev: 1, correct: true, answer: 0, answeredAt: '2026-11-17T00:00:00Z' }], []);
		expect([...db.keys()]).toEqual([]);
		ls.delete('edu-wiping');
	});
});
