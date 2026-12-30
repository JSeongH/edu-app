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

// 빈칸 채점: 뜻이 같은 표기만 같게 본다. 코드 이름·리터럴·명령은 대소문자와 안쪽 공백을 그대로 비교한다.
const plainQuotes = (s: string) => s.trim().replace(/[‘’`]/g, "'").replace(/[“”]/g, '"');
const HANGUL = /[가-힣]/;

// AI·JS: 용어(허용 답에 한글이 있다: 에피소드/episode)와 수(1e-2, 2GB)만 대소문자를 접는다. None, JSON.parse 같은 코드는 접지 않는다.
const foldsCase = (answers: string[]) => answers.some((a) => HANGUL.test(a) || /^[-−.]?\d/.test(a));

// 자료구조: 제곱 표기(²)를 같게 본다. 빅오 식과 한글 용어는 띄어쓰기를 무시하고,
// 코드는 연산자 둘레의 공백만 지운다(low==high는 맞고 N U L L은 틀리다).
function normalizeDsa(s: string, loose: boolean): string {
	const text = s.trim().replace(/²/g, '^2');
	if (loose) return text.replace(/\s+/g, '');
	return text.replace(/\s+/g, ' ').replace(/ (?=[^\p{L}\p{N}_])|(?<=[^\p{L}\p{N}_]) /gu, '');
}

// 터미널·Linux·Docker: 따옴표 밖의 이어진 공백과 파이프 둘레의 공백은 셸에서 뜻이 같다. 따옴표 안은 그대로 둔다.
const normalizeCommand = (s: string) =>
	plainQuotes(s).replace(/"[^"]*"|'[^']*'|\s*\|+\s*|\s+/g, (m) => (/^["']/.test(m) ? m : m.includes('|') ? ` ${m.trim()} ` : ' '));

// Dockerfile의 exec 형식(CMD ["a", "b"])은 JSON 배열이라 원소와 순서로 비교한다.
function normalizeDocker(s: string): string {
	const exec = /^(\S+)\s+(\[[^]*\])$/.exec(plainQuotes(s));
	if (exec) {
		try {
			return `${exec[1]} ${JSON.stringify(JSON.parse(exec[2]))}`;
		} catch {
			// JSON이 아니면 셸 명령처럼 비교한다
		}
	}
	return normalizeCommand(s);
}

function blankNormalizer(subject: string, answers: string[]): (s: string) => string {
	switch (subject) {
		case 'dsa': {
			const loose = answers.some((a) => HANGUL.test(a) || /^O\(/.test(a));
			return (s) => normalizeDsa(s, loose);
		}
		case 'docker':
			return normalizeDocker;
		case 'terminal-git':
		case 'linux':
			return normalizeCommand;
		case 'c':
		case 'claude':
			return plainQuotes;
		default:
			return foldsCase(answers) ? (s) => plainQuotes(s).toLowerCase() : plainQuotes;
	}
}

export function isCorrect(q: Question, given: number | boolean | string): boolean {
	if (q.type === 'blank') {
		const answers = q.answer as string[];
		const normalize = blankNormalizer(q.subject, answers);
		return answers.some((answer) => normalize(answer) === normalize(String(given)));
	}
	return q.answer === given;
}

export function answerLabel(q: Question): string {
	if (q.type === 'ox') return q.answer ? 'O (참)' : 'X (거짓)';
	if (q.type === 'blank') return (q.answer as string[])[0];
	return `${(q.answer as number) + 1}번`;
}
