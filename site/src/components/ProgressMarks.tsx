// 과목 홈의 "이어서 볼 장" 안내와, 학습 지도의 완료·읽는 중 표시(서버 렌더 목록을 그대로 두고 표시만 더한다).
import { useEffect, useState } from 'react';
import { openFrom, withPosition } from '../lib/resume';
import { CHANGED, progress } from '../lib/store';

// 웹에 올라간 장, 학습 지도 순서대로. key는 진도 키(src/lib/subject.ts의 pageKey)
export interface LiveChapter {
	key: string;
	href: string;
	num: number;
	title: string;
}

export default function ProgressMarks({ chapters }: { chapters: LiveChapter[] }) {
	const [done, setDone] = useState(0);
	const [next, setNext] = useState<{ chapter: LiveChapter; reading: boolean } | null>(null);

	useEffect(() => {
		async function mark() {
			const byId = new Map((await progress()).map((p) => [p.pageId, p]));
			// 가장 최근에 본 장. 형광펜(읽는 중)은 첫 화면처럼 이 장 하나에만 칠하고, 전에 열었다 둔 장은 '읽다 멈춤'으로만 적는다
			const seen = chapters.filter((c) => byId.has(c.key));
			const last = seen.length ? seen.reduce((a, b) => (byId.get(b.key)!.updatedAt > byId.get(a.key)!.updatedAt ? b : a)) : null;
			document.querySelectorAll<HTMLElement>('.course-map [data-chapter]').forEach((li) => {
				const p = byId.get(li.dataset.chapter!);
				const m = li.querySelector('.ch-mark')!;
				const now = !!p && !p.completed && li.dataset.chapter === last?.key;
				m.textContent = p?.completed ? '완료' : now ? '읽는 중' : p ? '읽다 멈춤' : '';
				li.classList.toggle('is-done', !!p?.completed);
				li.classList.toggle('is-reading', now);
			});
			setDone(chapters.filter((c) => byId.get(c.key)?.completed).length);
			// 가장 최근에 본 장이 안 끝났으면 그 장, 끝났으면 그다음 안 끝난 장
			if (!last) return setNext(null);
			const chapter = openFrom(chapters, chapters.indexOf(last), (c) => !!byId.get(c.key)?.completed);
			const p = chapter && byId.get(chapter.key);
			setNext(chapter ? { chapter: { ...chapter, href: withPosition(chapter.href, p) }, reading: !!p } : null);
		}
		mark();
		window.addEventListener(CHANGED, mark);
		return () => window.removeEventListener(CHANGED, mark);
	}, [chapters]);

	const target = next?.chapter ?? chapters[0];
	if (!target) return null;
	const finished = done === chapters.length;
	return (
		<div className="course-next">
			<p>
				<strong>{finished ? '모든 장을 마쳤다' : `${target.num}장 ${target.title}`}</strong>
				<span>{done > 0 ? `${chapters.length}장 중 ${done}장 완료` : `모두 ${chapters.length}장`}</span>
			</p>
			<a className="edu-btn" href={finished ? '/review/' : target.href}>
				{finished ? '복습하러 가기' : next?.reading ? '이어서 읽기' : next ? '다음 장 읽기' : '첫 장 열기'}
			</a>
		</div>
	);
}
