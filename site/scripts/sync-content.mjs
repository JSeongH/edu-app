// content/ai/*.md(유일한 원본) → src/content/docs/ai/chNN.mdx, content/ai/quiz/*.yaml → src/generated/quiz/chNN.json
// 생성 폴더는 매번 비우고 다시 만든다. 직접 고치지 않는다.
//   node scripts/sync-content.mjs           한 번
//   node scripts/sync-content.mjs --watch   원본이 바뀔 때마다
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { unified } from 'unified';
import remarkParse from 'remark-parse';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import remarkDirective from 'remark-directive';
import remarkMdx from 'remark-mdx';
import remarkStringify from 'remark-stringify';
import remarkRehype from 'remark-rehype';
import rehypeKatex from 'rehype-katex';
import rehypeStringify from 'rehype-stringify';
import { visit, SKIP } from 'unist-util-visit';
import YAML from 'yaml';
import { doubleDollarInline } from './math-delims.mjs';

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SRC = path.resolve(SITE, '../content/ai');
const OUT_DOCS = path.join(SITE, 'src/content/docs/ai');
const OUT_QUIZ = path.join(SITE, 'src/generated/quiz');
const COMPONENTS = '../../../components';

// 원고 코드 태그 → (Expressive Code 언어, 제목). PDF 라벨과 같다.
const CODE_TAGS = {
	output: ['text', '출력'],
	pc: ['text', '출력 (작성 PC 결과, 환경마다 다름)'],
	text: ['text', '출력 (작성 PC 모델 결과)'],
	sample: ['text', '출력 (실행마다 다름)'],
	bash: ['bash', '터미널 (Git Bash)'],
};

// singleTilde: false — 원고의 범위 표기(0~1000)가 한 줄에 두 번 나오면 취소선(~글자~)으로 읽히는 것을 막는다.
// 쓸 때는 남은 ~를 \~로 이스케이프하므로 Astro도 취소선으로 읽지 않는다.
const parser = unified().use(remarkParse).use(remarkGfm, { singleTilde: false }).use(remarkMath).use(remarkDirective);
const writer = unified()
	.use(remarkGfm)
	.use(remarkMath)
	.use(remarkMdx)
	// resourceLink: <https://…> 자동 링크는 MDX가 읽지 못하므로 [주소](주소)로 쓴다
	.use(remarkStringify, { resourceLink: true, bullet: '-', fences: true });
const toHtml = unified()
	.use(remarkParse)
	.use(remarkGfm, { singleTilde: false })
	.use(remarkMath)
	.use(remarkRehype)
	.use(rehypeKatex)
	.use(rehypeStringify);

function jsx(name, attrs) {
	return {
		type: 'mdxJsxFlowElement',
		name,
		attributes: Object.entries(attrs).map(([k, v]) => ({ type: 'mdxJsxAttribute', name: k, value: String(v) })),
		children: [],
	};
}

function splitFrontmatter(text, file) {
	const m = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n/);
	if (!m) throw new Error(`${file}: 프런트매터가 없다`);
	return [YAML.parse(m[1]), text.slice(m[0].length)];
}

function figureName(url) {
	return path.basename(decodeURI(url)).replace(/\.(png|svg)$/, '');
}

function convertChapter(file) {
	const text = fs.readFileSync(path.join(SRC, file), 'utf8');
	const [fm, body] = splitFrontmatter(text, file);
	const lineOf = (n) => n.position.start.line + text.slice(0, text.length - body.length).split('\n').length - 1; // 원고 파일의 행
	const id = file.slice(0, 4); // ch04
	const tree = parser.runSync(parser.parse(body));
	const used = new Set();
	const problems = [];
	for (const n of doubleDollarInline(tree, body)) problems.push(`${lineOf(n)}행: 블록 수식은 $$ 줄 사이에 쓴다(한 줄 $$식$$은 인라인)`);

	visit(tree, (node, index, parent) => {
		if (node.type === 'code') {
			const tag = (node.lang ?? '') + (node.meta ? ' ' + node.meta : '');
			if (tag === 'python norun') {
				node.lang = 'python';
				node.meta = 'title="실행하지 않는 코드"';
			} else if (CODE_TAGS[tag]) {
				const [lang, title] = CODE_TAGS[tag];
				node.lang = lang;
				node.meta = `title="${title}"`;
			}
			return;
		}
		if (node.type === 'leafDirective' || node.type === 'containerDirective' || node.type === 'textDirective') {
			if (node.type !== 'leafDirective') problems.push(`${node.name}: 한 줄 지시자(::)만 쓴다`);
			const a = node.attributes ?? {};
			let el;
			if (node.name === 'quiz') el = jsx('InlineQuiz', { id: a.id });
			else if (node.name === 'interactive') el = jsx('Interactive', { name: a.name, fallback: a.fallback });
			else problems.push(`알 수 없는 지시자 ${node.name}`);
			if (el) {
				used.add(el.name);
				parent.children[index] = el;
			}
			return SKIP;
		}
		// 문단 하나에 그림 하나: 라이트·다크 SVG 두 벌을 고르는 Figure 컴포넌트로
		if (node.type === 'paragraph' && node.children.length === 1 && node.children[0].type === 'image') {
			const img = node.children[0];
			parent.children[index] = jsx('Figure', { name: figureName(img.url), alt: img.alt ?? '' });
			used.add('Figure');
			return SKIP;
		}
	});

	// 장 끝 퀴즈는 "실습과 문제" 절 바로 앞에 넣는다
	const quizHeading = { type: 'heading', depth: 2, children: [{ type: 'text', value: '확인 문제' }] };
	const at = tree.children.findIndex((n) => n.type === 'heading' && n.depth === 2 && JSON.stringify(n).includes('실습과 문제'));
	const block = [quizHeading, jsx('ChapterQuiz', { chapter: id })];
	if (at >= 0) tree.children.splice(at, 0, ...block);
	else tree.children.push(...block);
	used.add('ChapterQuiz');

	if (problems.length) throw new Error(`${file}: ${problems.join(', ')}`);

	const imports = [...used].sort().map((n) => `import ${n} from '${COMPONENTS}/${n}.astro';`).join('\n');
	const label = `${String(fm.chapter).padStart(2, '0')}. ${fm.title}`;
	// resources는 검사 도구용(content/resources.yaml)이라 사이트로 옮기지 않는다
	const { resources: _resources, ...shown } = fm;
	const front = { ...shown, sidebar: { order: fm.order, label } };
	const mdx = `---\n${YAML.stringify(front)}---\n\n${imports}\n\n${writer.stringify(tree)}`;
	fs.writeFileSync(path.join(OUT_DOCS, `${id}.mdx`), mdx);
	return id;
}

function html(md) {
	if (!md) return '';
	const out = String(toHtml.processSync(md)).trim();
	// rehype-katex는 오류를 던지지 않고 katex-error로 남기므로 여기서 막는다(G3-4)
	if (out.includes('katex-error')) throw new Error(`KaTeX 오류: ${md}`);
	return out;
}

function convertQuiz(file) {
	const id = file.slice(0, 4);
	const items = YAML.parse(fs.readFileSync(path.join(SRC, 'quiz', file), 'utf8')) ?? [];
	const out = items.map((q) => ({
		id: q.id,
		rev: q.rev,
		placement: q.placement,
		section: q.section,
		type: q.type,
		promptHtml: html(q.prompt),
		code: q.code ?? null,
		choicesHtml: (q.choices ?? []).map((c) => html(String(c))),
		answer: q.answer,
		// "오답 해설:" 줄은 따로 문단으로
		explanationHtml: html(String(q.explanation ?? '').replace(/\n오답 해설:/, '\n\n**오답 해설:**')),
		docs: q.docs ?? null,
	}));
	fs.writeFileSync(path.join(OUT_QUIZ, `${id}.json`), JSON.stringify(out, null, 1));
}

function syncAll() {
	for (const dir of [OUT_DOCS, OUT_QUIZ]) {
		fs.rmSync(dir, { recursive: true, force: true });
		fs.mkdirSync(dir, { recursive: true });
	}
	// 프런트매터가 있는(웹 변환을 마친) 장만 올린다
	const chapters = fs
		.readdirSync(SRC)
		.filter((f) => /^ch\d\d_.*\.md$/.test(f) && fs.readFileSync(path.join(SRC, f), 'utf8').startsWith('---'));
	// 원고가 하나도 없으면 빈 사이트가 '성공'으로 빌드되지 않게 멈춘다
	if (!chapters.length) throw new Error(`sync-content: ${SRC}에서 웹 변환을 마친 장을 찾지 못했다`);
	const done = chapters.map(convertChapter);
	const quizDir = path.join(SRC, 'quiz');
	const quizzes = fs.existsSync(quizDir) ? fs.readdirSync(quizDir).filter((f) => /^ch\d\d\.yaml$/.test(f)) : [];
	quizzes.forEach(convertQuiz);
	for (const ch of done) {
		const q = path.join(OUT_QUIZ, `${ch}.json`);
		if (!fs.existsSync(q)) fs.writeFileSync(q, '[]');
	}
	// 실습 환경 파일(00장에서 내려받게 안내)
	fs.mkdirSync(path.join(SITE, 'public/notebooks/ai'), { recursive: true });
	fs.copyFileSync(path.resolve(SITE, '../requirements.txt'), path.join(SITE, 'public/notebooks/ai/requirements.txt'));
	console.log(`sync-content: 장 ${done.length}개 (${done.join(', ')}), 퀴즈 ${quizzes.length}개`);
}

syncAll();
if (process.argv.includes('--watch')) {
	let timer;
	fs.watch(SRC, { recursive: true }, () => {
		clearTimeout(timer);
		timer = setTimeout(() => {
			try {
				syncAll();
			} catch (e) {
				console.error(e.message);
			}
		}, 200);
	});
	console.log('sync-content: 감시 중', SRC);
}
