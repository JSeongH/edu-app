// 과목과 기록 키(J3). 장 id(chNN)·문항 id(chNN-iNN)는 과목마다 겹치므로 기기·서버에 저장하는 키는 모두 여기서 만들고 읽는다.
// 규칙: AI 과목(처음부터 있던 과목)은 접두 없이 그대로(ch04, ch04-i01) — 이미 저장된 기기 기록·서버 행과 바이트 단위로 같다.
//       다른 과목은 "<과목>:" 접두(js:ch06, js:ch06-i01). 서버 형식 검사는 supabase/migrations/0004_subject_keys.sql.
// 이 파일은 브라우저에서도 돈다(Node 모듈을 쓰지 않는다).

export const LEGACY_SUBJECT = 'ai';

const SUBJECT = /^[a-z][a-z0-9_-]{0,15}$/;
const CHAPTER = /^ch\d\d$/;
const QUESTION = /^ch\d\d-[ie]\d\d$/;

function prefixed(subject: string, local: string): string {
	if (!SUBJECT.test(subject)) throw new Error(`과목 이름이 올바르지 않다: ${JSON.stringify(subject)}`);
	return subject === LEGACY_SUBJECT ? local : `${subject}:${local}`;
}

// 진도 키(progress.pageId, 서버 page_id). pageKey('ai', 'ch04') → 'ch04', pageKey('js', 'ch06') → 'js:ch06'
export function pageKey(subject: string, chapter: string): string {
	if (!CHAPTER.test(chapter)) throw new Error(`장 id가 올바르지 않다: ${JSON.stringify(chapter)}`);
	return prefixed(subject, chapter);
}

// 문항 키(attempt.questionId, 서버 question_id). questionKey('js', 'ch06-i01') → 'js:ch06-i01'
export function questionKey(subject: string, id: string): string {
	if (!QUESTION.test(id)) throw new Error(`문항 id가 올바르지 않다: ${JSON.stringify(id)}`);
	return prefixed(subject, id);
}

// 키 → 과목과 과목 안 id. 접두가 없으면 AI. 형식이 맞지 않으면 null('ai:' 접두도 같은 기록의 두 번째 표기라 받지 않는다).
export function parseKey(key: string): { subject: string; local: string } | null {
	const i = key.indexOf(':');
	const subject = i < 0 ? LEGACY_SUBJECT : key.slice(0, i);
	const local = i < 0 ? key : key.slice(i + 1);
	if (i >= 0 && (subject === LEGACY_SUBJECT || !SUBJECT.test(subject))) return null;
	if (!CHAPTER.test(local) && !QUESTION.test(local)) return null;
	return { subject, local };
}

// 키가 속한 과목(형식이 틀리면 null)
export function subjectOfKey(key: string): string | null {
	return parseKey(key)?.subject ?? null;
}

// 문항 키 → 그 장의 진도 키('js:ch06-i01' → 'js:ch06', 'ch04-i03' → 'ch04')
export function chapterKeyOf(questionKeyStr: string): string | null {
	const p = parseKey(questionKeyStr);
	return p ? pageKey(p.subject, p.local.slice(0, 4)) : null;
}

// 접두가 붙은 키인가(AI가 아닌 과목). 서버가 0004를 적용하기 전에는 이런 키를 거부한다.
export function isPrefixedKey(key: string): boolean {
	return key.includes(':');
}

// 주소: 과목 홈 /js/, 장 /js/ch06/
export function subjectHref(subject: string): string {
	return `/${subject}/`;
}
export function chapterHref(subject: string, chapter: string): string {
	return `/${subject}/${chapter}/`;
}

// 문서 모음(Starlight docs) 항목 id → 과목·장. 'ai/ch04' → { subject: 'ai', chapter: 'ch04' }. 장이 아니면 null.
export function chapterEntry(entryId: string): { subject: string; chapter: string } | null {
	const m = /^([a-z][a-z0-9_-]{0,15})\/(ch\d\d)$/.exec(entryId);
	return m ? { subject: m[1], chapter: m[2] } : null;
}
