// 오늘의 학습(저장소 루트 daily/<종류>/YYYY-MM-DD.json·.md) 읽기. 서버 렌더 전용(.astro·.mdx에서만 부른다).
// 원본은 매일 아침 예약 작업이 저장소에 한 파일씩 더한다. 형식은 daily/README.md. 과목(content/<과목>)이 아니라서 content 밖에 둔다.
import fs from 'node:fs';
import path from 'node:path';
import YAML from 'yaml';
import { unified } from 'unified';
import type { TrackerJob } from './jobs';
import remarkParse from 'remark-parse';
import remarkGfm from 'remark-gfm';
import remarkRehype from 'remark-rehype';
import rehypeStringify from 'rehype-stringify';
// 빌드된 코드에서는 import.meta.url이 dist 쪽을 가리키므로, 빌드를 시작한 곳(site/ 또는 저장소 루트)에서 찾는다.
const ROOT =
	[path.resolve(process.cwd(), '../daily'), path.resolve(process.cwd(), 'daily')].find((p) => fs.existsSync(path.join(p, 'README.md'))) ??
	path.resolve(process.cwd(), '../daily');
const DATE = /^\d{4}-\d{2}-\d{2}$/;

export interface ToeicWord { word: string; meaning: string; example?: string }
export interface ToeicDay {
	date: string;
	words: ToeicWord[];
	review?: { kind: 'daily' | 'weekly'; items: { word: string; meaning: string }[] };
}
export interface NewsDay {
	date: string;
	lead?: string;
	items: { title: string; summary: string; source?: string }[];
	terms: { term: string; meaning: string }[];
}
export interface JobsDay { date: string; lead?: string; ids: string[]; notes?: string[] }
export interface Tracker { updated: string; categories: Record<string, string>; jobs: TrackerJob[] }
export interface AlgorithmDay { date: string; order?: number; topic: string; problem?: string; html: string }

// 날짜 파일 목록(최신이 앞). 밑줄로 시작하는 파일(_earlier-words.json 등)은 보조 자료라 뺀다.
function files(kind: string, ext: string): string[] {
	const dir = path.join(ROOT, kind);
	if (!fs.existsSync(dir)) return [];
	return fs
		.readdirSync(dir)
		.filter((f) => f.endsWith(ext) && DATE.test(f.slice(0, -ext.length)))
		.sort()
		.reverse()
		.map((f) => path.join(dir, f));
}

function readJson<T>(kind: string): T[] {
	return files(kind, '.json').map((f) => {
		const data = JSON.parse(fs.readFileSync(f, 'utf-8'));
		if (data.date !== path.basename(f, '.json')) throw new Error(`${f}: date가 파일 이름과 다르다`);
		return data as T;
	});
}

// 외부 링크는 http(s)만 받는다
export function safeUrl(url: string | null | undefined): string | null {
	if (!url) return null;
	try {
		const u = new URL(url);
		return u.protocol === 'https:' || u.protocol === 'http:' ? u.href : null;
	} catch {
		return null;
	}
}

export const toeicDays = () => readJson<ToeicDay>('toeic');
export const newsDays = () => readJson<NewsDay>('news');
export interface ArcaDay {
	date: string;
	lead: string;
	boards: {
		category: string;
		checkedAt: string;
		error?: string;
		note?: string;
		items: { title: string; summary: string; source: string }[];
	}[];
}
export const arcaDays = () => readJson<ArcaDay>('arca');
export const jobsDays = () => readJson<JobsDay>('jobs');

// 알고리즘은 코드 블록이 많아 마크다운(프런트매터 + 본문). 원문 HTML은 렌더하지 않는다(remark-rehype 기본값).
const md = unified().use(remarkParse).use(remarkGfm).use(remarkRehype).use(rehypeStringify);
export function algorithmDays(): AlgorithmDay[] {
	return files('algorithm', '.md').map((f) => {
		const text = fs.readFileSync(f, 'utf-8');
		const m = text.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
		if (!m) throw new Error(`${f}: 프런트매터가 없다`);
		const front = YAML.parse(m[1], { schema: 'failsafe' }) as Record<string, string>;
		if (front.date !== path.basename(f, '.md')) throw new Error(`${f}: date가 파일 이름과 다르다`);
		return {
			date: front.date,
			order: front.order ? Number(front.order) : undefined,
			topic: front.topic,
			problem: front.problem,
			html: String(md.processSync(m[2])),
		};
	});
}

// 'YYYY-MM-DD' → '12월 26일(토)'
const WEEK = '일월화수목금토';
export function dayLabel(date: string): string {
	const [y, mo, d] = date.split('-').map(Number);
	const w = new Date(Date.UTC(y, mo - 1, d)).getUTCDay();
	return `${mo}월 ${d}일(${WEEK[w]})`;
}

// 빌드한 날(한국 시간). 사이트는 매일 아침 새 자료가 올라올 때 다시 빌드된다.
export function todayKst(): string {
	return new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
}

export function daysBetween(from: string, to: string): number {
	return Math.round((Date.parse(to) - Date.parse(from)) / 86400000);
}

// 채용 트래커 원본(공고 전체, id는 지원 기록의 키라 바꾸지 않는다)
export function tracker(): Tracker {
	const f = path.join(ROOT, 'jobs', 'jobs.json');
	if (!fs.existsSync(f)) return { updated: '', categories: {}, jobs: [] };
	const data = JSON.parse(fs.readFileSync(f, 'utf-8')) as Tracker;
	const seen = new Set<string>();
	for (const j of data.jobs) {
		if (seen.has(j.id)) throw new Error(`jobs.json: id ${j.id}가 두 번 나온다`);
		seen.add(j.id);
	}
	return data;
}
