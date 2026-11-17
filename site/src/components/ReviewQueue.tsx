// 오늘 복습할 문항, 오늘 푼 문제, 오답노트. 문항마다 어느 장인지 보이고 그 장으로 간다.
import { useEffect, useState } from 'react';
import QuizItem from './QuizItem';
import { plannedTitles } from '../data/course';
import { allQuestions, currentRevs, type Question } from '../lib/quiz';
import { computeStates, dueIds, effectiveTime, koDay, nextDue, seoulDay, type Attempt, type QState } from '../lib/srs';
import { attempts, CHANGED, lastPage } from '../lib/store';

// 오늘(서울 날짜) 푼 문항의 마지막 결과. 같은 문항을 여러 번 풀었으면 가장 늦은 것 하나만
type DoneToday = { correct: boolean };

export default function ReviewQueue() {
	const [ready, setReady] = useState(false);
	const [states, setStates] = useState<Map<string, QState>>(new Map());
	const [today, setToday] = useState<Question[]>([]);
	const [done, setDone] = useState<Map<string, DoneToday>>(new Map());
	// 오답노트 목록도 탭을 열 때 고정한다. 맞혀서 오답노트에서 빠진 문항이 해설과 함께 바로 사라지지 않게 한다.
	const [wrongIds, setWrongIds] = useState<string[]>([]);
	const [tab, setTab] = useState<'today' | 'done' | 'wrong'>('today');
	const [chapter, setChapter] = useState('all');
	const [hasAny, setHasAny] = useState(false);
	const [resume, setResume] = useState<string | null>(null);

	useEffect(() => {
		async function load(first = false) {
			const all = await attempts();
			const s = computeStates(all, currentRevs());
			setStates(s);
			setDone(doneToday(all, currentRevs()));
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
	const doneList = allQuestions.filter((q) => done.has(q.id));
	const openWrong = () => {
		setWrongIds(wrongOf(states));
		setTab('wrong');
	};
	const chapters = [...new Set(wrong.map((q) => q.id.slice(0, 4)))].sort();
	const shown = tab === 'today' ? today : tab === 'done' ? doneList : wrong.filter((q) => chapter === 'all' || q.id.startsWith(chapter));
	// 오늘 목록 중 오늘 푼 문항 수(같은 날 다시 푼 것은 세지 않는다)
	const todayDay = seoulDay(Date.now());
	const doneInToday = today.filter((q) => states.get(q.id)?.lastDay === todayDay).length;
	const next = nextDue(states);
	const nextText = next ? `다음 복습은 ${koDay(next.day)}(${next.count}문항)이다.` : '';
	const goOn = resume ? <a href={resume}>마지막으로 본 장 이어 읽기</a> : <a href="/ai/ch00/">0장부터 시작하기</a>;

	return (
		<div className="review not-content">
			<div className="review-tabs" role="group" aria-label="복습 목록">
				<button type="button" aria-pressed={tab === 'today'} onClick={() => setTab('today')}>
					오늘 복습 {today.length}
				</button>
				<button type="button" aria-pressed={tab === 'done'} onClick={() => setTab('done')}>
					오늘 푼 문제 {doneList.length}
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
					오늘 {today.length}문항 중 {doneInToday}문항 완료
					{doneInToday === today.length ? ` · 오늘 복습을 마쳤다. ${nextText}` : ` · 남은 문항 ${today.length - doneInToday}`}
					{doneInToday === today.length && <> {goOn}</>}
				</p>
			)}
			{shown.length === 0 ? (
				tab === 'wrong' ? (
					<p>오답노트가 비어 있다.</p>
				) : tab === 'done' ? (
					<p>오늘 푼 문제가 없다. {goOn}</p>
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
						<ChapterLink id={q.id} />
						{tab === 'done' && (
							<p className={`review-done ${done.get(q.id)?.correct ? 'ok' : 'no'}`}>
								{done.get(q.id)?.correct ? '맞힘' : '틀림'}
								{states.get(q.id) && ` · 다음 복습 ${koDay(states.get(q.id)!.due)}`}
							</p>
						)}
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

// ch04-i03 → "4장 · 학습이란: 선형 회귀를 직접" (그 장으로 가는 링크)
function ChapterLink({ id }: { id: string }) {
	const ch = id.slice(0, 4);
	const n = Number(ch.slice(2));
	const title = plannedTitles[n];
	return (
		<a className="review-chapter" href={`/ai/${ch}/`}>
			{n}장{title && ` · ${title}`}
		</a>
	);
}

function wrongOf(s: Map<string, QState>) {
	return allQuestions.filter((q) => s.get(q.id)?.wrongNote).map((q) => q.id);
}

// 오늘 푼 문항 → 가장 늦은 풀이의 결과(문항마다 하나)
// 현재 판(rev)의 풀이만 센다. 문항을 고치면 옛 판의 결과는 지금 문항의 결과가 아니다(복습 일정도 현재 판만 본다).
function doneToday(all: Attempt[], revs: Map<string, number>) {
	const now = Date.now();
	const day = seoulDay(now);
	const m = new Map<string, DoneToday & { t: number }>();
	for (const a of all) {
		if (revs.get(a.questionId) !== a.rev) continue;
		const t = effectiveTime(a, now);
		if (seoulDay(t) !== day) continue;
		const o = m.get(a.questionId);
		if (!o || t >= o.t) m.set(a.questionId, { correct: a.correct, t });
	}
	return m;
}
