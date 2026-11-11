// lr-steps의 계산. 데이터와 기준값은 figures/ai/lr_steps_ref.py가 만든다.
import data from '../../data/interactive/lr-steps.json';

export const { hours, score, b0, divergeAt } = data;

export function loss(w: number): number {
	let s = 0;
	for (let i = 0; i < hours.length; i++) s += (hours[i] * w + b0 - score[i]) ** 2;
	return s / hours.length;
}

export function grad(w: number): number {
	let s = 0;
	for (let i = 0; i < hours.length; i++) s += 2 * hours[i] * (hours[i] * w + b0 - score[i]);
	return s / hours.length;
}

export function steps(lr: number, n: number): number[] {
	const path = [0];
	for (let k = 0; k < n; k++) path.push(path[k] - lr * grad(path[k]));
	return path;
}

// 바닥(손실 최소) 위치: 1차원 최소제곱 해
export const wStar = (() => {
	let num = 0;
	let den = 0;
	for (let i = 0; i < hours.length; i++) {
		num += hours[i] * (score[i] - b0);
		den += hours[i] ** 2;
	}
	return num / den;
})();

// 1차원 이차함수: 학습률이 경계(divergeAt)를 넘으면 발산, 같으면 두 점을 오가며 손실이 그대로, 절반을 넘으면 바닥을 지나쳤다 돌아온다
export function verdict(lr: number) {
	if (Math.abs(lr - divergeAt) < 1e-12) return '바닥 양쪽을 오가며 손실이 그대로';
	if (lr > divergeAt) return '오갈 때마다 높아짐(발산)';
	return lr > divergeAt / 2 ? '바닥 양쪽을 오가며 내려감' : '바닥 쪽으로 내려감';
}
