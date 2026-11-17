// 동기화 결과 알림(화면 아래 잠깐 뜨는 토스트). 보여 주는 쪽은 바닥글(overrides/Footer.astro)이라 어느 페이지에서나 보인다.
// 동기화(sync.ts)는 끝날 때 SYNCED, 실패하면 SYNC_FAILED를 낸다. 평소 배경 동기화는 알리지 않는다.
// 이용자가 올리기·다시 시도를 눌렀을 때만 알림 글을 예약(planNotice)하고, 다음 동기화가 끝나면 그 글을 띄운다.
// 로그인 복귀 페이지처럼 다른 페이지로 넘어간 뒤에 동기화가 끝나도 보이게 sessionStorage에 둔다.
export const SYNCED = 'edu:synced';
export const SYNC_FAILED = 'edu:sync-failed';
export const SYNC_REQUEST = 'edu:sync-request'; // 지금 동기화해 달라(SyncAgent가 듣는다)
export const TOAST = 'edu:toast'; // detail: { text, retry }
const NOTICE = 'edu:notice';

export function planNotice(text: string) {
	try {
		sessionStorage.setItem(NOTICE, text);
	} catch {}
}

export function hasNotice(): boolean {
	try {
		return !!sessionStorage.getItem(NOTICE);
	} catch {
		return false;
	}
}

// 예약한 글을 꺼내고 지운다(없으면 null)
export function takeNotice(): string | null {
	try {
		const t = sessionStorage.getItem(NOTICE);
		sessionStorage.removeItem(NOTICE);
		return t;
	} catch {
		return null;
	}
}

export function clearNotice() {
	try {
		sessionStorage.removeItem(NOTICE);
	} catch {}
}

export function toast(text: string, retry = false) {
	window.dispatchEvent(new CustomEvent(TOAST, { detail: { text, retry } }));
}

// 이용자가 누른 동기화: 성공하면 okText를 띄운다. 오프라인이면 지금 알리고, 연결된 뒤 동기화가 끝날 때 okText를 띄운다.
export function requestSync(okText: string) {
	planNotice(okText);
	if (!navigator.onLine) return toast('오프라인이다. 연결되면 올린다.');
	window.dispatchEvent(new Event(SYNC_REQUEST));
}
