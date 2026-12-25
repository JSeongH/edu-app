// 장을 열면 이 장에 필요한 자원(HTML·그림·스크립트·스타일)을 장별 캐시에 저장한다.
// 캐시 이름에 빌드 id를 넣어 두고, 배포가 바뀌면 다시 저장한 뒤 옛 캐시를 지운다(docs/01_설계.md 9절).
import { useEffect, useState } from 'react';
import { trackPosition } from '../lib/reading';
import { saveProgress } from '../lib/store';

type Status = 'idle' | 'saving' | 'saved' | 'stale' | 'error' | 'unsupported';
const LABEL: Record<Status, string> = {
	idle: '',
	saving: '오프라인 저장 중…',
	saved: '오프라인 저장됨',
	stale: '업데이트 있음 (온라인에서 다시 저장)',
	error: '오프라인 저장 실패',
	unsupported: '',
};

function chapterResources(): string[] {
	const urls = new Set<string>([location.pathname]);
	const add = (u: string | null) => {
		if (!u) return;
		const abs = new URL(u, location.href);
		if (abs.origin === location.origin) urls.add(abs.pathname);
	};
	document.querySelectorAll<HTMLImageElement>('img[src]').forEach((i) => add(i.getAttribute('src')));
	document.querySelectorAll('script[src]').forEach((s) => add(s.getAttribute('src')));
	document.querySelectorAll('link[rel="stylesheet"], link[rel="modulepreload"]').forEach((l) => add(l.getAttribute('href')));
	document.querySelectorAll('astro-island').forEach((el) => {
		add(el.getAttribute('component-url'));
		add(el.getAttribute('renderer-url'));
	});
	return [...urls];
}

// chapter: 진도 키(src/lib/subject.ts의 pageKey)
export default function SaveBadge({ chapter }: { chapter: string }) {
	const [status, setStatus] = useState<Status>('idle');

	useEffect(() => trackPosition(chapter), [chapter]);

	useEffect(() => {
		saveProgress(chapter, {});
		if (!('caches' in window) || !('serviceWorker' in navigator)) return setStatus('unsupported');
		const build = document.querySelector<HTMLMetaElement>('meta[name="edu-build"]')?.content ?? 'dev';
		const prefix = `chapter:${location.pathname}:`;
		const name = prefix + build;

		async function save() {
			const keys = await caches.keys();
			if (keys.includes(name)) return setStatus('saved');
			if (keys.some((k) => k.startsWith(prefix))) setStatus('stale');
			if (!navigator.onLine) return;
			setStatus('saving');
			try {
				// 서비스 워커가 없으면(개발 서버 등) ready가 끝나지 않으므로 10초에서 멈춘다
				await Promise.race([
					navigator.serviceWorker.ready,
					new Promise((_, no) => setTimeout(() => no(new Error('no service worker')), 10_000)),
				]);
				const cache = await caches.open(name);
				await cache.addAll(chapterResources());
				await Promise.all(keys.filter((k) => k.startsWith(prefix) && k !== name).map((k) => caches.delete(k)));
				setStatus('saved');
			} catch {
				await caches.delete(name);
				setStatus('error');
			}
		}
		save();
		window.addEventListener('online', save);
		return () => window.removeEventListener('online', save);
	}, [chapter]);

	if (!LABEL[status]) return null;
	return (
		<span className={`save-badge save-${status}`} role="status">
			{LABEL[status]}
		</span>
	);
}
