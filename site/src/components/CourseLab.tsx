import { useState } from 'react';
import { activities, groups, type LabId } from '../lib/lab';
import TreeLab from './TreeLab';
import '../styles/lab.css';

function Neuron() {
	const [weight, set] = useState(1);
	const score = weight * 2;
	return <>
		<label>가중치 {weight.toFixed(1)}
			<input type="range" min="0" max="3" step="0.1" value={weight} onChange={e => set(e.target.valueAsNumber)} />
		</label>
		<output>2 × {weight.toFixed(1)} = {score.toFixed(1)} · {score >= 3 ? '켜짐' : '꺼짐'}</output>
	</>;
}

function Prompt() {
	const [audience, setAudience] = useState(false);
	const [format, setFormat] = useState(false);
	return <>
		<button aria-pressed={audience} onClick={() => setAudience(!audience)}>대상 지정</button>
		<button aria-pressed={format} onClick={() => setFormat(!format)}>분량 지정</button>
		<output>{audience && '프로그래밍 입문자가 이해할 수 있게 '}변수를 {format && '세 문장으로 '}설명해 줘.</output>
	</>;
}

function Pointer() {
	const [key, point] = useState<'a' | 'b'>('a');
	const [values, change] = useState({ a: 10, b: 20 });
	return <>
		{(['a', 'b'] as const).map(k =>
			<button key={k} aria-pressed={key === k} onClick={() => point(k)}>{k} = {values[k]}</button>
		)}
		<button className="lab-action" onClick={() => change({ ...values, [key]: values[key] + 1 })}>(*p)++</button>
		<output>p = &amp;{key}　·　*p = {values[key]}</output>
	</>;
}

function Counter() {
	const [count, set] = useState(0);
	return <>
		<button className="lab-action" onClick={() => set(count + 1)}>클릭하기</button>
		<output>클릭 {count}회</output>
		<code>{`let count = 0;
button.onclick = () => {
  result.textContent = '클릭 ' + ++count + '회';
};`}</code>
	</>;
}

const history = [
	['git switch -c lab', 'main에서 출발합니다.'],
	['git add note.txt', 'lab에서 note.txt를 수정했습니다.'],
	['git commit -m "노트 추가"', '변경한 파일을 스테이지에 올렸습니다.'],
	['git switch main', 'lab에 새 커밋이 생겼습니다.'],
	['git merge lab', 'main으로 돌아왔습니다. 아직 변경 전입니다.'],
	['', '병합 완료! main과 lab이 같은 커밋을 가리킵니다.'],
];

function Branch() {
	const [step, set] = useState(0);
	const [command, message] = history[step];
	return <>
		<output>{message}</output>
		<button className="lab-action" disabled={!command} onClick={() => set(step + 1)}>{command || '실습 완료'}</button>
	</>;
}

const demos = { ai: Neuron, c: Pointer, claude: Prompt, js: Counter, 'terminal-git': Branch };

function Experiment({ id }: { id: LabId }) {
	const [run, reset] = useState(0);
	if (id === 'dsa') return <TreeLab />;
	const Demo = demos[id];
	return <>
		<img className="lab-object" src={'/lab/' + id + '.webp'} alt="" />
		<div className="lab-controls">
			<Demo key={run} />
			<button onClick={() => reset(run + 1)}>초기화</button>
		</div>
	</>;
}

interface Props {
	id: LabId;
	name: string;
	chapter: string;
	count: number;
	done: number;
	href: string;
	label: string;
}

export default function CourseLab({ id, name, count, done, href, label, chapter }: Props) {
	const [title, instruction] = activities[id];
	return (
		<section className="lab tree-lab" aria-label={title + ' 체험'}>
			<div className="lab-inner">
				<div>
					<a href="/">과목</a> / {groups.find(group => group.ids.includes(id))?.title}
					<strong>{name}</strong>
					<p>{done ? `${count}장 중 ${done}장 완료` : `${count}장`}{id === 'dsa' && ' · C 언어 기반'}</p>
					<div className="course-next">
						<div>{chapter}</div>
						<a className="lab-action" href={href}>{label}</a>
					</div>
					<div className="tree-note"><b>{title}</b>{instruction}</div>
				</div>
				<div><Experiment id={id} /></div>
			</div>
		</section>
	);
}
