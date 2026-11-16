// 모든 페이지에서: 열 때, 다시 온라인이 될 때, 이 기기에 새 기록이 생길 때(PENDING) 동기화한다.
// CHANGED는 동기화 자신도 내므로 여기서 들으면 동기화가 끝없이 반복된다.
import { useEffect } from 'react';
import { PENDING } from '../lib/store';
import { syncEnabled, syncNow } from '../lib/sync';

export default function SyncAgent() {
	useEffect(() => {
		if (!syncEnabled()) return;
		let t: ReturnType<typeof setTimeout>;
		const later = () => {
			clearTimeout(t);
			t = setTimeout(() => syncNow().catch(() => {}), 1500);
		};
		syncNow().catch(() => {});
		window.addEventListener('online', later);
		window.addEventListener(PENDING, later);
		return () => {
			window.removeEventListener('online', later);
			window.removeEventListener(PENDING, later);
		};
	}, []);
	return null;
}
