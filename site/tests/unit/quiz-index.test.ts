// 퀴즈 색인이 과목 이름을 일반 객체 키로 쓰지 않는지(J3 검수 R2). constructor 같은 상속 속성 이름의 과목도 따로 모이고,
// 기록 키 규칙에 어긋나는 이름(__proto__, toString)은 빌드에서 멈추며 Object.prototype을 건드리지 않는다.
import { describe, expect, it } from 'vitest';
import { buildQuizIndex } from '../../src/lib/quiz';
import { courseOf } from '../../src/data/course';

const q = (id: string) => ({
	id,
	rev: 1,
	placement: 'end' as const,
	section: '1-1',
	type: 'ox' as const,
	promptHtml: '',
	code: null,
	choicesHtml: [],
	answer: true,
	explanationHtml: '',
	docs: null,
});
const file = (subject: string, ch: string, ids: string[]) => [`../generated/quiz/${subject}/${ch}.json`, { default: ids.map(q) }] as const;

describe('퀴즈 색인과 상속 속성 이름', () => {
	it('과목 constructor도 다른 과목처럼 모인다', () => {
		const idx = buildQuizIndex(Object.fromEntries([file('ai', 'ch01', ['ch01-i01']), file('constructor', 'ch01', ['ch01-i01', 'ch01-i02'])]));
		expect(idx.chapter('constructor', 'ch01').map((x) => x.key)).toEqual(['constructor:ch01-i01', 'constructor:ch01-i02']);
		expect(idx.all.map((x) => x.key)).toEqual(['ch01-i01', 'constructor:ch01-i01', 'constructor:ch01-i02']);
		expect(idx.find('constructor', 'ch01-i02').key).toBe('constructor:ch01-i02');
		expect(idx.find('ai', 'ch01-i01').key).toBe('ch01-i01');
		expect((Object as unknown as Record<string, unknown>).ch01).toBeUndefined();
	});

	it('없는 과목 이름이 상속 속성이어도 빈 결과·"없다" 오류', () => {
		const idx = buildQuizIndex(Object.fromEntries([file('ai', 'ch01', ['ch01-i01'])]));
		for (const s of ['constructor', '__proto__', 'toString', 'hasOwnProperty']) {
			expect(idx.chapter(s, 'ch01')).toEqual([]);
			expect(() => idx.find(s, 'ch01-i01')).toThrow('없다');
		}
		expect(idx.all).toHaveLength(1);
	});

	it('키 규칙에 어긋나는 과목 이름(__proto__, toString)은 빌드에서 멈추고 프로토타입을 오염시키지 않는다', () => {
		for (const s of ['__proto__', 'toString']) {
			expect(() => buildQuizIndex(Object.fromEntries([file(s, 'ch01', ['ch01-i01'])]))).toThrow('과목 이름이 올바르지 않다');
		}
		expect(({} as Record<string, unknown>).ch01).toBeUndefined();
	});

	it('학습 지도는 자기 속성만 본다', () => {
		expect(courseOf('ai')?.parts.length).toBeGreaterThan(0);
		for (const s of ['constructor', '__proto__', 'toString', 'zz']) expect(courseOf(s)).toBeUndefined();
	});
});
