import { describe, expect, it } from 'vitest';
import { isCorrect, type Question } from '../../src/lib/quiz';

const blank = (subject: string, answers: string[]): Question => ({
	id: 'ch01-e01', subject, key: `${subject}:ch01-e01`, rev: 1, placement: 'end', section: '1-1',
	type: 'blank', promptHtml: '', code: null, choicesHtml: [], answer: answers, explanationHtml: '', docs: null,
});

describe('빈칸 답 채점', () => {
	it('C 식별자와 옵션의 대소문자를 구분한다', () => {
		expect(isCorrect(blank('c', ['-o']), '-o')).toBe(true);
		expect(isCorrect(blank('c', ['-o']), '-O')).toBe(false);
		expect(isCorrect(blank('c', ['NULL']), 'null')).toBe(false);
	});

	it('C에서는 유효한 동등 서식 답을 각각 등록해 허용한다', () => {
		expect(isCorrect(blank('c', ['%.2f', '%.2lf']), '%.2lf')).toBe(true);
	});

	it('다른 과목의 대소문자 무시 규칙을 유지한다', () => {
		expect(isCorrect(blank('js', ['Promise']), 'promise')).toBe(true);
	});
});
