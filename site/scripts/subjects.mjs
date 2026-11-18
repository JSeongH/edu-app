// 과목 목록과 과목 선택(J1). 사이드바(astro.config.mjs), 동기화(sync-content.mjs), 검사(check.mjs·print-pdf.mjs)가 함께 쓴다.
// 과목 = content/<id> 폴더. 폴더가 있는 과목만 사이트에 나온다.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const CONTENT_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../content');

// home: 과목 홈 주소(사이드바 첫 항목). requirements: 이 과목 실습 폴더(public/notebooks/<id>/)에 복사할 파일(저장소 기준)
export const SUBJECTS = [
	{ id: 'ai', label: 'AI 기초', home: '/ai/', requirements: 'requirements.txt' },
	{ id: 'js', label: 'JavaScript' }, // 과목 홈(/js/)은 사이트 공사(J3)에서 만든다
];

const NAME = /^[a-z][a-z0-9_-]*$/;

export function hasSubject(id) {
	try {
		return fs.statSync(path.join(CONTENT_ROOT, id)).isDirectory();
	} catch {
		return false;
	}
}

function fail(msg) {
	console.error(msg);
	process.exit(1);
}

function checked(id) {
	if (!NAME.test(id)) fail(`[과목 오류] EDU_SUBJECT=${JSON.stringify(id)}: 과목 이름은 영문 소문자·숫자·-·_만 쓴다`);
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
