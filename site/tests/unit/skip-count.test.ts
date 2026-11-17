// 전체 검사 표에서 건너뜀을 통과와 구분하려고 도구 출력의 요약 줄을 읽는지(RES-CONTRACT)
import { describe, expect, it } from 'vitest';
import { parseSummary, skippedCount } from '../../scripts/skip-count.mjs';

describe('parseSummary', () => {
	it('유효한 요약 줄', () => {
		expect(parseSummary('[해설 통과] a 1.0s\n발견 2 · 실행 2 · 건너뜀 0 · 통과 2 · 실패 0\n')).toEqual({
			found: 2, run: 2, skipped: 0, passed: 2, failed: 0,
		});
		expect(parseSummary('발견 4 · 실행 1 · 건너뜀 3 · 통과 0 · 실패 1\r\n!!! 건너뜀 3개는 통과가 아니다')).toEqual({
			found: 4, run: 1, skipped: 3, passed: 0, failed: 1,
		});
	});

	it('요약 줄이 없으면 null', () => {
		expect(parseSummary('')).toBeNull();
		expect(parseSummary('Traceback (most recent call last):\n  ...')).toBeNull();
		expect(parseSummary('설명: 발견 1 · 실행 1 · 건너뜀 0 · 통과 1 · 실패 0')).toBeNull();
		expect(parseSummary('발견 1 · 실행 1 · 건너뜀 0 · 통과 1')).toBeNull(); // 잘린 줄
	});

	it('항등식이 깨지면 null', () => {
		expect(parseSummary('발견 3 · 실행 1 · 건너뜀 1 · 통과 1 · 실패 0')).toBeNull(); // 발견 ≠ 실행 + 건너뜀
		expect(parseSummary('발견 2 · 실행 2 · 건너뜀 0 · 통과 1 · 실패 0')).toBeNull(); // 실행 ≠ 통과 + 실패
	});

	it('여러 요약 줄이면 마지막 줄로 판정', () => {
		const ok = '발견 1 · 실행 1 · 건너뜀 0 · 통과 1 · 실패 0';
		const broken = '발견 9 · 실행 1 · 건너뜀 0 · 통과 1 · 실패 0';
		expect(parseSummary(`${broken}\n${ok}`)).toEqual({ found: 1, run: 1, skipped: 0, passed: 1, failed: 0 });
		expect(parseSummary(`${ok}\n${broken}`)).toBeNull();
	});
});

describe('skippedCount', () => {
	it('건너뜀 0', () => {
		expect(skippedCount('[해설 통과] ch00.ipynb 4.0s\n발견 2 · 실행 2 · 건너뜀 0 · 통과 2 · 실패 0\n')).toBe(0);
	});

	it('건너뜀 K>0(윈도 줄바꿈 포함)', () => {
		const out = '[건너뜀] ch12.md: 없는 자원 mnist\r\n발견 1 · 실행 0 · 건너뜀 1 · 통과 0 · 실패 0\r\n!!! 건너뜀 1개는 통과가 아니다(자원 없음)\r\n';
		expect(skippedCount(out)).toBe(1);
		expect(skippedCount('발견 24 · 실행 18 · 건너뜀 6 · 통과 17 · 실패 1')).toBe(6);
	});

	it('요약 줄이 없으면 0', () => {
		expect(skippedCount('')).toBe(0);
		expect(skippedCount('Traceback (most recent call last):\n  ...\n!!! 건너뜀 3개는 통과가 아니다')).toBe(0);
		expect(skippedCount('설명: 발견 1 · 실행 0 · 건너뜀 1 · 통과 0 · 실패 0')).toBe(0); // 줄 처음이 아니면 요약 줄이 아니다
	});

	it('여러 장 출력이 섞이면 마지막 요약 줄', () => {
		const out = [
			'[해설 건너뜀] ch12_a.ipynb: 없는 자원 mnist',
			'[문제 건너뜀] ch12_a.ipynb: 없는 자원 mnist',
			'[해설 통과] ch11_b.ipynb 3.1s',
			'발견 4 · 실행 2 · 건너뜀 2 · 통과 2 · 실패 0',
			'[해설 통과] ch13_c.ipynb 2.0s',
			'발견 2 · 실행 2 · 건너뜀 0 · 통과 2 · 실패 0',
		].join('\n');
		expect(skippedCount(out)).toBe(0);
		expect(skippedCount(out.split('\n').slice(0, 4).join('\n'))).toBe(2);
	});
});
