// 사용법: EDU_SUBJECT=js node tools/run_js_dom.mjs [원고.md | ch03 …] [--content-root <content 폴더>] [--shots <폴더>] [--require-resources]
//   원고의 ```html 블록 바로 뒤 ```js dom 블록을 헤드리스 Chromium(site/node_modules의 Playwright)에서 실행하고 console 출력을 바로 뒤 ```output과 대조한다.
//   --shots를 주면 예제마다 <장 앞 4글자>_dom<순번>.png를 저장한다(기본 저장 안 함). 종료 코드는 check_js_snippets.mjs와 같다.
//
// 실행 방식(고정): 새 페이지(800×600, 배율 1, ko-KR, Asia/Seoul, 바깥 요청 전부 차단)에 html을 setContent로 싣고,
// js를 <script type="module">로 넣어 끝까지(최상위 await 포함) 기다린 뒤, 한 번 더 작업 차례(setTimeout 0)를 넘긴다.
// 출력 = 그동안의 console 메시지 글자(메시지당 한 줄). 페이지 오류·10초 초과는 실패. ```sample이면 대조하지 않는다.
// 클릭 같은 조작은 지시문이 아니라 js 안에서 element.click()으로 한다.
import fs from 'node:fs';
import path from 'node:path';
import {
	REPO, TIMEOUT_MS, parseArgs, subjectFromEnv, chapterFiles, readText, parseBlocks, normalizeOutput, firstDiff,
	resourceGate, requireResources, report, loadPlaywright, newIsolatedContext, shortErr,
} from './js_common.mjs';

const { opts, rest } = parseArgs(process.argv.slice(2), ['--content-root', '--resources', '--shots'], ['--require-resources']);
const contentRoot = path.resolve(opts['--content-root'] ?? path.join(REPO, 'content'));
const subject = subjectFromEnv(contentRoot);
const subjectDir = path.join(contentRoot, subject);
const requireRes = requireResources(opts);
const shots = opts['--shots'] ? path.resolve(opts['--shots']) : null;
const files = chapterFiles(subjectDir, rest);

// 원고에서 DOM 예제를 모은다. 형식 오류는 errors로.
function collect(file, text) {
	const name = path.basename(file);
	const blocks = parseBlocks(text);
	const examples = [];
	const errors = [];
	blocks.forEach((b, i) => {
		if (b.info !== 'js dom') return;
		const prev = blocks[i - 1];
		const next = blocks[i + 1];
		if (!prev || prev.info !== 'html') {
			errors.push(`[형식 오류] ${name}:${b.line}: js dom 블록 바로 앞에 html 블록이 없다`);
			return;
		}
		const expect = next && (next.info === 'output' || next.info === 'sample') ? next : null;
		examples.push({ where: `${name}:${b.line}`, html: prev.body, js: b.body, expect });
	});
	return { examples, errors };
}

async function runExample(browser, ex) {
	const ctx = await newIsolatedContext(browser);
	const logs = [];
	const errors = [];
	try {
		const page = await ctx.newPage();
		page.setDefaultTimeout(TIMEOUT_MS);
		page.on('console', (m) => logs.push(m.text()));
		page.on('pageerror', (e) => errors.push(e.message));
		const deadline = Date.now() + TIMEOUT_MS;
		await page.setContent(ex.html, { waitUntil: 'load', timeout: TIMEOUT_MS });
		await page.evaluate(() => {
			window.__eduDomDone = false;
		});
		let failedEarly = false;
		const errorWatch = new Promise((resolve) => page.once('pageerror', () => ((failedEarly = true), resolve())));
		if (errors.length) return { ok: false, why: `페이지 오류(html 안 스크립트): ${errors.join(' / ')}`, logs };
		await page.addScriptTag({ type: 'module', content: `${ex.js}\n;window.__eduDomDone = true;\n` });
		await Promise.race([
			page.waitForFunction(() => window.__eduDomDone === true, null, { timeout: Math.max(1, deadline - Date.now()), polling: 20 }),
			errorWatch,
		]);
		if (!failedEarly) await page.evaluate(() => new Promise((r) => setTimeout(r, 0)));
		if (errors.length) return { ok: false, why: `페이지 오류: ${errors.join(' / ')}`, logs };
		return { ok: true, logs, page };
	} catch (e) {
		const timedOut = /Timeout|timed out/i.test(e.message);
		return { ok: false, why: timedOut ? `[시간 초과] ${TIMEOUT_MS / 1000}초 안에 끝나지 않았다` : shortErr(e.message), logs, ctx };
	} finally {
		// page는 스크린샷 뒤에 닫는다(호출한 쪽)
		ex.ctx = ctx;
	}
}

async function closeQuietly(ctx) {
	await Promise.race([ctx.close().catch(() => {}), new Promise((r) => setTimeout(r, 3000))]);
}

const total = { found: 0, ran: 0, skipped: 0, passed: 0, failed: 0 };
let declErrors = 0;
const jobs = [];
for (const f of files) {
	if (!fs.existsSync(f)) {
		console.log(`[실패] 원고가 없다: ${f}`);
		total.found++, total.ran++, total.failed++;
		continue;
	}
	const text = readText(f);
	const { examples, errors } = collect(f, text);
	const n = examples.length + errors.length;
	if (!n) continue;
	const gate = resourceGate(f, text, opts['--resources'] ? path.resolve(opts['--resources']) : path.join(path.dirname(f), 'resources.yaml'));
	if (gate.skip) {
		if (gate.declError) declErrors++;
		total.found += n, total.skipped += n;
		continue;
	}
	for (const e of errors) console.log(e);
	total.found += errors.length, total.ran += errors.length, total.failed += errors.length; // 예제는 실행하면서 센다
	jobs.push({ file: f, examples });
}

if (jobs.length) {
	const { chromium } = loadPlaywright();
	const browser = await chromium.launch({ headless: true });
	try {
		if (shots) fs.mkdirSync(shots, { recursive: true });
		for (const { file, examples } of jobs) {
			let k = 0;
			for (const ex of examples) {
				k++;
				total.found++, total.ran++;
				const t0 = performance.now();
				const r = await runExample(browser, ex);
				let ok = r.ok;
				let msg = r.ok ? '' : `[실패] ${ex.where}: ${r.why}`;
				const act = normalizeOutput(r.logs.join('\n'));
				if (ok && ex.expect?.info === 'output') {
					const exp = normalizeOutput(ex.expect.body);
					const d = firstDiff(exp, act);
					if (d) {
						ok = false;
						msg =
							`[불일치] ${path.basename(file)}:${ex.expect.line} (js dom ${ex.where}) — 출력 ${d.index + 1}번째 줄, 원고 ${ex.expect.line + 1 + d.index}행\n` +
							`  원고: ${JSON.stringify(d.expected)}\n  실제: ${JSON.stringify(d.actual)}\n--- 원고 전체\n${exp}\n--- 실제 전체\n${act}`;
					}
				}
				if (ok && shots) {
					const out = path.join(shots, `${path.basename(file).slice(0, 4)}_dom${String(k).padStart(2, '0')}.png`);
					await r.page.screenshot({ path: out, fullPage: true, animations: 'disabled', caret: 'hide' });
					console.log(`[스크린샷] ${out}`);
				}
				await closeQuietly(ex.ctx);
				const secs = ((performance.now() - t0) / 1000).toFixed(1);
				if (ok) {
					total.passed++;
					console.log(`[통과] ${ex.where} (${secs}s)` + (ex.expect?.info === 'sample' ? ` sample(대조 안 함)\n${act}` : ''));
				} else {
					total.failed++;
					console.log(msg);
				}
			}
		}
	} finally {
		await Promise.race([browser.close().catch(() => {}), new Promise((r) => setTimeout(r, 5000))]);
	}
}
const code = report(total, requireRes, declErrors ? '자원 선언 오류' : '자원 없음');
process.exit(declErrors ? 1 : code);
