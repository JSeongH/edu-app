// 사용법: EDU_SUBJECT=js node tools/run_js_exercises.mjs [ch06 …] [--expect N] [--root <폴더>]   (기본 root: site/public/exercises/<과목>)
//   build_js_exercises.mjs가 만든 {문제,해설}/chNN_NN.(mjs|js|html) 짝을 실행한다(.js·.mjs는 Node 격리 실행, .html은 헤드리스 Chromium, 파일당 10초).
//   해설본은 check가 모두 "통과:"여야, 문제본은 "통과:"가 하나도 없고 모두 "실패:"(또는 TODO 때문에 중간에 오류 종료)여야 한다. --expect는 문제(짝) 수.
import fs from 'node:fs';
import path from 'node:path';
import {
	REPO, TIMEOUT_MS, parseArgs, subjectFromEnv, report, makeWork, removeTree, runNodeSandboxed, loadPlaywright,
	newIsolatedContext, shortErr,
} from './js_common.mjs';

const { opts, rest } = parseArgs(process.argv.slice(2), ['--expect', '--root', '--content-root']);
let root;
if (opts['--root']) root = path.resolve(opts['--root']);
else root = path.join(REPO, 'site', 'public', 'exercises', subjectFromEnv(path.resolve(opts['--content-root'] ?? path.join(REPO, 'content'))));
const expect = opts['--expect'] === undefined ? null : Number(opts['--expect']);
if (expect !== null && !(Number.isInteger(expect) && expect >= 0)) {
	console.error(`[인자 오류] --expect는 0 이상의 정수: ${opts['--expect']}`);
	process.exit(1);
}

const NAME = /^ch\d\d_\d+\.(mjs|js|html)$/;
const list = (d) => (fs.existsSync(path.join(root, d)) ? fs.readdirSync(path.join(root, d)).filter((f) => NAME.test(f)) : []);
const names = [...new Set([...list('문제'), ...list('해설')])]
	.filter((f) => !rest.length || rest.some((p) => f.startsWith(p)))
	.sort();

let browser = null;
async function runHtml(file) {
	if (!browser) browser = await loadPlaywright().chromium.launch({ headless: true });
	const ctx = await newIsolatedContext(browser);
	const logs = [];
	const errors = [];
	try {
		const page = await ctx.newPage();
		page.on('console', (m) => logs.push(m.text()));
		page.on('pageerror', (e) => errors.push(e.message));
		await page.setContent(fs.readFileSync(file, 'utf8'), { waitUntil: 'load', timeout: TIMEOUT_MS });
		await page.evaluate(() => new Promise((r) => setTimeout(r, 0)), null);
		return { crashed: errors.length > 0, out: logs.join('\n'), err: errors.join(' / ') };
	} catch (e) {
		return { crashed: true, out: logs.join('\n'), err: /Timeout/i.test(e.message) ? `[시간 초과] ${TIMEOUT_MS / 1000}초` : shortErr(e.message) };
	} finally {
		await Promise.race([ctx.close().catch(() => {}), new Promise((r) => setTimeout(r, 3000))]);
	}
}

function runJs(file) {
	const work = makeWork('jsex_');
	try {
		const f = path.join(work, path.basename(file));
		fs.copyFileSync(file, f);
		const r = runNodeSandboxed(work, f);
		const err = r.timedOut ? `[시간 초과] ${TIMEOUT_MS / 1000}초` : shortErr(r.stderr);
		return { crashed: r.timedOut || r.status !== 0, out: r.stdout, err };
	} finally {
		removeTree(work);
	}
}

const run = (file) => (file.endsWith('.html') ? runHtml(file) : runJs(file));
const tally = (out) => ({
	pass: out.split(/\r?\n/).filter((l) => l.startsWith('통과: ')),
	fail: out.split(/\r?\n/).filter((l) => l.startsWith('실패: ')),
});

const total = { found: 0, ran: 0, skipped: 0, passed: 0, failed: 0 };
try {
	for (const n of names) {
		total.found++, total.ran++;
		const problems = [];
		const pf = path.join(root, '문제', n);
		const sf = path.join(root, '해설', n);
		if (!fs.existsSync(pf) || !fs.existsSync(sf)) problems.push(`짝이 없다(${fs.existsSync(pf) ? '해설' : '문제'}본 없음)`);
		else {
			const t0 = performance.now();
			const s = await run(sf);
			const st = tally(s.out);
			if (s.crashed) problems.push(`해설본이 오류로 끝났다: ${s.err}`);
			if (!st.pass.length) problems.push('해설본에 "통과:" 줄이 없다');
			if (st.fail.length) problems.push(`해설본 점검 실패 ${st.fail.length}개:\n  ${st.fail.join('\n  ')}`);
			const ptext = fs.readFileSync(pf, 'utf8');
			if (!ptext.includes('/* TODO */')) problems.push('문제본에 /* TODO */가 없다');
			const p = await run(pf);
			const pt = tally(p.out);
			if (pt.pass.length) problems.push(`문제본(빈칸 상태)인데 통과한 점검 ${pt.pass.length}개 — 점검이 허술하다:\n  ${pt.pass.join('\n  ')}`);
			if (!p.crashed && pt.fail.length !== st.pass.length)
				problems.push(`문제본 실패 수 ${pt.fail.length}가 해설본 점검 수 ${st.pass.length}와 다르다`);
			if (!problems.length)
				console.log(
					`[통과] ${n} 해설 ${st.pass.length}개 통과, 문제 ` + (p.crashed ? `TODO로 오류 종료` : `${pt.fail.length}개 실패`) +
						` (${((performance.now() - t0) / 1000).toFixed(1)}s)`,
				);
		}
		if (problems.length) {
			total.failed++;
			console.log(`[실패] ${n}\n  - ${problems.join('\n  - ')}`);
		} else total.passed++;
	}
} finally {
	if (browser) await Promise.race([browser.close().catch(() => {}), new Promise((r) => setTimeout(r, 5000))]);
}
let code = report(total, false);
if (expect !== null && total.found !== expect) {
	console.log(`[개수 불일치] 기대 문제 ${expect}개, 발견 ${total.found}개 (${root})`);
	code = 1;
}
process.exit(code);
