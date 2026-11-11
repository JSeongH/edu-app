// 학습 지도에 완료·읽는 중 표시를 붙인다(서버 렌더 목록을 그대로 두고 표시만 더한다).
import { useEffect } from 'react';
import { CHANGED, progress } from '../lib/store';

export default function ProgressMarks() {
	useEffect(() => {
		async function mark() {
			const byId = new Map((await progress()).map((p) => [p.pageId, p]));
			document.querySelectorAll<HTMLElement>('.course-map [data-chapter]').forEach((li) => {
				const p = byId.get(li.dataset.chapter!);
				const m = li.querySelector('.ch-mark')!;
				m.textContent = p?.completed ? '완료' : p ? '읽는 중' : '';
				li.classList.toggle('is-done', !!p?.completed);
			});
		}
		mark();
		window.addEventListener(CHANGED, mark);
		return () => window.removeEventListener(CHANGED, mark);
	}, []);
	return null;
}
