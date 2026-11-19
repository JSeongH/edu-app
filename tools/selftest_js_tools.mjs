// 사용법: node tools/selftest_js_tools.mjs
//   JS 과목 검사 도구(check_js_snippets·run_js_dom·build_js_exercises·run_js_exercises·run_js_predict·build_svg_figures)를 임시 폴더의 가짜 과목 zztest로 시험한다.
//   임시 폴더는 스스로 만들고 끝나면 지운다(저장소에는 아무것도 남기지 않는다). 시간 초과 시험 때문에 30초쯤 걸린다.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const TOOLS = path.dirname(fileURLToPath(import.meta.url));
const F = '```';
const BASE = fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), 'selftest_js_')));
const CONTENT = path.join(BASE, 'content');
const SUBJ = path.join(CONTENT, 'zztest');
const CH = path.join(SUBJ, 'ch01_테스트.md');
const DATA = path.join(BASE, 'data');
const results = [];

function check(name, ok, detail = '') {
	results.push(ok);
	console.log(`${ok ? '통과' : '실패'}  ${name}` + (ok ? '' : `\n${detail}`));
}

function tool(script, args, env = {}) {
	const r = spawnSync(process.execPath, [path.join(TOOLS, script), ...args], {
		encoding: 'utf8',
		env: { ...process.env, EDU_SUBJECT: 'zztest', EDU_DATA_DIR: DATA, EDU_REQUIRE_RESOURCES: '', ...env },
		timeout: 120_000,
		windowsHide: true,
	});
	return { code: r.status, out: (r.stdout ?? '') + (r.stderr ?? '') };
}

const snippets = (args = [], env) => tool('check_js_snippets.mjs', [CH, '--content-root', CONTENT, ...args], env);
const dom = (args = [], env) => tool('run_js_dom.mjs', [CH, '--content-root', CONTENT, ...args], env);
const chapter = (...parts) => fs.writeFileSync(CH, ['---', 'title: 시험', '---', '', ...parts].join('\n') + '\n');
const block = (info, body) => `${F}${info}\n${body}\n${F}\n`;
const show = (r) => `종료 ${r.code}\n${r.out}`;

try {
	fs.mkdirSync(SUBJ, { recursive: true });
	fs.mkdirSync(DATA, { recursive: true });

	// ── J2: check_js_snippets ──
	const good = [
		block('js', "const a = [1, 2, 3];\nconsole.log(a.map((x) => x * 2).join(','));\nawait new Promise((r) => setTimeout(r, 10));\nconsole.log('끝  ');"),
		block('output', '2,4,6\r\n끝'),
		block('js', '// continue\nconsole.log(a.length);'),
		block('output', '3'),
		block('js', 'console.log(Date.now(), Math.random());'),
		block('sample', '1700000000000 0.5'),
		block('js', [
			"import http from 'node:http';",
			"import fs from 'node:fs';",
			"const srv = http.createServer((q, s) => s.end('{\"ok\":true}'));",
			"await new Promise((r) => srv.listen(0, '127.0.0.1', r));",
			"const res = await fetch('http://127.0.0.1:' + srv.address().port + '/');",
			'console.log(await res.text());',
			'srv.close();',
			"fs.writeFileSync('임시.txt', '작업 폴더 안 쓰기');",
			"console.log(fs.readFileSync('임시.txt', 'utf8'));",
		].join('\n')),
		block('output', '{"ok":true}\n작업 폴더 안 쓰기'),
		block('js norun', 'const x = 1;\nconsole.log(x);'),
		block('html', '<p id="p">안녕</p>'),
		block('console', '> 1 + 1\n2'),
		block('bash', 'node app.mjs'),
	];
	chapter(...good);
	let r = snippets();
	check('J2(a)(c)(g) 맞는 js+output·sample·continue·로컬 서버·임시 폴더 쓰기 통과', r.code === 0 && /발견 1 · 실행 1 · 건너뜀 0 · 통과 1 · 실패 0/.test(r.out) && /\[sample\]/.test(r.out), show(r));

	chapter(block('js', "console.log('하나');\nconsole.log('둘');"), block('output', '하나\n셋'));
	r = snippets();
	check('J2(b) 틀린 output은 실패·종료 1, 블록·줄 표시', r.code === 1 && /\[불일치\] ch01_테스트\.md:\d+ \(js 블록 ch01_테스트\.md:5\) — 출력 2번째 줄, 원고 \d+행/.test(r.out) && /원고: "셋"/.test(r.out), show(r));

	chapter(block('js', "console.log('a');"), block('output', 'a'), block('js', '// continue\nconsole.log(b);'), block('output', 'x'));
	r = snippets();
	check('J2(g) continue 블록도 앞 블록 변수가 없으면 실패', r.code === 1 && /\[실패\] ch01_테스트\.md:13/.test(r.out), show(r));

	chapter(block('js', "console.log('a');"), block('output', 'a'), block('js norun', 'const x = ;'));
	r = snippets();
	check('J2(d) norun 문법 오류를 잡음', r.code === 1 && /\[문법 오류\] ch01_테스트\.md:13/.test(r.out), show(r));

	chapter(block('js', 'while (true) {}'), block('output', ''));
	const t0 = Date.now();
	r = snippets();
	const secs = (Date.now() - t0) / 1000;
	check(`J2(e) 무한 루프는 10초 뒤 시간 초과 실패(${secs.toFixed(1)}초)`, r.code === 1 && /\[시간 초과\]/.test(r.out) && secs >= 10 && secs < 30, show(r));

	chapter(block('js', "const r = await fetch('https://example.com/');\nconsole.log(r.status);"), block('output', '200'));
	r = snippets();
	check('J2(f) 외부 주소 fetch를 정적으로 거부', r.code === 1 && /\[네트워크 금지\] ch01_테스트\.md:5/.test(r.out), show(r));

	chapter(block('js', "const host = ['example', 'com'].join('.');\nconst r = await fetch('http://' + host + '/');\nconsole.log(r.status);"), block('output', '200'));
	r = snippets();
	check('J2(f) 정적으로 안 보이는 외부 연결도 실행 중 차단', r.code === 1 && /네트워크 금지\] 외부 호스트 연결: example\.com/.test(r.out), show(r));

	const outside = path.join(BASE, '밖.txt');
	chapter(block('js', `import fs from 'node:fs';\nfs.writeFileSync(${JSON.stringify(outside)}, 'x');`), block('output', ''));
	r = snippets();
	check('J2 임시 폴더 밖 쓰기는 권한 오류로 실패', r.code === 1 && /ERR_ACCESS_DENIED/.test(r.out) && !fs.existsSync(outside), show(r));

	chapter(block('python', "print('x')"));
	r = snippets();
	check('J2 모르는 태그는 실패', r.code === 1 && /\[알 수 없는 태그\]/.test(r.out), show(r));

	fs.writeFileSync(path.join(SUBJ, 'resources.yaml'), '- id: fake-data\n  kind: dataset\n  check: FAKE/raw\n');
	fs.writeFileSync(CH, ['---', 'title: 시험', 'resources: [fake-data]', '---', '', ...good].join('\n') + '\n');
	r = snippets();
	check('J2 자원이 없으면 건너뜀(종료 0, 요약에 건너뜀 1)', r.code === 0 && /발견 1 · 실행 0 · 건너뜀 1 · 통과 0 · 실패 0/.test(r.out) && /!!! 건너뜀/.test(r.out), show(r));
	r = snippets(['--require-resources']);
	check('J2 --require-resources면 건너뜀도 종료 1', r.code === 1 && /건너뜀 1/.test(r.out), show(r));
	fs.mkdirSync(path.join(DATA, 'FAKE', 'raw'), { recursive: true });
	r = snippets();
	check('J2 자원이 생기면 실행해서 통과', r.code === 0 && /통과 1 · 실패 0/.test(r.out), show(r));

	r = tool('check_js_snippets.mjs', ['--content-root', CONTENT], { EDU_SUBJECT: 'nosuch' });
	check('J2(h) 과목 폴더가 없으면 [과목 없음]·종료 1', r.code === 1 && /\[과목 없음\] EDU_SUBJECT=nosuch: content\/nosuch 폴더가 없다/.test(r.out), show(r));

	// ── J5: run_js_dom ──
	const page = block('html', '<main>\n  <button id="btn">눌러</button>\n  <p id="msg">처음</p>\n</main>');
	const script = [
		"const btn = document.querySelector('#btn');",
		"btn.addEventListener('click', () => { document.querySelector('#msg').textContent = '눌렸다'; console.log('클릭'); });",
		'btn.click();',
		"await new Promise((r) => setTimeout(r, 10));",
		"console.log(document.querySelector('#msg').textContent);",
		"console.log(document.body.innerHTML.includes('눌렸다'));",
	].join('\n');
	fs.rmSync(path.join(SUBJ, 'resources.yaml'));
	chapter(block('js', "console.log('node');"), block('output', 'node'), page, block('js dom', script), block('output', '클릭\n눌렸다\ntrue'));
	r = snippets();
	check('J2는 js dom 블록을 문법만 보고 그 output은 J5에 넘김', r.code === 0 && /DOM\(run_js_dom 몫\) 1개/.test(r.out), show(r));
	r = dom();
	check('J5 출력 일치 통과(click 시뮬레이션)', r.code === 0 && /발견 1 · 실행 1 · 건너뜀 0 · 통과 1 · 실패 0/.test(r.out) && !/\[스크린샷\]/.test(r.out), show(r));

	const shots1 = path.join(BASE, 'shots1');
	const shots2 = path.join(BASE, 'shots2');
	const r1 = dom(['--shots', shots1]);
	const r2 = dom(['--shots', shots2]);
	const norm = (s, d) => s.split(d).join('<shots>').replace(/\(\d+\.\d+s\)/g, '(s)');
	const png1 = path.join(shots1, 'ch01_dom01.png');
	const png2 = path.join(shots2, 'ch01_dom01.png');
	check('J5 --shots면 스크린샷 저장', r1.code === 0 && fs.existsSync(png1) && fs.statSync(png1).size > 0, show(r1));
	check(
		'J5 같은 입력 두 번 실행: 출력·스크린샷이 같다',
		r2.code === 0 && norm(r1.out, shots1) === norm(r2.out, shots2) && fs.existsSync(png2) && fs.readFileSync(png1).equals(fs.readFileSync(png2)),
		`${show(r1)}\n---\n${show(r2)}`,
	);

	chapter(page, block('js dom', script), block('output', '클릭\n처음\ntrue'));
	r = dom();
	check('J5 틀린 출력은 실패·종료 1', r.code === 1 && /\[불일치\] ch01_테스트\.md:\d+ \(js dom ch01_테스트\.md:\d+\) — 출력 2번째 줄/.test(r.out), show(r));

	chapter(page, block('js dom', "document.querySelector('#없음').click();"), block('output', ''));
	r = dom();
	check('J5 페이지 오류는 실패', r.code === 1 && /페이지 오류/.test(r.out), show(r));

	chapter(block('html', '<p>x</p>'), block('js dom', 'while (true) {}'), block('output', ''), page, block('js dom', "console.log('뒤');"), block('output', '뒤'));
	r = dom();
	check('J5 무한 루프는 10초 시간 초과 실패, 다음 예제는 계속 실행', r.code === 1 && /\[시간 초과\]/.test(r.out) && /통과 1 · 실패 1/.test(r.out), show(r));

	chapter(block('js dom', "console.log('x');"), block('output', 'x'));
	r = dom();
	check('J5 앞에 html이 없는 js dom은 형식 오류', r.code === 1 && /\[형식 오류\]/.test(r.out), show(r));

	// ── J4: build_js_exercises·run_js_exercises ──
	const SRC = path.join(BASE, 'exercises', 'zztest');
	const OUT = path.join(BASE, 'public', 'exercises', 'zztest');
	fs.mkdirSync(path.join(SRC, 'ch06'), { recursive: true });
	const ex1 = (sol) =>
		[
			'// 배열의 합',
			'function sum(xs) {',
			'// === 문제 ===',
			'\treturn /* TODO */;',
			'// === 해설 ===',
			`\t${sol}`,
			'// === 끝 ===',
			'}',
			'',
			"await check('합', () => sum([1, 2, 3]), 6);",
			"await check('빈 배열', () => sum([]), 0);",
			'',
		].join('\n');
	const ex2 = [
		'<!doctype html>',
		'<html>',
		'<head>',
		'<meta charset="utf-8">',
		'</head>',
		'<body>',
		'<ul id="list"></ul>',
		'<script>',
		'function addItem(text) {',
		'// === 문제 ===',
		'\t/* TODO */',
		'// === 해설 ===',
		"\tconst li = document.createElement('li');",
		'\tli.textContent = text;',
		"\tdocument.querySelector('#list').append(li);",
		'// === 끝 ===',
		'}',
		"addItem('사과');",
		"check('항목 수', document.querySelectorAll('#list li').length, 1);",
		'</script>',
		'</body>',
		'</html>',
		'',
	].join('\n');
	fs.writeFileSync(path.join(SRC, 'ch06', '문제01.mjs'), ex1('return xs.reduce((a, b) => a + b, 0);'));
	fs.writeFileSync(path.join(SRC, 'ch06', '문제02.html'), ex2);
	const build = () => tool('build_js_exercises.mjs', ['--src', SRC, '--out', OUT]);
	const runEx = (args = []) => tool('run_js_exercises.mjs', ['--root', OUT, ...args]);

	r = build();
	const p1 = path.join(OUT, '문제', 'ch06_01.mjs');
	const s1 = path.join(OUT, '해설', 'ch06_01.mjs');
	check(
		'J4 빌드: 문제본엔 TODO만, 해설본엔 완성 코드만',
		r.code === 0 && fs.readFileSync(p1, 'utf8').includes('/* TODO */') && !fs.readFileSync(p1, 'utf8').includes('reduce') &&
			fs.readFileSync(s1, 'utf8').includes('reduce') && !fs.readFileSync(s1, 'utf8').includes('TODO') && fs.existsSync(path.join(OUT, '해설', 'ch06_02.html')),
		show(r),
	);
	const before = fs.readFileSync(s1);
	build();
	check('J4 빌드를 다시 해도 같은 파일', fs.readFileSync(s1).equals(before));
	r = runEx(['--expect', '2']);
	check('J4 문제본은 모두 실패, 해설본은 모두 통과(.mjs·.html)', r.code === 0 && /발견 2 · 실행 2 · 건너뜀 0 · 통과 2 · 실패 0/.test(r.out), show(r));
	r = runEx(['--expect', '3']);
	check('J4 기대 수 불일치를 잡음', r.code === 1 && /\[개수 불일치\] 기대 문제 3개, 발견 2개/.test(r.out), show(r));

	fs.writeFileSync(path.join(SRC, 'ch06', '문제01.mjs'), ex1('return xs.reduce((a, b) => a + b, 1);'));
	build();
	r = runEx(['--expect', '2']);
	check('J4 망가진 해설본을 잡음', r.code === 1 && /\[실패\] ch06_01\.mjs/.test(r.out) && /해설본 점검 실패 2개/.test(r.out), show(r));

	// 빈 배열이면 undefined를 기대하는 점검: 빈칸(undefined 반환)인 문제본에서도 통과해 버린다
	const weak = ex1('return xs.length ? xs.reduce((a, b) => a + b, 0) : undefined;').replace('sum([]), 0)', 'sum([]), undefined)');
	fs.writeFileSync(path.join(SRC, 'ch06', '문제01.mjs'), weak);
	build();
	r = runEx(['--expect', '2']);
	check('J4 빈칸인데 통과하는 허술한 점검을 잡음', r.code === 1 && /점검이 허술하다/.test(r.out), show(r));

	fs.writeFileSync(path.join(SRC, 'ch06', '문제01.mjs'), ex1('return 0;').replace('\treturn /* TODO */;', '\treturn 0;'));
	r = build();
	check('J4 문제 구간에 TODO가 없으면 빌드 형식 오류', r.code === 1 && /\[형식 오류\] ch06\/문제01\.mjs:3: 문제 구간에 \/\* TODO \*\/가 없다/.test(r.out), show(r));

	// ── J6: run_js_predict(check_quiz.py가 JS predict를 돌리는 실행기) ──
	const predict = (codes) => {
		const p = spawnSync(process.execPath, [path.join(TOOLS, 'run_js_predict.mjs')], { input: JSON.stringify(codes), encoding: 'utf8', timeout: 120_000, windowsHide: true });
		const last = (p.stdout ?? '').trim().split('\n').pop();
		try {
			return { code: p.status, res: JSON.parse(last), out: p.stdout + p.stderr };
		} catch {
			return { code: p.status, res: null, out: p.stdout + p.stderr };
		}
	};
	const pr = predict([
		'console.log([1, 2].map((x) => x * 3));',
		'function f() { return this; }\nconsole.log(f(), typeof this);',
		'const n = 1;\nn = 2;',
		"await fetch('https://example.com/');",
		'while (true) {}',
	]);
	const [a1, a2, a3, a4, a5] = pr.res ?? [];
	check(
		'J6 predict 실행기: .mjs 모듈 출력(this undefined), 오류 이름 줄, 외부 주소 거부, 무한 루프 시간 초과',
		pr.code === 0 && a1?.status === 0 && a1.out === '[ 3, 6 ]' && a2?.out === 'undefined undefined' && a3?.status !== 0 && /^TypeError/.test(a3?.err) &&
			a4?.blocked === true && a5?.timedOut === true,
		JSON.stringify(pr.res) + '\n' + pr.out,
	);

	// ── J6: build_svg_figures(손으로 쓴 SVG → 라이트·다크 두 벌) ──
	const FIG = path.join(BASE, 'figures', 'zztest');
	const FOUT = path.join(BASE, 'public', 'figures', 'zztest');
	fs.mkdirSync(FIG, { recursive: true });
	const svg = (fill) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10" fill="${fill}" stroke="#1f2d3a"/><text fill="#1f2d3a">글</text></svg>\n`;
	fs.writeFileSync(path.join(FIG, '상자.svg'), svg('#bee3f8'));
	const svgBuild = (args = []) => tool('build_svg_figures.mjs', ['--src', FIG, '--out', FOUT, ...args]);
	r = svgBuild();
	const dark = fs.existsSync(path.join(FOUT, '상자.dark.svg')) ? fs.readFileSync(path.join(FOUT, '상자.dark.svg'), 'utf8') : '';
	check(
		'J6 SVG 두 벌: 라이트는 원본 그대로, 다크는 팔레트 짝으로(INK·GRAY처럼 겹치는 값도 한 번에)',
		r.code === 0 && fs.readFileSync(path.join(FOUT, '상자.light.svg'), 'utf8') === svg('#bee3f8') && dark.includes('fill="#1e3a5f"') && dark.includes('stroke="#e2e8f0"') && !dark.includes('#1f2d3a'),
		show(r),
	);
	r = svgBuild(['--check']);
	check('J6 SVG --check: 맞으면 통과', r.code === 0, show(r));
	fs.writeFileSync(path.join(FIG, '상자.svg'), svg('#c6f6d5'));
	r = svgBuild(['--check']);
	check('J6 SVG --check: 원본을 고치고 다시 만들지 않으면 실패', r.code === 1 && /\[다시 만들어야 함\]/.test(r.out), show(r));
	fs.writeFileSync(path.join(FIG, '상자.svg'), svg('red'));
	r = svgBuild();
	check('J6 SVG 팔레트 밖 색은 형식 오류', r.code === 1 && /팔레트 밖 색 fill="red"/.test(r.out), show(r));
	const { PALETTE } = await import(new URL('./build_svg_figures.mjs', import.meta.url));
	const py = fs.readFileSync(path.join(TOOLS, '..', 'figures', 'ai', 'figures.py'), 'utf8');
	const pyColors = (theme) => [...py.matchAll(new RegExp(`"${theme}": dict\\(([^)]*)\\)`, 'g'))].flatMap((m) => [...m[1].matchAll(/"(#[0-9a-f]{6})"/g)].map((x) => x[1]));
	const lightPy = pyColors('light');
	const darkPy = pyColors('dark');
	check(
		'J6 SVG 팔레트가 AI 그림(figures/ai/figures.py THEMES·FILLS)과 같다',
		lightPy.length === 12 && JSON.stringify(Object.keys(PALETTE)) === JSON.stringify(lightPy) && JSON.stringify(Object.values(PALETTE)) === JSON.stringify(darkPy),
		JSON.stringify({ lightPy, darkPy }),
	);
} finally {
	fs.rmSync(BASE, { recursive: true, force: true });
	if (fs.existsSync(BASE)) console.log(`[경고] 임시 폴더를 지우지 못했다: ${BASE}`);
}

const bad = results.filter((x) => !x).length;
console.log(`\n시험 ${results.length}개 · 통과 ${results.length - bad} · 실패 ${bad}`);
process.exit(bad ? 1 : 0);
