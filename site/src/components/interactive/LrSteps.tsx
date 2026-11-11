// ch04 4-7절: b를 고정하고 w 하나만 움직일 때, 학습률에 따른 경사하강 걸음.
import { useId, useMemo, useState } from 'react';
import { divergeAt, loss, steps, verdict, wStar } from './lr-steps-math';

const W_MIN = -2.5;
const W_MAX = 10.5;
const L_MAX = 2200;
const VIEW_W = 420; // 좁게 잡아 휴대폰 폭에서도 눈금 글자가 읽히게 한다
const VIEW_H = 250;
const PAD = { l: 46, r: 10, t: 10, b: 38 };

const sx = (w: number) => PAD.l + ((w - W_MIN) / (W_MAX - W_MIN)) * (VIEW_W - PAD.l - PAD.r);
const sy = (l: number) => PAD.t + (1 - Math.min(l, L_MAX) / L_MAX) * (VIEW_H - PAD.t - PAD.b);
const fmt = (x: number, d = 3) => (Math.abs(x) >= 1e4 ? x.toExponential(2) : x.toFixed(d));

export default function LrSteps() {
	const [lr, setLr] = useState(0.005);
	const [n, setN] = useState(8);
	const id = useId();
	const path = useMemo(() => steps(lr, n), [lr, n]);
	const curve = useMemo(() => {
		const pts: string[] = [];
		for (let k = 0; k <= 120; k++) {
			const w = W_MIN + ((W_MAX - W_MIN) * k) / 120;
			pts.push(`${sx(w).toFixed(1)},${sy(loss(w)).toFixed(1)}`);
		}
		return pts.join(' ');
	}, []);
	const visible = path.filter((w) => w >= W_MIN && w <= W_MAX && loss(w) <= L_MAX);

	return (
		<figure className="lr-steps" aria-labelledby={`${id}-cap`}>
			<figcaption id={`${id}-cap`}>
				학습률 {lr.toFixed(3)}, {n}스텝: <strong>{verdict(lr)}</strong>
			</figcaption>
			<div className="lr-controls">
				<label>
					학습률 <output>{lr.toFixed(3)}</output>
					<input type="range" min={0.001} max={0.03} step={0.001} value={lr} onChange={(e) => setLr(Number(e.target.value))} />
				</label>
				<label>
					스텝 수 <output>{n}</output>
					<input type="range" min={1} max={12} step={1} value={n} onChange={(e) => setN(Number(e.target.value))} />
				</label>
			</div>
			<svg viewBox={`0 0 ${VIEW_W} ${VIEW_H}`} role="img" aria-label={`손실 곡선 위에 0에서 출발한 ${n}개 걸음. ${verdict(lr)}. 아래 표에 값이 있다.`}>
				<line className="lr-axis" x1={PAD.l} y1={VIEW_H - PAD.b} x2={VIEW_W - PAD.r} y2={VIEW_H - PAD.b} />
				<line className="lr-axis" x1={PAD.l} y1={PAD.t} x2={PAD.l} y2={VIEW_H - PAD.b} />
				{[0, 2.5, 5, 7.5, 10].map((w) => (
					<text key={w} className="lr-tick" x={sx(w)} y={VIEW_H - PAD.b + 16} textAnchor="middle">
						{w}
					</text>
				))}
				{[0, 1000, 2000].map((l) => (
					<text key={l} className="lr-tick" x={PAD.l - 6} y={sy(l) + 4} textAnchor="end">
						{l}
					</text>
				))}
				<text className="lr-tick" x={(VIEW_W + PAD.l) / 2} y={VIEW_H - 4} textAnchor="middle">
					w
				</text>
				<polyline className="lr-curve" points={curve} />
				<line className="lr-star" x1={sx(wStar)} y1={PAD.t} x2={sx(wStar)} y2={VIEW_H - PAD.b} />
				<polyline className="lr-path" points={visible.map((w) => `${sx(w)},${sy(loss(w))}`).join(' ')} />
				{visible.map((w, k) => (
					<circle key={k} className="lr-dot" cx={sx(w)} cy={sy(loss(w))} r={k === 0 ? 5 : 4} />
				))}
			</svg>
			<details className="lr-table">
				<summary>걸음마다 값 보기</summary>
				<table>
					<thead>
						<tr>
							<th scope="col">스텝</th>
							<th scope="col">w</th>
							<th scope="col">손실 MSE</th>
						</tr>
					</thead>
					<tbody>
						{path.map((w, k) => (
							<tr key={k}>
								<td>{k}</td>
								<td>{fmt(w)}</td>
								<td>{fmt(loss(w), 1)}</td>
							</tr>
						))}
					</tbody>
				</table>
			</details>
			<div className="lr-try">
				<p>
					<strong>직접 해 볼 것</strong>
				</p>
				<ol>
					<li>학습률 0.005와 0.020을 비교한다. 어느 쪽이 바닥(점선, w ≈ {wStar.toFixed(2)})을 지나쳤다 돌아오는가?</li>
					<li>학습률을 0.001씩 올려 걸음이 높아지기 시작하는 값을 찾는다. 이 데이터에서는 약 {divergeAt.toFixed(4)}다.</li>
				</ol>
			</div>
		</figure>
	);
}
