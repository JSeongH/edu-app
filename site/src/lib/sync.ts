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

	const out = await queued(user);
	if (out.length) {
		const rows = out.map((a) => ({
			id: a.id,
			user_id: user,
			question_id: a.questionId,
			question_rev: a.rev,
			correct: a.correct,
			answer: a.answer,
			answered_at: a.answeredAt,
		}));
		const { error } = await sb.from('attempts').upsert(rows, { onConflict: 'id', ignoreDuplicates: true });
		if (error) throw error;
		await markSent(user, out.map((a) => a.id));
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
