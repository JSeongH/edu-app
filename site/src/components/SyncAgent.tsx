// 모든 페이지에서: 열 때, 다시 온라인이 될 때, 새 풀이가 생길 때 동기화한다.
import { useEffect } from 'react';
import { CHANGED } from '../lib/store';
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
		window.addEventListener(CHANGED, later);
		return () => {
			window.removeEventListener('online', later);
			window.removeEventListener(CHANGED, later);
		};
	}, []);
	return null;
}
