// 전체 검사(docs/02_품질기준.md). 미리보기 서버가 필요한 e2e·PDF는 이 스크립트가 띄우고 끈다.
//   npm run check            모든 자동 게이트
//   npm run check -- --fast  원고·퀴즈·단위 검사만(빌드·브라우저 제외)
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';

const fast = process.argv.includes('--fast');
const py = process.platform === 'win32' ? 'python' : 'python3';
const chapters = fs
	.readdirSync('../content/ai')
	.filter((f) => /^ch\d\d_.*\.md$/.test(f) && fs.readFileSync(`../content/ai/${f}`, 'utf8').startsWith('---'));
const results = [];

function step(name, cmd, args, opts = {}) {
	process.stdout.write(`\n▶ ${name}\n`);
	const r = spawnSync(cmd, args, { stdio: 'inherit', shell: process.platform === 'win32', ...opts });
	results.push([name, r.status === 0]);
	return r.status === 0;
}

for (const f of chapters) step(`G2-1 원고 코드 ${f.slice(0, 4)}`, py, ['-I', '-X', 'utf8', '../tools/check_snippets.py', `../content/ai/${f}`]);
step('G1-2 용어 표기', py, ['-I', '-X', 'utf8', '../tools/check_terms.py']);
step('G4-1~4 퀴즈', py, ['-I', '-X', 'utf8', '../tools/check_quiz.py']);
step('G9-2·그림 계산 단위 시험', 'npx', ['vitest', 'run']);

if (!fast) {
	const prefixes = chapters.map((f) => f.slice(0, 4));
	// G2-3: 노트북을 다시 만들어도 커밋한 것과 같은지(git이 있으면 diff로 본다)
	for (const ch of prefixes) spawnSync(py, ['-I', '-X', 'utf8', '../tools/build.py', ch], { stdio: 'ignore' });
	step('G2-3 노트북 재생성 차이 0', 'git', ['diff', '--exit-code', '--', 'public/notebooks']);
	step('G2-2 노트북 실행', py, ['-I', '-X', 'utf8', '../tools/run_notebooks.py', 'ch', '--expect', String(prefixes.length * 2)]);
	step('빌드', 'npm', ['run', 'build']);
	// 이미 떠 있는 미리보기 서버가 있으면 그것을 쓴다(Astro 7은 미리보기 서버를 하나만 띄운다)
	const up = await fetch('http://127.0.0.1:4321/').then(() => true, () => false);
	const server = up ? null : spawn('npx', ['astro', 'preview', '--port', '4321', '--host', '127.0.0.1'], { shell: process.platform === 'win32', stdio: 'ignore' });
	if (server) await new Promise((r) => setTimeout(r, 4000));
	step('G4-7·8, G5, G6, G7, G8-2~4, G9-8 화면 검사', 'npx', ['playwright', 'test']);
	step('G10-1 PDF', 'node', ['scripts/print-pdf.mjs']);
	if (server) {
		server.kill();
		spawnSync('npx', ['astro', 'preview', 'stop'], { shell: process.platform === 'win32', stdio: 'ignore' });
	}
}

console.log('\n결과');
for (const [name, ok] of results) console.log(`${ok ? '통과' : '실패'}  ${name}`);
process.exit(results.every(([, ok]) => ok) ? 0 : 1);
