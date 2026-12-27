// Supabase 로그인(GitHub, PKCE)과 기록 동기화. 환경변수가 없으면 기기 저장만 한다.
import { createClient, type SupabaseClient } from '@supabase/supabase-js';
import { TRACK_KEY } from './jobs';
import { clearNotice, SYNC_FAILED, SYNCED } from './notice';
import type { Attempt } from './srs';
import { absorb, bindTo, boundUser, clearDevice, freezeDevice, guestSummary, markSent, progressOf, queued, setSessionUser, type Progress } from './store';
import { isPrefixedKey } from './subject';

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

// 로그인 뒤 돌아갈 주소. 같은 사이트의 경로(`/`로 시작, `//`·`/\` 아님)만 받고, 아니면 설정 페이지로 간다.
// 브라우저는 `\`를 `/`로 읽으므로 `/\evil.com`도 다른 사이트 주소가 된다. 로그인 복귀 페이지로 다시 가는 것도 막는다.
// 돌려줄 값은 정규화한 뒤의 문자열이다. `/.//evil.com`은 정규화하면 `//evil.com`이 되므로 결과를 다시 검사한다.
export function safeReturn(raw: string | null, origin: string): string {
	const fallback = '/settings/';
	const local = (s: string) => s.startsWith('/') && !s.startsWith('//') && !s.startsWith('/\\');
	if (!raw || !local(raw)) return fallback;
	try {
		const u = new URL(raw, origin);
		const out = u.pathname + u.search + u.hash;
		if (u.origin !== origin || !local(out) || new URL(out, origin).origin !== origin || u.pathname.startsWith('/auth/')) return fallback;
		return out;
	} catch {
		return fallback;
	}
}

export async function signOut() {
	await supabase()?.auth.signOut();
	await setSessionUser(null);
}

// 공용 PC에서 다 쓴 뒤: 이 기기의 로그인 세션과 기록을 지운다. 끝나면 부른 쪽이 새로고침한다.
// 서버에는 이 세션만 끝내 달라고 하고(scope local, 다른 기기 로그인은 그대로) 응답은 최대 3초만 기다린다.
// 응답과 상관없이 Supabase 저장 키를 직접 지운다. 기기 묶임도 풀려 다음 사람이 자기 계정으로 로그인할 수 있다.
// 쓰기를 먼저 멈추고 잠시 기다린 뒤 지운다. 이미 시작된 다른 탭의 쓰기가 끝날 시간이다.
export async function forgetDevice() {
	freezeDevice();
	const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
	const sb = supabase();
	await Promise.all([wait(500), sb ? Promise.race([sb.auth.signOut({ scope: 'local' }).catch(() => {}), wait(3000)]) : null]);
	if (url) {
		const prefix = `sb-${new URL(url).hostname.split('.')[0]}-`;
		for (const k of Object.keys(localStorage)) if (k.startsWith(prefix)) localStorage.removeItem(k);
	}
	sessionStorage.removeItem('returnTo');
	localStorage.removeItem(LAST_SYNC);
	localStorage.removeItem(KEYS_HOLD);
	localStorage.removeItem(TRACK_KEY); // 채용 트래커의 관심·지원 단계·메모
	clearNotice();
	await clearDevice();
}

// 마지막으로 끝까지 동기화한 시각(localStorage, 페이지를 옮겨도 남는다)과 마지막 실패 이유(이 페이지 안에서만).
// 설정 화면의 "마지막 동기화" 표시가 읽는다. 끝나면 SYNCED, 실패하면 SYNC_FAILED(detail: 이유)를 낸다.
const LAST_SYNC = 'edu-last-sync';
let lastError: string | null = null;
export function syncStatus(): { at: number | null; error: string | null } {
	let at: number | null = null;
	try {
		const v = Number(localStorage.getItem(LAST_SYNC));
		if (v > 0) at = v;
	} catch {}
	return { at, error: lastError };
}
function noteSynced() {
	lastError = null;
	try {
		localStorage.setItem(LAST_SYNC, String(Date.now()));
	} catch {}
	window.dispatchEvent(new Event(SYNCED));
}
// 서버 오류(PostgREST)는 message가 없거나 본문 그대로일 수 있다. 글이 없으면 일반 문구로 둔다.
function noteFailed(e: unknown) {
	const m = (e as { message?: unknown })?.message;
	lastError = typeof m === 'string' && m.trim() ? m : '서버 오류';
	window.dispatchEvent(new CustomEvent(SYNC_FAILED, { detail: lastError }));
}

// 세션을 확인하고 기기 묶임 규칙을 적용한다. 다른 계정이면 로그아웃시킨다.
// askMerge: 로그인할 때 이 기기에 로그인 전 기록이 있으면 계정에 올릴지 묻는다(로그인 복귀 페이지만 넘긴다).
// 넘기지 않으면 올리지 않는다. 동의 없이 기기 기록을 서버로 보내지 않는다. 놓친 기록은 설정에서 올린다.
type GuestSummary = Awaited<ReturnType<typeof guestSummary>>;
export async function resolveSession(askMerge?: (g: GuestSummary) => boolean | Promise<boolean>): Promise<{ user: string | null; error?: string }> {
	const sb = supabase();
	if (!sb) return { user: null };
	const { data } = await sb.auth.getSession();
	const id = data.session?.user.id ?? null;
	if (!id) {
		await setSessionUser(null);
		return { user: null };
	}
	// 다른 계정에 묶인 기기면 묻지 않는다(아래에서 거부한다)
	const bound = await boundUser();
	let merge = false;
	if (askMerge && (!bound || bound === id)) {
		const g = await guestSummary();
		if (g.attempts || g.chapters) merge = await askMerge(g);
	}
	if ((await bindTo(id, merge)) === 'other') {
		await sb.auth.signOut();
		await setSessionUser(null);
		return { user: null, error: '이 기기는 다른 계정에 연결되어 있습니다. 처음 로그인한 계정만 쓸 수 있습니다.' };
	}
	await setSessionUser(id);
	return { user: id };
}

const BATCH = 100;
// 서버 한도: 하루 1,000개(0002_limits.sql), 계정 전체 50,000개(0003_total_limit.sql), 진도 400행(0004_subject_keys.sql).
// 걸리면 남은 풀이는 대기열에 둔다.
const LIMIT_TEXT = {
	daily: '하루에 올릴 수 있는 풀이 수(1,000개)를 넘었다. 남은 기록은 내일 다시 올린다.',
	total: '이 계정에 저장할 수 있는 풀이 수(50,000개)를 넘었다. 남은 기록은 이 기기에만 남는다.',
	progress: '이 계정에 저장할 수 있는 진도 수(400개)를 넘었다. 새 장의 진도는 이 기기에만 남는다.',
};
type Limit = keyof typeof LIMIT_TEXT;
type DbError = { code?: string; message?: string };
const limitOf = (e: DbError): Limit | null =>
	e.message?.includes('attempts daily limit exceeded')
		? 'daily'
		: e.message?.includes('attempts total limit exceeded')
			? 'total'
			: e.message?.includes('progress total limit exceeded')
				? 'progress'
				: null;

// 과목 접두 키(js:ch06, js:ch06-i01)는 서버에 0004_subject_keys.sql을 적용해야 받는다. 적용 전 서버는 형식 검사 위반(23514)으로
// 거부한다. 그때 AI 기록(접두 없음)까지 막히지 않게 접두 키는 따로 보내고, 거부되면 대기열에 두고 KEYS_RETRY_MS 동안 다시 보내지 않는다
// (페이지를 열 때마다 같은 요청을 되풀이하지 않게 localStorage에 둔다). 이용자가 다시 시도를 누르면 기다리지 않고 보낸다.
export const KEYS_TEXT = '서버가 아직 새 과목의 기록을 받지 않는다(서버 갱신 전). 그 과목 기록은 이 기기에 남기고 나중에 다시 올린다.';
export const KEYS_RETRY_MS = 10 * 60_000;
const KEYS_HOLD = 'edu-keys-hold';
export const keyRejected = (e: DbError) => e.code === '23514' && /(question_id|page_id)_check/.test(e.message ?? '');
function holdUntil(): number {
	try {
		return Number(localStorage.getItem(KEYS_HOLD)) || 0;
	} catch {
		return 0;
	}
}
function setHold(until: number | null) {
	try {
		if (until) localStorage.setItem(KEYS_HOLD, String(until));
		else localStorage.removeItem(KEYS_HOLD);
	} catch {}
}

// 풀이 올리기. AI 키(접두 없음)를 먼저, 접두 키를 나중에 묶음으로 보낸다. 성공한 묶음만 대기열에서 뺀다.
// 반환: 한도에 걸렸는지(걸리면 남은 풀이는 모두 대기열에 둔다), 접두 키가 형식 검사로 거부됐는지.
export async function uploadAttempts(
	sb: SupabaseClient,
	user: string,
	out: Attempt[],
	sendPrefixed: boolean,
): Promise<{ limited: Limit | null; keysRejected: boolean }> {
	const groups = [out.filter((a) => !isPrefixedKey(a.questionId)), sendPrefixed ? out.filter((a) => isPrefixedKey(a.questionId)) : []];
	for (const [g, list] of groups.entries()) {
		for (let i = 0; i < list.length; i += BATCH) {
			const part = list.slice(i, i + BATCH);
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
			const limited = error ? limitOf(error) : null;
			if (limited) return { limited, keysRejected: false };
			if (error && g === 1 && keyRejected(error)) return { limited: null, keysRejected: true };
			if (error) throw error;
			await markSent(user, part.map((a) => a.id));
		}
	}
	return { limited: null, keysRejected: false };
}

// 진도 올리기. 서버 행과 합친 값을 AI 키 한 번, 접두 키 한 번으로 나눠 보낸다(접두 키 거부가 AI 진도를 막지 않게).
export async function uploadProgress(
	sb: SupabaseClient,
	user: string,
	prog: Progress[],
	remoteP: { page_id: string; completed: boolean; last_position: string | null; updated_at: string }[],
	sendPrefixed: boolean,
): Promise<{ limited: Limit | null; keysRejected: boolean }> {
	const remoteById = new Map(remoteP.map((r) => [r.page_id, r]));
	const rows = prog.map((p) => {
		const r = remoteById.get(p.pageId);
		const newer = !r || p.updatedAt > r.updated_at;
		return {
			user_id: user,
			page_id: p.pageId,
			completed: p.completed || !!r?.completed,
			last_position: newer ? (p.lastPosition ?? r?.last_position ?? null) : (r!.last_position ?? p.lastPosition),
			updated_at: newer ? p.updatedAt : r!.updated_at,
		};
	});
	const groups = [rows.filter((r) => !isPrefixedKey(r.page_id)), sendPrefixed ? rows.filter((r) => isPrefixedKey(r.page_id)) : []];
	const send = async (list: typeof rows) => (await sb.from('progress').upsert(list, { onConflict: 'user_id,page_id' })).error;
	let limited: Limit | null = null;
	let keysRejected = false;
	for (const [g, list] of groups.entries()) {
		if (!list.length) continue;
		let error = await send(list);
		// 진도 행 상한(400)은 문장 단위라 새 행이 하나라도 섞이면 기존 행 갱신(완료 표시 등)까지 되돌아간다.
		// 서버에 이미 있는 행만 다시 보내 갱신은 반영한다. 새 행은 기기에 남아 다음 동기화 때 다시 보낸다.
		if (error && limitOf(error)) {
			limited = limitOf(error);
			const existing = list.filter((r) => remoteById.has(r.page_id));
			error = existing.length && existing.length < list.length ? await send(existing) : null;
		}
		if (!error) continue;
		if (limitOf(error)) limited = limitOf(error);
		else if (g === 1 && keyRejected(error)) keysRejected = true;
		else throw error;
	}
	return { limited, keysRejected };
}

// 서버는 한 번에 최대 1,000행만 돌려준다(Supabase 기본 Max rows). 키 순서로 나눠 받아 전부 모은다.
// 건너뛰기(offset) 대신 마지막 키 다음부터 받는다. 받는 사이 다른 기기가 행을 넣어도 밀리거나 빠지지 않는다.
// 빈 쪽이 올 때까지 받는다. 서버 Max rows가 PAGE보다 낮게 바뀌어도 덜 받은 쪽을 끝으로 잘못 보지 않는다.
const PAGE = 1000;
export async function fetchAll(sb: SupabaseClient, table: 'attempts' | 'progress', key: 'id' | 'page_id') {
	const all: any[] = [];
	for (let last: string | null = null; ; ) {
		const q = sb.from(table).select('*');
		const { data, error } = await (last === null ? q : q.gt(key, last)).order(key).limit(PAGE);
		if (error) throw error;
		if (!data.length) return all;
		all.push(...data);
		last = data[data.length - 1][key];
	}
}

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
let forceNext = false;
// force: 이용자가 누른 동기화. 접두 키 거부 뒤 기다리는 시간(KEYS_RETRY_MS)을 무시하고 다시 보낸다.
export function syncNow(force = false): Promise<void> {
	if (force) forceNext = true;
	if (running) {
		again = true;
		return running;
	}
	// 끝까지 돌았고 다시 돌 것이 없을 때만 "동기화했다"로 친다(한 번 더 돌 때는 그 뒤에 알린다)
	running = doSync()
		.then(
			(ran) => {
				if (ran && !again) noteSynced();
			},
			(e) => {
				noteFailed(e);
				throw e;
			},
		)
		.finally(() => {
			running = null;
			if (again) {
				again = false;
				syncNow().catch(() => {});
			}
		});
	return running;
}

// 반환값: 서버와 끝까지 주고받았는지(설정이 없거나 오프라인·로그아웃이면 false)
async function doSync(): Promise<boolean> {
	const sb = supabase();
	if (!sb || !navigator.onLine) return false;
	const { user } = await resolveSession();
	if (!user) return false;

	// 나눠 보내고 성공한 묶음만 보낸 것으로 친다. 서버 한도에 걸리면 남은 풀이는 대기열에 두고
	// 진도·조회는 계속한다. 한 번에 다 보내면 한도를 넘는 순간 묶음 전체가 되돌아가 매번 실패한다.
	const force = forceNext;
	forceNext = false;
	const sendPrefixed = force || Date.now() >= holdUntil();
	const out = await queued(user);
	const up = await uploadAttempts(sb, user, out, sendPrefixed);
	let limited = up.limited;
	let keysRejected = up.keysRejected;
	const prog = await progressOf(user);
	if (prog.length) {
		const remoteP = await fetchAll(sb, 'progress', 'page_id');
		const pr = await uploadProgress(sb, user, prog, remoteP, sendPrefixed);
		limited ??= pr.limited;
		keysRejected ||= pr.keysRejected;
	}
	if (keysRejected) setHold(Date.now() + KEYS_RETRY_MS);
	else if (sendPrefixed) setHold(null);
	// 기다리는 중이라 보내지 않은 접두 키가 남았으면 그 이유를 계속 보인다
	const heldBack = !sendPrefixed && (out.some((a) => isPrefixedKey(a.questionId)) || prog.some((p) => isPrefixedKey(p.pageId)));

	const ra = await fetchAll(sb, 'attempts', 'id');
	const rp = await fetchAll(sb, 'progress', 'page_id');
	const remote: Attempt[] = ra.map((r) => ({
		id: r.id,
		owner: user,
		questionId: r.question_id,
		rev: r.question_rev,
		correct: r.correct,
		answer: r.answer,
		answeredAt: r.answered_at,
		receivedAt: r.received_at,
	}));
	const remoteProgress: Progress[] = rp.map((r) => ({
		pageId: r.page_id,
		completed: r.completed,
		lastPosition: r.last_position,
		updatedAt: r.updated_at,
	}));
	await absorb(user, remote, remoteProgress);
	// 한도 때문에 다 올리지 못했으면 "동기화했다"로 치지 않는다(진도·받기는 위에서 끝냈다). 설정의 상태 줄에 이유가 보인다.
	if (limited) throw new Error(LIMIT_TEXT[limited]);
	if (keysRejected || heldBack) throw new Error(KEYS_TEXT);
	return true;
}
