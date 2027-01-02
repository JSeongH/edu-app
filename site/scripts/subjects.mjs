// 과목 목록과 과목 선택(J1). 사이드바(astro.config.mjs), 동기화(sync-content.mjs), 검사(check.mjs·print-pdf.mjs)가 함께 쓴다.
// 과목 = content/<id> 폴더. 폴더가 있는 과목만 사이트에 나온다.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const CONTENT_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../content');

// 과목 홈은 모두 /<id>/다(J3). ai는 손으로 쓴 src/content/docs/ai.mdx, 나머지는 sync-content가 만든다.
// requirements: 이 과목 실습 폴더(public/notebooks/<id>/)에 복사할 파일(저장소 기준)
// lang: 원고 코드 언어(웹 코드 라벨·검사 도구가 고른다). tools/check_quiz.py의 LANG 표와 같게 둔다.
export const SUBJECTS = [
	{ id: 'ai', label: 'AI 기초', requirements: 'requirements.txt', lang: 'python' },
	{ id: 'js', label: 'JavaScript', lang: 'js' },
	{ id: 'c', label: 'C 언어', lang: 'c' },
	{ id: 'dsa', label: '자료구조와 알고리즘', lang: 'c' },
	{ id: 'terminal-git', label: '터미널과 Git', lang: 'bash' },
	{ id: 'linux', label: 'Linux 서버 기초', lang: 'bash' },
	{ id: 'docker', label: 'Docker', lang: 'bash' },
	{ id: 'claude', label: 'Claude 잘 쓰기', lang: 'bash' },
	{ id: 'netsec', label: '네트워크 보안', lang: 'python' },
	{ id: 'cs', label: '컴퓨터 공학', lang: 'python' },
	{ id: 'arch', label: '소프트웨어 아키텍처', lang: 'python' },
];

// 과목 이름표. 목록에 없는 과목(EDU_SUBJECT로만 켠 시험 과목 등)은 id를 그대로 쓴다.
export function subjectLabel(id) {
	return SUBJECTS.find((s) => s.id === id)?.label ?? id;
}

// 과목 언어. 목록에 없는 시험 과목은 js(ai 다음 과목들의 규칙)
export function subjectLang(id) {
	return SUBJECTS.find((s) => s.id === id)?.lang ?? 'js';
}

// 과목 이름은 기록 키 접두가 되므로 서버 형식 검사(0004_subject_keys.sql)·src/lib/subject.ts와 같게 16자까지
const NAME = /^[a-z][a-z0-9_-]{0,15}$/;

export function hasSubject(id) {
	try {
		return fs.statSync(path.join(CONTENT_ROOT, id)).isDirectory();
	} catch {
		return false;
	}
}

// 웹에 올리는 장(ch04, …). 프런트매터가 있는(웹 변환을 마친) 원고만 센다.
export function publishedFiles(id) {
	const dir = path.join(CONTENT_ROOT, id);
	return fs.readdirSync(dir).filter((f) => /^ch\d\d_.*\.md$/.test(f) && fs.readFileSync(path.join(dir, f), 'utf8').startsWith('---'));
}
export function publishedChapters(id) {
	return publishedFiles(id).map((f) => f.slice(0, 4)).sort();
}

function fail(msg) {
	console.error(msg);
	process.exit(1);
}

function checked(id) {
	if (!NAME.test(id)) fail(`[과목 오류] EDU_SUBJECT=${JSON.stringify(id)}: 과목 이름은 영문 소문자로 시작하고 소문자·숫자·-·_로 16자까지 쓴다`);
	if (!hasSubject(id)) fail(`[과목 없음] EDU_SUBJECT=${id}: content/${id} 폴더가 없다`);
	return id;
}

// 검사 도구용 과목 하나: EDU_SUBJECT(기본 ai). 이름이 이상하거나 content/<과목>이 없으면 메시지를 내고 종료 1.
export function subjectFromEnv(env = process.env) {
	return checked(env.EDU_SUBJECT || 'ai');
}

// 동기화용 과목 목록. EDU_SUBJECT="ai,js"처럼 쉼표로 여럿을 줄 수 있고, 준 과목은 모두 있어야 한다(없으면 종료 1).
// 주지 않으면 SUBJECTS 중 content/<id>가 있는 과목만 고르고, 없는 과목은 skipped로 돌려준다.
export function subjectsFromEnv(env = process.env) {
	if (!env.EDU_SUBJECT) {
		const ids = SUBJECTS.map((s) => s.id);
		return { ids: ids.filter(hasSubject), skipped: ids.filter((id) => !hasSubject(id)) };
	}
	const ids = [...new Set(env.EDU_SUBJECT.split(',').map((s) => s.trim()).filter(Boolean))];
	if (!ids.length) fail(`[과목 오류] EDU_SUBJECT=${JSON.stringify(env.EDU_SUBJECT)}: 과목이 없다`);
	return { ids: ids.map(checked), skipped: [] };
}
