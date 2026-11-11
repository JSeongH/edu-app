// 장 끝 문항의 최근 결과 요약. 모두 한 번 이상 풀면 장을 완료로 기록한다.
import { useEffect, useState } from 'react';
import { attempts, CHANGED, saveProgress } from '../lib/store';

export default function ChapterScore({ chapter, ids, revs }: { chapter: string; ids: string[]; revs: number[] }) {
	const [done, setDone] = useState(0);
	const [right, setRight] = useState(0);

	useEffect(() => {
		const rev = new Map(ids.map((id, i) => [id, revs[i]]));
		async function load() {
			const latest = new Map<string, boolean>();
			for (const a of (await attempts()).sort((x, y) => x.answeredAt.localeCompare(y.answeredAt)))
				if (rev.get(a.questionId) === a.rev) latest.set(a.questionId, a.correct);
			setDone(latest.size);
			setRight([...latest.values()].filter(Boolean).length);
			if (latest.size === ids.length) await saveProgress(chapter, { completed: true });
		}
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, [chapter]);

	return (
		<p className="chapter-score" aria-live="polite">
			{done === 0
				? `${ids.length}문항. 풀면 결과가 기록되고 복습 일정에 들어간다.`
				: `${ids.length}문항 중 ${done}문항 풂 · 최근 결과 ${right}개 정답${done === ids.length ? ' · 이 장 완료' : ''}`}
		</p>
	);
}
