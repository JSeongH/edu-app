// 인쇄용 페이지 도우미.
import type { Question } from './quiz';

export const isPrint = (url: URL) => url.pathname.startsWith('/print/');

export function answerHtml(q: Question): string {
	if (q.type === 'ox') return q.answer ? 'O (참)' : 'X (거짓)';
	if (q.type === 'blank') return (q.answer as string[]).map((a) => `<code>${a}</code>`).join(' 또는 ');
	const i = q.answer as number;
	return `${i + 1}번 ${q.choicesHtml[i].replace(/^<p>|<\/p>$/g, '')}`;
}
