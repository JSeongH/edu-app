// 이 기기의 학습 기록(IndexedDB). 기록마다 소유자를 붙인다: 로그인 전 'guest', 로그인 뒤 사용자 id.
import { clear, get, set as idbSet, update as idbUpdate } from 'idb-keyval';
import type { Attempt } from './srs';

export interface Progress {
	pageId: string; // 진도 키(src/lib/subject.ts의 pageKey: ai는 ch04, 다른 과목은 js:ch06)
	completed: boolean;
	lastPosition: string | null; // 마지막으로 본 절의 앵커
	updatedAt: string;
}

// 이 기기 기록을 지우는 중이거나 지운 뒤에는 쓰지 않는다. 늦게 끝난 동기화가 지운 기록을 되살리지 못하게 한다(SEC-07).
// 지우는 탭이 시작할 때 'freeze', 다 지운 뒤 'done'을 알린다. 다른 탭은 freeze에 쓰기를 멈추고 done에 새로고침한다.
// 지우기 전에 새로고침하면 옛 기록을 다시 읽으므로 done까지 기다린다. 지우는 중에 새로 연 탭은 WIPING 표시를 보고 멈춘다.
// done이 오지 않으면(지우던 탭이 닫힘) 10초 뒤 새로고침한다.
const WIPING = 'edu-wiping';
const WIPE_MAX_MS = 10_000;
let frozen = false;
const set: typeof idbSet = (k, v) => (frozen ? Promise.resolve() : idbSet(k, v));
const update: typeof idbUpdate = (k, f) => (frozen ? Promise.resolve() : idbUpdate(k, f));
// 보낼 때도 이 채널을 쓴다. 보낸 채널 객체는 자기 알림을 받지 않는다(같은 탭의 다른 객체로 보내면 이 탭도 받는다).
const wipeChannel = typeof window !== 'undefined' && 'BroadcastChannel' in window ? new BroadcastChannel('edu:wipe') : null;
function freezeHere(untilMs: number) {
	frozen = true;
	setTimeout(() => location.reload(), untilMs);
}
if (wipeChannel) {
	wipeChannel.onmessage = (e) => (e.data === 'done' ? location.reload() : freezeHere(WIPE_MAX_MS));
	try {
		const since = Date.now() - Number(localStorage.getItem(WIPING));
		if (since >= 0 && since < WIPE_MAX_MS) freezeHere(WIPE_MAX_MS - since);
	} catch {}
}

const K = {
	bound: 'boundUser', // 이 기기가 묶인 계정 id(1인용)
	attempts: (o: string) => `attempts:${o}`,
	queue: (o: string) => `queue:${o}`,
	progress: (o: string) => `progress:${o}`,
	lastPage: (o: string) => `lastPage:${o}`,
};

// CHANGED: 화면을 다시 그린다. PENDING: 이 기기에서 새로 생긴 기록이 있어 올려야 한다(동기화 예약은 이것만 듣는다).
// 동기화가 끝날 때 내는 CHANGED가 다시 동기화를 부르면 요청이 끝없이 반복된다(배포 검수 SEC-01).
export const CHANGED = 'edu:changed';
export const PENDING = 'edu:pending';

function changed(pending = false) {
	window.dispatchEvent(new Event(CHANGED));
	if (pending) window.dispatchEvent(new Event(PENDING));
}

export async function currentOwner(): Promise<string> {
	return (await get<string>('sessionUser')) ?? 'guest';
}

export async function setSessionUser(id: string | null) {
	if (((await get<string>('sessionUser')) ?? null) === id) return;
	await set('sessionUser', id ?? undefined);
	changed();
}

export async function boundUser(): Promise<string | undefined> {
	return get<string>(K.bound);
}

// 로그인 전(guest) 기록 수. 첫 로그인 때 계정에 올릴지 묻는 데 쓴다.
export async function guestSummary(): Promise<{ attempts: number; chapters: number }> {
	const a = (await get<Attempt[]>(K.attempts('guest'))) ?? [];
	const p = (await get<Progress[]>(K.progress('guest'))) ?? [];
	return { attempts: a.length, chapters: p.length };
}

// 처음 로그인한 계정에 기기를 묶는다. merge면 guest 기록을 그 계정으로 옮긴다(서버로 올라간다).
// merge가 아니면 guest 기록은 그대로 둔다. 로그아웃하면 다시 보이고, 다음 로그인 때나 설정에서 다시 올릴 수 있다.
export async function bindTo(userId: string, merge = false): Promise<'ok' | 'other'> {
	const bound = await get<string>(K.bound);
	if (bound && bound !== userId) return 'other';
	if (merge) await mergeGuestInto(userId);
	if (!bound) await set(K.bound, userId);
	return 'ok';
}

// guest 기록을 계정으로 옮기고 대기열에 넣는다(다음 동기화 때 서버로 간다). 이용자가 동의했을 때만 부른다.
export async function mergeGuestInto(userId: string) {
	const guest = (await get<Attempt[]>(K.attempts('guest'))) ?? [];
	const moved = guest.map((a) => ({ ...a, owner: userId }));
	await update<Attempt[]>(K.attempts(userId), (old = []) => mergeAttempts(old, moved));
	await update<string[]>(K.queue(userId), (old = []) => [...new Set([...old, ...moved.map((a) => a.id)])]);
	const gp = (await get<Progress[]>(K.progress('guest'))) ?? [];
	await update<Progress[]>(K.progress(userId), (old = []) => mergeProgress(old, gp));
	await set(K.attempts('guest'), []);
	await set(K.queue('guest'), []);
	await set(K.progress('guest'), []);
	changed(true);
}

export function mergeAttempts(a: Attempt[], b: Attempt[]): Attempt[] {
	const byId = new Map(a.map((x) => [x.id, x]));
	for (const x of b) byId.set(x.id, { ...byId.get(x.id), ...x });
	return [...byId.values()];
}

// 완료는 둘 중 하나라도 참이면 참, 위치는 늦게 바뀐 쪽. 그쪽에 위치가 없으면(장을 열기만 함) 다른 쪽 위치를 남긴다
export function mergeProgress(a: Progress[], b: Progress[]): Progress[] {
	const m = new Map(a.map((p) => [p.pageId, p]));
	for (const p of b) {
		const o = m.get(p.pageId);
		if (!o) m.set(p.pageId, p);
		else {
			const [newer, older] = p.updatedAt > o.updatedAt ? [p, o] : [o, p];
			m.set(p.pageId, { ...newer, completed: o.completed || p.completed, lastPosition: newer.lastPosition ?? older.lastPosition });
		}
	}
	return [...m.values()];
}

export async function attempts(): Promise<Attempt[]> {
	return attemptsOf(await currentOwner());
}

export async function attemptsOf(owner: string): Promise<Attempt[]> {
	return (await get<Attempt[]>(K.attempts(owner))) ?? [];
}

export async function record(questionId: string, rev: number, correct: boolean, answer: unknown): Promise<Attempt> {
	const owner = await currentOwner();
	const a: Attempt = { id: crypto.randomUUID(), owner, questionId, rev, correct, answer, answeredAt: new Date().toISOString() };
	await update<Attempt[]>(K.attempts(owner), (old = []) => [...old, a]);
	await update<string[]>(K.queue(owner), (old = []) => [...old, a.id]);
	changed(true);
	return a;
}

export async function queued(owner: string): Promise<Attempt[]> {
	const ids = new Set((await get<string[]>(K.queue(owner))) ?? []);
	const all = (await get<Attempt[]>(K.attempts(owner))) ?? [];
	return all.filter((a) => ids.has(a.id) && a.owner === owner);
}

export async function markSent(owner: string, ids: string[]) {
	const done = new Set(ids);
	await update<string[]>(K.queue(owner), (old = []) => old.filter((id) => !done.has(id)));
}

export async function absorb(owner: string, remote: Attempt[], remoteProgress: Progress[]) {
	await update<Attempt[]>(K.attempts(owner), (old = []) => mergeAttempts(old, remote));
	await update<Progress[]>(K.progress(owner), (old = []) => mergeProgress(old, remoteProgress));
	changed();
}

export async function progress(): Promise<Progress[]> {
	return (await get<Progress[]>(K.progress(await currentOwner()))) ?? [];
}

export async function progressOf(owner: string): Promise<Progress[]> {
	return (await get<Progress[]>(K.progress(owner))) ?? [];
}

// 바뀐 것이 없으면(이미 완료한 장을 다시 완료로 기록하는 등) 쓰지도 알리지도 않는다.
// 완료한 장은 화면을 그릴 때마다 완료를 기록하므로, 알리면 다시 그리기와 기록이 끝없이 이어진다.
// owner: 진도를 다른 기록(풀이)에서 계산했다면 그 기록을 읽은 소유자를 넘긴다. 읽는 사이 다른 탭에서 로그인하면
// 현재 소유자가 바뀌어, 로그인 전 풀이로 계산한 완료가 계정 진도로 저장·전송된다(MRG-01).
export async function saveProgress(pageId: string, patch: Partial<Progress>, owner?: string) {
	owner ??= await currentOwner();
	const now = new Date().toISOString();
	let dirty = false;
	// 비교와 저장을 한 트랜잭션(update) 안에서 한다. 밖에서 읽은 값으로 덮으면 동시 저장·병합(absorb)이 되돌아간다.
	await update<Progress[]>(K.progress(owner), (cur = []) => {
		const o = cur.find((p) => p.pageId === pageId);
		const base = o ?? { pageId, completed: false, lastPosition: null, updatedAt: now };
		const n = { ...base, ...patch, completed: base.completed || !!patch.completed, updatedAt: now };
		if (o && o.completed === n.completed && o.lastPosition === n.lastPosition) return cur;
		dirty = true;
		return [...cur.filter((p) => p.pageId !== pageId), n];
	});
	await set(K.lastPage(owner), { pageId, path: location.pathname, at: now });
	if (dirty) changed(true);
}

// 읽던 절만 바꾼다. 화면에 보이는 값이 아니라서 알리지 않는다(절마다 다시 그리기·동기화가 돌지 않게).
// 서버에는 다음 동기화 때 함께 올라간다.
export async function savePosition(pageId: string, lastPosition: string | null) {
	const now = new Date().toISOString();
	await update<Progress[]>(K.progress(await currentOwner()), (cur = []) => {
		const o = cur.find((p) => p.pageId === pageId);
		if (o && o.lastPosition === lastPosition) return cur;
		const n = { ...(o ?? { pageId, completed: false }), lastPosition, updatedAt: now };
		return [...cur.filter((p) => p.pageId !== pageId), n];
	});
}

export async function lastPage(): Promise<{ pageId: string; path: string; at: string } | undefined> {
	return get(K.lastPage(await currentOwner()));
}

// 아직 올리지 않은 풀이 수(모든 소유자). guest 기록은 로그인 전이라 올라간 적이 없다.
export async function unsentCount(): Promise<number> {
	const owners = ['guest', (await get<string>(K.bound)) ?? 'guest'];
	let n = 0;
	for (const o of new Set(owners)) n += (await queued(o)).length;
	return n;
}

// 이 기기 기록 지우기 1단계: 이 탭과 다른 탭의 쓰기를 멈춘다.
export function freezeDevice() {
	frozen = true;
	localStorage.setItem(WIPING, String(Date.now()));
	wipeChannel?.postMessage('freeze');
}

// 2단계: 이 기기의 기록·기기 묶임·로그인 사용자를 모두 지우고 다른 탭을 새로고침한다(공용 PC용).
// 서버에 올라간 기록은 그대로다. 이 탭의 화면 상태는 지우지 않으므로 부른 쪽이 새로고침한다.
export async function clearDevice() {
	await clear();
	localStorage.removeItem(WIPING);
	wipeChannel?.postMessage('done');
}
