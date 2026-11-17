// 진도를 풀이에서 계산할 때, 읽은 소유자로 저장하는지(MRG-01).
// 계산 중에 다른 탭에서 로그인해 현재 소유자가 바뀌어도 로그인 전 풀이로 계산한 완료가 계정 진도가 되면 안 된다.
import { beforeAll, describe, expect, it, vi } from 'vitest';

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
	vi.stubGlobal('location', { pathname: '/ai/ch01/', reload: () => {} });
	store = await import('../../src/lib/store');
});

describe('진도 저장 소유자 고정', () => {
	it('읽은 뒤 로그인해도 읽은 소유자(guest)로 저장', async () => {
		const owner = await store.currentOwner(); // 아직 로그인 전
		expect(owner).toBe('guest');
		db.set('sessionUser', 'u1'); // 그 사이 다른 탭에서 로그인
		await store.saveProgress('ch01', { completed: true }, owner);
		expect(db.get('progress:guest')).toMatchObject([{ pageId: 'ch01', completed: true }]);
		expect(db.get('progress:u1')).toBeUndefined();
		expect(db.get('queue:u1')).toBeUndefined();
	});
	it('소유자를 넘기지 않으면 지금 소유자로 저장(기존 동작)', async () => {
		await store.saveProgress('ch02', {});
		expect(db.get('progress:u1')).toMatchObject([{ pageId: 'ch02' }]);
	});
});
