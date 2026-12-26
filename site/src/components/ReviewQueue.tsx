// 오늘 복습할 문항, 오늘 푼 문제, 오답노트. 문항마다 어느 장인지 보이고 그 장으로 간다.
// 상태는 기록 키(q.key, src/lib/subject.ts)로 센다. 과목이 여럿이면 과목 고르기가 보이고 장 표시에 과목 이름이 붙는다.
import { useEffect, useState } from 'react';
import QuizItem, { type Solved } from './QuizItem';
import { allQuestions as everyQuestion, currentRevs, type Question } from '../lib/quiz';
import { computeStates, dueIds, effectiveTime, koDay, nextDue, seoulDay, type Attempt, type QState } from '../lib/srs';
import { resumeFrom, type Resume } from '../lib/resume';
import { attempts, CHANGED, lastPage, progress } from '../lib/store';
import { chapterHref, chapterKeyOf, parseKey } from '../lib/subject';

// 빌드에 올라간 과목(src/lib/catalog.ts의 builtSubjects)
export interface ReviewSubject {
	id: string;
	label: string;
	first: string; // 첫 장 주소
	chapters: string[]; // 웹에 올라간 장
	titles: Record<string, string>; // ch04 → 장 제목
}

// 오늘(서울 날짜) 푼 문항의 마지막 결과. 같은 문항을 여러 번 풀었으면 가장 늦은 것 하나만
type DoneToday = Solved;

export default function ReviewQueue({ subjects }: { subjects: ReviewSubject[] }) {
	const [ready, setReady] = useState(false);
	const [states, setStates] = useState<Map<string, QState>>(new Map());
	const [today, setToday] = useState<Question[]>([]);
	const [done, setDone] = useState<Map<string, DoneToday>>(new Map());
	// 오답노트 목록도 탭을 열 때 고정한다. 맞혀서 오답노트에서 빠진 문항이 해설과 함께 바로 사라지지 않게 한다.
	const [wrongIds, setWrongIds] = useState<string[]>([]);
	const [tab, setTab] = useState<'today' | 'done' | 'wrong'>('today');
	const [subject, setSubject] = useState('all');
	const [chapter, setChapter] = useState('all');
	const [hasAny, setHasAny] = useState(false);
	const [resume, setResume] = useState<Resume | null>(null);
	const built = new Set(subjects.map((s) => s.id));
	const multi = subjects.length > 1;

	useEffect(() => {
		async function load(first = false) {
			const all = await attempts();
			const s = computeStates(all, currentRevs());
			setStates(s);
			setDone(doneToday(all, currentRevs()));
			setHasAny(all.length > 0);
			setResume(resumeFrom((await lastPage())?.path, await progress(), subjects));
			// 오늘 목록은 처음 열 때 고정한다. 풀자마자 목록에서 사라지면 해설을 읽을 수 없다.
			if (first) {
				const ids = new Set(dueIds(s));
				setToday(everyQuestion.filter((q) => built.has(q.subject) && ids.has(q.key)));
				setWrongIds(wrongOf(everyQuestion, s));
			}
			setReady(true);
		}
		load(true);
		const onChange = () => load();
		window.addEventListener(CHANGED, onChange);
		return () => window.removeEventListener(CHANGED, onChange);
	}, []);

	if (!ready) return <p>불러오는 중…</p>;
	// 고른 과목의 문항(전체면 빌드에 올라간 모든 과목)
	const inSubject = (q: Question) => built.has(q.subject) && (subject === 'all' || q.subject === subject);
	const allQuestions = everyQuestion.filter(inSubject);
	const todayShown = today.filter(inSubject);
	const wrong = allQuestions.filter((q) => wrongIds.includes(q.key));
	const doneList = allQuestions.filter((q) => done.has(q.key));
	const openWrong = () => {
		setWrongIds(wrongOf(everyQuestion, states));
		setTab('wrong');
	};
	const chapters = [...new Set(wrong.map((q) => chapterKeyOf(q.key)!))].sort();
	const shown = tab === 'today' ? todayShown : tab === 'done' ? doneList : wrong.filter((q) => chapter === 'all' || chapterKeyOf(q.key) === chapter);
	// 오늘 목록 중 오늘 푼 문항 수(같은 날 다시 푼 것은 세지 않는다)
	const todayDay = seoulDay(Date.now());
	const doneInToday = todayShown.filter((q) => states.get(q.key)?.lastDay === todayDay).length;
	// 다음 복습일: 고른 과목의 문항만 본다
	const keys = new Set(allQuestions.map((q) => q.key));
	const next = nextDue(new Map([...states].filter(([k]) => keys.has(k))));
	const nextText = next ? `다음 복습은 ${koDay(next.day)}(${next.count}문항)이다.` : '';
	const start = subjects.find((s) => s.id === subject) ?? subjects[0];
	const goOn = resume?.kind === 'finished' ? null : resume ? (
		<a href={resume.href}>{resume.kind === 'next' ? '다음 장 읽기' : '마지막으로 본 장 이어 읽기'}</a>
	) : start ? (
		<a href={start.first}>{start.id === 'ai' ? '0장부터 시작하기' : `${start.label} 첫 장부터 시작하기`}</a>
	) : null;
	const labelOf = (id: string) => subjects.find((s) => s.id === id)?.label ?? id;
	// 오답노트 장 고르기의 이름: 과목이 여럿이고 전체를 보는 중이면 과목 이름을 붙인다
	const chapterName = (key: string) => {
		const p = parseKey(key)!;
		return `${multi && subject === 'all' ? `${labelOf(p.subject)} ` : ''}${p.local.slice(2)}장`;
	};

	return (
		<div className="review not-content">
			<div className="review-tabs" role="group" aria-label="복습 목록">
				<button type="button" aria-pressed={tab === 'today'} onClick={() => setTab('today')}>
					오늘 복습 {todayShown.length}
				</button>
				<button type="button" aria-pressed={tab === 'done'} onClick={() => setTab('done')}>
					오늘 푼 문제 {doneList.length}
				</button>
				<button type="button" aria-pressed={tab === 'wrong'} onClick={openWrong}>
					오답노트 {tab === 'wrong' ? wrong.length : wrongOf(allQuestions, states).length}
				</button>
			</div>
			{multi && (
				<label className="review-filter">
					과목
					<select
						value={subject}
						onChange={(e) => {
							setSubject(e.target.value);
							setChapter('all');
						}}
					>
						<option value="all">전체</option>
						{subjects.map((s) => (
							<option key={s.id} value={s.id}>
								{s.label}
							</option>
						))}
					</select>
				</label>
			)}
			{tab === 'wrong' && chapters.length > 1 && (
				<label className="review-filter">
					장
					<select value={chapter} onChange={(e) => setChapter(e.target.value)}>
						<option value="all">전체</option>
						{chapters.map((c) => (
							<option key={c} value={c}>
								{chapterName(c)}
							</option>
						))}
					</select>
				</label>
			)}
			{tab === 'today' && todayShown.length > 0 && (
				<p className="review-progress" aria-live="polite">
					오늘 {todayShown.length}문항 중 {doneInToday}문항 완료
					{doneInToday === todayShown.length ? ` · 오늘 복습을 마쳤다. ${nextText}` : ` · 남은 문항 ${todayShown.length - doneInToday}`}
					{doneInToday === todayShown.length && <> {goOn}</>}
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
					// 탭마다 따로 그린다. 오늘 푼 문항은 내 답과 해설부터 보이고, 오답노트는 다시 풀도록 비워 둔다
					<div key={`${tab} ${q.key}`}>
						<ChapterLink q={q} subjects={subjects} withSubject={multi} />
						{tab === 'done' && (
							<p className={`review-done ${done.get(q.key)?.correct ? 'ok' : 'no'}`}>
								{done.get(q.key)?.correct ? '맞힘' : '틀림'}
								{states.get(q.key) && ` · 다음 복습 ${koDay(states.get(q.key)!.due)}`}
							</p>
						)}
						{tab === 'wrong' && !states.get(q.key)?.wrongNote && (
							<p className="review-left">맞혀서 오답노트에서 빠졌다. 다음에 오답노트를 열면 목록에 없다.</p>
						)}
						<QuizItem q={q} index={i} solved={tab === 'wrong' ? undefined : done.get(q.key)} />
					</div>
				))
			)}
		</div>
	);
}

// ch04-i03 → "4장 · 학습이란: 선형 회귀를 직접" (그 장으로 가는 링크). 과목이 여럿이면 앞에 과목 이름을 붙인다.
function ChapterLink({ q, subjects, withSubject }: { q: Question; subjects: ReviewSubject[]; withSubject: boolean }) {
	const ch = q.id.slice(0, 4);
	const n = Number(ch.slice(2));
	const s = subjects.find((x) => x.id === q.subject);
	const title = s?.titles[ch];
	return (
		<a className="review-chapter" href={chapterHref(q.subject, ch)}>
			{withSubject && `${s?.label ?? q.subject} · `}
			{n}장{title && ` · ${title}`}
		</a>
	);
}

function wrongOf(qs: Question[], s: Map<string, QState>) {
	return qs.filter((q) => s.get(q.key)?.wrongNote).map((q) => q.key);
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
		if (!o || t >= o.t) m.set(a.questionId, { correct: a.correct, answer: a.answer, t });
	}
	return m;
}
