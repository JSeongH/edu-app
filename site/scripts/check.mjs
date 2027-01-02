// 전체 검사(docs/02_품질기준.md). 미리보기 서버가 필요한 e2e·PDF는 이 스크립트가 띄우고 끈다.
//   npm run check            모든 자동 게이트
//   npm run check -- --fast  원고·퀴즈·단위 검사만(빌드·브라우저 제외)
//   과목은 EDU_SUBJECT(기본 ai). 하위 도구도 같은 환경 변수를 물려받는다. content/<과목>이 없으면 멈춘다.
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import { parseSummary } from './skip-count.mjs';
import { subjectFromEnv } from './subjects.mjs';

const fast = process.argv.includes('--fast');
// Preview server port (default 4321). Each worktree uses its own port so runs never reuse
// another worktree's server. Child tools (build, playwright, print-pdf) inherit it via env.
const port = process.env.EDU_PORT || '4321';
if (!/^\d{2,5}$/.test(port)) {
	console.error(`[port error] EDU_PORT=${port}`);
	process.exit(1);
}
process.env.EDU_PORT = port;
process.env.SITE_URL ||= `http://localhost:${port}`;
// BASE_URL은 넣지 않는다: 빌드가 물려받으면 Astro의 기본 경로(import.meta.env.BASE_URL)가 바뀌어 메뉴의 현재 장 표시가 사라진다
// EDU_PYTHON: 검사에 쓸 Python(예: python3.12). 원고·노트북의 고정 출력은 Python 3.12 기준이다(docs/07 2절).
const py = process.env.EDU_PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const subject = subjectFromEnv();
const chapters = fs
	.readdirSync(`../content/${subject}`)
	.filter((f) => /^ch\d\d_.*\.md$/.test(f) && fs.readFileSync(`../content/${subject}/${f}`, 'utf8').startsWith('---'));
const results = [];

function step(name, cmd, args, opts = {}) {
	process.stdout.write(`\n▶ ${name}\n`);
	const r = spawnSync(cmd, args, { stdio: 'inherit', shell: process.platform === 'win32', ...opts });
	results.push([name, r.status === 0 ? '통과' : '실패']);
	return r.status === 0;
}

// 자원 검사 도구용: 출력을 바로 내보내면서 stdout만 모아 두고, 요약 줄의 건너뜀 K>0이면 '건너뜀 K'로 적는다.
// 종료 코드가 0이 아니면 그대로 실패(EDU_REQUIRE_RESOURCES=1이면 도구가 건너뜀을 종료 1로 낸다).
// 종료 코드 0이어도 요약 줄이 없거나 항등식이 깨지면 실패.
// 파이썬은 파이프로 받으면 출력을 모아 두므로 -u로 바로 내보내게 한다(-I라 PYTHONUNBUFFERED는 무시된다).
// shell 없이 실행한다(인자를 그대로 넘긴다). 윈도에서도 PATH의 python(.exe)을 찾는다.
function stepCounted(name, cmd, args) {
	process.stdout.write(`\n▶ ${name}\n`);
	return new Promise((resolve) => {
		const chunks = [];
		const child = spawn(cmd, args, { stdio: ['inherit', 'pipe', 'pipe'], shell: false });
		child.stdout.on('data', (b) => (process.stdout.write(b), chunks.push(b)));
		child.stderr.on('data', (b) => process.stderr.write(b));
		let done = false; // 'error' 뒤에 'close'가 또 올 수 있다
		child.on('error', (e) => {
			if (done) return;
			done = true;
			console.error(e.message);
			results.push([name, '실패']);
			resolve(false);
		});
		child.on('close', (code) => {
			if (done) return;
			done = true;
			const out = Buffer.concat(chunks).toString('utf8');
			const s = parseSummary(out);
			let state;
			if (code !== 0) state = '실패';
			else if (!s) state = /^발견 /m.test(out) ? '실패 (요약 이상)' : '실패 (요약 없음)';
			else state = s.skipped > 0 ? `건너뜀 ${s.skipped}` : '통과';
			results.push([name, state]);
			resolve(state === '통과' || state.startsWith('건너뜀'));
		});
	});
}

if (subject === 'js') {
	// JS 과목: Node로 js 블록 대조, DOM 예제는 헤드리스 Chromium(tools/check_js_snippets.mjs·run_js_dom.mjs)
	for (const f of chapters) await stepCounted(`G2-1 원고 코드 ${f.slice(0, 4)}`, process.execPath, ['../tools/check_js_snippets.mjs', `../content/${subject}/${f}`]);
	if (chapters.length) await stepCounted('G2-1 DOM 예제', process.execPath, ['../tools/run_js_dom.mjs', ...chapters.map((f) => `../content/${subject}/${f}`)]);
} else if (['terminal-git', 'linux', 'docker'].includes(subject)) {
	for (const f of chapters) step('G2-1 원고 Bash 문법 ' + f.slice(0, 4), py, ['-I', '-X', 'utf8', '../tools/check_bash_snippets.py', '../content/' + subject + '/' + f], { shell: false });
} else if (subject === 'claude') {
	for (const f of chapters) step('G2-1 원고 Bash 문법 ' + f.slice(0, 4), py, ['-I', '-X', 'utf8', '../tools/check_bash_snippets.py', '--allow-none', '../content/' + subject + '/' + f], { shell: false });
	step('G2-2 연습 프로젝트 시험 상태와 zip', process.execPath, ['../tools/build_claude_practice.mjs', '--check'], { shell: false });
} else if (subject === 'c' || subject === 'dsa') {
	if (subject === 'c') step('G4 C 코드 블록 문항 누락 회귀 검사', py,
		['-X', 'utf8', '../tools/selftest_c_quiz.py'], { shell: false });
	for (const f of chapters) step(`G2-1 원고 코드 ${f.slice(0, 4)}`, py, ['-I', '-X', 'utf8', '../tools/check_c_snippets.py', `../content/${subject}/${f}`], { shell: false });
} else for (const f of chapters) await stepCounted(`G2-1 원고 코드 ${f.slice(0, 4)}`, py, ['-I', '-u', '-X', 'utf8', '../tools/check_snippets.py', `../content/${subject}/${f}`]);
step('G1-2 용어 표기', py, ['-I', '-X', 'utf8', '../tools/check_terms.py']);
step('G7-3 그림 대체 텍스트·설명·두 벌', py, ['-I', '-X', 'utf8', '../tools/check_figures.py']);
step('G4-1~4 퀴즈', py, ['-I', '-X', 'utf8', '../tools/check_quiz.py']);
step('G9-2·그림 계산 단위 시험', 'npx', ['vitest', 'run']);

if (!fast && subject === 'c') {
	step('G2-2 C 실습·경계값·실패 경로', py,
		['-I', '-X', 'utf8', '../tools/check_c_runtime.py',
			'--phase', 'solutions', '--phase', 'allocation', '--phase', 'ledger', '--phase', 'io'],
		{ shell: false });
}

if (!fast && !['c', 'dsa', 'terminal-git', 'linux', 'docker', 'claude'].includes(subject)) {
	const prefixes = chapters.map((f) => f.slice(0, 4));
	// G2-3: 노트북을 다시 만들어도 커밋한 것과 같은지(git이 있으면 diff로 본다)
	for (const ch of prefixes) spawnSync(py, ['-I', '-X', 'utf8', '../tools/build.py', ch], { stdio: 'ignore' });
	step('G2-3 노트북 재생성 차이 0', 'git', ['diff', '--exit-code', '--', `public/notebooks/${subject}`]);
	await stepCounted('G2-2 노트북 실행', py, ['-I', '-u', '-X', 'utf8','../tools/run_notebooks.py', 'ch', '--expect', String(prefixes.length * 2)]);
}
if (!fast) {
	const buildEnv = { ...process.env };
	// Include AI and JS to exercise cross-subject isolation in the C checks.
	if (['c', 'dsa', 'terminal-git', 'linux', 'docker', 'claude', 'netsec', 'cs', 'arch'].includes(subject)) delete buildEnv.EDU_SUBJECT;
	step('빌드', 'npm', ['run', 'build'], { env: buildEnv });
	// 이미 떠 있는 미리보기 서버가 있으면 그것을 쓴다(Astro 7은 미리보기 서버를 하나만 띄운다)
	const up = await fetch(`http://localhost:${port}/`).then(() => true, () => false);
	const server = up ? null : spawn('npx', ['astro', 'preview', '--port', port], { shell: process.platform === 'win32', stdio: 'ignore' });
	if (server) await new Promise((r) => setTimeout(r, 4000));
	step('G4-7·8, G5, G6, G7, G8-2~4, G9-8 화면 검사', 'npx', ['playwright', 'test']);
	const pdfEnv = { ...process.env };
	if (subject === 'c') pdfEnv.EDU_PDF_OUT ||= '../review/tmp/pdf/c';
	if (subject === 'dsa') pdfEnv.EDU_PDF_OUT ||= '../review/tmp/pdf/dsa';
	if (subject === 'terminal-git') pdfEnv.EDU_PDF_OUT ||= '../review/tmp/pdf/terminal-git';
	if (subject === 'claude') pdfEnv.EDU_PDF_OUT ||= '../review/tmp/pdf/claude';
	if (subject === 'linux') pdfEnv.EDU_PDF_OUT ||= '../review/tmp/pdf/linux';
	if (subject === 'docker') pdfEnv.EDU_PDF_OUT ||= '../review/tmp/pdf/docker';
	if (subject === 'netsec') pdfEnv.EDU_PDF_OUT ||= '../review/tmp/pdf/netsec';
	if (subject === 'cs') pdfEnv.EDU_PDF_OUT ||= '../review/tmp/pdf/cs';
	step('G10-1 PDF', 'node', ['scripts/print-pdf.mjs'], { env: pdfEnv });
	if (server) {
		server.kill();
		spawnSync('npx', ['astro', 'preview', 'stop'], { shell: process.platform === 'win32', stdio: 'ignore' });
	}
}

console.log('\n결과');
for (const [name, state] of results) console.log(`${state}  ${name}`);
if (results.some(([, state]) => state.startsWith('건너뜀')))
	console.log('건너뜀은 통과가 아니다. 장 완료 판정은 EDU_REQUIRE_RESOURCES=1로 돌린다');
process.exit(results.every(([, state]) => !state.startsWith('실패')) ? 0 : 1);
