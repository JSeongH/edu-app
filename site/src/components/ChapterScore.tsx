// 장 끝 문항의 최근 결과 요약. 모두 한 번 이상 풀면 장을 완료로 기록한다.
import { useEffect, useState } from 'react';
import { attemptsOf, CHANGED, currentOwner, saveProgress } from '../lib/store';

// chapter: 진도 키, ids: 문항 기록 키(둘 다 src/lib/subject.ts로 만든 값)
export default function ChapterScore({ chapter, ids, revs }: { chapter: string; ids: string[]; revs: number[] }) {
	const [done, setDone] = useState(0);
	const [right, setRight] = useState(0);

	useEffect(() => {
		const rev = new Map(ids.map((id, i) => [id, revs[i]]));
		async function load() {
			// 읽은 소유자로 저장한다(사이에 다른 탭에서 로그인해도 로그인 전 풀이가 계정 진도가 되지 않게)
			const owner = await currentOwner();
			const latest = new Map<string, boolean>();
			for (const a of (await attemptsOf(owner)).sort((x, y) => x.answeredAt.localeCompare(y.answeredAt)))
				if (rev.get(a.questionId) === a.rev) latest.set(a.questionId, a.correct);
			setDone(latest.size);
			setRight([...latest.values()].filter(Boolean).length);
			if (latest.size === ids.length) await saveProgress(chapter, { completed: true }, owner);
		}
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, [chapter]);

	return (
		<p className="chapter-score" aria-live="polite">
			{done === 0
				? `${ids.length}문항이다. 푼 문제는 내일부터 오늘의 복습에 다시 나온다.`
				: `${ids.length}문항 중 ${done}문항 풂 · 최근 결과 ${right}개 정답${done === ids.length ? ' · 이 장 완료' : ''}`}
		</p>
	);
}
