// 빌드에 올라간 과목과 장 목록(서버 렌더 전용: .astro·.mdx에서만 부른다). 브라우저 컴포넌트에는 이 결과를 props로 넘긴다.
// 과목 = 문서 모음에 <과목>/chNN 장이 하나라도 있는 과목. 장이 없는 과목은 어디에도 나오지 않는다.
import { getCollection } from 'astro:content';
import { SUBJECTS, subjectLabel } from '../../scripts/subjects.mjs';
import { courseOf } from '../data/course';
import { chapterEntry, chapterHref, subjectHref } from './subject';

export interface SubjectInfo {
	id: string;
	label: string;
	home: string; // /<과목>/
	first: string; // 첫 장 주소
	chapters: string[]; // 웹에 올라간 장 id(ch00…), 순서대로
	titles: Record<string, string>; // 장 id → 제목(웹에 올라간 장 + 학습 지도의 계획 제목)
}

export async function builtSubjects(): Promise<SubjectInfo[]> {
	const entries = await getCollection('docs', (e) => chapterEntry(e.id) !== null);
	const by = new Map<string, { chapter: string; title: string }[]>();
	for (const e of entries) {
		const c = chapterEntry(e.id)!;
		by.set(c.subject, [...(by.get(c.subject) ?? []), { chapter: c.chapter, title: e.data.title }]);
	}
	const known = SUBJECTS.map((s) => s.id);
	const order = (id: string) => (known.includes(id) ? known.indexOf(id) : known.length);
	return [...by.keys()]
		.sort((a, b) => order(a) - order(b) || a.localeCompare(b))
		.map((id) => {
			const chs = by.get(id)!.sort((a, b) => a.chapter.localeCompare(b.chapter));
			const planned = courseOf(id)?.plannedTitles ?? {};
			const titles: Record<string, string> = Object.fromEntries(
				Object.entries(planned).map(([n, t]) => [`ch${String(n).padStart(2, '0')}`, t]),
			);
			// 웹에 올라간 장은 실제 제목을 쓴다. 계획 제목은 아직 안 올라간 장에만 남는다(첫 화면 "지난번에 읽던 곳"이 원고 제목과 달랐다)
			for (const c of chs) titles[c.chapter] = c.title;
			return { id, label: subjectLabel(id), home: subjectHref(id), first: chapterHref(id, chs[0].chapter), chapters: chs.map((c) => c.chapter), titles };
		});
}
