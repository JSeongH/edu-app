// 장 PDF 출력과 검사(G10-1). 미리보기 서버가 떠 있어야 한다(npx astro preview).
//   node scripts/print-pdf.mjs            → ../review/tmp/pdf/chNN.pdf, chNN-print.png (EDU_PDF_OUT으로 폴더 지정)
//   과목은 EDU_SUBJECT(기본 ai): /<과목>/chNN/과 /print/<과목>/chNN/을 비교한다. content/<과목>이나 dist/print/<과목>이 없으면 멈춘다.
// 검사: 인쇄 페이지의 그림 수·수식 수가 웹 장과 같고, 이미지 로드 실패 0, 퀴즈는 장 끝·정답은 부록.
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from '@playwright/test';
import { subjectFromEnv } from './subjects.mjs';

const BASE = process.env.BASE_URL ?? `http://localhost:${process.env.EDU_PORT || '4321'}`;
const subject = subjectFromEnv();
const OUT = path.resolve(process.env.EDU_PDF_OUT || '../review/tmp/pdf');
if (!fs.existsSync(`dist/print/${subject}`)) {
	console.error(`[과목 없음] EDU_SUBJECT=${subject}: 인쇄 페이지 dist/print/${subject}가 없다(빌드했는지, 과목 인쇄 페이지가 있는지 확인)`);
	process.exit(1);
}
fs.mkdirSync(OUT, { recursive: true });
const chapters = fs.readdirSync(`dist/print/${subject}`).filter((d) => /^ch\d\d$/.test(d)).sort();

const browser = await chromium.launch();
const page = await browser.newPage({ colorScheme: 'light' });
let fails = 0;
const count = () =>
	page.evaluate(() => ({
		figures: document.querySelectorAll('.edu-figure .fig-light').length,
		// 부록 "정답:" 줄은 정답 보기를 다시 적은 것이라 세지 않는다(같은 수식이 문항 보기에서 이미 세어진다)
		katex: [...document.querySelectorAll('.katex')].filter((k) => !k.closest('.print-answer > p')).length,
		katexErr: document.querySelectorAll('.katex-error').length,
		quizzes: document.querySelectorAll('[data-qid]').length,
	}));

for (const ch of chapters) {
	await page.goto(`${BASE}/${subject}/${ch}/`);
	const web = await count();
	await page.goto(`${BASE}/print/${subject}/${ch}/`, { waitUntil: 'networkidle' });
	await page.evaluate(async () => {
		document.querySelectorAll('img').forEach((i) => (i.loading = 'eager'));
		await Promise.all([...document.images].map((i) => (i.complete ? null : new Promise((r) => (i.onload = i.onerror = r)))));
	});
	const pr = await count();
	const broken = await page.evaluate(() => [...document.images].filter((i) => i.offsetParent && !i.naturalWidth).map((i) => i.src));
	const answers = await page.locator('.print-answer').count();
	const problems = [];
	if (pr.figures !== web.figures) problems.push(`그림 수 웹 ${web.figures} ≠ 인쇄 ${pr.figures}`);
	if (pr.katex !== web.katex) problems.push(`수식 수 웹 ${web.katex} ≠ 인쇄 ${pr.katex}`);
	if (pr.katexErr) problems.push(`KaTeX 오류 ${pr.katexErr}`);
	if (broken.length) problems.push(`이미지 로드 실패 ${broken.join(', ')}`);
	if (pr.quizzes !== web.quizzes || answers !== web.quizzes) problems.push(`문항 웹 ${web.quizzes}, 인쇄 ${pr.quizzes}, 부록 정답 ${answers}`);
	await page.emulateMedia({ media: 'print' });
	await page.pdf({ path: path.join(OUT, `${ch}.pdf`), format: 'A4', printBackground: true, preferCSSPageSize: true });
	await page.screenshot({ path: path.join(OUT, `${ch}-print.png`), fullPage: true });
	await page.emulateMedia({ media: 'screen' });
	const kb = Math.round(fs.statSync(path.join(OUT, `${ch}.pdf`)).size / 1024);
	console.log(`[${problems.length ? '실패' : '통과'}] ${ch} 그림 ${pr.figures}, 수식 ${pr.katex}, 문항 ${pr.quizzes}, PDF ${kb}KB${problems.length ? '\n  ' + problems.join('\n  ') : ''}`);
	fails += problems.length;
}
await browser.close();
process.exit(fails ? 1 : 0);
