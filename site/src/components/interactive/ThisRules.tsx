import { useId, useState } from 'react';
import { thisCalls, thisDefinitions, thisReason, thisResults } from './js-traces';

export default function ThisRules() {
	const id = useId();
	const [definition, setDefinition] = useState(0);
	const [call, setCall] = useState(0);

	return (
		<figure className="js-trace" aria-labelledby={id}>
			<figcaption id={id}>ES 모듈에서 호출 방식에 따른 this</figcaption>
			<div className="js-trace-actions">
				<div className="js-trace-field">
					<label htmlFor={`${id}-definition`}>함수 정의</label>
					<select id={`${id}-definition`} value={definition} onChange={(event) => setDefinition(Number(event.currentTarget.value))}>
						{thisDefinitions.map((label, index) => <option key={label} value={index}>{label}</option>)}
					</select>
				</div>
				<div className="js-trace-field">
					<label htmlFor={`${id}-call`}>호출 방식</label>
					<select id={`${id}-call`} value={call} onChange={(event) => setCall(Number(event.currentTarget.value))}>
						{thisCalls.map((label, index) => <option key={label} value={index}>{label}</option>)}
					</select>
				</div>
			</div>
			<p className="js-trace-result" role="status">
				<code>{thisCalls[call]}</code> → <strong>{thisResults[definition][call]}</strong>
			</p>
			<p>{thisReason(definition, call)}</p>
		</figure>
	);
}
