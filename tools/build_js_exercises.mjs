// 사용법: EDU_SUBJECT=js node tools/build_js_exercises.mjs [ch06 …] [--src <원본 폴더> --out <내보낼 폴더>]
//   exercises/<과목>/chNN/문제NN.(mjs|js|html) 원본 한 벌에서 site/public/exercises/<과목>/{문제,해설}/chNN_NN.<확장자>를 만든다.
//   --src·--out을 둘 다 주면 과목 폴더를 보지 않는다. 같은 원본이면 몇 번을 만들어도 같은 파일이 나온다.
//
// 원본 형식: 공통 코드 사이에 구간 표지(줄 전체, html이면 <!-- … -->로 써도 된다)를 둔다.
//   // === 문제 ===   여기부터 문제본에만 들어간다. 빈칸 자리는 /* TODO */ (구간마다 하나 이상)
//   // === 해설 ===   여기부터 해설본에만 들어간다(채운 완성 코드. TODO 없음)
//   // === 끝 ===     공통 코드로 돌아온다
// 파일마다 check(이름, 실제, 기대) 호출이 하나 이상 있어야 한다. check 도구(js_common.mjs CHECK_HELPER)는 이 빌드가 넣는다:
// .js·.mjs는 파일 끝에 붙이고(줄 번호 유지), .html은 <head> 바로 뒤(없으면 맨 앞)에 <script>로 넣는다.
import fs from 'node:fs';
import path from 'node:path';
import { REPO, parseArgs, subjectFromEnv, readText, die, CHECK_HELPER } from './js_common.mjs';

const { opts, rest } = parseArgs(process.argv.slice(2), ['--src', '--out', '--content-root']);
let src, out;
if (opts['--src'] && opts['--out']) {
	src = path.resolve(opts['--src']);
	out = path.resolve(opts['--out']);
} else {
	if (opts['--src'] || opts['--out']) die('[인자 오류] --src와 --out은 함께 준다');
	const subject = subjectFromEnv(path.resolve(opts['--content-root'] ?? path.join(REPO, 'content')));
	src = path.join(REPO, 'exercises', subject);
	out = path.join(REPO, 'site', 'public', 'exercises', subject);
}

const MARKER = /^\s*(?:\/\/|<!--)\s*===\s*(문제|해설|끝)\s*===\s*(?:-->)?\s*$/;
const SOURCE = /^문제(\d+)\.(mjs|js|html)$/;

// 원본 글 → { problem, solution } 또는 Error
function split(text, name) {
	const lines = text.split('\n');
	const prob = [];
	const sol = [];
	let mode = 'common';
	let region = null; // { line, todo }
	let regions = 0;
	lines.forEach((l, i) => {
		const m = MARKER.exec(l);
		if (m) {
			const want = { common: '문제', 문제: '해설', 해설: '끝' }[mode];
			if (m[1] !== want) throw new Error(`${name}:${i + 1}: "${m[1]}" 표지 자리가 아니다(지금 기대: ${want})`);
			if (m[1] === '해설' && !region.todo) throw new Error(`${name}:${region.line}: 문제 구간에 /* TODO */가 없다`);
			if (m[1] === '문제') region = { line: i + 1, todo: false };
			if (m[1] === '끝') regions++;
			mode = m[1] === '끝' ? 'common' : m[1];
			return;
		}
		if (l.includes('/* TODO */')) {
			if (mode === '문제') region.todo = true;
			else throw new Error(`${name}:${i + 1}: /* TODO */는 문제 구간에만 쓴다`);
		}
		if (mode !== '해설') prob.push(l);
		if (mode !== '문제') sol.push(l);
	});
	if (mode !== 'common') throw new Error(`${name}: 구간이 "// === 끝 ===" 으로 닫히지 않았다`);
	if (!regions) throw new Error(`${name}: 문제·해설 구간이 하나도 없다`);
	if (!/\bcheck\s*\(/.test(text)) throw new Error(`${name}: check(…) 점검 호출이 없다`);
	return { problem: prob.join('\n'), solution: sol.join('\n') };
}

function withHelper(code, ext) {
	code = code.replace(/\s+$/, '') + '\n';
	if (ext !== 'html') return `${code}\n${CHECK_HELPER}`;
	const tag = `<script>\n${CHECK_HELPER}</script>\n`;
	const m = /<head[^>]*>\n?/i.exec(code);
	return m ? code.slice(0, m.index + m[0].length) + tag + code.slice(m.index + m[0].length) : tag + code;
}

function main() {
	if (!fs.existsSync(src)) {
		console.log(`[알림] 실습 원본 폴더가 없다: ${src} (만들 것 없음)`);
		return 0;
	}
	const chapters = fs.readdirSync(src).filter((d) => /^ch\d\d$/.test(d) && (!rest.length || rest.some((p) => d.startsWith(p)))).sort();
	let made = 0;
	let errors = 0;
	for (const ch of chapters) {
		for (const f of fs.readdirSync(path.join(src, ch)).sort()) {
			const m = SOURCE.exec(f);
			if (!m) {
				console.log(`[무시] ${ch}/${f}: 원본 이름은 문제NN.(mjs|js|html)`);
				continue;
			}
			try {
				const { problem, solution } = split(readText(path.join(src, ch, f)), `${ch}/${f}`);
				const target = `${ch}_${m[1].padStart(2, '0')}.${m[2]}`;
				for (const [dir, code] of [['문제', problem], ['해설', solution]]) {
					fs.mkdirSync(path.join(out, dir), { recursive: true });
					fs.writeFileSync(path.join(out, dir, target), withHelper(code, m[2]));
				}
				made++;
				console.log(`[만듦] ${ch}/${f} → {문제,해설}/${target}`);
			} catch (e) {
				errors++;
				console.log(`[형식 오류] ${e.message}`);
			}
		}
	}
	console.log(`문제 ${made}개 만듦, 형식 오류 ${errors}개`);
	return errors ? 1 : 0;
}

process.exit(main());
