// 검색어의 조사를 뗀다. Pagefind는 한국어 어간을 처리하지 않아 "학습률이"로 찾으면 그 글자 그대로 나온 곳만 센다.
// Pagefind는 낱말의 앞부분으로도 찾으므로 "학습률"로 바꾸면 "학습률이"·"학습률을"이 모두 걸린다.
// 두 글자 이상 남을 때만 떼고("평가"·"경로"는 그대로), 조사처럼 끝나는 낱말은 예외로 둔다.
const PARTICLE = /(?<=[가-힣A-Za-z0-9]{2})(에서|으로|을|를|은|는|이|가|의|에|로|와|과)$/;
const KEEP = /(플로|카를로|평가|증가|추가|전문가|정의|경로|결과|효과)$/;

export function stripParticles(term: string): string {
	if (term.includes('"')) return term; // 따옴표로 묶으면 그대로 찾는다
	return term
		.split(' ')
		.map((w) => (KEEP.test(w) ? w : w.replace(PARTICLE, '')))
		.join(' ');
}
