// 서버에 0004_subject_keys.sql을 적용하기 전(과목 접두 키를 형식 검사 23514로 거부)에 새 과목 기록을 올릴 때(J3):
// AI 기록은 그대로 올라가고, 거부된 새 과목 기록은 대기열에 남고, 다시 보내기는 KEYS_RETRY_MS 동안 멈춘다(이용자가 누르면 바로).
// 0004를 적용한 서버(accepts=true)에서는 다시 시도로 다 올라간다. 실제 Supabase에는 닿지 않는다(가짜 클라이언트).
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { pageKey, questionKey } from '../../src/lib/subject';

const db = new Map<string, unknown>();
vi.mock('idb-keyval', () => ({
	get: async (k: string) => db.get(k),
	set: async (k: string, v: unknown) => void db.set(k, v),
	update: async (k: string, f: (old: unknown) => unknown) => void db.set(k, f(db.get(k))),
	clear: async () => db.clear(),
}));

// PostgREST 흉내: upsert는 형식 검사(옛 규칙이면 접두 키 거부)를 하고, select는 gt·order·limit을 받는다.
const server = { accepts: false, attempts: [] as Record<string, any>[], progress: [] as Record<string, any>[], upserts: [] as { table: string; keys: string[] }[] };
const OLD = { attempts: /^ch\d\d-[ie]\d\d$/, progress: /^ch\d\d$/ };
const NEW = { attempts: /^([a-z][a-z0-9_-]{0,15}:)?ch\d\d-[ie]\d\d$/, progress: /^([a-z][a-z0-9_-]{0,15}:)?ch\d\d$/ };
const fakeClient = {
	auth: { getSession: async () => ({ data: { session: { user: { id: 'u' } } } }) },
	from: (table: 'attempts' | 'progress') => ({
		upsert: async (rows: Record<string, any>[]) => {
			const col = table === 'attempts' ? 'question_id' : 'page_id';
			server.upserts.push({ table, keys: rows.map((r) => r[col]) });
			const re = (server.accepts ? NEW : OLD)[table];
			if (rows.some((r) => !re.test(r[col])))
				return { error: { code: '23514', message: `new row for relation "${table}" violates check constraint "${table}_${col}_check"` } };
			const k = table === 'attempts' ? 'id' : 'page_id';
			let next = server[table];
			for (const r of rows) next = [...next.filter((x) => x[k] !== r[k]), { ...r, received_at: '2026-11-18T00:00:00Z' }];
			// 0004의 진도 상한(사용자당 400행)은 문장 단위: 넘으면 묶음 전체(기존 행 갱신 포함)가 되돌아간다
			if (table === 'progress' && next.length > 400) return { error: { code: 'P0001', message: 'progress total limit exceeded' } };
			server[table] = next;
			return { error: null };
		},
		select: () => {
			const c: { gt?: string; key?: string } = {};
			const q = {
				gt: (_k: string, v: string) => ((c.gt = v), q),
				order: (k: string) => ((c.key = k), q),
				limit: () => q,
				then: (resolve: (r: unknown) => void) => {
					const k = c.key!;
					const data = [...server[table]].sort((a, b) => (a[k] < b[k] ? -1 : 1)).filter((r) => c.gt === undefined || r[k] > c.gt);
					resolve({ data, error: null });
				},
			};
			return q;
		},
	}),
};
vi.mock('@supabase/supabase-js', () => ({ createClient: () => fakeClient }));

let sync: typeof import('../../src/lib/sync');
const ls = new Map<string, string>();
beforeAll(async () => {
	vi.stubEnv('PUBLIC_SUPABASE_URL', 'https://example.invalid');
	vi.stubEnv('PUBLIC_SUPABASE_PUBLISHABLE_KEY', 'test');
	vi.stubGlobal('window', { dispatchEvent: () => true });
	vi.stubGlobal('navigator', { onLine: true });
	vi.stubGlobal('localStorage', { getItem: (k: string) => ls.get(k) ?? null, setItem: (k: string, v: string) => ls.set(k, v), removeItem: (k: string) => ls.delete(k) });
	vi.stubGlobal('location', { pathname: '/', reload: () => {} });
	sync = await import('../../src/lib/sync');
});

const at = (id: string, questionId: string) => ({ id, owner: 'u', questionId, rev: 1, correct: true, answer: 0, answeredAt: '2026-11-17T00:00:00Z' });
const sentPrefixed = () => server.upserts.filter((u) => u.keys.some((k) => k.includes(':'))).length;

describe('0004 적용 전 서버에 새 과목 기록 올리기', () => {
	it('AI 기록은 올라가고 새 과목 기록은 대기열에 남으며, 다시 보내기는 폭주하지 않는다', async () => {
		const AI = questionKey('ai', 'ch01-i01');
		const ZZ = questionKey('zz', 'ch01-i01');
		db.set('boundUser', 'u');
		db.set('sessionUser', 'u');
		db.set('attempts:u', [at('a1', AI), at('z1', ZZ)]);
		db.set('queue:u', ['a1', 'z1']); // 한 묶음(100개 이하)에 섞여 있다
		const t = '2026-11-17T00:00:00Z';
		db.set('progress:u', [
			{ pageId: pageKey('ai', 'ch01'), completed: true, lastPosition: null, updatedAt: t },
			{ pageId: pageKey('zz', 'ch01'), completed: true, lastPosition: null, updatedAt: t },
		]);

		// 1회: 거부는 오류로 알리되(상태 줄) AI 기록·진도는 서버에 들어간다
		await expect(sync.syncNow()).rejects.toThrow(sync.KEYS_TEXT);
		expect(server.attempts.map((r) => r.question_id)).toEqual(['ch01-i01']);
		expect(server.progress.map((r) => r.page_id)).toEqual(['ch01']);
		expect(db.get('queue:u')).toEqual(['z1']);
		expect(sync.syncStatus().error).toBe(sync.KEYS_TEXT);
		expect(sentPrefixed()).toBe(2); // 풀이 1번 + 진도 1번
		// 받은 기록과 합쳐도 두 과목 풀이는 따로 남는다
		expect((db.get('attempts:u') as { questionId: string }[]).map((a) => a.questionId).sort()).toEqual([AI, ZZ].sort());

		// 2~4회(페이지를 열 때마다 도는 배경 동기화): 기다리는 동안 새 과목 키는 보내지 않는다
		for (let i = 0; i < 3; i++) await expect(sync.syncNow()).rejects.toThrow(sync.KEYS_TEXT);
		expect(sentPrefixed()).toBe(2);
		expect(db.get('queue:u')).toEqual(['z1']);

		// 기다림이 끝나면 한 번 더 보낸다(그리고 다시 기다린다)
		ls.set('edu-keys-hold', String(Date.now() - 1));
		await expect(sync.syncNow()).rejects.toThrow(sync.KEYS_TEXT);
		expect(sentPrefixed()).toBe(4);
		expect(Number(ls.get('edu-keys-hold'))).toBeGreaterThan(Date.now() + sync.KEYS_RETRY_MS - 60_000);

		// 이용자가 다시 시도를 누르면 기다리지 않고 보낸다(아직 거부)
		await expect(sync.syncNow(true)).rejects.toThrow(sync.KEYS_TEXT);
		expect(sentPrefixed()).toBe(6);

		// 서버에 0004를 적용한 뒤: 배경 동기화는 아직 기다리고, 다시 시도를 누르면 다 올라가고 기다림이 풀린다
		server.accepts = true;
		await expect(sync.syncNow()).rejects.toThrow(sync.KEYS_TEXT);
		expect(sentPrefixed()).toBe(6);
		await expect(sync.syncNow(true)).resolves.toBeUndefined();
		expect(db.get('queue:u')).toEqual([]);
		expect(server.attempts.map((r) => r.question_id).sort()).toEqual(['ch01-i01', 'zz:ch01-i01']);
		expect(server.progress.map((r) => r.page_id).sort()).toEqual(['ch01', 'zz:ch01']);
		expect(ls.has('edu-keys-hold')).toBe(false);
		expect(sync.syncStatus().error).toBeNull();
	});

	it('AI 기록이 거부(23514)되면 지금처럼 오류를 던진다(접두 키만 기다림 대상)', async () => {
		server.accepts = false;
		const { error } = { error: { code: '23514', message: 'violates check constraint "attempts_question_id_check"' } };
		expect(sync.keyRejected(error)).toBe(true);
		expect(sync.keyRejected({ code: '23514', message: 'violates check constraint "attempts_answer_size"' })).toBe(false);
		const sb = fakeClient as never;
		await expect(sync.uploadAttempts(sb, 'u', [at('bad', 'ch1-i01')], true)).rejects.toMatchObject({ code: '23514' });
	});

	it('진도 400행 상한에 걸려도 서버에 있던 장의 갱신은 반영되고 새 장만 기기에 남는다', async () => {
		server.accepts = true;
		const old = '2026-11-01T00:00:00Z';
		const now = '2026-11-18T00:00:00Z';
		// 서버: AI ch00(미완료) + 다른 과목 399행 = 400행(상한)
		server.progress = [
			{ user_id: 'u', page_id: 'ch00', completed: false, last_position: null, updated_at: old },
			...Array.from({ length: 399 }, (_, i) => ({
				user_id: 'u',
				page_id: pageKey(`t${Math.floor(i / 100)}`, `ch${String(i % 100).padStart(2, '0')}`),
				completed: false,
				last_position: null,
				updated_at: old,
			})),
		];
		const local = [
			{ pageId: pageKey('ai', 'ch00'), completed: true, lastPosition: null, updatedAt: now }, // 기존 행 완료 갱신
			{ pageId: pageKey('ai', 'ch01'), completed: false, lastPosition: null, updatedAt: now }, // 새 행
		];
		const r = await sync.uploadProgress(fakeClient as never, 'u', local, [...server.progress] as never, true);
		expect(r.limited).toBe('progress');
		expect(server.progress).toHaveLength(400);
		expect(server.progress.find((p) => p.page_id === 'ch00')?.completed).toBe(true);
		expect(server.progress.find((p) => p.page_id === 'ch01')).toBeUndefined();
		// 상한 이유는 상태 줄 문구로 보인다(LIMIT_TEXT.progress). 새 장 ch01 진도는 기기 기록(progress:u)에 그대로 남아 다음에 다시 보낸다.
	});

	it('서버로 가는 키는 기기 기록 키 그대로다(동기화는 키를 만들지 않고 옮기기만 한다)', async () => {
		server.accepts = true;
		server.upserts = [];
		db.set('queue:u', ['k1', 'k2']);
		const keys = [questionKey('ai', 'ch02-i03'), questionKey('js', 'ch02-i03')];
		db.set('attempts:u', [at('k1', keys[0]), at('k2', keys[1])]);
		await sync.uploadAttempts(fakeClient as never, 'u', [at('k1', keys[0]), at('k2', keys[1])], true);
		expect(server.upserts.flatMap((u) => u.keys)).toEqual(['ch02-i03', 'js:ch02-i03']);
	});
});
