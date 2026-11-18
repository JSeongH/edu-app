import { useId, useState } from 'react';
import { propagationFrames, queueFrames, stackFrames } from './js-traces';

type Mode = 'call-stack' | 'event-loop' | 'event-propagation';

const headings: Record<Mode, string> = {
	'call-stack': '호출 스택 한 단계씩 보기',
	'event-loop': '이벤트 루프 한 단계씩 보기',
	'event-propagation': '이벤트 전달 한 단계씩 보기',
};

export default function JsTrace({ mode }: { mode: Mode }) {
	const id = useId();
	const [step, setStep] = useState(0);
	const [variant, setVariant] = useState(false);
	const frames = mode === 'call-stack' ? stackFrames : mode === 'event-loop' ? queueFrames(variant) : propagationFrames(variant);
	const frame = frames[step];
	const pendingTitle = mode === 'call-stack' ? '호출 스택 · 아래에서 위 순서' : mode === 'event-loop' ? '대기 중인 콜백' : '남은 리스너';
	const toggle = mode === 'event-loop' ? '첫 Promise에서 다음 마이크로태스크 예약' : '버튼에서 이벤트 전달 중단';

	return (
		<figure className="js-trace" aria-labelledby={id}>
			<figcaption id={id}>{headings[mode]}</figcaption>
			{mode !== 'call-stack' && (
				<label className="js-trace-option">
					<input type="checkbox" checked={variant} onChange={(event) => {
						setVariant(event.currentTarget.checked);
						setStep(0);
					}} />
					{toggle}
				</label>
			)}
			<div className="js-trace-actions">
				<button type="button" onClick={() => setStep((n) => Math.max(n - 1, 0))} aria-disabled={step === 0}>이전 단계</button>
				<button type="button" onClick={() => setStep((n) => Math.min(n + 1, frames.length - 1))} aria-disabled={step === frames.length - 1}>다음 단계</button>
				<button type="button" onClick={() => setStep(0)}>처음부터</button>
			</div>
			<p className="js-trace-result" role="status">{step + 1}/{frames.length}단계 · {frame.label}</p>
			<dl className="js-trace-lists">
				<div>
					<dt>{pendingTitle}</dt>
					<dd>{frame.pending.length ? <ol>{frame.pending.map((entry) => <li key={entry}>{entry}</li>)}</ol> : '없음'}</dd>
				</div>
				<div>
					<dt>지금까지의 출력</dt>
					<dd>{frame.output.length ? <ol>{frame.output.map((entry) => <li key={entry}>{entry}</li>)}</ol> : '아직 없음'}</dd>
				</div>
			</dl>
		</figure>
	);
}
