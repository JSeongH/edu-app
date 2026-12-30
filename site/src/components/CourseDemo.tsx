// 과목 홈 맨 아래의 짧은 체험. 장 목록을 다 본 뒤 손으로 한 번 만져 보는 자리다.
// 그림 파일 없이 글과 버튼, 작은 SVG만 쓴다.
import { useState } from 'react';

const demos = {
	ai: ['뉴런의 가중치', '입력값은 2다. 가중치를 움직여 점수가 3 이상일 때 뉴런이 켜지는지 본다.'],
	claude: ['요청 다듬기', '조건을 하나씩 켜 본다. 누구를 위해 어떤 형태로 답할지가 요청에 더해진다.'],
	c: ['포인터가 가리키는 곳', 'p가 가리킬 변수를 고르고 *p를 1 늘린다. 어느 변수의 값이 바뀌는지 본다.'],
	js: ['클릭 이벤트', '버튼을 누를 때마다 클릭 횟수가 1씩 는다. 아래 코드가 글자를 바꾼다.'],
	dsa: ['너비 우선 탐색', '뿌리에서 가까운 노드부터, 같은 층에서는 왼쪽부터 방문한다.'],
	linux: ['권한 숫자', '소유자·그룹·기타의 r, w, x를 켜고 끈다. 세 자리 숫자와 ls -l 표기가 함께 바뀐다.'],
	docker: ['빌드 캐시', '바꿀 파일을 고르고 다시 빌드한다. 어느 줄부터 캐시를 쓰지 못하고 다시 실행되는지 본다.'],
	'terminal-git': ['브랜치 합치기', '명령을 차례로 눌러 새 브랜치에서 고친 내용을 main에 합친다.'],
} as const;

type DemoId = keyof typeof demos;
export function hasDemo(id: string): id is DemoId {
	return Object.hasOwn(demos, id);
}

function Neuron() {
	const [weight, set] = useState(1);
	const score = weight * 2;
	return <>
		<label>가중치 {weight.toFixed(1)}
			<input type="range" min="0" max="3" step="0.1" value={weight} onChange={e => set(e.target.valueAsNumber)} />
		</label>
		<output>2 × {weight.toFixed(1)} = {score.toFixed(1)}, {score >= 3 ? '켜짐' : '꺼짐'}</output>
	</>;
}

function Prompt() {
	const [audience, setAudience] = useState(false);
	const [format, setFormat] = useState(false);
	return <>
		<button type="button" aria-pressed={audience} onClick={() => setAudience(!audience)}>대상 정하기</button>
		<button type="button" aria-pressed={format} onClick={() => setFormat(!format)}>분량 정하기</button>
		<output>{audience && '프로그래밍 입문자가 이해할 수 있게 '}변수를 {format && '세 문장으로 '}설명해 줘.</output>
	</>;
}

function Pointer() {
	const [key, point] = useState<'a' | 'b'>('a');
	const [values, change] = useState({ a: 10, b: 20 });
	return <>
		<span className="demo-label" id="demo-target">p가 가리킬 변수</span>
		{(['a', 'b'] as const).map(k =>
			<button type="button" key={k} aria-pressed={key === k} aria-describedby="demo-target" onClick={() => point(k)}>{k} = {values[k]}</button>
		)}
		<button type="button" className="demo-run" onClick={() => change({ ...values, [key]: values[key] + 1 })}>(*p)++ 실행</button>
		<output>p = &amp;{key}, *p = {values[key]}</output>
	</>;
}

function Counter() {
	const [count, set] = useState(0);
	return <>
		<button type="button" className="demo-run" onClick={() => set(count + 1)}>클릭하기</button>
		<output>클릭 {count}회</output>
		<pre><code>{`let count = 0;
button.onclick = () => {
  result.textContent = '클릭 ' + ++count + '회';
};`}</code></pre>
	</>;
}

// 권한 비트: 소유자·그룹·기타 × r(4)·w(2)·x(1)
const who = ['소유자', '그룹', '기타'] as const;
const bits = [['r', 4], ['w', 2], ['x', 1]] as const;
function Perm() {
	const [on, set] = useState([6, 4, 4]);
	const flip = (i: number, v: number) => set(on.map((n, j) => (j === i ? n ^ v : n)));
	const text = on.map((n) => bits.map(([c, v]) => (n & v ? c : '-')).join('')).join('');
	return <>
		{who.map((w, i) => (
			<span key={w} className="demo-group" role="group" aria-label={w}>
				<span className="demo-label">{w}</span>
				{bits.map(([c, v]) => <button type="button" key={c} aria-pressed={(on[i] & v) !== 0} onClick={() => flip(i, v)}>{c}</button>)}
			</span>
		))}
		<output>chmod {on.join('')} → -{text}</output>
	</>;
}

// Dockerfile 줄과 각 줄이 읽는 파일. 바뀐 파일을 읽는 첫 줄부터 아래는 모두 다시 실행된다
const steps = [
	['FROM python:3.12-slim', null],
	['COPY requirements.txt .', 'requirements.txt'],
	['RUN pip install -r requirements.txt', null],
	['COPY . .', 'app.py'],
	['CMD ["python", "app.py"]', null],
] as const;
function Cache() {
	const [changed, set] = useState<'app.py' | 'requirements.txt'>('app.py');
	const miss = steps.findIndex(([, reads]) => reads === changed);
	return <>
		<span className="demo-label" id="demo-file">고친 파일</span>
		{(['app.py', 'requirements.txt'] as const).map((f) => <button type="button" key={f} aria-pressed={changed === f} aria-describedby="demo-file" onClick={() => set(f)}>{f}</button>)}
		<pre><code>{steps.map(([line], i) => `${i < miss ? 'CACHED ' : '실행   '} ${line}`).join('\n')}</code></pre>
		<output>{miss}개 줄은 캐시를 쓰고, {steps.length - miss}개 줄은 다시 실행한다.</output>
	</>;
}

// 명령 하나를 실행하면 그 결과 문장이 나온다
const history = [
	['git switch -c lab', 'main에 있다. 새 브랜치 lab을 만들고 옮겨 간다.'],
	['git add note.txt', 'lab에서 note.txt를 고쳤다. 고친 파일을 스테이지에 올린다.'],
	['git commit -m "노트 추가"', '스테이지에 올린 변경을 커밋으로 남긴다.'],
	['git switch main', 'lab에 새 커밋이 생겼다. main으로 돌아간다.'],
	['git merge lab', 'main에는 아직 lab의 커밋이 없다. lab을 합친다.'],
	['', '합치기를 마쳤다. main과 lab이 같은 커밋을 가리킨다.'],
];

function Branch() {
	const [step, set] = useState(0);
	const [command, message] = history[step];
	return <>
		<output>{message}</output>
		<button type="button" className="demo-run" disabled={!command} onClick={() => set(step + 1)}>{command || '실습 완료'}</button>
	</>;
}

// 노드 자리(0~100 좌표), 층 순서
const nodes = [[50, 12], [29, 42], [71, 42], [16, 76], [39, 76], [61, 76], [84, 76]];
const edges = [[0, 1], [0, 2], [1, 3], [1, 4], [2, 5], [2, 6]];

function Tree() {
	const [step, visit] = useState(0);
	return <>
		<svg className="demo-tree" viewBox="0 0 100 90" role="img" aria-label={`이진 트리 노드 7개. ${step}개 방문`}>
			{edges.map(([a, b]) => <line key={`${a}-${b}`} x1={nodes[a][0]} y1={nodes[a][1]} x2={nodes[b][0]} y2={nodes[b][1]} />)}
			{nodes.map(([x, y], i) => (
				<g key={i} data-visited={i < step}>
					<circle cx={x} cy={y} r="8" />
					<text x={x} y={y}>{i + 1}</text>
				</g>
			))}
		</svg>
		<output aria-live="polite">방문 순서: {step ? nodes.slice(0, step).map((_, i) => i + 1).join(' → ') : '시작 전'}</output>
		<button type="button" className="demo-run" disabled={step === nodes.length} onClick={() => visit(step + 1)}>{step === nodes.length ? '탐색 완료' : '다음 노드 방문'}</button>
	</>;
}

const parts = { ai: Neuron, c: Pointer, claude: Prompt, js: Counter, dsa: Tree, 'terminal-git': Branch, linux: Perm, docker: Cache };

export default function CourseDemo({ id }: { id: DemoId }) {
	const [run, reset] = useState(0);
	const [title, instruction] = demos[id];
	const Demo = parts[id];
	return (
		<section className="course-demo" aria-labelledby="course-demo-title">
			<h2 id="course-demo-title">해 보기: {title}</h2>
			<p>{instruction}</p>
			<div className="demo-controls">
				<Demo key={run} />
				<button type="button" className="demo-reset" onClick={() => reset(run + 1)}>처음부터</button>
			</div>
		</section>
	);
}
