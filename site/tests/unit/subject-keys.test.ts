// 과목 기록 키(J3): AI 키는 기존과 바이트 단위로 같고, 다른 과목은 접두가 붙고, 해석이 왕복한다.
import { describe, expect, it } from 'vitest';
import { chapterEntry, chapterKeyOf, isPrefixedKey, pageKey, parseKey, questionKey, subjectOfKey } from '../../src/lib/subject';

describe('AI 키는 입력 그대로', () => {
	it('진도·문항', () => {
		for (const ch of ['ch00', 'ch04', 'ch19']) expect(pageKey('ai', ch)).toBe(ch);
		for (const id of ['ch00-i01', 'ch04-e03', 'ch12-i10']) expect(questionKey('ai', id)).toBe(id);
	});
	it('바이트 단위로 같다', () => {
		const enc = (s: string) => [...new TextEncoder().encode(s)];
		expect(enc(pageKey('ai', 'ch04'))).toEqual(enc('ch04'));
		expect(enc(questionKey('ai', 'ch04-i01'))).toEqual(enc('ch04-i01'));
	});
});

describe('다른 과목은 접두', () => {
	it('js·zz', () => {
		expect(pageKey('js', 'ch06')).toBe('js:ch06');
		expect(questionKey('js', 'ch06-i01')).toBe('js:ch06-i01');
		expect(questionKey('zz', 'ch01-e02')).toBe('zz:ch01-e02');
		expect(pageKey('sql_2-x', 'ch10')).toBe('sql_2-x:ch10');
	});
	it('같은 chNN이라도 과목이 다르면 키가 다르다', () => {
		expect(pageKey('ai', 'ch01')).not.toBe(pageKey('zz', 'ch01'));
		expect(questionKey('ai', 'ch01-i01')).not.toBe(questionKey('zz', 'ch01-i01'));
	});
	it('형식이 틀린 입력은 거부(서버 형식 검사와 같은 규칙)', () => {
		for (const s of ['JS', '1js', '', 'a:b', 'abcdefghijklmnopq']) expect(() => pageKey(s, 'ch01')).toThrow();
		for (const c of ['ch1', 'ch100', 'CH01', 'ch01-i01']) expect(() => pageKey('js', c)).toThrow();
		for (const q of ['ch01', 'ch01-x01', 'ch01-i1']) expect(() => questionKey('js', q)).toThrow();
	});
});

describe('해석', () => {
	it('왕복', () => {
		for (const subject of ['ai', 'js', 'zz', 'abcdefghijklmnop']) {
			for (const ch of ['ch00', 'ch07']) expect(parseKey(pageKey(subject, ch))).toEqual({ subject, local: ch });
			for (const id of ['ch00-i01', 'ch07-e12']) expect(parseKey(questionKey(subject, id))).toEqual({ subject, local: id });
		}
	});
	it('접두 없는 옛 키는 ai', () => {
		expect(parseKey('ch04')).toEqual({ subject: 'ai', local: 'ch04' });
		expect(subjectOfKey('ch04-i01')).toBe('ai');
		expect(isPrefixedKey('ch04-i01')).toBe(false);
		expect(isPrefixedKey('js:ch04-i01')).toBe(true);
	});
	it('틀린 키는 null(ai: 접두는 같은 기록의 두 번째 표기라 받지 않는다)', () => {
		for (const k of ['ai:ch04', 'JS:ch04', 'js::ch04', 'a:b:ch04', 'js:', ':ch04', 'q', 'js:ch4']) expect(parseKey(k)).toBeNull();
	});
	it('문항 키 → 장 키', () => {
		expect(chapterKeyOf('ch04-i03')).toBe('ch04');
		expect(chapterKeyOf('js:ch06-i01')).toBe('js:ch06');
	});
	it('문서 항목 id → 과목·장', () => {
		expect(chapterEntry('ai/ch04')).toEqual({ subject: 'ai', chapter: 'ch04' });
		expect(chapterEntry('zz/ch01')).toEqual({ subject: 'zz', chapter: 'ch01' });
		for (const id of ['ai', 'zz', 'review', 'ai/ch04/x', 'zz/index']) expect(chapterEntry(id)).toBeNull();
	});
});
