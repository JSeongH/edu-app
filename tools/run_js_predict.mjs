// 사용법: node tools/run_js_predict.mjs < 코드목록.json   (tools/check_quiz.py가 JS 과목의 predict 문항을 돌릴 때 부른다)
//   입력: JSON 문자열 배열(문항 code). 출력: 같은 순서의 JSON 배열 { status, out, err, timedOut, blocked }.
//   코드마다 임시 폴더의 .mjs 모듈로 따로 실행한다(check_js_snippets.mjs와 같은 조건: 10초, 네트워크·임시 폴더 밖 쓰기 금지).
import fs from 'node:fs';
import path from 'node:path';
import { makeWork, removeTree, externalCalls, runNodeSandboxed, normalizeOutput } from './js_common.mjs';

const codes = JSON.parse(fs.readFileSync(0, 'utf8'));
if (!Array.isArray(codes) || codes.some((c) => typeof c !== 'string')) {
	console.error('[입력 오류] 문자열 배열(JSON)이어야 한다');
	process.exit(2);
}
const work = makeWork('jspredict_');
const results = [];
try {
	codes.forEach((code, i) => {
		const ext = externalCalls(code);
		if (ext.length) {
			results.push({ status: null, out: '', err: `[네트워크 금지] 외부 주소 호출 ${ext.join(', ')}`, timedOut: false, blocked: true });
			return;
		}
		const f = path.join(work, `Q${i}.mjs`);
		fs.writeFileSync(f, code.endsWith('\n') ? code : code + '\n');
		const r = runNodeSandboxed(work, f);
		const errLines = normalizeOutput(r.stderr).split('\n').filter((l) => /\S/.test(l) && !/^\s+at /.test(l) && !/^Node\.js v/.test(l));
		// 잡히지 않은 에러는 stderr 끝이 "Node.js vNN"이라 이름: 메시지 줄을 고른다
		const named = errLines.filter((l) => /^[A-Za-z]*Error\b|^\[/.test(l));
		results.push({
			status: r.status,
			out: normalizeOutput(r.stdout),
			err: (named.length ? named : errLines).slice(-1)[0] ?? '',
			timedOut: r.timedOut,
			blocked: false,
		});
	});
} finally {
	removeTree(work);
}
// 결과는 마지막 줄 하나(앞에 임시 폴더 경고 같은 줄이 있을 수 있다)
process.stdout.write('\n' + JSON.stringify(results) + '\n');
