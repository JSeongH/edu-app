// sync-content가 만든 퀴즈 JSON(src/generated/quiz)을 읽고 채점한다.
export interface Question {
	id: string;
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

const files = import.meta.glob<{ default: Question[] }>('../generated/quiz/*.json', { eager: true });

export const questionsByChapter: Record<string, Question[]> = Object.fromEntries(
	Object.entries(files).map(([p, m]) => [p.match(/(ch\d\d)\.json$/)![1], m.default]),
);

export const allQuestions: Question[] = Object.values(questionsByChapter).flat();

export function findQuestion(id: string): Question {
	const q = allQuestions.find((x) => x.id === id);
	if (!q) throw new Error(`퀴즈 문항 ${id}가 없다`);
	return q;
}

export const currentRevs = () => new Map(allQuestions.map((q) => [q.id, q.rev]));

// 빈칸: 앞뒤 공백, 대소문자, 따옴표 종류만 같게 본다
export function normalizeBlank(s: string): string {
	return s.trim().toLowerCase().replace(/[‘’`]/g, "'").replace(/[“”]/g, '"');
}

export function isCorrect(q: Question, given: number | boolean | string): boolean {
	if (q.type === 'blank') return (q.answer as string[]).some((a) => normalizeBlank(a) === normalizeBlank(String(given)));
	return q.answer === given;
}

export function answerLabel(q: Question): string {
	if (q.type === 'ox') return q.answer ? 'O (참)' : 'X (거짓)';
	if (q.type === 'blank') return (q.answer as string[])[0];
	return `${(q.answer as number) + 1}번`;
}
