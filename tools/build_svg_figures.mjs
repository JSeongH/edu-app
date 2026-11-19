// 사용법: EDU_SUBJECT=js node tools/build_svg_figures.mjs [이름 …] [--check] [--src <원본 폴더> --out <내보낼 폴더>]
//   손으로 쓴 SVG 원본 figures/<과목>/{이름}.svg(라이트 색) 하나에서 site/public/figures/<과목>/{이름}.{light,dark}.svg 두 벌을 만든다.
//   --check는 쓰지 않고 지금 두 벌이 원본과 맞는지만 본다(tools/check_figures.py가 부른다). 종료 코드: 문제 없으면 0, 있으면 1.
//
// 색 규칙: 원본에는 아래 PALETTE의 라이트 색(#소문자 6자리)과 none·transparent만 쓴다. 다크 벌은 색을 짝 맞춰 바꾼 것이다.
// 팔레트는 AI 그림(figures/ai/figures.py THEMES·FILLS)과 같은 값이라 두 과목 그림의 색이 같다(selftest_js_tools.mjs가 대조).
// 글자는 <text>로 두고(검색·확대), font-family에 시스템 글꼴 폴백을 적는다. <script>·바깥 주소(http) 참조는 거부한다.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { REPO, parseArgs, subjectFromEnv, readText, die } from './js_common.mjs';

// 라이트 → 다크
export const PALETTE = {
	'#1f2d3a': '#e2e8f0', // INK 글자·선
	'#2b6cb0': '#63b3ed', // BLUE
	'#c53030': '#fc8181', // RED
	'#2f855a': '#68d391', // GREEN
	'#718096': '#a0aec0', // MUTED
	'#e2e8f0': '#2d3748', // GRAY 격자·옅은 선
	'#bee3f8': '#1e3a5f', // 칸 채우기 blue
	'#c6f6d5': '#1c4532', // green
	'#fefcbf': '#4a4220', // yellow
	'#fed7d7': '#5a2626', // red
	'#f7fafc': '#232a35', // faint
	'#ffffff': '#17181c', // edge(배경색)
};
const NAMED_OK = new Set(['none', 'transparent']);
// 색이 들어가는 속성(속성 값 또는 style 안의 선언)
const COLOR_PROP = /\b(fill|stroke|stop-color|flood-color|lighting-color|color)\s*(=\s*["']|:\s*)([^"';>]+)/gi;

// 원본 글 → 문제 목록(비면 통과)
export function lint(svg) {
	const errs = [];
	if (!/<svg\b[^>]*\bviewBox=/.test(svg)) errs.push('<svg>에 viewBox가 없다');
	if (/<script\b/i.test(svg)) errs.push('<script>는 쓰지 않는다');
	if (/\bhref\s*=\s*["']\s*(https?:)?\/\//i.test(svg) || /url\(\s*["']?(https?:)?\/\//i.test(svg)) errs.push('바깥 주소 참조는 쓰지 않는다');
	for (const m of svg.matchAll(COLOR_PROP)) {
		const v = m[3].trim();
		if (NAMED_OK.has(v.toLowerCase()) || /^url\(#/.test(v)) continue;
		if (!Object.hasOwn(PALETTE, v)) errs.push(`팔레트 밖 색 ${m[1]}=${JSON.stringify(v)} (라이트 팔레트의 #소문자 6자리만)`);
	}
	for (const m of svg.matchAll(/#[0-9a-fA-F]{3,8}\b/g)) if (!Object.hasOwn(PALETTE, m[0])) errs.push(`팔레트 밖 색 ${m[0]}`);
	return [...new Set(errs)];
}

export function toDark(svg) {
	return svg.replace(/#[0-9a-f]{6}\b/g, (c) => PALETTE[c] ?? c);
}

function main() {
	const { opts, rest } = parseArgs(process.argv.slice(2), ['--src', '--out', '--content-root'], ['--check']);
	let src, out;
	if (opts['--src'] && opts['--out']) {
		src = path.resolve(opts['--src']);
		out = path.resolve(opts['--out']);
	} else {
		if (opts['--src'] || opts['--out']) die('[인자 오류] --src와 --out은 함께 준다');
		const subject = subjectFromEnv(path.resolve(opts['--content-root'] ?? path.join(REPO, 'content')));
		src = path.join(REPO, 'figures', subject);
		out = path.join(REPO, 'site', 'public', 'figures', subject);
	}
	const names = fs.existsSync(src)
		? fs.readdirSync(src).filter((f) => f.endsWith('.svg')).map((f) => f.slice(0, -4)).filter((n) => !rest.length || rest.includes(n)).sort()
		: [];
	let bad = 0;
	for (const n of rest) if (!names.includes(n)) (bad++, console.log(`[없음] ${path.join(src, n + '.svg')}`));
	for (const name of names) {
		const svg = readText(path.join(src, `${name}.svg`));
		const errs = lint(svg);
		if (errs.length) {
			bad++;
			console.log(`[형식 오류] ${name}.svg: ${errs.join(' / ')}`);
			continue;
		}
		const want = { light: svg, dark: toDark(svg) };
		for (const [theme, body] of Object.entries(want)) {
			const f = path.join(out, `${name}.${theme}.svg`);
			if (opts['--check']) {
				if (!fs.existsSync(f) || readText(f) !== body) {
					bad++;
					console.log(`[다시 만들어야 함] ${path.relative(REPO, f)}가 원본과 다르다(node tools/build_svg_figures.mjs로 다시 만든다)`);
				}
			} else {
				fs.mkdirSync(out, { recursive: true });
				fs.writeFileSync(f, body);
			}
		}
		if (!opts['--check']) console.log(`[만듦] ${name}.svg → ${name}.{light,dark}.svg`);
	}
	console.log(`SVG 원본 ${names.length}개, 문제 ${bad}건` + (opts['--check'] ? ' (확인만)' : ''));
	return bad ? 1 : 0;
}

// selftest가 PALETTE·lint를 불러 쓸 수 있게, 직접 실행할 때만 main을 돈다
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) process.exit(main());
