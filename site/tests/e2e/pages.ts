import fs from 'node:fs';
import path from 'node:path';

// 검사할 페이지: 고정 페이지 + 웹에 올라간 장(빌드 결과에서 찾는다)
const dist = path.resolve('dist/ai');
export const chapters = fs.existsSync(dist) ? fs.readdirSync(dist).filter((d) => /^ch\d\d$/.test(d)).sort() : [];
const quizRoot = path.resolve('src/generated/quiz');
export const builtSubjects = fs.existsSync(quizRoot)
	? fs.readdirSync(quizRoot).filter((subject) => fs.existsSync(path.resolve('dist', subject, 'index.html'))).sort()
	: [];
const built = (subject: string) =>
	fs.existsSync(path.resolve('dist', subject)) ? fs.readdirSync(path.resolve('dist', subject)).filter((d) => /^ch\d\d$/.test(d)).sort() : [];
export const terminalGitChapters = built('terminal-git');
export const claudeChapters = built('claude');
export const linuxChapters = built('linux');
export const dockerChapters = built('docker');
export const netsecChapters = built('netsec');
export const csChapters = built('cs');
export const archChapters = built('arch');
export const publicStudyPaths = builtSubjects.flatMap((subject) => [
	`/${subject}/`,
	...fs.readdirSync(path.resolve('dist', subject)).filter((ch) => /^ch\d\d$/.test(ch)).map((ch) => `/${subject}/${ch}/`),
]);
// 오늘의 학습(매일 자료가 더해진다)
export const dailyPaths = ['/daily/', '/daily/algorithm/', '/daily/news/', '/daily/toeic/', '/daily/jobs/', '/daily/arca/'];
// 용어집(과목과 따로 두는 참고 페이지)
export const glossaryPaths = ['/glossary/design/'];
export const pages = ['/', '/review/', '/settings/', '/offline/', '/privacy/', ...dailyPaths, ...glossaryPaths, ...publicStudyPaths];
// 페이지가 많아 한 검사가 제한 시간을 넘지 않게 묶음으로 나눈다(묶음끼리는 동시에 돈다)
export const pageGroups = Array.from({ length: Math.ceil(pages.length / 25) }, (_, i) => pages.slice(i * 25, (i + 1) * 25));
export const widths = [360, 390, 768, 1440];

export function quizIds(ch: string, subject = 'ai'): string[] {
	const f = path.resolve(`src/generated/quiz/${subject}/${ch}.json`);
	return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')).map((q: { id: string }) => subject === 'ai' ? q.id : `${subject}:${q.id}`) : [];
}
