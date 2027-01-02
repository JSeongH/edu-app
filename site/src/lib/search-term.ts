// 검색어의 조사를 뗀다. Pagefind는 한국어 어간을 처리하지 않아 "학습률이"로 찾으면 그 글자 그대로 나온 곳만 센다.
// Pagefind는 낱말의 앞부분으로도 찾으므로 "학습률"로 바꾸면 "학습률이"·"학습률을"이 모두 걸린다.
// 두 글자 이상 남을 때만 떼고("평가"·"경로"는 그대로), 조사처럼 끝나는 낱말은 예외로 둔다.
const PARTICLE = /(?<=[가-힣A-Za-z0-9]{2})(에서|으로|을|를|은|는|이|가|의|에|로|와|과)$/;
const KEEP = /(플로|카를로|평가|증가|추가|전문가|정의|경로|결과|효과|웨이|스파이)$/;

// 원고가 영어로만(파인튜닝은 미세조정으로만) 적는 이름을 한글로 찾는 경우. 페치는 컴퓨터 공학 과목이 한글 용어로 쓰므로 넣지 않는다. 원고에 한글 표기도 나오는 낱말(트랜스포머·커밋 등)은 넣지 않는다.
const ENGLISH: Record<string, string> = {
	프로미스: 'Promise', 어싱크: 'async', 어웨이트: 'await', 제이슨: 'JSON', 돔: 'DOM', 로컬스토리지: 'localStorage',
	넘파이: 'NumPy', 판다스: 'pandas', 파이토치: 'PyTorch', 텐서플로: 'TensorFlow', 텐서플로우: 'TensorFlow', 사이킷런: 'scikit-learn', 맷플롯립: 'Matplotlib', 주피터: 'Jupyter', 허깅페이스: 'Hugging Face', 쿠다: 'CUDA',
	로라: 'LoRA', 래그: 'RAG', 렐루: 'ReLU', 아담: 'Adam', 버트: 'BERT', 지피티: 'GPT', 엘엘엠: 'LLM', 씨엔엔: 'CNN', 알엔엔: 'RNN', 엘에스티엠: 'LSTM', 케이민즈: 'KMeans', 피시에이: 'PCA',
	파인튜닝: '미세조정',
	말록: 'malloc', 스트럭트: 'struct',
	깃: 'Git', 깃허브: 'GitHub', 깃배시: 'Git Bash', 배시: 'Bash', 머지: 'merge', 스태시: 'stash', 브이에스코드: 'VS Code', 리눅스: 'Linux', 도커: 'Docker', 윈도우: 'Windows',
};

// 검색창이 Pagefind에 넘기기 전에 하는 처리 전부
export function searchTerm(term: string): string {
	if (term.includes('"')) return term;
	const english = (w: string) => (Object.hasOwn(ENGLISH, w) ? ENGLISH[w] : undefined);
	// "넘파이"처럼 조사 같은 글자로 끝나는 이름이 있어 떼기 전에 먼저 본다
	return term
		.split(' ')
		.map((w) => english(w) ?? english(stripParticles(w)) ?? stripParticles(w))
		.join(' ');
}

export function stripParticles(term: string): string {
	if (term.includes('"')) return term; // 따옴표로 묶으면 그대로 찾는다
	return term
		.split(' ')
		.map((w) => (KEEP.test(w) ? w : w.replace(PARTICLE, '')))
		.join(' ');
}
