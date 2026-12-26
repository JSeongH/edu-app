import { useState } from 'react';
import '../styles/lab.css';

// Centers of the spheres in tree.webp in level order, as percentages.
const nodes = [[49.92,11.47],[28.75,38.9],[71,38.9],[16.17,65.32],[38.58,65.32],[61.25,65.32],[83.83,65.32]];

export default function TreeLab() {
	const [step, visit] = useState(0);
	return (
		<>
			<div className="lab-tree" aria-hidden="true">
				<img src="/lab/tree.webp" width="1024" height="930" alt="" />
				{nodes.map(([x,y],i) => <span key={i} data-visited={i < step} style={{left:x+'%',top:y+'%'}}>{i+1}</span>)}
			</div>
			<div className="lab-controls">
				<output aria-live="polite">방문 순서　{step ? nodes.slice(0,step).map((_,i)=>i+1).join(' → ') : '시작 전'}</output>
				<button className="lab-action" disabled={step === nodes.length} onClick={()=>visit(step+1)}>{step === nodes.length ? '탐색 완료' : '다음 단계'}</button>
				<button onClick={()=>visit(0)}>초기화</button>
			</div>
		</>
	);
}
