// 과목별 학습 지도. AI 기초 제목은 계획서(교육자료/AI/계획서.md 3절) 기준. 웹에 올라간 장은 빌드 때 콘텐츠에서 확인한다.
export const parts = [
	{ name: '1부 출발', chapters: [0, 1, 2, 3, 4, 5] },
	{ name: '2부 고전 머신러닝', chapters: [6, 7, 8, 9] },
	{ name: '3부 딥러닝', chapters: [10, 11, 12, 13, 14, 15] },
	{ name: '4부 LLM 활용', chapters: [16, 17, 18, 19] },
	{ name: '5부 강화학습', chapters: [20, 21, 22, 23, 24, 25, 26] },
	{ name: '6부 이미지 생성과 이해', chapters: [27, 28, 29, 30, 31] },
	{ name: '7부 언어 모델 심화', chapters: [32, 33, 34, 35, 36] },
	{ name: '8부 도구를 쓰는 학습 도우미', chapters: [37, 38, 39, 40, 41] },
	{ name: '9부 분야별 응용', chapters: [42, 43, 44, 45] },
	{ name: '10부 데이터·운영·프로젝트', chapters: [46, 47, 48, 49, 50] },
];

export const plannedTitles: Record<number, string> = {
	0: '학습 안내와 실습 환경',
	1: 'AI의 흐름',
	2: '데이터를 숫자로: NumPy',
	3: '표 데이터 다루기: pandas',
	4: '학습이란: 선형 회귀를 직접',
	5: '일반화와 평가',
	6: '선형 분류와 정규화',
	7: '트리와 앙상블',
	8: '거리와 비지도 학습',
	9: '표 데이터 실전 파이프라인',
	10: '신경망과 역전파',
	11: 'PyTorch 학습 루프',
	12: 'CNN과 이미지',
	13: '시퀀스와 RNN',
	14: '어텐션과 트랜스포머',
	15: '사전학습과 전이학습',
	16: 'LLM은 어떻게 글을 만드나',
	17: '임베딩·검색·RAG',
	18: 'LLM을 맞추고 가볍게',
	19: '어떤 AI를 쓸까: 총정리',
	20: '강화학습 입문',
	21: '탐험과 활용',
	22: '가치 함수와 벨만 방정식',
	23: '경험에서 배우는 SARSA와 Q-learning',
	24: '딥 강화학습과 DQN',
	25: '정책 경사와 Actor-Critic',
	26: 'PPO와 보상 설계',
	27: '객체 탐지와 분할, IoU와 NMS',
	28: 'ViT와 자기지도 표현',
	29: '오토인코더와 VAE',
	30: '확산 모델과 흐름 매칭',
	31: 'CLIP과 시각 언어 모델',
	32: 'RoPE·GQA·KV 캐시·MoE',
	33: '토크나이저·정제·작은 언어 모델 사전학습',
	34: 'SFT와 선호 쌍, 보상 모델, DPO',
	35: '검증 가능한 보상과 추론, GRPO',
	36: '증류·양자화·추측 디코딩',
	37: '지시문과 맥락, 구조화 출력',
	38: '도구 호출과 MCP의 역할',
	39: '계획·관찰·상태·종료',
	40: '재검색과 역할 분담',
	41: '에이전트 평가와 안전',
	42: '시계열 예측',
	43: '추천 시스템',
	44: '이상 탐지',
	45: '모방학습과 오프라인 강화학습',
	46: '데이터 수명주기와 합성 데이터',
	47: '모델 제공과 운영',
	48: '신뢰성·공정성과 자동 평가의 한계',
	49: '선택 프로젝트',
	50: 'RAG를 웹 서비스로: FastAPI·벡터 DB·Docker',
};

// 원고는 있지만 아직 웹 변환·검수를 마치지 않은 장
export const draftedChapters = new Set([1, 2, 3, 5, 6, 7, 8, 9, 10, 11]);

// 과목별 학습 지도(J3). 여기 없는 과목은 웹에 올라간 장만 순서대로 보인다(CourseMap).
export interface Course {
	parts: { name: string; chapters: number[] }[];
	plannedTitles: Record<number, string>;
	draftedChapters: Set<number>;
}
const claude: Course = {
	parts: [
		{ name: '1부 요청과 검증', chapters: [0, 1, 2, 3, 4] },
		{ name: '2부 Claude Code', chapters: [5, 6, 7] },
	],
	plannedTitles: {
		0: 'LLM 이해하기와 작업 환경',
		1: '요청 잘 쓰기',
		2: '대화와 컨텍스트 관리',
		3: '결과 검증하기',
		4: 'Claude로 공부하기',
		5: 'Claude Code 도구 상자',
		6: '토큰과 비용',
		7: '종합 실습: 내 작업 방식',
	},
	draftedChapters: new Set(),
};
const linux: Course = {
	parts: [
		{ name: '1부 시스템 다루기', chapters: [0, 1, 2, 3] },
		{ name: '2부 텍스트와 자동화', chapters: [4, 5] },
		{ name: '3부 서버 운영', chapters: [6, 7, 8, 9] },
	],
	plannedTitles: {
		0: '과정 안내와 실습 환경',
		1: '파일 시스템 구조와 링크',
		2: '사용자, 그룹, 권한',
		3: '패키지 설치와 관리',
		4: '텍스트 처리로 로그 읽기',
		5: '셸 스크립트 작성',
		6: '서비스와 예약 작업',
		7: '네트워크 확인 명령',
		8: '자원 확인과 장애 대응',
		9: '종합 실습: 작은 서버 준비하기',
	},
	draftedChapters: new Set(),
};
const docker: Course = {
	parts: [
		{ name: '1부 이미지와 컨테이너', chapters: [0, 1, 2, 3] },
		{ name: '2부 데이터와 네트워크', chapters: [4, 5] },
		{ name: '3부 여러 서비스와 배포', chapters: [6, 7, 8, 9] },
	],
	plannedTitles: {
		0: '과정 안내와 설치',
		1: '이미지와 컨테이너',
		2: 'Dockerfile로 이미지 만들기',
		3: '층과 빌드 캐시, 작은 이미지',
		4: '볼륨과 바인드 마운트',
		5: '네트워크와 포트',
		6: 'Docker Compose로 여러 서비스 띄우기',
		7: '설정, 비밀값, 보안',
		8: '레지스트리와 배포',
		9: '문제 해결과 종합 실습',
	},
	draftedChapters: new Set(),
};
const courses: Record<string, Course> = { ai: { parts, plannedTitles, draftedChapters }, claude, linux, docker };
// 과목 이름으로 찾는다. 자기 속성만 본다(constructor 같은 상속 속성을 학습 지도로 읽지 않게).
export function courseOf(subject: string): Course | undefined {
	return Object.hasOwn(courses, subject) ? courses[subject] : undefined;
}

// 과목 한 줄 소개(첫 화면 과목 목록, 과목 홈)
const blurbs: Record<string, string> = {
	ai: '데이터 다루기부터 머신러닝, 딥러닝, LLM 활용까지. 장마다 실습 노트북이 있다.',
	js: '변수와 함수에서 출발해 DOM, 비동기를 거쳐 할 일 목록 앱을 만든다.',
	c: '첫 프로그램부터 포인터, 동적 메모리, 파일 입출력까지 익히고 지출 기록기를 만든다.',
	dsa: 'C17로 배열·연결 구조·트리·그래프를 구현하며 탐색·정렬·백트래킹·동적 계획법·탐욕법·최단 경로·매개 변수 탐색·구현 문제를 익힌다.',
	'terminal-git': 'Git Bash로 파일을 찾고, Git으로 변경을 기록하고, 안전한 협업 흐름을 익힌다. 환경 변수, 프로세스와 포트, ssh 원격 접속까지 다룬다.',
	linux: 'Ubuntu 서버에서 파일 시스템, 사용자와 권한, 패키지, 셸 스크립트, systemd 서비스, 네트워크와 자원 확인을 익히고 작은 서버를 직접 준비한다.',
	docker: '이미지와 컨테이너, Dockerfile과 빌드 캐시, 볼륨과 네트워크, Compose, 비밀값과 배포까지 익히고 여러 컨테이너로 된 서비스를 띄운다.',
	claude: '요청을 빠짐없이 쓰고, 결과를 근거로 검증하고, Claude Code의 도구를 문제에 맞게 고른다.',
};
export function blurbOf(subject: string): string {
	return Object.hasOwn(blurbs, subject) ? blurbs[subject] : '';
}
