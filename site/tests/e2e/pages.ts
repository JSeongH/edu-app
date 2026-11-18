import fs from 'node:fs';
import path from 'node:path';

// 검사할 페이지: 고정 페이지 + 웹에 올라간 장(빌드 결과에서 찾는다)
const dist = path.resolve('dist/ai');
export const chapters = fs.existsSync(dist) ? fs.readdirSync(dist).filter((d) => /^ch\d\d$/.test(d)).sort() : [];
export const pages = ['/', '/ai/', '/review/', '/settings/', '/offline/', '/privacy/', ...chapters.map((c) => `/ai/${c}/`)];
export const widths = [360, 390, 768, 1440];

export function quizIds(ch: string): string[] {
	const f = path.resolve(`src/generated/quiz/ai/${ch}.json`);
	return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')).map((q: { id: string }) => q.id) : [];
}
