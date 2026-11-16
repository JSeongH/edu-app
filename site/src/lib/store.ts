// 이 기기의 학습 기록(IndexedDB). 기록마다 소유자를 붙인다: 로그인 전 'guest', 로그인 뒤 사용자 id.
import { get, set, update } from 'idb-keyval';
import type { Attempt } from './srs';

export interface Progress {
	pageId: string; // 장 id(ch04)
	completed: boolean;
	lastPosition: string | null; // 마지막으로 본 절의 앵커
	updatedAt: string;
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

// 처음 로그인한 계정에 기기를 묶고, 그때까지의 guest 기록을 그 계정으로 합친다
export async function bindTo(userId: string): Promise<'ok' | 'other'> {
	const bound = await get<string>(K.bound);
	if (bound && bound !== userId) return 'other';
	if (!bound) {
		const guest = (await get<Attempt[]>(K.attempts('guest'))) ?? [];
		const moved = guest.map((a) => ({ ...a, owner: userId }));
		await update<Attempt[]>(K.attempts(userId), (old = []) => mergeAttempts(old, moved));
		await update<string[]>(K.queue(userId), (old = []) => [...new Set([...old, ...moved.map((a) => a.id)])]);
		const gp = (await get<Progress[]>(K.progress('guest'))) ?? [];
		await update<Progress[]>(K.progress(userId), (old = []) => mergeProgress(old, gp));
		await set(K.attempts('guest'), []);
		await set(K.queue('guest'), []);
		await set(K.progress('guest'), []);
		await set(K.bound, userId);
	}
	return 'ok';
}

export function mergeAttempts(a: Attempt[], b: Attempt[]): Attempt[] {
	const byId = new Map(a.map((x) => [x.id, x]));
	for (const x of b) byId.set(x.id, { ...byId.get(x.id), ...x });
	return [...byId.values()];
}

// 완료는 둘 중 하나라도 참이면 참, 위치는 늦게 바뀐 쪽
export function mergeProgress(a: Progress[], b: Progress[]): Progress[] {
	const m = new Map(a.map((p) => [p.pageId, p]));
	for (const p of b) {
		const o = m.get(p.pageId);
		if (!o) m.set(p.pageId, p);
		else {
			const newer = p.updatedAt > o.updatedAt ? p : o;
			m.set(p.pageId, { ...newer, completed: o.completed || p.completed });
		}
	}
	return [...m.values()];
}

export async function attempts(): Promise<Attempt[]> {
	return (await get<Attempt[]>(K.attempts(await currentOwner()))) ?? [];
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
export async function saveProgress(pageId: string, patch: Partial<Progress>) {
	const owner = await currentOwner();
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

export async function lastPage(): Promise<{ pageId: string; path: string; at: string } | undefined> {
	return get(K.lastPage(await currentOwner()));
}
