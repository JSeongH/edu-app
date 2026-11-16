// 사이트 주소(canonical·사이트맵·og:url의 기준)를 정한다(SEO-03).
// Cloudflare Pages 운영 빌드(CF_PAGES=1, 브랜치 master)에서 SITE_URL이 없거나 로컬·IP 주소면 빌드를 멈춘다.
// 로컬 빌드와 미리보기 브랜치 빌드는 전처럼 localhost로 둔다.
import { isIP } from 'node:net';

export const LOCAL_SITE = 'http://localhost:4321';
// Cloudflare Pages의 Production branch. 대시보드에서 바꾸면 여기도 같이 바꾼다(다르면 검사를 건너뛴다).
const PRODUCTION_BRANCH = 'master';

/** @param {Record<string, string | undefined>} env */
export function resolveSite(env) {
	const site = env.SITE_URL?.trim() || undefined;
	if (env.CF_PAGES !== '1' || env.CF_PAGES_BRANCH !== PRODUCTION_BRANCH) return site ?? LOCAL_SITE;
	if (!site) throw new Error('SEO-03: 운영 빌드에 SITE_URL이 없다. Cloudflare Pages Production 변수에 넣는다.');
	let url;
	try {
		url = new URL(site);
	} catch {
		throw new Error(`SEO-03: SITE_URL이 주소 형식이 아니다: ${site}`);
	}
	if (!/^https?:$/.test(url.protocol)) throw new Error(`SEO-03: SITE_URL이 http(s) 주소가 아니다: ${site}`);
	// 끝의 점(localhost.)과 IPv6 괄호를 떼고 본다. 운영 주소는 도메인이어야 하므로 IP 주소는 모두 막는다.
	const host = url.hostname.replace(/\.$/, '').replace(/^\[|\]$/g, '');
	if (host === 'localhost' || host.endsWith('.localhost') || isIP(host)) {
		throw new Error(`SEO-03: 운영 빌드의 SITE_URL이 로컬 주소나 IP 주소다: ${site}`);
	}
	return site;
}
