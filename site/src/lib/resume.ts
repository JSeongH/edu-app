// 이어 읽기: 마지막으로 본 장이 안 끝났으면 읽던 절로, 끝났으면 그다음 안 끝난 장으로 보낸다.
// 첫 화면·과목 홈·오늘의 복습이 같은 장을 권하도록 여기서 정한다.
import type { Progress } from './store';
import { chapterEntry, chapterHref, pageKey } from './subject';

export interface Resume {
	subject: string;
	chapter: string; // 권하는 장(finished면 마지막으로 본 장)
	href: string;
	kind: 'reading' | 'next' | 'finished'; // 읽던 장, 아직 열지 않은 다음 장, 과목을 모두 마침
	from: string; // 마지막으로 본 장
}

// 장 주소에 읽던 절의 앵커를 붙인다
export function withPosition(href: string, p?: Pick<Progress, 'lastPosition'>): string {
	return p?.lastPosition ? `${href}#${encodeURIComponent(p.lastPosition)}` : href;
}

// at번째가 끝나지 않았으면 그대로, 끝났으면 뒤에서 먼저, 없으면 앞에서 안 끝난 것을 찾는다
export function openFrom<T>(list: T[], at: number, done: (x: T) => boolean): T | undefined {
	return list.slice(at).find((x) => !done(x)) ?? list.find((x) => !done(x));
}

// path: 마지막으로 연 장의 주소('/ai/ch04/'). 지금 빌드에 없는 장이면 null
export function resumeFrom(path: string | undefined, progress: Progress[], subjects: { id: string; chapters: string[] }[]): Resume | null {
	const e = path ? chapterEntry(path.replace(/^\/|\/$/g, '')) : null;
	const s = e && subjects.find((x) => x.id === e.subject);
	const at = e && s ? s.chapters.indexOf(e.chapter) : -1;
	if (!e || !s || at < 0) return null;
	const byKey = new Map(progress.map((p) => [p.pageId, p]));
	const of = (ch: string) => byKey.get(pageKey(s.id, ch));
	const chapter = openFrom(s.chapters, at, (ch) => !!of(ch)?.completed);
	if (!chapter) return { subject: s.id, chapter: e.chapter, href: '/review/', kind: 'finished', from: e.chapter };
	const reading = chapter === e.chapter || !!of(chapter);
	return { subject: s.id, chapter, href: withPosition(chapterHref(s.id, chapter), of(chapter)), kind: reading ? 'reading' : 'next', from: e.chapter };
}
