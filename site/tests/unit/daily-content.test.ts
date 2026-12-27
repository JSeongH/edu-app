import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import { algorithmDays, arcaDays, daysBetween, jobsDays, newsDays, safeUrl, toeicDays, tracker } from '../../src/lib/daily';
import { sources } from '../../src/lib/arca.mjs';

it('날짜가 실제 달력과 맞고 각 루틴이 첫 기록부터 마지막 기록까지 이어진다', () => {
	for (const read of [algorithmDays, arcaDays, jobsDays, newsDays, toeicDays]) {
		const days = read();
		expect(days.length, read.name).toBeGreaterThan(0);
		days.forEach(({ date }, i) => {
			expect(new Date(date).toISOString().slice(0, 10)).toBe(date);
			if (i) expect(daysBetween(date, days[i - 1].date), read.name + date).toBe(1);
		});
	}
});

it('토익은 새 단어 15개와 전날 또는 이번 주 단어로 만든 복습을 제공한다', () => {
	const earlier = JSON.parse(readFileSync(new URL('../../../daily/toeic/_earlier-words.json', import.meta.url), 'utf8'));
	const seen = new Set<string>(earlier.words.map((w: string) => w.toLowerCase()));
	const days = toeicDays().reverse();
	for (const [i, day] of days.entries()) {
		expect(day.words).toHaveLength(15);
		const weekly = new Date(day.date).getUTCDay() === 0;
		expect(day.review?.kind).toBe(weekly ? 'weekly' : 'daily');
		const quiz = day.review!.items;
		expect(quiz).toHaveLength(weekly ? 10 : 5);
		expect(new Set(quiz.map(q => q.meaning)).size).toBe(quiz.length);
		expect(new Set(quiz.map(q => q.word)).size).toBe(quiz.length);
		const pool = days.slice(Math.max(0, i - (weekly ? 6 : 1)), weekly ? i + 1 : i).flatMap(d => d.words);
		for (const q of quiz) {
			if (!i) expect(seen.has(q.word.toLowerCase())).toBe(true);
			else expect(pool.find(w => w.word === q.word)?.meaning, q.word).toBe(q.meaning);
		}
		for (const { word, meaning } of day.words) {
			const key = word.trim().toLowerCase();
			expect(key && meaning.trim()).toBeTruthy();
			expect(seen.has(key), word).toBe(false);
			seen.add(key);
		}
	}
});

it('시사 경제는 기사 세 건의 출처와 용어 두세 개를 제공한다', () => {
	for (const { items, terms } of newsDays()) {
		expect(items).toHaveLength(3);
		expect([2, 3]).toContain(terms.length);
		for (const item of items) expect(item.title.trim() && item.summary.trim() && safeUrl(item.source)).toBeTruthy();
		for (const term of terms) expect(term.term.trim() && term.meaning.trim()).toBeTruthy();
	}
});

it('알고리즘은 진도 번호와 어제 연습 문제의 풀이가 연결된다', () => {
	const days = algorithmDays().reverse();
	for (const [i, day] of days.entries()) {
		expect(day.order).toBe(i + 1);
		expect(day.problem).toBeTruthy();
		expect(day.html).toContain('오늘의 연습 문제: ' + day.problem);
		if (i) expect(day.html).toContain('어제 문제 풀이: ' + days[i - 1].problem);
	}
});

it('채용 공고는 최초 등록일에 한 번만 연결되고 원본과 일치한다', () => {
	const { jobs, categories } = tracker();
	const byId = new Map(jobs.map(j => [j.id, j]));
	const seen = new Set<string>();
	for (const day of jobsDays()) {
		for (const id of day.ids) {
			expect(seen.has(id), id).toBe(false);
			seen.add(id);
			const job = byId.get(id);
			expect(job?.found, id).toBe(day.date);
			expect(categories[job!.cat]).toBeTruthy();
			expect(safeUrl(job!.url)).toBeTruthy();
		}
	}
});

it('아카라이브 네 분류의 상태와 글 링크를 검증하고 중복 수록을 막는다', () => {
	const seen = new Set<string>();
	for (const day of arcaDays()) {
		expect(day.boards.map(b => b.category)).toEqual(sources.map(s => s.category));
		for (const [i, board] of day.boards.entries()) {
			expect(Number.isFinite(Date.parse(board.checkedAt))).toBe(true);
			if (board.error !== undefined) expect(board.error.trim()).toBeTruthy();
			for (const item of board.items) {
				expect(item.title.trim() && item.summary.trim()).toBeTruthy();
				expect(item.source).toMatch(new RegExp('^https://arca\\.live/b/' + sources[i].channel + '/[0-9]+$'));
				expect(seen.has(item.source)).toBe(false);
				seen.add(item.source);
			}
		}
	}
});
