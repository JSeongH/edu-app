// 로그인 복귀 주소가 같은 사이트의 경로만 받는지(배포 검수 SEC-05)
import { describe, expect, it } from 'vitest';
import { safeReturn } from '../../src/lib/sync';

const O = 'https://edu-app.pages.dev';

describe('safeReturn', () => {
	it('같은 사이트 경로는 그대로', () => {
		expect(safeReturn('/ai/ch04/', O)).toBe('/ai/ch04/');
		expect(safeReturn('/ai/ch04/#quiz', O)).toBe('/ai/ch04/#quiz');
		expect(safeReturn('/review/?q=1', O)).toBe('/review/?q=1');
	});

	it('비었거나 없으면 설정 페이지', () => {
		expect(safeReturn(null, O)).toBe('/settings/');
		expect(safeReturn('', O)).toBe('/settings/');
	});

	it('다른 사이트로 가는 주소는 막는다', () => {
		for (const raw of ['//evil.com', '//evil.com/x', '/\\evil.com', 'https://evil.com/', 'javascript:alert(1)', 'ai/ch04/', ' /ai/']) {
			expect(safeReturn(raw, O)).toBe('/settings/');
		}
	});

	// 처음 문자열은 같은 사이트 경로지만 정규화하면 `//evil.com`이 되는 입력(Codex SEC-05-01)
	it('정규화 뒤 다른 사이트가 되는 경로도 막는다', () => {
		for (const raw of ['/.//evil.com', '/x/..//evil.com', '/%2e//evil.com', '/%2E%2E//evil.com', '/.\t//evil.com', '/./\\evil.com', '/..//evil.com']) {
			const out = safeReturn(raw, O);
			expect(new URL(out, O).origin, raw).toBe(O);
			expect(out.startsWith('//'), raw).toBe(false);
		}
	});

	it('로그인 복귀 페이지로 다시 가지 않는다', () => {
		expect(safeReturn('/auth/callback/', O)).toBe('/settings/');
	});
});
