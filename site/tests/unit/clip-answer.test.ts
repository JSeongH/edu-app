// 서버 answer 제한(0002_limits.sql: JSON 1,000바이트, jsonb가 받는 문자)에 맞춰 보내기 전에 줄이는지(SEC-02)
import { describe, expect, it } from 'vitest';
import { clipAnswer } from '../../src/lib/sync';

const bytes = (v: unknown) => new TextEncoder().encode(JSON.stringify(v)).length;

describe('clipAnswer', () => {
	it('숫자·참거짓·짧은 문자열은 그대로', () => {
		expect(clipAnswer(2)).toBe(2);
		expect(clipAnswer(false)).toBe(false);
		expect(clipAnswer('가'.repeat(200))).toBe('가'.repeat(200));
	});

	it('긴 문자열은 900바이트 이하로 줄인다', () => {
		for (const s of ['가'.repeat(1000), 'a'.repeat(5000), '"'.repeat(1000), '\u0001'.repeat(1000), '😀'.repeat(500)]) {
			const c = clipAnswer(s) as string;
			expect(bytes(c)).toBeLessThanOrEqual(900);
			expect(s.startsWith(c)).toBe(true);
			expect(c.length).toBeGreaterThan(100);
		}
	});

	it('NUL은 빼고 짝 없는 서로게이트는 바꾼다', () => {
		expect(clipAnswer('a\0b')).toBe('ab');
		expect(clipAnswer('a\uD800b\uDC00')).toBe('a�b�');
		expect(clipAnswer('😀')).toBe('😀');
	});
});
