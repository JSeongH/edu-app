export type TraceFrame = {
	label: string;
	pending: readonly string[];
	output: readonly string[];
};

export const stackFrames: readonly TraceFrame[] = [
	{ label: '바깥 코드가 order()를 호출한다.', pending: ['바깥 코드', 'order'], output: [] },
	{ label: 'order가 시작을 출력하고 pack()을 부른다.', pending: ['바깥 코드', 'order', 'pack'], output: ['주문 시작'] },
	{ label: 'pack이 포장을 출력한 뒤 반환한다.', pending: ['바깥 코드', 'order'], output: ['주문 시작', '포장'] },
	{ label: 'order가 끝을 출력한 뒤 반환한다.', pending: ['바깥 코드'], output: ['주문 시작', '포장', '주문 끝'] },
	{ label: '바깥 코드도 실행을 마친다.', pending: [], output: ['주문 시작', '포장', '주문 끝', '파일 끝'] },
];

export function queueFrames(nested: boolean): TraceFrame[] {
	const result: TraceFrame[] = [
		{ label: '동기 코드가 콜백을 예약한다.', pending: ['마이크로태스크: 첫 Promise', '태스크: 타이머'], output: [] },
		{ label: '현재 동기 실행이 끝난다.', pending: ['마이크로태스크: 첫 Promise', '태스크: 타이머'], output: ['동기'] },
	];
	const output = ['동기', '첫 Promise'];
	result.push({
		label: nested ? '첫 Promise 콜백이 다음 마이크로태스크를 추가한다.' : '첫 Promise 콜백이 끝나 큐가 빈다.',
		pending: nested ? ['마이크로태스크: 다음 Promise', '태스크: 타이머'] : ['태스크: 타이머'],
		output: [...output],
	});
	if (nested) {
		output.push('다음 Promise');
		result.push({ label: '추가한 마이크로태스크도 실행한다.', pending: ['태스크: 타이머'], output: [...output] });
	}
	result.push({ label: '마이크로태스크가 모두 끝나 타이머를 실행한다.', pending: [], output: [...output, '타이머'] });
	return result;
}

export function propagationFrames(stopAtTarget: boolean): TraceFrame[] {
	const visits = ['부모 캡처', '버튼 대상', ...(stopAtTarget ? [] : ['부모 버블링'])];
	return [
		{ label: '버튼 클릭 이벤트가 시작된다.', pending: visits, output: [] },
		...visits.map((visit, i) => ({
			label: stopAtTarget && i === 1 ? '버튼에서 stopPropagation()을 호출해 부모 버블링을 건너뛴다.' : visit + ' 리스너를 실행한다.',
			pending: visits.slice(i + 1),
			output: visits.slice(0, i + 1),
		})),
	];
}

export const thisDefinitions = ['function 표현식', '메서드 단축 문법', '화살표 함수'] as const;
export const thisCalls = [
	'cat.hello()',
	'const f = cat.hello; f()',
	'cat.hello.call(dog)',
	'cat.hello.bind(dog)()',
	'new cat.hello()',
	'[1].map(cat.hello)',
] as const;

export const thisResults = [
	['cat', 'undefined', 'dog', 'dog', '새 객체', 'undefined'],
	['cat', 'undefined', 'dog', 'dog', 'TypeError', 'undefined'],
	['undefined', 'undefined', 'undefined', 'undefined', 'TypeError', 'undefined'],
] as const;

export function thisReason(definition: number, call: number) {
	if (call === 4) {
		return definition === 0 ? 'new가 새 객체를 만들고 생성자 호출의 this로 전달한다.' : '이 정의는 생성자로 호출할 수 없어 TypeError가 난다.';
	}
	if (definition === 2) return '화살표 함수는 정의 위치의 this를 읽는다. 이 예는 ES 모듈 최상위이므로 undefined다.';
	return [
		'점 왼쪽의 cat이 메서드 호출의 this가 된다.',
		'함수를 꺼내 일반 호출하면 이 모듈의 엄격 모드에서 this가 undefined다.',
		'call의 첫 인수가 이번 호출의 this가 된다.',
		'bind가 만든 함수는 연결한 dog를 this로 사용한다.',
		'',
		'map에 함수를 그대로 넘겼고 thisArg를 생략해 콜백의 this가 undefined다.',
	][call];
}
