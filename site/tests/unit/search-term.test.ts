// 검색어 조사 떼기: 조사는 떼고, 용어 사전의 낱말은 다치지 않는다.
import fs from 'node:fs';
import { expect, test } from 'vitest';
import YAML from 'yaml';
import { searchTerm, stripParticles } from '../../src/lib/search-term';

test('조사를 뗀다', () => {
	const cases = { 학습률이: '학습률', 가상환경을: '가상환경', 경사하강법으로: '경사하강법', 터미널에서: '터미널', 'NumPy의 배열은': 'NumPy 배열', 경로로: '경로' };
	for (const [q, want] of Object.entries(cases)) expect(stripParticles(q), q).toBe(want);
});

test('짧은 낱말·조사처럼 끝나는 낱말·따옴표 검색은 그대로', () => {
	for (const q of ['평가', '차이', '정의', '교차 평가', '재정의', '최단경로', '', 'C는', '"학습률이 크면"']) expect(stripParticles(q), q).toBe(q);
});

test('용어 사전의 한 낱말 용어는 그대로', () => {
	const terms = fs.readdirSync('../content').flatMap((s) => (YAML.parse(fs.readFileSync(`../content/${s}/glossary.yaml`, 'utf8')) ?? []) as { term: string }[]);
	const words = terms.map((t) => String(t.term)).filter((t) => !t.includes(' '));
	expect(words.length).toBeGreaterThan(100);
	expect(words.filter((w) => searchTerm(w) !== w)).toEqual([]);
});

test('한글로 적은 영어 이름을 원고 표기로 바꾼다', () => {
	const cases = { 프로미스를: 'Promise', 넘파이: 'NumPy', '넘파이 배열은': 'NumPy 배열', 깃허브에서: 'GitHub', 텐서플로: 'TensorFlow', '"프로미스"': '"프로미스"', constructor: 'constructor' };
	for (const [q, want] of Object.entries(cases)) expect(searchTerm(q), q).toBe(want);
});
