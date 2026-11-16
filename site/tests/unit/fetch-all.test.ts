// 동기화 조회가 서버의 1,000행 제한을 넘는 기록도 전부 받는지(배포 검수 SEC-03)
import type { SupabaseClient } from '@supabase/supabase-js';
import { describe, expect, it } from 'vitest';
import { fetchAll } from '../../src/lib/sync';

// PostgREST처럼 gt·order·limit을 받고 한 번에 최대 maxRows행만 돌려주는 가짜 클라이언트.
// onPage는 응답을 돌려주기 직전에 불러 그 사이 다른 기기가 행을 넣는 상황을 만든다.
function fake(rows: Record<string, string>[], opts: { maxRows?: number; onPage?: (n: number) => void; error?: object } = {}) {
	const calls: { gt?: string; limit?: number }[] = [];
	const sb = {
		from: () => ({
			select: () => {
				const c: { gt?: string; key?: string; limit?: number } = {};
				const q = {
					gt: (_k: string, v: string) => ((c.gt = v), q),
					order: (k: string) => ((c.key = k), q),
					limit: (n: number) => ((c.limit = n), q),
					then: (resolve: (r: unknown) => void) => {
						calls.push({ gt: c.gt, limit: c.limit });
						opts.onPage?.(calls.length);
						if (opts.error) return resolve({ data: null, error: opts.error });
						const k = c.key!;
						const sorted = [...rows].sort((a, b) => (a[k] < b[k] ? -1 : 1)).filter((r) => c.gt === undefined || r[k] > c.gt);
						resolve({ data: sorted.slice(0, Math.min(c.limit ?? Infinity, opts.maxRows ?? 1000)), error: null });
					},
				};
				return q;
			},
		}),
	} as unknown as SupabaseClient;
	return { sb, calls };
}

const ids = (n: number, from = 0) => Array.from({ length: n }, (_, i) => ({ id: `id-${String(from + i).padStart(5, '0')}` }));

describe('fetchAll', () => {
	it('1,000행보다 적으면 한 번 받고 빈 쪽을 확인한다', async () => {
		const { sb, calls } = fake(ids(5));
		expect(await fetchAll(sb, 'attempts', 'id')).toHaveLength(5);
		expect(calls).toEqual([{ gt: undefined, limit: 1000 }, { gt: 'id-00004', limit: 1000 }]);
	});

	it('비어 있으면 한 번만 조회한다', async () => {
		const { sb, calls } = fake([]);
		expect(await fetchAll(sb, 'attempts', 'id')).toEqual([]);
		expect(calls).toHaveLength(1);
	});

	it('1,000행을 넘으면 마지막 키 다음부터 이어 받아 전부 모은다', async () => {
		const { sb, calls } = fake(ids(2345));
		const all = await fetchAll(sb, 'attempts', 'id');
		expect(all.map((r) => r.id)).toEqual(ids(2345).map((r) => r.id));
		expect(calls.map((c) => c.gt)).toEqual([undefined, 'id-00999', 'id-01999', 'id-02344']);
	});

	it('서버 Max rows가 1,000보다 낮아도 전부 받는다', async () => {
		const { sb, calls } = fake(ids(1200), { maxRows: 500 });
		expect((await fetchAll(sb, 'attempts', 'id')).map((r) => r.id)).toEqual(ids(1200).map((r) => r.id));
		expect(calls).toHaveLength(4);
	});

	it('받는 사이 행이 추가되어도 중복·누락이 없다', async () => {
		const rows = ids(1500);
		const { sb } = fake(rows, { onPage: (n) => n === 2 && rows.push({ id: 'id-00000a' }, { id: 'id-99999' }) });
		const all = (await fetchAll(sb, 'attempts', 'id')).map((r) => r.id);
		expect(new Set(all).size).toBe(all.length);
		expect(all).toHaveLength(1501); // 이미 지난 키 앞에 끼운 행은 다음 동기화에서 받는다
		expect(all).toContain('id-99999');
	});

	it('조회가 실패하면 오류를 던진다', async () => {
		const { sb } = fake([], { error: { message: 'boom' } });
		await expect(fetchAll(sb, 'progress', 'page_id')).rejects.toEqual({ message: 'boom' });
	});
});
