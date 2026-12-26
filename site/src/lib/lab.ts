export const groups = [
	{ title: '컴퓨터 원리', ids: ['c', 'dsa'] },
	{ title: 'AI와 수학', ids: ['ai', 'claude', 'math'] },
	{ title: '웹 개발', ids: ['js', 'html', 'django', 'sql'] },
	{ title: '공용 도구', ids: ['terminal-git'] },
];

export const activities = {
	ai: ['뉴런의 가중치', '입력값은 2입니다. 가중치를 움직여 점수가 3 이상일 때 뉴런이 켜지는 모습을 확인해 보세요.'],
	claude: ['요청 다듬기', '조건을 하나씩 선택해 보세요. 누구를 위해 어떤 형태로 답해야 하는지 요청이 구체적으로 바뀝니다.'],
	c: ['포인터가 가리키는 곳', 'p가 가리킬 변수를 선택하고 *p의 값을 바꿔 보세요. 어느 변수의 값이 달라질까요?'],
	js: ['클릭 이벤트', '버튼을 누르면 클릭 횟수가 1씩 늘어납니다. 글자가 바뀌는 코드도 함께 살펴보세요.'],
	dsa: ['너비 우선 탐색', '뿌리에서 가까운 노드부터 왼쪽에서 오른쪽으로 방문해 보세요.'],
	'terminal-git': ['브랜치 합치기', '실습용 저장소에서 새 브랜치를 만들고 변경 사항을 main에 합쳐 보세요.'],
};

export type LabId = keyof typeof activities;
export function hasLab(id: string): id is LabId {
	return Object.hasOwn(activities, id);
}
