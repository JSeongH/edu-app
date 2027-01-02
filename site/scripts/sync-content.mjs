// content/<과목>/*.md(유일한 원본) → src/content/docs/<과목>/chNN.mdx,
// content/<과목>/quiz/*.yaml → src/generated/quiz/<과목>/chNN.json
// 생성 폴더는 매번 비우고 다시 만든다. 직접 고치지 않는다.
//   node scripts/sync-content.mjs           한 번(과목: subjects.mjs의 목록 중 content/<과목>이 있는 것, 없는 과목은 건너뛴다)
//   node scripts/sync-content.mjs --watch   원본이 바뀔 때마다
//   EDU_SUBJECT=ai,js node scripts/sync-content.mjs   과목을 정해서(준 과목은 모두 있어야 한다)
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
import { CONTENT_ROOT, publishedFiles, SUBJECTS, subjectLabel, subjectLang, subjectsFromEnv } from './subjects.mjs';

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const QUIZ_ROOT = path.join(SITE, 'src/generated/quiz');
const COMPONENTS = '../../../components';

// 과목별 경로. 장 번호가 과목마다 겹치므로 생성물도 과목 폴더로 나눈다.
function paths(subject) {
	return {
		subject,
		src: path.join(CONTENT_ROOT, subject),
		docs: path.join(SITE, 'src/content/docs', subject),
		quiz: path.join(QUIZ_ROOT, subject),
	};
}

// 원고 코드 태그 → (Expressive Code 언어, 제목). 과목 언어(subjects.mjs lang)마다 표가 따로다. python은 PDF 라벨과 같다.
// 표에 없는 태그(python·js 아닌 것)는 그대로 둔다. js 과목의 태그 규칙은 tools/check_js_snippets.mjs 머리 주석.
const CODE_TAGS = {
	c: {
		c: ['c', 'C'],
		'c norun': ['c', 'C (실행하지 않는 코드)'],
		output: ['text', '출력'],
		bash: ['bash', '터미널'],
		powershell: ['powershell', 'PowerShell'],
	},
	python: {
		'python norun': ['python', '실행하지 않는 코드'],
		output: ['text', '출력'],
		pc: ['text', '출력 (작성 PC 결과, 환경마다 다름)'],
		text: ['text', '출력 (작성 PC 모델 결과)'],
		sample: ['text', '출력 (실행마다 다름)'],
		bash: ['bash', '터미널 (Git Bash)'],
	},
	js: {
		js: ['js', 'JavaScript'],
		'js norun': ['js', 'JavaScript (실행하지 않는 코드)'],
		'js dom': ['js', 'JavaScript (브라우저 DOM 예제)'],
		html: ['html', 'HTML'],
		console: ['text', '브라우저 콘솔'],
		output: ['text', '출력'],
		sample: ['text', '출력 (실행마다 다름)'],
		bash: ['bash', '터미널'],
	},
	bash: {
		bash: ['bash', 'Git Bash'],
		output: ['text', '출력'],
	},
};
// 과목 하나만 쓰는 태그 표. 있으면 언어 표보다 먼저 쓴다. prompt·reply는 실행하지 않는 글이다.
const SUBJECT_TAGS = {
	linux: {
		bash: ['bash', '터미널 (Ubuntu)'],
		output: ['text', '출력'],
		pc: ['text', '출력 (작성 PC 결과, 환경마다 다름)'],
		sample: ['text', '출력 (실행마다 다름)'],
		powershell: ['powershell', 'PowerShell (Windows)'],
		text: ['text', '파일 내용'],
		ini: ['ini', '설정 파일'],
	},
	docker: {
		bash: ['bash', '터미널'],
		output: ['text', '출력'],
		pc: ['text', '출력 (작성 PC 결과, 환경마다 다름)'],
		sample: ['text', '출력 (실행마다 다름)'],
		powershell: ['powershell', 'PowerShell (Windows)'],
		dockerfile: ['dockerfile', 'Dockerfile'],
		compose: ['yaml', 'compose.yaml'],
		yaml: ['yaml', 'YAML'],
		text: ['text', '파일 내용'],
		python: ['python', 'Python'],
	},
	netsec: {
		python: ['python', 'Python'],
		'python norun': ['python', '실행하지 않는 코드'],
		output: ['text', '출력'],
		pc: ['text', '출력 (작성 PC 결과, 환경마다 다름)'],
		sample: ['text', '출력 (실행마다 다름)'],
		lab: ['text', '출력 (실험실 실행 결과)'],
		bash: ['bash', '터미널 (WSL Ubuntu·실험실 컨테이너)'],
		dockerfile: ['dockerfile', 'Dockerfile'],
		compose: ['yaml', 'compose.yaml'],
		nft: ['text', 'nftables 규칙 파일'],
		conf: ['text', '설정 파일'],
	},
	cs: {
		python: ['python', 'Python'],
		'python norun': ['python', '실행하지 않는 코드'],
		c: ['c', 'C'],
		'c norun': ['c', 'C (실행하지 않는 코드)'],
		output: ['text', '출력'],
		pc: ['text', '출력 (작성 PC 결과, 환경마다 다름)'],
		sample: ['text', '출력 (실행마다 다름)'],
		lab: ['text', '출력 (작성 환경 실행 결과)'],
		bash: ['bash', '터미널 (WSL Ubuntu)'],
		conf: ['text', '설정 파일'],
	},
	arch: {
		python: ['python', 'Python'],
		'python norun': ['python', '실행하지 않는 코드'],
		output: ['text', '출력'],
		pc: ['text', '출력 (작성 PC 결과, 환경마다 다름)'],
		sample: ['text', '출력 (실행마다 다름)'],
		lab: ['text', '출력 (작성 환경 실행 결과)'],
		bash: ['bash', '터미널 (WSL Ubuntu)'],
		conf: ['text', '설정 파일'],
	},
	claude: {
		bash: ['bash', '터미널'],
		powershell: ['powershell', 'PowerShell'],
		output: ['text', '출력'],
		prompt: ['text', 'Claude에게 보내는 요청', 'wrap'], // 글이라 긴 줄을 접어 보여 준다
		text: ['text', '자료', 'wrap'],
		reply: ['text', '응답 예시 (매번 다름)', 'wrap'],
		command: ['text', 'Claude Code에 입력', 'wrap'],
		markdown: ['markdown', '파일 내용', 'wrap'],
	},
};

// 앞서 가는 참조 태그 "개념(→16장)"(docs/04_팀운영.md 12절 6): 그 장이 이 과목에 올라와 있으면 /<과목>/chNN/ 링크로 바꾼다.
// 아직 없는 장이면 글자 그대로 둔다(깨진 링크를 만들지 않는다). 장 번호·순서 검사는 tools/check_terms.py가 한다.
const FORWARD_REF = /\(→(\d{1,2})장\)/g;
function linkForwardRefs(tree, subject, published) {
	visit(tree, (node, index, parent) => {
		if (node.type === 'link' || node.type === 'linkReference') return SKIP;
		if (node.type !== 'text' || !parent) return;
		const parts = [];
		let last = 0;
		for (const m of node.value.matchAll(FORWARD_REF)) {
			const ch = `ch${m[1].padStart(2, '0')}`;
			if (!published.has(ch)) continue;
			parts.push({ type: 'text', value: node.value.slice(last, m.index) + '(' });
			parts.push({ type: 'link', url: `/${subject}/${ch}/`, children: [{ type: 'text', value: `→${Number(m[1])}장` }] });
			last = m.index + m[0].length - 1; // 닫는 괄호는 다음 글자로 남긴다
		}
		if (!parts.length) return;
		parts.push({ type: 'text', value: node.value.slice(last) });
		const kept = parts.filter((n) => n.type !== 'text' || n.value !== '');
		parent.children.splice(index, 1, ...kept);
		return [SKIP, index + kept.length];
	});
}

// 참고 자료 목록 "- 이름: <https://긴 주소>"는 이름에 링크를 건다. 긴 주소가 두 줄씩 차지하지 않게 한다(인쇄에서는 print.css가 주소를 붙인다).
// 주소가 여럿이면 코드 이름(괄호 안 인수 이름은 빼고)과 수가 같을 때만 차례대로 짝짓고, 아니면 그대로 둔다.
function nameReferences(tree) {
	const bare = (n) => n.type === 'link' && n.children.length === 1 && n.children[0].value === n.url;
	visit(tree, 'listItem', (item) => {
		const para = item.children[0];
		if (para?.type !== 'paragraph') return;
		const kids = para.children;
		const at = kids.findIndex((n) => n.type === 'link');
		const before = kids[at - 1];
		if (at < 1 || before.type !== 'text' || !/:\s*$/.test(before.value)) return;
		const tail = kids.slice(at);
		const links = tail.filter(bare);
		if (!tail.every((n) => bare(n) || (n.type === 'text' && /^[\s,]*$/.test(n.value)))) return;
		const label = kids.slice(0, at);
		label[at - 1] = { type: 'text', value: before.value.replace(/\s*:\s*$/, '') };
		const names = label.filter((n) => n.value !== '');
		if (links.length === 1) para.children = [{ type: 'link', url: links[0].url, children: names }];
		else {
			let depth = 0;
			const codes = names.filter((n) => {
				if (n.type === 'text') depth += (n.value.match(/\(/g) ?? []).length - (n.value.match(/\)/g) ?? []).length;
				return n.type === 'inlineCode' && depth === 0;
			});
			if (codes.length === links.length) para.children = names.map((n) => (codes.includes(n) ? { type: 'link', url: links[codes.indexOf(n)].url, children: [n] } : n));
		}
	});
}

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

function convertChapter(p, file, published) {
	const tags = SUBJECT_TAGS[p.subject] ?? CODE_TAGS[subjectLang(p.subject)] ?? {};
	const text = fs.readFileSync(path.join(p.src, file), 'utf8');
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
			if (Object.hasOwn(tags, tag)) {
				const [lang, title, option] = tags[tag];
				node.lang = lang;
				node.meta = `title="${title}"` + (option ? ` ${option}` : '');
			}
			return;
		}
		if (node.type === 'leafDirective' || node.type === 'containerDirective' || node.type === 'textDirective') {
			if (node.type !== 'leafDirective') problems.push(`${node.name}: 한 줄 지시자(::)만 쓴다`);
			const a = node.attributes ?? {};
			let el;
			// 문항 id(chNN-iNN)는 과목마다 겹치므로 과목을 함께 넘긴다(J3)
			if (node.name === 'quiz') el = jsx('InlineQuiz', { subject: p.subject, id: a.id });
			// 인터랙티브 그림 이름도 과목마다 따로다(과목, 이름). 대체 그림도 그 과목 그림 폴더에서 찾는다
			else if (node.name === 'interactive') el = jsx('Interactive', { subject: p.subject, name: a.name, fallback: a.fallback });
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
			parent.children[index] = jsx('Figure', { subject: p.subject, name: figureName(img.url), alt: img.alt ?? '' });
			used.add('Figure');
			return SKIP;
		}
	});

	nameReferences(tree);
	linkForwardRefs(tree, p.subject, published);

	// 장 끝 퀴즈는 "실습과 문제" 절 바로 앞에 넣는다
	const quizHeading = { type: 'heading', depth: 2, children: [{ type: 'text', value: '확인 문제' }] };
	const at = tree.children.findIndex((n) => n.type === 'heading' && n.depth === 2 && JSON.stringify(n).includes('실습과 문제'));
	const block = [quizHeading, jsx('ChapterQuiz', { subject: p.subject, chapter: id })];
	if (at >= 0) tree.children.splice(at, 0, ...block);
	else tree.children.push(...block);
	used.add('ChapterQuiz');

	if (problems.length) throw new Error(`${file}: ${problems.join(', ')}`);

	const imports = [...used].sort().map((n) => `import ${n} from '${COMPONENTS}/${n}.astro';`).join('\n');
	const label = `${String(fm.chapter).padStart(2, '0')}. ${fm.title}`;
	// resources는 검사 도구용(content/<과목>/resources.yaml)이라 사이트로 옮기지 않는다
	const { resources: _resources, ...shown } = fm;
	const front = { ...shown, sidebar: { order: fm.order, label } };
	const mdx = `---\n${YAML.stringify(front)}---\n\n${imports}\n\n${writer.stringify(tree)}`;
	fs.writeFileSync(path.join(p.docs, `${id}.mdx`), mdx);
	return id;
}

function html(md) {
	if (!md) return '';
	const out = String(toHtml.processSync(md)).trim();
	// rehype-katex는 오류를 던지지 않고 katex-error로 남기므로 여기서 막는다(G3-4)
	if (out.includes('katex-error')) throw new Error(`KaTeX 오류: ${md}`);
	return out;
}

function convertQuiz(p, file) {
	const id = file.slice(0, 4);
	const items = YAML.parse(fs.readFileSync(path.join(p.src, 'quiz', file), 'utf8')) ?? [];
	const out = items.map((q) => ({
		id: q.id,
		rev: q.rev,
		placement: q.placement,
		section: q.section,
		type: q.type,
		promptHtml: html(q.prompt),
		code: q.code ?? null,
		// C output choices are literal output: preserve newlines and characters
		// such as < and backticks in web, no-JS and print views alike.
		choicesHtml: (q.choices ?? []).map((c) =>
			['c', 'dsa', 'terminal-git', 'linux', 'docker', 'netsec', 'cs', 'arch'].includes(p.subject) && q.type === 'predict'
				? `<pre><code>${String(c).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</code></pre>`
				: html(String(c)),
		),
		answer: q.answer,
		// "오답 해설:" 줄은 따로 문단으로
		explanationHtml: html(String(q.explanation ?? '').replace(/\n오답 해설:/, '\n\n**오답 해설:**')),
		docs: q.docs ?? null,
	}));
	fs.writeFileSync(path.join(p.quiz, `${id}.json`), JSON.stringify(out, null, 1));
}

// 과목 홈(/<과목>/). 손으로 쓴 src/content/docs/<과목>.mdx가 있으면(ai) 그것을 쓰고, 없으면 학습 지도만 있는 홈을 만든다.
// 생성 폴더(src/content/docs/<과목>/) 안에 두므로 다음 동기화 때 지우고 다시 만든다. 사이드바에는 '과목 홈' 링크로 따로 나온다.
function writeHome(p) {
	if (fs.existsSync(path.join(SITE, 'src/content/docs', `${p.subject}.mdx`))) return false;
	const front = { title: subjectLabel(p.subject), description: `${subjectLabel(p.subject)} 과목의 학습 지도`, prev: false, tableOfContents: false, sidebar: { hidden: true } };
	const mdx = `---\n${YAML.stringify(front)}---\n\nimport CourseMap from '${COMPONENTS}/CourseMap.astro';\n\n<CourseMap subject="${p.subject}" />\n`;
	fs.writeFileSync(path.join(p.docs, 'index.mdx'), mdx);
	return true;
}

// 이번에 올리지 않는 과목의 옛 생성물을 지운다. 남아 있으면 그 과목이 사이트(퀴즈 목록·인쇄 페이지)에 섞여 나온다.
// 퀴즈 폴더는 전부 생성물이다. 문서 폴더는 생성물(chNN.mdx·index.mdx)만 든 과목 폴더만 지운다(손으로 쓴 파일이 있으면 둔다).
function removeStale(ids) {
	if (fs.existsSync(QUIZ_ROOT))
		for (const e of fs.readdirSync(QUIZ_ROOT, { withFileTypes: true }))
			if (e.isDirectory() && !ids.includes(e.name)) fs.rmSync(path.join(QUIZ_ROOT, e.name), { recursive: true, force: true });
	const docsRoot = path.join(SITE, 'src/content/docs');
	for (const e of fs.readdirSync(docsRoot, { withFileTypes: true })) {
		if (!e.isDirectory() || ids.includes(e.name)) continue;
		const dir = path.join(docsRoot, e.name);
		const files = fs.readdirSync(dir);
		if (files.length && files.every((f) => /^(ch\d\d|index)\.mdx$/.test(f))) {
			fs.rmSync(dir, { recursive: true, force: true });
			console.log(`sync-content: 이번에 올리지 않는 과목의 생성물 src/content/docs/${e.name}/를 지웠다`);
		}
	}
}

function syncSubject(subject) {
	const p = paths(subject);
	for (const dir of [p.docs, p.quiz]) {
		fs.rmSync(dir, { recursive: true, force: true });
		fs.mkdirSync(dir, { recursive: true });
	}
	const chapters = publishedFiles(subject);
	// 원고가 하나도 없으면 빈 사이트가 '성공'으로 빌드되지 않게 멈춘다
	if (!chapters.length) throw new Error(`sync-content: ${p.src}에서 웹 변환을 마친 장을 찾지 못했다`);
	const published = new Set(chapters.map((f) => f.slice(0, 4)));
	const done = chapters.map((f) => convertChapter(p, f, published));
	const quizDir = path.join(p.src, 'quiz');
	const quizzes = fs.existsSync(quizDir) ? fs.readdirSync(quizDir).filter((f) => /^ch\d\d\.yaml$/.test(f)) : [];
	quizzes.forEach((f) => convertQuiz(p, f));
	for (const ch of done) {
		const q = path.join(p.quiz, `${ch}.json`);
		if (!fs.existsSync(q)) fs.writeFileSync(q, '[]');
	}
	// 실습 환경 파일(00장에서 내려받게 안내). 과목마다 public/notebooks/<과목>/에 둔다
	const req = SUBJECTS.find((s) => s.id === subject)?.requirements;
	if (req) {
		fs.mkdirSync(path.join(SITE, 'public/notebooks', subject), { recursive: true });
		fs.copyFileSync(path.resolve(SITE, '..', req), path.join(SITE, 'public/notebooks', subject, path.basename(req)));
	}
	if (writeHome(p)) console.log(`sync-content: [${subject}] 과목 홈 src/content/docs/${subject}/index.mdx를 만들었다`);
	console.log(`sync-content: [${subject}] 장 ${done.length}개 (${done.join(', ')}), 퀴즈 ${quizzes.length}개`);
}

const { ids, skipped } = subjectsFromEnv();
function syncAll() {
	if (skipped.length) console.log(`sync-content: content/ 아래 폴더가 없어 건너뛴 과목 ${skipped.join(', ')}`);
	if (!ids.length) throw new Error('sync-content: 올릴 과목이 없다(content/<과목> 폴더가 하나도 없다)');
	// 과목 폴더로 나누기 전(J1 이전)의 src/generated/quiz/chNN.json이 남아 있으면 지운다
	if (fs.existsSync(QUIZ_ROOT))
		for (const e of fs.readdirSync(QUIZ_ROOT, { withFileTypes: true })) if (e.isFile()) fs.rmSync(path.join(QUIZ_ROOT, e.name));
	removeStale(ids);
	ids.forEach(syncSubject);
}

syncAll();
if (process.argv.includes('--watch')) {
	let timer;
	for (const subject of ids) {
		fs.watch(paths(subject).src, { recursive: true }, () => {
			clearTimeout(timer);
			timer = setTimeout(() => {
				try {
					syncAll();
				} catch (e) {
					console.error(e.message);
				}
			}, 200);
		});
	}
	console.log('sync-content: 감시 중', ids.map((s) => paths(s).src).join(', '));
}
