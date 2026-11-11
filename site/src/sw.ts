/// <reference lib="webworker" />
// 서비스 워커(injectManifest). navigateFallback은 쓰지 않는다: 온라인 이동까지 가로채기 때문이다(docs/01_설계.md 9절).
import { cleanupOutdatedCaches, matchPrecache, precacheAndRoute } from 'workbox-precaching';
import { registerRoute, setDefaultHandler } from 'workbox-routing';
import { NetworkFirst } from 'workbox-strategies';

declare const self: ServiceWorkerGlobalScope & { __WB_MANIFEST: Array<{ url: string; revision: string | null }> };

precacheAndRoute(self.__WB_MANIFEST);
cleanupOutdatedCaches();

self.addEventListener('message', (e) => {
	if (e.data?.type === 'SKIP_WAITING') self.skipWaiting();
});
// 첫 방문 페이지도 바로 제어해서, 그 장을 곧바로 저장할 수 있게 한다
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));

const pages = new NetworkFirst({ cacheName: 'pages', networkTimeoutSeconds: 3 });

// 페이지 이동: 네트워크 우선(3초) → 저장된 장(어느 캐시든) → 오프라인 안내. 로그인 복귀 경로는 건드리지 않는다.
registerRoute(
	({ request, url }) => request.mode === 'navigate' && url.origin === self.location.origin && !url.pathname.startsWith('/auth/'),
	async (options) => {
		try {
			const res = await pages.handle(options);
			if (res) return res;
		} catch {
			// 네트워크와 pages 캐시 모두 실패
		}
		const saved = await caches.match(options.request, { ignoreSearch: true });
		if (saved) return saved;
		return (await matchPrecache('/offline/')) ?? Response.error();
	},
);

// 그 밖의 GET: 네트워크 우선, 실패하면(오프라인) 저장된 것(장별 캐시 포함).
// 저장본을 먼저 쓰면 그림·노트북처럼 이름이 바뀌지 않는 파일이 고친 뒤에도 옛것으로 나간다.
setDefaultHandler(async ({ request }) => {
	try {
		return await fetch(request);
	} catch (e) {
		if (new URL(request.url).origin === self.location.origin) {
			const hit = await caches.match(request, { ignoreSearch: true });
			if (hit) return hit;
		}
		throw e;
	}
});
