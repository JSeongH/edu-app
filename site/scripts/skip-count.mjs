// 검사 도구(tools/check_snippets.py·run_notebooks.py) 출력의 요약 줄을 읽는다.
//   발견 N · 실행 M · 건너뜀 K · 통과 P · 실패 F
// 요약 줄이 여러 개면(출력이 섞인 경우) 마지막 줄을 본다. stdout만 넘긴다.
const SUMMARY = /^발견 (\d+) · 실행 (\d+) · 건너뜀 (\d+) · 통과 (\d+) · 실패 (\d+)\s*$/gm;

function lastSummary(text) {
	let last = null;
	for (const m of String(text).matchAll(SUMMARY)) last = m;
	return last;
}

// 유효하면 {found, run, skipped, passed, failed}. 줄이 없거나 항등식(발견=실행+건너뜀, 실행=통과+실패)이 깨지면 null.
export function parseSummary(text) {
	const m = lastSummary(text);
	if (!m) return null;
	const [found, run, skipped, passed, failed] = m.slice(1).map(Number);
	if (found !== run + skipped || run !== passed + failed) return null;
	return { found, run, skipped, passed, failed };
}

// 건너뜀 수. 줄이 없으면 0.
export function skippedCount(text) {
	const m = lastSummary(text);
	return m ? Number(m[3]) : 0;
}
