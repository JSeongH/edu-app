import { describe, expect, it } from 'vitest';
import { findQuestion, isCorrect, type Question } from '../../src/lib/quiz';

const blank = (subject: string, answers: string[]): Question => ({
	id: 'ch01-e01', subject, key: `${subject}:ch01-e01`, rev: 1, placement: 'end', section: '1-1',
	type: 'blank', promptHtml: '', code: null, choicesHtml: [], answer: answers, explanationHtml: '', docs: null,
});

describe('빈칸 답 채점', () => {
	it('AI 05장 검증 비율에서 근삿값과 정확한 분수를 구별한다', () => {
		const q = findQuestion('ai', 'ch05-e02');
		expect(isCorrect(q, '1/3')).toBe(true);
		expect(isCorrect(q, '1 / 3')).toBe(true);
		expect(isCorrect(q, '0.33')).toBe(false);
	});

	it('AI 17장 검색 접두어에서 따옴표 안의 공백을 확인한다', () => {
		const q = findQuestion('ai', 'ch17-e03');
		expect(isCorrect(q, '"query: "')).toBe(true);
		expect(isCorrect(q, "'query: '")).toBe(true);
		expect(isCorrect(q, '"query:"')).toBe(false);
		expect(isCorrect(q, '"query:" ')).toBe(false);
	});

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

	it('자료구조에서는 식의 띄어쓰기와 제곱 표기를 같게 보고 대소문자는 구분한다', () => {
		expect(isCorrect(findQuestion('dsa', 'ch02-e06'), 'low==high')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch07-e03'), 'O(n²)')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch07-e08'), 'O(nlogn)')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch09-i04'), 'n / m')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch01-e02'), '비교')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch06-e03'), 'null')).toBe(false);
		expect(isCorrect(findQuestion('dsa', 'ch07-e03'), 'O(n)')).toBe(false);
	});

	it('터미널에서는 이어진 공백과 같은 뜻의 옵션을 받아들이고 대소문자는 구분한다', () => {
		expect(isCorrect(findQuestion('terminal-git', 'ch05-e02'), 'git  init -b  main')).toBe(true);
		expect(isCorrect(findQuestion('terminal-git', 'ch06-e05'), '--patch')).toBe(true);
		expect(isCorrect(findQuestion('terminal-git', 'ch07-i02'), 'git restore --staged -- README.md')).toBe(true);
		expect(isCorrect(findQuestion('terminal-git', 'ch01-e02'), 'ls -la')).toBe(true);
		expect(isCorrect(findQuestion('terminal-git', 'ch07-i02'), 'git restore README.md')).toBe(false);
		expect(isCorrect(findQuestion('terminal-git', 'ch05-e02'), 'git init -B main')).toBe(false);
	});
});
