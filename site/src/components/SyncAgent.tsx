// 모든 페이지에서: 열 때, 다시 온라인이 될 때, 이 기기에 새 기록이 생길 때(PENDING) 동기화한다.
// 이용자가 올리기·다시 시도를 누르면(SYNC_REQUEST) 바로 동기화한다.
// CHANGED는 동기화 자신도 내므로 여기서 들으면 동기화가 끝없이 반복된다.
import { useEffect } from 'react';
import { SYNC_REQUEST } from '../lib/notice';
import { PENDING } from '../lib/store';
import { syncEnabled, syncNow } from '../lib/sync';

export default function SyncAgent() {
	useEffect(() => {
		if (!syncEnabled()) return;
		let t: ReturnType<typeof setTimeout>;
		const now = () => syncNow().catch(() => {});
		// 이용자가 누른 동기화는 서버가 거부한 새 과목 기록도 기다리지 않고 다시 보낸다(sync.ts KEYS_RETRY_MS)
		const forced = () => syncNow(true).catch(() => {});
		const later = () => {
			clearTimeout(t);
			t = setTimeout(now, 1500);
		};
		now();
		window.addEventListener('online', later);
		window.addEventListener(PENDING, later);
		window.addEventListener(SYNC_REQUEST, forced);
		return () => {
			window.removeEventListener('online', later);
			window.removeEventListener(PENDING, later);
			window.removeEventListener(SYNC_REQUEST, forced);
		};
	}, []);
	return null;
}
