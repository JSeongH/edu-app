// 사용법: EDU_SUBJECT=js node tools/check_js_snippets.mjs [원고.md | ch03 …] [--content-root <content 폴더>] [--require-resources]
//   원고의 ```js 블록을 블록마다 따로 Node(.mjs 모듈, 블록당 10초, 네트워크·임시 폴더 밖 쓰기 금지)로 실행하고 바로 뒤 ```output과 대조한다.
//   태그 규칙은 아래 주석. 종료 코드: 모두 통과 0, 실패 1, 자원이 없어 건너뛰면 0이지만 요약에 건너뜀으로 따로 센다.
//
// - ```js         실행한다. 첫 줄이 "// continue"면 바로 앞 js 블록의 코드(그 블록의 continue 포함)를 앞에 붙여 실행하고,
//                  출력은 이 블록 부분만 본다.
// - ```js norun   실행하지 않고 문법만 확인한다(node --check).
// - ```js dom     DOM 예제(바로 앞 ```html이 문서). 여기서는 문법만 확인하고, 실행·대조는 tools/run_js_dom.mjs가 한다.
// - ```output     바로 앞 js 블록의 stdout과 정확히 같아야 한다(CRLF·줄 끝 공백·앞뒤 빈 줄만 정규화).
// - ```sample     시각·난수처럼 매번 다른 출력. 실행만 하고 대조하지 않는다.
// - ```html       DOM 예제의 시작 문서. ```console 브라우저 콘솔 예시. ```bash 터미널 명령. 셋 다 실행하지 않는다.
// 그 밖의 태그, 짝 없는 output·sample, 실행할 js 블록 0개, 블록의 오류 종료·시간 초과는 실패다.
// 프런트매터 resources: [id, …]가 content/<과목>/resources.yaml(kind: dataset만)에 비추어 없으면 장을 건너뛴다.
import fs from 'node:fs';
import path from 'node:path';
import {
	REPO, TIMEOUT_MS, parseArgs, subjectFromEnv, chapterFiles, readText, parseBlocks, normalizeOutput, firstDiff,
	resourceGate, requireResources, report, makeWork, removeTree, externalCalls, runNodeSandboxed, checkSyntax, shortErr,
} from './js_common.mjs';

const { opts, rest } = parseArgs(process.argv.slice(2), ['--content-root', '--resources'], ['--require-resources']);
const contentRoot = path.resolve(opts['--content-root'] ?? path.join(REPO, 'content'));
const subject = subjectFromEnv(contentRoot);
const subjectDir = path.join(contentRoot, subject);
const requireRes = requireResources(opts);
const files = chapterFiles(subjectDir, rest);
const MARK = '\u001eEDU_CONTINUE\u001e';
const RUN_TAGS = new Set(['js', 'js norun', 'js dom', 'output', 'sample', 'html', 'console', 'bash']);

const total = { found: 0, ran: 0, skipped: 0, passed: 0, failed: 0 };
let declErrors = 0;

function checkChapter(file) {
	const text = readText(file);
	const name = path.basename(file);
	const gate = resourceGate(file, text, opts['--resources'] ? path.resolve(opts['--resources']) : path.join(path.dirname(file), 'resources.yaml'));
	if (gate.skip) {
		if (gate.declError) declErrors++;
		return 'skip';
	}
	console.log(`\n== ${name}`);
	const blocks = parseBlocks(text);
	let fails = 0;
	const fail = (msg) => {
		fails++;
		console.log(msg);
	};
	const count = { 'output 대조': 0, 'sample(대조 안 함)': 0, '문법만(norun)': 0, 'DOM(run_js_dom 몫)': 0, '미실행(html·console·bash)': 0 };
	let nRun = 0;
	let last = null; // 바로 앞 실행 결과 { line, out } | { dom: true } | null
	let prevCode = null; // 바로 앞 js 블록의 실제 실행 코드(continue용)
	const work = makeWork('jssnip_');
	try {
		for (const b of blocks) {
			const where = `${name}:${b.line}`;
			if (b.unclosed) {
				fail(`[실패] ${where}: 닫히지 않은 코드 블록`);
				break;
			}
			if (!RUN_TAGS.has(b.info)) {
				fail(`[알 수 없는 태그] ${where}: ${JSON.stringify(b.info)}`);
				last = null;
				continue;
			}
			if (b.info === 'js') {
				nRun++;
				const ext = externalCalls(b.body);
				const cont = /^\/\/\s*continue\s*$/.test(b.body.split('\n')[0].trim());
				if (cont && prevCode === null) {
					fail(`[continue 오류] ${where}: 이어 붙일 앞 js 블록이 없다`);
					last = { line: b.line, out: null };
					prevCode = null;
					continue;
				}
				const code = cont ? `${prevCode}\nprocess.stdout.write(${JSON.stringify(MARK + '\n')});\n${b.body}\n` : `${b.body}\n`;
				prevCode = code;
				if (ext.length) {
					fail(`[네트워크 금지] ${where}: 외부 주소 호출 ${ext.join(', ')} (루프백 localhost·127.0.0.1만 허용)`);
					last = { line: b.line, out: null };
					continue;
				}
				const f = path.join(work, `L${b.line}.mjs`);
				fs.writeFileSync(f, code);
				const t0 = performance.now();
				const r = runNodeSandboxed(work, f);
				const secs = ((performance.now() - t0) / 1000).toFixed(1);
				let out = r.stdout;
				if (cont) out = out.slice(out.lastIndexOf(MARK) >= 0 ? out.lastIndexOf(MARK) + MARK.length : 0);
				if (r.timedOut) {
					fail(`[시간 초과] ${where}: ${TIMEOUT_MS / 1000}초 안에 끝나지 않았다`);
					out = null;
				} else if (r.status !== 0) {
					fail(`[실패] ${where}: 종료 코드 ${r.status} (임시 파일 L숫자 = 원고 줄 번호)\n${shortErr(r.stderr)}`);
					out = null;
				} else console.log(`[실행] ${where} (${secs}s)`);
				last = { line: b.line, out };
			} else if (b.info === 'js norun' || b.info === 'js dom') {
				const f = path.join(work, `L${b.line}.mjs`);
				fs.writeFileSync(f, b.body + '\n');
				const r = checkSyntax(f);
				if (!r.ok) fail(`[문법 오류] ${where}: ${b.info} 블록\n${shortErr(r.stderr)}`);
				if (b.info === 'js dom') {
					nRun++;
					count['DOM(run_js_dom 몫)']++;
					last = { dom: true };
				} else {
					count['문법만(norun)']++;
					last = null;
				}
				prevCode = null;
			} else if (b.info === 'output' || b.info === 'sample') {
				if (last?.dom) {
					// DOM 예제의 출력은 run_js_dom.mjs가 대조한다
				} else if (last === null) {
					fail(`[짝 없음] ${where}: 바로 앞에 실행한 js 블록이 없는 ${b.info} 블록`);
				} else if (last.out === null) {
					// 앞 블록이 이미 실패로 세어졌다
				} else if (b.info === 'output') {
					count['output 대조']++;
					const exp = normalizeOutput(b.body);
					const act = normalizeOutput(last.out);
					const d = firstDiff(exp, act);
					if (d)
						fail(
							`[불일치] ${where} (js 블록 ${name}:${last.line}) — 출력 ${d.index + 1}번째 줄, 원고 ${b.line + 1 + d.index}행\n` +
								`  원고: ${JSON.stringify(d.expected)}\n  실제: ${JSON.stringify(d.actual)}\n--- 원고 전체\n${exp}\n--- 실제 전체\n${act}`,
						);
				} else {
					count['sample(대조 안 함)']++;
					console.log(`[sample] ${where}\n--- 원고\n${normalizeOutput(b.body)}\n--- 실제\n${normalizeOutput(last.out)}`);
				}
				last = null;
			} else {
				count['미실행(html·console·bash)']++;
				last = null;
				if (b.info !== 'html') prevCode = null;
			}
		}
		if (nRun === 0) fail(`[실패] ${name}: 실행할 js 블록이 없다`);
		console.log(`실행 ${nRun}개, ` + Object.entries(count).map(([k, v]) => `${k} ${v}개`).join(', ') + `, 실패·불일치 ${fails}개`);
	} finally {
		removeTree(work);
	}
	return fails ? 'fail' : 'pass';
}

for (const f of files) {
	total.found++;
	if (!fs.existsSync(f)) {
		console.log(`[실패] 원고가 없다: ${f}`);
		total.ran++;
		total.failed++;
		continue;
	}
	const r = checkChapter(f);
	if (r === 'skip') total.skipped++;
	else {
		total.ran++;
		total[r === 'pass' ? 'passed' : 'failed']++;
	}
}
if (total.found === 0) console.log(`[알림] ${path.relative(REPO, subjectDir) || subjectDir}에 검사할 원고(chNN_*.md)가 없다`);
const code = report(total, requireRes, declErrors ? '자원 선언 오류' : '자원 없음');
process.exit(declErrors ? 1 : code);
