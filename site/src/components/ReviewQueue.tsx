// 오늘 복습할 문항과 오답노트.
import { useEffect, useState } from 'react';
import QuizItem from './QuizItem';
import { allQuestions, currentRevs, type Question } from '../lib/quiz';
import { computeStates, dueIds, koDay, nextDue, seoulDay, type QState } from '../lib/srs';
import { attempts, CHANGED, lastPage } from '../lib/store';

export default function ReviewQueue() {
	const [ready, setReady] = useState(false);
	const [states, setStates] = useState<Map<string, QState>>(new Map());
	const [today, setToday] = useState<Question[]>([]);
	// 오답노트 목록도 탭을 열 때 고정한다. 맞혀서 오답노트에서 빠진 문항이 해설과 함께 바로 사라지지 않게 한다.
	const [wrongIds, setWrongIds] = useState<string[]>([]);
	const [tab, setTab] = useState<'today' | 'wrong'>('today');
	const [chapter, setChapter] = useState('all');
	const [hasAny, setHasAny] = useState(false);
	const [resume, setResume] = useState<string | null>(null);

	useEffect(() => {
		async function load(first = false) {
			const all = await attempts();
			const s = computeStates(all, currentRevs());
			setStates(s);
			setHasAny(all.length > 0);
			setResume((await lastPage())?.path ?? null);
			// 오늘 목록은 처음 열 때 고정한다. 풀자마자 목록에서 사라지면 해설을 읽을 수 없다.
			if (first) {
				const ids = new Set(dueIds(s));
				setToday(allQuestions.filter((q) => ids.has(q.id)));
				setWrongIds(wrongOf(s));
			}
			setReady(true);
		}
		load(true);
		const onChange = () => load();
		window.addEventListener(CHANGED, onChange);
		return () => window.removeEventListener(CHANGED, onChange);
	}, []);

	if (!ready) return <p>불러오는 중…</p>;
	const wrong = allQuestions.filter((q) => wrongIds.includes(q.id));
	const openWrong = () => {
		setWrongIds(wrongOf(states));
		setTab('wrong');
	};
	const chapters = [...new Set(wrong.map((q) => q.id.slice(0, 4)))].sort();
	const shown = tab === 'today' ? today : wrong.filter((q) => chapter === 'all' || q.id.startsWith(chapter));
	// 오늘 목록 중 오늘 푼 문항 수(같은 날 다시 푼 것은 세지 않는다)
	const todayDay = seoulDay(Date.now());
	const doneToday = today.filter((q) => states.get(q.id)?.lastDay === todayDay).length;
	const next = nextDue(states);
	const nextText = next ? `다음 복습은 ${koDay(next.day)}(${next.count}문항)이다.` : '';
	const goOn = resume ? <a href={resume}>마지막으로 본 장 이어 읽기</a> : <a href="/ai/ch00/">0장부터 시작하기</a>;

	return (
		<div className="review not-content">
			<div className="review-tabs" role="group" aria-label="복습 목록">
				<button type="button" aria-pressed={tab === 'today'} onClick={() => setTab('today')}>
					오늘 복습 {today.length}
				</button>
				<button type="button" aria-pressed={tab === 'wrong'} onClick={openWrong}>
					오답노트 {tab === 'wrong' ? wrong.length : wrongOf(states).length}
				</button>
			</div>
			{tab === 'wrong' && chapters.length > 1 && (
				<label className="review-filter">
					장
					<select value={chapter} onChange={(e) => setChapter(e.target.value)}>
						<option value="all">전체</option>
						{chapters.map((c) => (
							<option key={c} value={c}>
								{c.slice(2)}장
							</option>
						))}
					</select>
				</label>
			)}
			{tab === 'today' && today.length > 0 && (
				<p className="review-progress" aria-live="polite">
					오늘 {today.length}문항 중 {doneToday}문항 완료
					{doneToday === today.length ? ` · 오늘 복습을 마쳤다. ${nextText}` : ` · 남은 문항 ${today.length - doneToday}`}
					{doneToday === today.length && <> {goOn}</>}
				</p>
			)}
			{shown.length === 0 ? (
				tab === 'wrong' ? (
					<p>오답노트가 비어 있다.</p>
				) : hasAny ? (
					<p>
						오늘 복습할 문항이 없다. {nextText} {goOn}
					</p>
				) : (
					<p>
						아직 푼 문항이 없다. 장을 읽으며 문제를 풀면 복습 일정이 생긴다. {goOn}
					</p>
				)
			) : (
				shown.map((q, i) => (
					<div key={q.id}>
						{tab === 'wrong' && !states.get(q.id)?.wrongNote && (
							<p className="review-left">맞혀서 오답노트에서 빠졌다. 다음에 오답노트를 열면 목록에 없다.</p>
						)}
						<QuizItem q={q} index={i} />
					</div>
				))
			)}
		</div>
	);
}

function wrongOf(s: Map<string, QState>) {
	return allQuestions.filter((q) => s.get(q.id)?.wrongNote).map((q) => q.id);
}
