// sync-content가 만든 퀴즈 JSON(src/generated/quiz/<과목>/chNN.json)을 읽고 채점한다.
// 문항 id(chNN-iNN)는 과목마다 겹치므로 기록에는 key(과목 키, src/lib/subject.ts)를 쓴다. AI 문항의 key는 id와 같다.
import { questionKey } from './subject';

export interface Question {
	id: string; // 과목 안 id(ch04-i01). 화면·인쇄에 보인다
	subject: string; // 과목(ai, js…)
	key: string; // 기록 키: ai는 id 그대로, 다른 과목은 '<과목>:<id>'
	rev: number;
	placement: 'inline' | 'end';
	section: string;
	type: 'mcq' | 'ox' | 'blank' | 'predict';
	promptHtml: string;
	code: string | null;
	choicesHtml: string[];
	answer: number | boolean | string[];
	explanationHtml: string;
	docs: string | null;
}

const files = import.meta.glob<{ default: Omit<Question, 'subject' | 'key'>[] }>('../generated/quiz/*/*.json', { eager: true });

// 과목 → 장 → 문항. 과목 이름이 키라서 일반 객체({})를 쓰면 constructor 같은 상속 속성과 부딪힌다(Map을 쓴다).
// 과목 이름은 기록 키 규칙(src/lib/subject.ts)을 따라야 한다. 어긋나면(__proto__, toString 등) 빌드가 멈춘다.
export function buildQuizIndex(entries: Record<string, { default: Omit<Question, 'subject' | 'key'>[] }>) {
	const bySubject = new Map<string, Map<string, Question[]>>();
	for (const [p, m] of Object.entries(entries)) {
		const [, subject, ch] = p.match(/quiz\/([^/]+)\/(ch\d\d)\.json$/)!;
		const qs = m.default.map((q) => ({ ...q, subject, key: questionKey(subject, q.id) }));
		if (!bySubject.has(subject)) bySubject.set(subject, new Map());
		bySubject.get(subject)!.set(ch, qs);
	}
	const all: Question[] = [...bySubject.keys()]
		.sort()
		.flatMap((s) => [...bySubject.get(s)!.keys()].sort().flatMap((ch) => bySubject.get(s)!.get(ch)!));
	return {
		all,
		chapter: (subject: string, chapter: string): Question[] => bySubject.get(subject)?.get(chapter) ?? [],
		find: (subject: string, id: string): Question => {
			const q = all.find((x) => x.subject === subject && x.id === id);
			if (!q) throw new Error(`퀴즈 문항 ${subject}/${id}가 없다`);
			return q;
		},
	};
}

const index = buildQuizIndex(files);
export const allQuestions: Question[] = index.all;
export const chapterQuestions = index.chapter;
export const findQuestion = index.find;

// 기록 키 → 현재 판(rev)
export const currentRevs = () => new Map(allQuestions.map((q) => [q.key, q.rev]));

// 빈칸: 앞뒤 공백, 대소문자, 따옴표 종류만 같게 본다
export function normalizeBlank(s: string): string {
	return s.trim().toLowerCase().replace(/[‘’`]/g, "'").replace(/[“”]/g, '"');
}

// 자료구조 빈칸: 식의 띄어쓰기와 제곱 표기(²)만 같게 본다. C 이름이 있어 대소문자는 구분한다.
const normalizeDsa = (s: string) => s.replace(/\s+/g, '').replace(/²/g, '^2');

// 터미널 빈칸: 이어진 공백은 셸에서 하나와 같으므로 하나로 본다. 명령은 대소문자를 구분한다.
const normalizeCommand = (s: string) => s.trim().replace(/\s+/g, ' ').replace(/[‘’`]/g, "'").replace(/[“”]/g, '"');

export function isCorrect(q: Question, given: number | boolean | string): boolean {
	if (q.type === 'blank') {
		const normalize = (text: string) => q.subject === 'dsa' ? normalizeDsa(text) : ['terminal-git', 'linux', 'docker'].includes(q.subject) ? normalizeCommand(text) : q.subject === 'c' || q.subject === 'claude'
			? text.trim().replace(/[‘’`]/g, "'").replace(/[“”]/g, '"')
			: normalizeBlank(text);
		return (q.answer as string[]).some((answer) => normalize(answer) === normalize(String(given)));
	}
	return q.answer === given;
}

export function answerLabel(q: Question): string {
	if (q.type === 'ox') return q.answer ? 'O (참)' : 'X (거짓)';
	if (q.type === 'blank') return (q.answer as string[])[0];
	return `${(q.answer as number) + 1}번`;
}
