import fs from 'node:fs';
import path from 'node:path';

// 검사할 페이지: 고정 페이지 + 웹에 올라간 장(빌드 결과에서 찾는다)
const dist = path.resolve('dist/ai');
export const chapters = fs.existsSync(dist) ? fs.readdirSync(dist).filter((d) => /^ch\d\d$/.test(d)).sort() : [];
const quizRoot = path.resolve('src/generated/quiz');
export const builtSubjects = fs.existsSync(quizRoot)
	? fs.readdirSync(quizRoot).filter((subject) => fs.existsSync(path.resolve('dist', subject, 'index.html'))).sort()
	: [];
export const terminalGitChapters = fs.existsSync(path.resolve('dist/terminal-git'))
	? fs.readdirSync(path.resolve('dist/terminal-git')).filter((d) => /^ch\d\d$/.test(d)).sort()
	: [];
export const claudeChapters = fs.existsSync(path.resolve('dist/claude'))
	? fs.readdirSync(path.resolve('dist/claude')).filter((d) => /^ch\d\d$/.test(d)).sort()
	: [];
export const pages = [
	'/', '/ai/', '/review/', '/settings/', '/offline/', '/privacy/',
	...chapters.map((c) => `/ai/${c}/`),
	'/terminal-git/',
	...terminalGitChapters.map((c) => `/terminal-git/${c}/`),
	...(claudeChapters.length ? ['/claude/'] : []),
	...claudeChapters.map((c) => `/claude/${c}/`),
];
export const publicStudyPaths = builtSubjects.flatMap((subject) => [
	`/${subject}/`,
	...fs.readdirSync(path.resolve('dist', subject)).filter((ch) => /^ch\d\d$/.test(ch)).map((ch) => `/${subject}/${ch}/`),
]);
export const widths = [360, 390, 768, 1440];

export function quizIds(ch: string, subject = 'ai'): string[] {
	const f = path.resolve(`src/generated/quiz/${subject}/${ch}.json`);
	return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')).map((q: { id: string }) => subject === 'ai' ? q.id : `${subject}:${q.id}`) : [];
}
