// 운영 빌드에서 SITE_URL이 없거나 로컬 주소면 빌드를 멈추는지(SEO-03)
import { describe, expect, it } from 'vitest';
import { LOCAL_SITE, resolveSite } from '../../scripts/site-url.mjs';

const prod = { CF_PAGES: '1', CF_PAGES_BRANCH: 'master' };

describe('resolveSite', () => {
	it('로컬 빌드는 SITE_URL이 없으면 localhost', () => {
		expect(resolveSite({})).toBe(LOCAL_SITE);
		expect(resolveSite({ SITE_URL: 'https://edu-app.pages.dev' })).toBe('https://edu-app.pages.dev');
	});

	it('미리보기 브랜치 빌드는 막지 않는다', () => {
		expect(resolveSite({ CF_PAGES: '1', CF_PAGES_BRANCH: 'worktree-x' })).toBe(LOCAL_SITE);
	});

	it('운영 빌드는 배포 주소를 그대로 쓴다', () => {
		expect(resolveSite({ ...prod, SITE_URL: 'https://edu-app.pages.dev' })).toBe('https://edu-app.pages.dev');
		// 숫자로 시작하는 도메인은 IP가 아니다
		expect(resolveSite({ ...prod, SITE_URL: 'https://127.example.com' })).toBe('https://127.example.com');
	});

	it('운영 빌드에 SITE_URL이 없거나 비면 실패', () => {
		expect(() => resolveSite(prod)).toThrow(/SITE_URL이 없다/);
		expect(() => resolveSite({ ...prod, SITE_URL: '  ' })).toThrow(/SITE_URL이 없다/);
	});

	it('운영 빌드에 로컬·IP·잘못된 주소면 실패', () => {
		const local = ['http://localhost:4321', 'http://LOCALHOST', 'http://app.localhost', 'http://localhost.', 'http://LOCALHOST.:4321', 'http://app.localhost.'];
		const ip = ['http://127.0.0.1:4321', 'http://127.1', 'http://0.0.0.0', 'http://192.168.0.10', 'http://[::1]:4321', 'http://[::ffff:127.0.0.1]', 'http://[::]'];
		for (const s of [...local, ...ip]) {
			expect(() => resolveSite({ ...prod, SITE_URL: s }), s).toThrow(/로컬 주소나 IP 주소/);
		}
		expect(() => resolveSite({ ...prod, SITE_URL: 'edu-app.pages.dev' })).toThrow(/주소 형식/);
		expect(() => resolveSite({ ...prod, SITE_URL: 'ftp://edu-app.pages.dev' })).toThrow(/http\(s\) 주소가 아니다/);
		expect(() => resolveSite({ ...prod, SITE_URL: 'localhost:4321' })).toThrow(/http\(s\) 주소가 아니다/);
	});
});
