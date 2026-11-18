// JS 과목 검사 도구(check_js_snippets·run_js_dom·build_js_exercises·run_js_exercises)가 함께 쓰는 부품. 직접 실행하지 않는다.
// 과목 규칙은 site/scripts/subjects.mjs(J1)와 같다. 다만 시험용으로 content 루트를 --content-root로 바꿀 수 있다.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

export const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const TIMEOUT_MS = 10_000; // 블록(파일)당 시간 제한
const NAME = /^[a-z][a-z0-9_-]*$/;

// ── 인자 ──
// 옵션 이름 목록을 받아 { opts, rest }. 값 없는 옵션은 flags에 둔다.
export function parseArgs(argv, valued = [], flags = []) {
	const opts = {};
	const rest = [];
	for (let i = 0; i < argv.length; i++) {
		const a = argv[i];
		if (valued.includes(a)) {
			if (i + 1 >= argv.length) die(`[인자 오류] ${a} 뒤에 값이 없다`);
			opts[a] = argv[++i];
		} else if (flags.includes(a)) opts[a] = true;
		else if (a.startsWith('--')) die(`[인자 오류] 모르는 옵션: ${a}`);
		else rest.push(a);
	}
	return { opts, rest };
}

export function die(msg) {
	console.error(msg);
	process.exit(1);
}

// ── 과목(J1과 같은 메시지). JS 도구라서 기본값은 js ──
export function subjectFromEnv(contentRoot, env = process.env) {
	const id = env.EDU_SUBJECT || 'js';
	if (!NAME.test(id)) die(`[과목 오류] EDU_SUBJECT=${JSON.stringify(id)}: 과목 이름은 영문 소문자·숫자·-·_만 쓴다`);
	let ok = false;
	try {
		ok = fs.statSync(path.join(contentRoot, id)).isDirectory();
	} catch {}
	if (!ok) die(`[과목 없음] EDU_SUBJECT=${id}: content/${id} 폴더가 없다`);
	return id;
}

// 원고 목록: 인자가 .md면 그 파일, 아니면 이름 앞부분(예: ch03). 인자가 없으면 과목 폴더의 chNN_*.md 전부.
export function chapterFiles(subjectDir, rest) {
	const files = rest.filter((a) => a.endsWith('.md')).map((a) => path.resolve(a));
	const prefixes = rest.filter((a) => !a.endsWith('.md'));
	if (files.length && !prefixes.length) return files;
	const all = fs
		.readdirSync(subjectDir)
		.filter((f) => /^ch\d\d_.*\.md$/.test(f))
		.sort()
		.map((f) => path.join(subjectDir, f));
	const picked = prefixes.length ? all.filter((f) => prefixes.some((p) => path.basename(f).startsWith(p))) : all;
	return [...files, ...picked];
}

// ── 원고 읽기 ──
export function readText(file) {
	return fs.readFileSync(file, 'utf8').replace(/^﻿/, '').replace(/\r\n?/g, '\n');
}

// 코드 펜스 블록: { info, body, line(여는 펜스의 원고 줄 번호, 1부터) }
export function parseBlocks(text) {
	const lines = text.split('\n');
	const blocks = [];
	for (let i = 0; i < lines.length; i++) {
		const m = /^```(.*)$/.exec(lines[i]);
		if (!m) continue;
		const start = i;
		let j = i + 1;
		while (j < lines.length && !/^```\s*$/.test(lines[j])) j++;
		if (j >= lines.length) {
			blocks.push({ info: m[1].trim(), body: lines.slice(start + 1).join('\n'), line: start + 1, unclosed: true });
			break;
		}
		blocks.push({ info: m[1].trim().replace(/\s+/g, ' '), body: lines.slice(start + 1, j).join('\n'), line: start + 1 });
		i = j;
	}
	return blocks;
}

// 출력 정규화: CRLF→LF, 줄 끝 공백 제거, 앞뒤 빈 줄 제거
export function normalizeOutput(s) {
	const lines = String(s).replace(/\r\n?/g, '\n').split('\n').map((l) => l.replace(/[ \t]+$/, ''));
	while (lines.length && lines[0] === '') lines.shift();
	while (lines.length && lines[lines.length - 1] === '') lines.pop();
	return lines.join('\n');
}

// 기대와 실제의 첫 차이. 같으면 null. { index(0부터), expected, actual }
export function firstDiff(expected, actual) {
	const e = expected.split('\n');
	const a = actual.split('\n');
	for (let i = 0; i < Math.max(e.length, a.length); i++) {
		if (e[i] !== a[i]) return { index: i, expected: e[i] ?? '(없음)', actual: a[i] ?? '(없음)' };
	}
	return null;
}

// ── 자원(check_snippets.py의 규칙을 줄인 것. JS 과목은 dataset만: EDU_DATA_DIR 아래 check 경로) ──
export function dataDir() {
	const v = process.env.EDU_DATA_DIR;
	return v ? path.resolve(v) : path.join(os.homedir(), '.cache', 'edu-app', 'data');
}

function unquote(v) {
	v = v.trim();
	if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) return v.slice(1, -1);
	return v;
}

// 프런트매터의 resources 목록. 없으면 []. 형식이 틀리면 Error(선언 오류).
// 지원 형식: resources: [a, b]  또는  resources: 다음 줄들의 "  - a"
export function chapterResources(text) {
	if (!text.startsWith('---')) return [];
	const lines = text.split('\n');
	if (lines[0] !== '---') throw new Error(`프런트매터 첫 줄은 ---만 있어야 한다: ${JSON.stringify(lines[0])}`);
	const end = lines.indexOf('---', 1);
	if (end < 0) throw new Error('프런트매터를 닫는 --- 줄이 없다');
	const fm = lines.slice(1, end);
	const k = fm.findIndex((l) => /^resources\s*:/.test(l));
	if (k < 0) return [];
	const v = fm[k].replace(/^resources\s*:/, '').trim();
	let ids;
	if (v.startsWith('[')) {
		if (!v.endsWith(']')) throw new Error(`resources 목록이 ]로 닫히지 않았다: ${v}`);
		ids = v.slice(1, -1).split(',').map(unquote).filter((s) => s !== '');
	} else if (v === '') {
		ids = [];
		for (const l of fm.slice(k + 1)) {
			const m = /^\s+-\s*(.*)$/.exec(l);
			if (!m) break;
			ids.push(unquote(m[1]));
		}
	} else throw new Error(`resources는 목록이어야 한다: ${v}`);
	if (!ids.length || ids.some((i) => !i)) throw new Error(`resources는 비지 않은 문자열 목록이어야 한다: ${v || '(빈 목록)'}`);
	return ids;
}

function safeRel(v) {
	return (
		typeof v === 'string' && v !== '' && !v.includes('\\') && !v.startsWith('/') && !/^[A-Za-z]:/.test(v) &&
		!path.isAbsolute(v) && v.split('/').every((s) => s !== '' && s !== '..')
	);
}

// 선언 파일(resources.yaml)의 "- id: x / kind: dataset / check: 경로" 항목들. 다른 키는 읽고 버린다.
function readDecl(file) {
	const items = [];
	let cur = null;
	for (const raw of readText(file).split('\n')) {
		if (/^\s*(#|$)/.test(raw)) continue;
		const m = /^(\s*)(-\s+)?([A-Za-z_][\w-]*)\s*:\s*(.*)$/.exec(raw);
		if (!m) throw new Error(`해석할 수 없는 줄: ${raw}`);
		if (m[2]) items.push((cur = {}));
		else if (!cur) throw new Error(`항목(- id: …) 밖의 줄: ${raw}`);
		cur[m[3]] = unquote(m[4]);
	}
	return items;
}

// { missing: [...], errors: [...] }
export function missingResources(ids, declPath) {
	if (!ids.length) return { missing: [], errors: [] };
	if (!fs.existsSync(declPath)) return { missing: [...ids], errors: [`자원 선언 파일이 없다: ${declPath}`] };
	let items;
	try {
		items = readDecl(declPath);
	} catch (e) {
		return { missing: [...ids], errors: [`자원 선언 파일 해석 실패: ${e.message}`] };
	}
	const decl = new Map();
	const errors = [];
	for (const r of items) {
		let err = null;
		if (!r.id) err = `id가 없다: ${JSON.stringify(r)}`;
		else if (r.kind !== 'dataset') err = `${r.id}: JS 과목 도구는 kind: dataset만 안다: ${JSON.stringify(r.kind)}`;
		else if (!safeRel(r.check)) err = `${r.id}: check는 안전한 상대 경로여야 한다: ${JSON.stringify(r.check)}`;
		else if (decl.has(r.id)) err = `id 중복: ${r.id}`;
		if (err) errors.push(`잘못된 자원 선언: ${err}`);
		else decl.set(r.id, r);
	}
	const missing = [];
	for (const id of ids) {
		if (!decl.has(id)) {
			errors.push(`선언되지 않은 자원 id: ${id}`);
			missing.push(id);
		} else if (!fs.existsSync(path.join(dataDir(), decl.get(id).check))) missing.push(id);
	}
	return { missing, errors };
}

// 장 하나의 자원 판정. 건너뛰어야 하면 { skip: true, declError } 와 함께 메시지를 찍는다.
export function resourceGate(file, text, declPath) {
	let r;
	try {
		r = missingResources(chapterResources(text), declPath);
	} catch (e) {
		r = { missing: [], errors: [`${path.basename(file)}: ${e.message}`] };
	}
	if (!r.missing.length && !r.errors.length) return { skip: false, declError: false };
	for (const e of r.errors) console.log(`[자원 선언 오류] ${e}`);
	console.log(`[건너뜀] ${path.basename(file)}: ` + (r.missing.length ? `없는 자원 ${r.missing.join(', ')}` : '자원 선언 오류'));
	return { skip: true, declError: r.errors.length > 0 };
}

export function requireResources(opts) {
	return Boolean(opts['--require-resources']) || process.env.EDU_REQUIRE_RESOURCES === '1';
}

// ── 요약(check_snippets.py와 같은 줄. site/scripts/skip-count.mjs가 읽는다) ──
export function report({ found, ran, skipped, passed, failed }, require, note = '자원 없음') {
	if (found !== ran + skipped || ran !== passed + failed) throw new Error(`요약 항등식 오류 ${[found, ran, skipped, passed, failed]}`);
	console.log(`발견 ${found} · 실행 ${ran} · 건너뜀 ${skipped} · 통과 ${passed} · 실패 ${failed}`);
	if (skipped) console.log(`!!! 건너뜀 ${skipped}개는 통과가 아니다(${note})` + (require ? ' — --require-resources라 실패로 본다' : ''));
	return failed || (skipped && require) ? 1 : 0;
}

// ── 임시 폴더 ──
export function makeWork(prefix) {
	return fs.realpathSync.native(fs.mkdtempSync(path.join(os.tmpdir(), prefix)));
}

export function removeTree(dir, tries = 3) {
	for (let i = 0; i <= tries; i++) {
		try {
			fs.rmSync(dir, { recursive: true, force: true });
		} catch {}
		if (!fs.existsSync(dir)) return true;
		if (i < tries) Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 500);
	}
	console.log(`[임시 폴더 남음] ${dir}`);
	console.log('[경고] 임시 폴더를 지우지 못했다(파일을 쥔 프로세스가 있을 수 있다). 검사 결과에는 영향 없음');
	return false;
}

// ── 네트워크 금지 ──
// Node 24에는 권한 모델의 네트워크 제한(--allow-net)이 없다. 그래서 두 겹으로 막는다.
// 1) 정적: fetch·http(s).get/request·WebSocket 등에 루프백이 아닌 주소 문자열을 바로 넘기면 거부
// 2) 실행: net.Socket.connect를 감싸 루프백이 아닌 호스트로의 연결을 오류로 만든다(fetch·http·https·tls·WebSocket 모두 이 길을 지난다)
const LOOPBACK = /^(localhost|127(?:\.\d{1,3}){3}|::1|\[::1\])$/i;
const CALL_URL = /\b(fetch|get|request|connect|WebSocket|EventSource)\s*\(\s*(['"`])(?:https?|wss?):\/\/([^/'"`:?#\s]+)/g;

export function externalCalls(code) {
	const hits = [];
	for (const m of code.matchAll(CALL_URL)) if (!LOOPBACK.test(m[3])) hits.push(`${m[1]}(… ${m[3]} …)`);
	return hits;
}

export const NET_GUARD = `// 검사 도구가 넣은 네트워크 차단(루프백만 허용)
import net from 'node:net';
const allow = ${LOOPBACK};
const orig = net.Socket.prototype.connect;
net.Socket.prototype.connect = function (...args) {
	let a = args[0];
	if (Array.isArray(a)) a = a[0];
	let host;
	if (a && typeof a === 'object') host = a.path ? null : (a.host ?? 'localhost');
	else if (typeof a === 'string' && Number.isNaN(Number(a))) host = null;
	else host = typeof args[1] === 'string' ? args[1] : 'localhost';
	if (host !== null && !allow.test(String(host))) throw new Error('[네트워크 금지] 외부 호스트 연결: ' + host);
	return orig.apply(this, args);
};
`;

// ── Node 격리 실행 ──
// work 폴더(임시)에 file을 두고 실행한다. 읽기는 work와 EDU_DATA_DIR, 쓰기는 work만 허용(--permission).
// 자식 프로세스·워커·애드온은 권한 모델이 막는다. 반환: { status, stdout, stderr, timedOut }
export function runNodeSandboxed(work, file, { timeout = TIMEOUT_MS, extraRead = [] } = {}) {
	const guard = path.join(work, '__edu_net_guard.mjs');
	if (!fs.existsSync(guard)) fs.writeFileSync(guard, NET_GUARD);
	const env = { ...process.env, NO_COLOR: '1', EDU_DATA_DIR: dataDir() };
	for (const k of ['NODE_OPTIONS', 'FORCE_COLOR', 'NODE_PATH']) delete env[k];
	const reads = [work, ...extraRead, dataDir()].filter((p) => fs.existsSync(p));
	const args = [
		'--permission',
		...reads.map((p) => `--allow-fs-read=${p}`),
		`--allow-fs-write=${work}`,
		'--import',
		pathToUrl(guard),
		file,
	];
	const r = spawnSync(process.execPath, args, { cwd: work, env, encoding: 'utf8', timeout, maxBuffer: 16 << 20, windowsHide: true });
	const timedOut = r.error?.code === 'ETIMEDOUT' || (r.status === null && r.signal !== null);
	return { status: r.status, stdout: r.stdout ?? '', stderr: (r.stderr ?? '') + (r.error && !timedOut ? String(r.error) : ''), timedOut };
}

// 문법만 확인(node --check). 반환: { ok, stderr }
export function checkSyntax(file) {
	const r = spawnSync(process.execPath, ['--check', file], { encoding: 'utf8', timeout: TIMEOUT_MS, windowsHide: true });
	return { ok: r.status === 0, stderr: r.stderr ?? '' };
}

function pathToUrl(p) {
	return 'file:///' + p.replace(/\\/g, '/').replace(/^\//, '');
}

// ── Playwright(사이트 쪽 설치본을 쓴다. 새로 설치하지 않는다) ──
export function loadPlaywright() {
	try {
		return createRequire(path.join(REPO, 'site', 'package.json'))('playwright');
	} catch (e) {
		die(`[Playwright 없음] site/node_modules에서 playwright를 찾지 못했다(site에서 npm install이 되어 있어야 한다): ${e.message}`);
	}
}

// 브라우저 컨텍스트 공통 설정: 화면 크기·배율·언어·시간대 고정, 바깥 요청 전부 차단
export async function newIsolatedContext(browser) {
	const ctx = await browser.newContext({
		viewport: { width: 800, height: 600 },
		deviceScaleFactor: 1,
		locale: 'ko-KR',
		timezoneId: 'Asia/Seoul',
		reducedMotion: 'reduce',
		serviceWorkers: 'block',
	});
	await ctx.route('**/*', (route) => route.abort('blockedbyclient'));
	return ctx;
}

// ── 실습 점검 도구(J4). build_js_exercises.mjs가 문제본·해설본에 넣는다 ──
// check(이름, 실제값 또는 함수, 기대값): 같으면 "통과: 이름", 다르거나 오류면 "실패: 이름 — 이유"를 console.log한다.
// 함수를 주면 불러서 그 결과(Promise면 기다린 값)를 본다. 비교는 깊은 비교(Object.is, 배열·일반 객체·Map·Set).
// 모두 function 선언이라 .js·.mjs 파일 끝에 붙여도 앞에서 부를 수 있다(학습자 코드 줄 번호가 바뀌지 않게).
export const EXERCISE_MARK = '// ── 점검 도구(자동으로 넣은 코드, 고치지 마세요) ──';
export const CHECK_HELPER = `${EXERCISE_MARK}
function __eduShow(v) {
	if (v === undefined) return 'undefined';
	if (typeof v === 'function') return '함수';
	if (v instanceof Map) return 'Map(' + __eduShow([...v]) + ')';
	if (v instanceof Set) return 'Set(' + __eduShow([...v]) + ')';
	try {
		const s = JSON.stringify(v);
		return s === undefined ? String(v) : s;
	} catch {
		return String(v);
	}
}
function __eduEq(a, b) {
	if (Object.is(a, b)) return true;
	if (typeof a !== 'object' || typeof b !== 'object' || a === null || b === null) return false;
	if (Object.getPrototypeOf(a) !== Object.getPrototypeOf(b)) return false;
	if (a instanceof Map || a instanceof Set) return __eduEq([...a], [...b]);
	const ka = Object.keys(a);
	const kb = Object.keys(b);
	return ka.length === kb.length && ka.every((k) => Object.prototype.hasOwnProperty.call(b, k) && __eduEq(a[k], b[k]));
}
async function check(name, actual, expected) {
	try {
		const v = typeof actual === 'function' ? await actual() : await actual;
		if (__eduEq(v, expected)) console.log('통과: ' + name);
		else console.log('실패: ' + name + ' — 기대 ' + __eduShow(expected) + ', 실제 ' + __eduShow(v));
	} catch (e) {
		console.log('실패: ' + name + ' — 오류 ' + (e && e.message ? e.message : String(e)));
	}
}
`;

export function shortErr(s, n = 1200) {
	s = String(s).trim();
	return s.length > n ? s.slice(0, n) + ' …' : s;
}
