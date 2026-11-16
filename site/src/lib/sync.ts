// Supabase 로그인(GitHub, PKCE)과 기록 동기화. 환경변수가 없으면 기기 저장만 한다.
import { createClient, type SupabaseClient } from '@supabase/supabase-js';
import type { Attempt } from './srs';
import { absorb, bindTo, markSent, progressOf, queued, setSessionUser, type Progress } from './store';

const url = import.meta.env.PUBLIC_SUPABASE_URL as string | undefined;
const key = import.meta.env.PUBLIC_SUPABASE_PUBLISHABLE_KEY as string | undefined;

let client: SupabaseClient | null = null;
export function supabase(): SupabaseClient | null {
	if (!url || !key) return null;
	client ??= createClient(url, key, { auth: { flowType: 'pkce', detectSessionInUrl: false, persistSession: true } });
	return client;
}

export const syncEnabled = () => !!(url && key);

export async function signIn() {
	const sb = supabase();
	if (!sb) return;
	sessionStorage.setItem('returnTo', location.pathname + location.hash);
	await sb.auth.signInWithOAuth({ provider: 'github', options: { redirectTo: `${location.origin}/auth/callback/` } });
}

export async function signOut() {
	await supabase()?.auth.signOut();
	await setSessionUser(null);
}

// 세션을 확인하고 기기 묶임 규칙을 적용한다. 다른 계정이면 로그아웃시킨다.
export async function resolveSession(): Promise<{ user: string | null; error?: string }> {
	const sb = supabase();
	if (!sb) return { user: null };
	const { data } = await sb.auth.getSession();
	const id = data.session?.user.id ?? null;
	if (!id) {
		await setSessionUser(null);
		return { user: null };
	}
	if ((await bindTo(id)) === 'other') {
		await sb.auth.signOut();
		await setSessionUser(null);
		return { user: null, error: '이 기기는 다른 계정에 연결되어 있습니다. 처음 로그인한 계정만 쓸 수 있습니다.' };
	}
	await setSessionUser(id);
	return { user: id };
}

const BATCH = 100;
const isDailyLimit = (e: { message?: string }) => !!e.message?.includes('attempts daily limit exceeded');

// 서버는 answer를 JSON 1,000바이트까지 받는다(0002_limits.sql). 입력 제한(200자)이 생기기 전에 저장한 긴 답도
// 대기열을 막지 않게, 보내기 전에 줄인다. 정답 여부는 correct에 따로 있어 답 문자열은 참고용이다.
// jsonb가 거부하는 NUL과 짝 없는 서로게이트도 바꾼다(한 행이 거부되면 묶음 전체가 실패한다).
export function clipAnswer(answer: unknown): unknown {
	if (typeof answer !== 'string') return answer;
	const size = (s: string) => new TextEncoder().encode(JSON.stringify(s)).length;
	let s = answer.replace(/\0/g, '').replace(/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/g, '�');
	while (size(s) > 900) s = Array.from(s).slice(0, -Math.max(1, Math.ceil((size(s) - 900) / 6))).join('');
	return s;
}

// 동기화 중에 다시 요청되면(그 사이 새 풀이가 생기면) 끝난 뒤 한 번 더 돈다. 그냥 합치면 새 풀이가 대기열에 남는다.
let running: Promise<void> | null = null;
let again = false;
export function syncNow(): Promise<void> {
	if (running) {
		again = true;
		return running;
	}
	running = doSync().finally(() => {
		running = null;
		if (again) {
			again = false;
			syncNow().catch(() => {});
		}
	});
	return running;
}

async function doSync() {
	const sb = supabase();
	if (!sb || !navigator.onLine) return;
	const { user } = await resolveSession();
	if (!user) return;

	// 나눠 보내고 성공한 묶음만 보낸 것으로 친다. 서버 하루 한도(0002_limits.sql)에 걸리면 남은 풀이는 대기열에 두고
	// 진도·조회는 계속한다. 한 번에 다 보내면 한도를 넘는 순간 묶음 전체가 되돌아가 매번 실패한다.
	const out = await queued(user);
	for (let i = 0; i < out.length; i += BATCH) {
		const part = out.slice(i, i + BATCH);
		const rows = part.map((a) => ({
			id: a.id,
			user_id: user,
			question_id: a.questionId,
			question_rev: a.rev,
			correct: a.correct,
			answer: clipAnswer(a.answer),
			answered_at: a.answeredAt,
		}));
		const { error } = await sb.from('attempts').upsert(rows, { onConflict: 'id', ignoreDuplicates: true });
		if (error && isDailyLimit(error)) break;
		if (error) throw error;
		await markSent(user, part.map((a) => a.id));
	}
	const prog = await progressOf(user);
	if (prog.length) {
		const { data: remoteP } = await sb.from('progress').select('*');
		const remoteById = new Map((remoteP ?? []).map((r) => [r.page_id, r]));
		const rows = prog.map((p) => {
			const r = remoteById.get(p.pageId);
			const newer = !r || p.updatedAt > r.updated_at;
			return {
				user_id: user,
				page_id: p.pageId,
				completed: p.completed || !!r?.completed,
				last_position: newer ? p.lastPosition : r.last_position,
				updated_at: newer ? p.updatedAt : r.updated_at,
			};
		});
		const { error } = await sb.from('progress').upsert(rows, { onConflict: 'user_id,page_id' });
		if (error) throw error;
	}

	const { data: ra, error: e1 } = await sb.from('attempts').select('*');
	const { data: rp, error: e2 } = await sb.from('progress').select('*');
	if (e1 || e2) throw e1 ?? e2;
	const remote: Attempt[] = (ra ?? []).map((r) => ({
		id: r.id,
		owner: user,
		questionId: r.question_id,
		rev: r.question_rev,
		correct: r.correct,
		answer: r.answer,
		answeredAt: r.answered_at,
		receivedAt: r.received_at,
	}));
	const remoteProgress: Progress[] = (rp ?? []).map((r) => ({
		pageId: r.page_id,
		completed: r.completed,
		lastPosition: r.last_position,
		updatedAt: r.updated_at,
	}));
	await absorb(user, remote, remoteProgress);
}
