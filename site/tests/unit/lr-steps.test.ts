// lr-steps의 웹 계산이 Python 기준값(figures/ai/lr_steps_ref.py)과 같은지 본다(허용오차 1e-6).
import { describe, expect, it } from 'vitest';
import data from '../../src/data/interactive/lr-steps.json';
import { loss, steps } from '../../src/components/interactive/lr-steps-math';

describe('lr-steps', () => {
	for (const [lr, ref] of Object.entries(data.ref)) {
		it(`학습률 ${lr}의 걸음과 손실`, () => {
			const w = steps(Number(lr), ref.w.length - 1);
			w.forEach((v, k) => {
				expect(Math.abs(v - ref.w[k])).toBeLessThan(1e-6 * Math.max(1, Math.abs(ref.w[k])));
				expect(Math.abs(loss(v) - ref.loss[k])).toBeLessThan(1e-6 * Math.max(1, Math.abs(ref.loss[k])));
			});
		});
	}
});

describe('판정 경계', () => {
	it('경계값에서는 발산이 아니라 손실이 그대로', async () => {
		const { verdict, divergeAt } = await import('../../src/components/interactive/lr-steps-math');
		expect(verdict(divergeAt)).toBe('바닥 양쪽을 오가며 손실이 그대로');
		expect(verdict(divergeAt + 0.001)).toContain('발산');
		expect(verdict(0.005)).toBe('바닥 쪽으로 내려감');
		expect(verdict(0.02)).toBe('바닥 양쪽을 오가며 내려감');
	});
});
