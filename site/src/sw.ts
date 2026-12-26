/// <reference lib="webworker" />
// 서비스 워커(injectManifest). navigateFallback은 쓰지 않는다: 온라인 이동까지 가로채기 때문이다(docs/01_설계.md 9절).
import { ExpirationPlugin } from 'workbox-expiration';
import { cleanupOutdatedCaches, matchPrecache, precacheAndRoute } from 'workbox-precaching';
import { registerRoute, setDefaultHandler } from 'workbox-routing';
import { CacheFirst, NetworkFirst } from 'workbox-strategies';

declare const self: ServiceWorkerGlobalScope & { __WB_MANIFEST: Array<{ url: string; revision: string | null }> };

precacheAndRoute(self.__WB_MANIFEST);
cleanupOutdatedCaches();

self.addEventListener('message', (e) => {
	if (e.data?.type === 'SKIP_WAITING') self.skipWaiting();
});
// 첫 방문 페이지도 바로 제어해서, 그 장을 곧바로 저장할 수 있게 한다.
// 제한 없이 쌓던 옛 'pages' 캐시는 지운다. 그 항목들은 만료 기록이 없어 제한이 닿지 않는다(SEC-04).
self.addEventListener('activate', (e) => e.waitUntil(Promise.all([self.clients.claim(), caches.delete('pages')])));

// 지나가며 연 페이지 캐시는 최근 50개·30일까지만 둔다(SEC-04). 저장소가 차면 이 캐시부터 비운다.
// 사용자가 "오프라인 저장"한 장은 장별 캐시에 따로 있어 여기서 지우지 않는다.
const PAGES_CACHE = 'pages-v2';
const pages = new NetworkFirst({
	cacheName: PAGES_CACHE,
	networkTimeoutSeconds: 3,
	plugins: [new ExpirationPlugin({ maxEntries: 50, maxAgeSeconds: 30 * 24 * 60 * 60, purgeOnQuotaError: true })],
});

// 오프라인 대체: 장별 저장본("chapter:…")과 precache에서만 찾는다.
// pages 캐시를 직접 뒤지면 만료 판정(플러그인)을 건너뛰어 지난 페이지가 나간다. pages는 위 NetworkFirst만 쓴다.
async function savedMatch(request: Request): Promise<Response | undefined> {
	for (const name of await caches.keys()) {
		if (!name.startsWith('chapter:') && !name.startsWith('workbox-precache')) continue;
		const hit = await (await caches.open(name)).match(request, { ignoreSearch: true });
		if (hit) return hit;
	}
}

// 페이지 이동: 네트워크 우선(3초, pages 캐시) → 저장된 장 → 오프라인 안내. 로그인 복귀 경로는 건드리지 않는다.
registerRoute(
	({ request, url }) => request.mode === 'navigate' && url.origin === self.location.origin && !url.pathname.startsWith('/auth/'),
	async (options) => {
		try {
			const res = await pages.handle(options);
			if (res) return res;
		} catch {
			// 네트워크와 pages 캐시 모두 실패
		}
		const saved = await savedMatch(options.request);
		if (saved) return saved;
		return (await matchPrecache('/offline/')) ?? Response.error();
	},
);

// Pretendard 조각: 파일 이름에 해시가 있어 내용이 바뀌지 않는다. 한 번 받은 조각은 저장본을 먼저 쓴다.
// 미리 저장하지 않으므로(astro.config.mjs globIgnores) 읽은 페이지의 글자 조각만 쌓인다. 92개 전부 들어갈 자리다.
registerRoute(
	({ url }) => url.origin === self.location.origin && /^\/_astro\/PretendardVariable\.subset\.[^/]+\.woff2$/.test(url.pathname),
	new CacheFirst({
		cacheName: 'fonts-v1',
		plugins: [new ExpirationPlugin({ maxEntries: 100, maxAgeSeconds: 365 * 24 * 60 * 60, purgeOnQuotaError: true })],
	}),
);

// 그 밖의 GET: 네트워크 우선, 실패하면(오프라인) 저장된 것(장별 캐시·precache).
// 저장본을 먼저 쓰면 그림·노트북처럼 이름이 바뀌지 않는 파일이 고친 뒤에도 옛것으로 나간다.
setDefaultHandler(async ({ request }) => {
	try {
		return await fetch(request);
	} catch (e) {
		if (new URL(request.url).origin === self.location.origin) {
			const hit = await savedMatch(request);
			if (hit) return hit;
		}
		throw e;
	}
});
