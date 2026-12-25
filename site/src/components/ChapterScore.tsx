// 장 끝 문항의 최근 결과 요약. 모두 한 번 이상 풀면 장을 완료로 기록한다.
// 문제 묶음 위에는 한 줄로, 마지막 문제 아래(end)에는 점수·틀린 문제·다음 복습·다음 장을 보인다.
import { useEffect, useState } from 'react';
import { computeStates, koDay, seoulDay } from '../lib/srs';
import { attemptsOf, CHANGED, currentOwner, saveProgress } from '../lib/store';

interface Props {
	chapter: string; // 진도 키
	ids: string[]; // 문항 기록 키(둘 다 src/lib/subject.ts로 만든 값)
	revs: number[];
	end?: boolean;
	next?: { href: string; name: string } | null; // 다음 장(마지막 장이면 null)
}

export default function ChapterScore({ chapter, ids, revs, end = false, next = null }: Props) {
	const [latest, setLatest] = useState<Map<string, boolean>>(new Map());
	const [due, setDue] = useState<string | null>(null); // 이 장 문항의 가장 가까운 복습일

	useEffect(() => {
		const rev = new Map(ids.map((id, i) => [id, revs[i]]));
		async function load() {
			// 읽은 소유자로 저장한다(사이에 다른 탭에서 로그인해도 로그인 전 풀이가 계정 진도가 되지 않게)
			const owner = await currentOwner();
			const all = await attemptsOf(owner);
			const m = new Map<string, boolean>();
			for (const a of [...all].sort((x, y) => x.answeredAt.localeCompare(y.answeredAt)))
				if (rev.get(a.questionId) === a.rev) m.set(a.questionId, a.correct);
			setLatest(m);
			setDue([...computeStates(all, rev).values()].map((s) => s.due).sort()[0] ?? null);
			if (m.size === ids.length) await saveProgress(chapter, { completed: true }, owner);
		}
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, [chapter]);

	const total = ids.length;
	const done = latest.size;
	const right = [...latest.values()].filter(Boolean).length;

	if (!end)
		return (
			<p className="chapter-score" aria-live="polite">
				{done === 0
					? `${total}문항이다. 푼 문제는 내일부터 오늘의 복습에 다시 나온다.`
					: `${total}문항 중 ${done}문항 풂 · 최근 결과 ${right}개 정답${done === total ? ' · 이 장 완료' : ''}`}
			</p>
		);

	const links = (want: (id: string) => boolean) =>
		ids.map((id, i) =>
			want(id) ? (
				<a key={id} href={`#q-${id}`}>
					{i + 1}번
				</a>
			) : null,
		);
	if (done < total)
		return (
			<div className="chapter-end">
				{done === 0 ? (
					<p>{total}문항을 모두 풀면 여기에 결과가 나오고 이 장이 완료된다.</p>
				) : (
					<p className="chapter-end-list">
						<span>
							{total}문항 중 {done}문항 풂. 남은 문제:
						</span>
						{links((id) => !latest.has(id))}
					</p>
				)}
			</div>
		);
	return (
		<div className="chapter-end is-done">
			<p className="chapter-end-title">
				이 장을 마쳤다. {total}문항 중 {right}개 정답
			</p>
			{right < total && (
				<p className="chapter-end-list">
					<span>틀린 문제:</span>
					{links((id) => latest.get(id) === false)}
				</p>
			)}
			{due && (
				<p>
					{due <= seoulDay(Date.now()) ? (
						<>
							이 장에 오늘 다시 풀 문제가 있다. <a href="/review/">복습하러 가기</a>
						</>
					) : (
						`이 장의 문제는 ${koDay(due)}부터 오늘의 복습에 다시 나온다.`
					)}
				</p>
			)}
			{next ? (
				<p className="chapter-end-next">
					<a className="edu-btn" href={next.href}>
						다음 장 읽기
					</a>
					<span>{next.name}</span>
				</p>
			) : (
				<p>이 과목의 마지막 장이다.</p>
			)}
		</div>
	);
}
