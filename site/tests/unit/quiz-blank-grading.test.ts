import { describe, expect, it } from 'vitest';
import { allQuestions, findQuestion, isCorrect, type Question } from '../../src/lib/quiz';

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

	it('AI·JS의 코드 이름과 리터럴은 대소문자를 구분한다', () => {
		for (const [subject, id, wrong, right] of [
			['ai', 'ch37-i04', 'none', 'None'],
			['ai', 'ch37-e03', 'NULL', 'null'],
			['js', 'ch05-i07', 'json.parse', 'JSON.parse()'],
			['js', 'ch10-i05', 'preventdefault', 'preventDefault'],
			['js', 'ch10-e02', 'addeventlistener', 'addEventListener'],
			['js', 'ch10-e08', 'stoppropagation', 'stopPropagation'],
		]) {
			expect(isCorrect(findQuestion(subject, id), wrong), `${id} ${wrong}`).toBe(false);
			expect(isCorrect(findQuestion(subject, id), ` ${right} `), `${id} ${right}`).toBe(true);
		}
	});

	it('AI·JS의 용어와 수는 대소문자를 접는다', () => {
		expect(isCorrect(findQuestion('ai', 'ch20-e01'), 'Episode')).toBe(true);
		expect(isCorrect(findQuestion('js', 'ch11-i01'), 'Call Stack')).toBe(true);
		expect(isCorrect(findQuestion('ai', 'ch04-e08'), '1E-2')).toBe(true);
		expect(isCorrect(findQuestion('ai', 'ch00-i06'), '2gb')).toBe(true);
	});

	it('모든 빈칸 문항은 등록한 허용 답을 모두 정답으로 본다', () => {
		for (const q of allQuestions.filter((x) => x.type === 'blank'))
			for (const a of q.answer as unknown[]) {
				expect(typeof a, `${q.key}: 허용 답은 따옴표로 묶어 문자열로 적는다`).toBe('string');
				expect(isCorrect(q, `  ${a} `), `${q.key} ${a}`).toBe(true);
			}
	});

	it('Linux에서는 파이프 둘레의 공백을 같게 보고 ||와 |는 구별한다', () => {
		const q = findQuestion('linux', 'ch08-i06');
		expect(isCorrect(q, 'du -sh *|sort -h')).toBe(true);
		expect(isCorrect(q, 'du -sh * || sort -h')).toBe(false);
	});

	it('Docker exec 형식은 배열의 원소와 순서로 비교한다', () => {
		const q = findQuestion('docker', 'ch02-i09');
		expect(isCorrect(q, 'CMD [ "python", "app.py" ]')).toBe(true);
		expect(isCorrect(q, 'CMD ["app.py", "python"]')).toBe(false);
		expect(isCorrect(q, 'CMD ["python app.py"]')).toBe(false);
		expect(isCorrect(q, "CMD ['python', 'app.py']")).toBe(false);
	});

	it('자료구조에서는 식의 띄어쓰기와 제곱 표기를 같게 보고 대소문자는 구분한다', () => {
		expect(isCorrect(findQuestion('dsa', 'ch02-e06'), 'low==high')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch07-e03'), 'O(n²)')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch07-e08'), 'O(nlogn)')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch09-i04'), 'n / m')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch01-e02'), '비교')).toBe(true);
		expect(isCorrect(findQuestion('dsa', 'ch06-e03'), 'null')).toBe(false);
		expect(isCorrect(findQuestion('dsa', 'ch06-e03'), 'N U L L')).toBe(false);
		expect(isCorrect(findQuestion('dsa', 'ch02-e06'), 'l ow == high')).toBe(false);
		expect(isCorrect(findQuestion('dsa', 'ch07-e03'), 'O(n)')).toBe(false);
	});

	it('터미널에서는 이어진 공백과 같은 뜻의 옵션을 받아들이고 대소문자는 구분한다', () => {
		expect(isCorrect(findQuestion('terminal-git', 'ch05-e02'), 'git  init -b  main')).toBe(true);
		expect(isCorrect(findQuestion('terminal-git', 'ch06-e05'), '--patch')).toBe(true);
		expect(isCorrect(findQuestion('terminal-git', 'ch07-i02'), 'git restore --staged -- README.md')).toBe(true);
		expect(isCorrect(findQuestion('terminal-git', 'ch01-e02'), 'ls -la')).toBe(true);
		expect(isCorrect(findQuestion('terminal-git', 'ch07-i02'), 'git restore README.md')).toBe(false);
		expect(isCorrect(findQuestion('terminal-git', 'ch05-e02'), 'git init -B main')).toBe(false);
		expect(isCorrect(findQuestion('terminal-git', 'ch06-i04'), 'git  commit -m "Add project overview"')).toBe(true);
		expect(isCorrect(findQuestion('terminal-git', 'ch06-i04'), 'git commit -m "Add  project overview"')).toBe(false);
	});
});
