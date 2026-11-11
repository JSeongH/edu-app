// 오늘 복습할 문항과 오답노트.
import { useEffect, useState } from 'react';
import QuizItem from './QuizItem';
import { allQuestions, currentRevs, type Question } from '../lib/quiz';
import { computeStates, dueIds, type QState } from '../lib/srs';
import { attempts, CHANGED } from '../lib/store';

export default function ReviewQueue() {
	const [ready, setReady] = useState(false);
	const [states, setStates] = useState<Map<string, QState>>(new Map());
	const [today, setToday] = useState<Question[]>([]);
	const [tab, setTab] = useState<'today' | 'wrong'>('today');
	const [chapter, setChapter] = useState('all');

	useEffect(() => {
		async function load(first = false) {
			const s = computeStates(await attempts(), currentRevs());
			setStates(s);
			// 오늘 목록은 처음 열 때 고정한다. 풀자마자 목록에서 사라지면 해설을 읽을 수 없다.
			if (first) {
				const ids = new Set(dueIds(s));
				setToday(allQuestions.filter((q) => ids.has(q.id)));
			}
			setReady(true);
		}
		load(true);
		const onChange = () => load();
		window.addEventListener(CHANGED, onChange);
		return () => window.removeEventListener(CHANGED, onChange);
	}, []);

	if (!ready) return <p>불러오는 중…</p>;
	const wrong = allQuestions.filter((q) => states.get(q.id)?.wrongNote);
	const chapters = [...new Set(wrong.map((q) => q.id.slice(0, 4)))].sort();
	const shown = tab === 'today' ? today : wrong.filter((q) => chapter === 'all' || q.id.startsWith(chapter));

	return (
		<div className="review not-content">
			<div className="review-tabs" role="tablist">
				<button role="tab" aria-selected={tab === 'today'} onClick={() => setTab('today')}>
					오늘 복습 {today.length}
				</button>
				<button role="tab" aria-selected={tab === 'wrong'} onClick={() => setTab('wrong')}>
					오답노트 {wrong.length}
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
			{shown.length === 0 ? (
				<p>{tab === 'today' ? '오늘 복습할 문항이 없다. 장을 읽고 문제를 풀면 복습 일정이 생긴다.' : '오답노트가 비어 있다.'}</p>
			) : (
				shown.map((q, i) => <QuizItem key={q.id} q={q} index={i} />)
			)}
		</div>
	);
}
