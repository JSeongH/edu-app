// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import react from '@astrojs/react';
import sitemap from '@astrojs/sitemap';
import { AstroPWAIntegration as AstroPWA } from '@vite-pwa/astro';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import { unified } from '@astrojs/markdown-remark';
import { loadEnv } from 'vite';
import cspInlineHashes from './scripts/csp-inline-hashes.mjs';
import { resolveSite } from './scripts/site-url.mjs';
import { publishedChapters, subjectLabel, subjectsFromEnv } from './scripts/subjects.mjs';
import { courseOf } from './src/data/course.ts';

// .env의 Supabase 주소를 CSP connect-src에 넣는다(없으면 기기 저장만 하므로 추가 출처 없음)
const { PUBLIC_SUPABASE_URL: supabaseUrl = '' } = loadEnv(process.env.NODE_ENV ?? 'production', process.cwd(), 'PUBLIC_');
const supabase = supabaseUrl ? [supabaseUrl, supabaseUrl.replace(/^https/, 'wss')] : [];

// 사이트맵에서 뺄 경로(SEO-01). 인쇄용·로그인 복귀·오프라인 안내·개인 기록 화면은 검색에 내보내지 않는다.
const notInSitemap = ['/print/', '/auth/', '/offline/', '/review/', '/settings/'];

const site = resolveSite(process.env);

// 빌드하는 과목: sync-content와 같은 규칙(EDU_SUBJECT, 없으면 subjects.mjs 목록 중 content/<과목>이 있는 것).
// 사이드바의 과목 묶음과 서비스 워커가 미리 저장할 과목 홈을 여기서 정한다.
const subjectIds = subjectsFromEnv().ids;
// 학습 지도(src/data/course.ts)가 있는 과목은 과목 홈처럼 부로 묶는다. 읽는 장이 든 부만 펼쳐진다.
function chapterItems(id) {
	const course = courseOf(id);
	if (!course) return [{ autogenerate: { directory: id } }];
	const live = publishedChapters(id).map((ch) => Number(ch.slice(2)));
	const link = (n) => ({ slug: `${id}/ch${String(n).padStart(2, '0')}` });
	const grouped = new Set(course.parts.flatMap((p) => p.chapters));
	return [
		...course.parts
			.map((p) => ({ label: p.name, collapsed: true, items: p.chapters.filter((n) => live.includes(n)).map(link) }))
			.filter((p) => p.items.length),
		...live.filter((n) => !grouped.has(n)).map(link),
	];
}
const subjectGroups = subjectIds.map((id) => ({
	label: subjectLabel(id),
	collapsed: true, // 장이 100개가 넘는다. 지금 읽는 과목만 펼쳐진다
	items: [{ label: '과목 홈', link: `/${id}/` }, ...chapterItems(id)],
}));

export default defineConfig({
	site,
	// 모든 주소를 /로 끝낸다. 서비스 워커의 미리 저장 주소도 같은 형식이 된다.
	trailingSlash: 'always',
	// CSP(G9-8): 인라인 스크립트·스타일 해시는 Astro가 자동으로 넣는다.
	security: {
		csp: {
			directives: [
				"default-src 'self'",
				"img-src 'self' data: https://avatars.githubusercontent.com",
				"font-src 'self' data:",
				// Cloudflare Web Analytics: 배포 때 Cloudflare가 넣는 beacon 스크립트가 측정값을 보낸다
				`connect-src 'self' ${supabase.join(' ')} https://cloudflareinsights.com`.replace(/\s+/g, ' '),
				"worker-src 'self'",
				"manifest-src 'self'",
				"base-uri 'self'",
				"form-action 'self'",
			],
			// KaTeX·Starlight 아이콘은 style 속성을 쓴다. 해시가 있으면 style-src의 'unsafe-inline'은 무시되므로
			// 속성(style-src-attr)만 따로 허용한다. <style> 요소는 해시로 막는다.
			styleDirective: { resources: ["'self'", { resource: "'unsafe-inline'", kind: 'attribute' }] },
			// Pagefind 검색은 WebAssembly를 쓴다. Cloudflare Web Analytics beacon은 외부 스크립트다
			scriptDirective: { resources: ["'self'", "'wasm-unsafe-eval'", 'https://static.cloudflareinsights.com'] },
		},
	},
	vite: {
		// 배포마다 바뀌는 값. 장별 오프라인 저장을 다시 할지 판단한다.
		define: { __BUILD_ID__: JSON.stringify(Date.now().toString(36)) },
	},
	markdown: {
		// Astro 7 기본 처리기(Sätteri) 대신 unified를 써서 remark-math·rehype-katex를 붙인다
		processor: unified({ remarkPlugins: [remarkMath], rehypePlugins: [rehypeKatex] }),
	},
	integrations: [
		// Starlight는 @astrojs/sitemap이 이미 있으면 자기 것을 넣지 않는다. filter를 주려고 직접 등록한다.
		sitemap({ filter: (page) => !notInSitemap.some((p) => new URL(page).pathname.startsWith(p)) }),
		starlight({
			title: '복습 노트',
			description: 'AI·JavaScript·C 언어·자료구조·Git을 읽고, 풀고, 다시 복습하는 학습 사이트',
			locales: { root: { label: '한국어', lang: 'ko' } },
			// Google Search Console·네이버 서치어드바이저 소유 확인(edu-app.pages.dev)
			head: [
				{ tag: 'meta', attrs: { name: 'google-site-verification', content: '2EVT7X0Tyrwljl2WIAGh8GxDoiaYkWox4brKbZpoMIc' } },
				{ tag: 'meta', attrs: { name: 'naver-site-verification', content: 'ea3cf04d4e5929d5683821af74722b39b05b39d1' } },
				// Starlight 기본값은 lang('ko')이다. Open Graph 형식(언어_지역)으로 덮어쓴다(SEO-05).
				{ tag: 'meta', attrs: { property: 'og:locale', content: 'ko_KR' } },
				// 공유 미리보기 이미지(SEO-04). scripts/make-og.mjs로 만든다. og:image는 절대 주소여야 한다.
				{ tag: 'meta', attrs: { property: 'og:image', content: new URL('/og.png', site).href } },
				{ tag: 'meta', attrs: { property: 'og:image:width', content: '1200' } },
				{ tag: 'meta', attrs: { property: 'og:image:height', content: '630' } },
				{ tag: 'meta', attrs: { property: 'og:image:alt', content: '복습 노트: 읽고, 풀고, 잊을 때쯤 다시 푼다' } },
				{ tag: 'meta', attrs: { name: 'twitter:card', content: 'summary_large_image' } },
			],
			// Pretendard(OFL-1.1): 글자 범위별로 92개로 나눈 파일. 페이지에 나온 글자의 조각만 받는다
			customCss: ['pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css', 'katex/dist/katex.min.css', './src/styles/custom.css'],
			components: {
				Head: './src/components/overrides/Head.astro',
				Footer: './src/components/overrides/Footer.astro',
				ThemeSelect: './src/components/overrides/ThemeSelect.astro',
				Search: './src/components/overrides/Search.astro',
				PageTitle: './src/components/overrides/PageTitle.astro',
				SiteTitle: './src/components/overrides/SiteTitle.astro',
			},
			sidebar: [
				{ label: '시작', items: [{ label: '처음 화면', link: '/' }, { label: '오늘의 복습', link: '/review/' }, { label: '설정', link: '/settings/' }] },
				// 매일 아침 예약 작업이 daily/에 더하는 자료(src/lib/daily.ts). 분야는 /daily/ 위쪽 탭으로 오간다
				{
					label: '오늘의 학습',
					collapsed: true,
					items: [
						{ label: '한눈에', link: '/daily/' },
						{ label: '알고리즘', link: '/daily/algorithm/' },
						{ label: '시사 경제', link: '/daily/news/' },
						{ label: '토익 단어', link: '/daily/toeic/' },
						{ label: '채용 공고', link: '/daily/jobs/' },
						{ label: 'AI 커뮤니티', link: '/daily/arca/' },
					],
				},
				// 과목과 따로 두는 참고 용어집(src/content/docs/glossary/)
				{ label: '용어집', collapsed: true, items: [{ label: '디자인 실무', link: '/glossary/design/' }] },
				...subjectGroups,
			],
			pagination: true,
			lastUpdated: false,
			credits: false,
		}),
		react(),
		cspInlineHashes(), // AstroPWA보다 앞(HTML을 고친 뒤에 미리 저장 해시를 계산하게)
		AstroPWA({
			// TypeScript 서비스 워커는 vite-plugin-pwa 2.0부터 buildSW 전략으로 빌드한다
			strategies: 'buildSW',
			// 미리 저장할 파일 하나의 한도. 모든 과목의 퀴즈가 한 묶음(quiz.*.js)이라 2026-12-27에 기본 2MiB를 넘어 4MiB로 늘렸다
			maximumFileSizeToCacheInBytes: 4 * 1024 * 1024,
			filename: 'sw.js',
			registerType: 'prompt',
			injectRegister: false,
			manifest: {
				name: '복습 노트',
				short_name: '복습 노트',
				description: 'AI·JavaScript·C 언어·자료구조·Git을 읽고, 풀고, 다시 복습하는 학습 사이트',
				lang: 'ko',
				start_url: '/',
				display: 'standalone',
				background_color: '#ffffff',
				theme_color: '#1d4faf',
				icons: [
					{ src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
					{ src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
					{ src: '/icons/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
				],
			},
			buildSW: {
				swSrc: 'src/sw.ts',
				// 화면 틀(JS·CSS·수식 글꼴)과 첫 화면·과목 홈·오프라인 안내만 미리 저장한다. 장은 열 때 저장한다.
				globPatterns: ['**/*.{js,css,woff2}', 'index.html', ...subjectIds.map((id) => `${id}/index.html`), 'offline/index.html', 'favicon.svg'],
				// Pretendard 조각(모두 약 3MB)은 미리 저장하지 않는다. 쓴 조각만 서비스 워커가 열 때 저장한다(src/sw.ts)
				globIgnores: ['pagefind/**', '_astro/PretendardVariable.subset.*.woff2'],
			},
			devOptions: { enabled: false },
		}),
	],
});
