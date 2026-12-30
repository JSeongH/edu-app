// 문항 하나. 서버 렌더 결과만으로도(JS 없이) 문항·보기·정답(펼치기)이 보이고,
// 화면에 들어오면 채점·기록 기능이 붙는다.
import { useEffect, useId, useState } from 'react';
import { answerLabel, isCorrect, type Question } from '../lib/quiz';
import { effectiveTime, koDay, seoulDay } from '../lib/srs';
import { attempts, CHANGED, record } from '../lib/store';

const TYPE_LABEL = { mcq: '객관식', ox: 'O/X', blank: '빈칸', predict: '결과 예측' } as const;

// 손으로 그은 모양이라 끝이 딱 맞지 않는다
function PenMark({ ok, still }: { ok: boolean; still: boolean }) {
	return (
		<svg className={`quiz-mark${still ? ' is-still' : ''}`} viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
			<path pathLength={1} d={ok ? 'M62 6C30-2 4 20 5 52c1 30 24 45 50 43 28-2 43-24 40-50C92 20 72 4 44 9' : 'M88 4C64 34 40 66 10 97'} />
		</svg>
	);
}

// solved: 이미 푼 결과. 주면 내 답과 정답, 해설이 펼쳐진 채로 시작하고 "다시 풀기"로 비운다(오늘 푼 문제)
export interface Solved {
	correct: boolean;
	answer: unknown;
}

export default function QuizItem({ q, index, solved }: { q: Question; index?: number; solved?: Solved }) {
	const [live, setLive] = useState(false);
	const [pick, setPick] = useState<number | boolean | null>(typeof solved?.answer === 'number' || typeof solved?.answer === 'boolean' ? solved.answer : null);
	const [again, setAgain] = useState(false);
	const [text, setText] = useState(typeof solved?.answer === 'string' ? solved.answer : '');
	const [result, setResult] = useState<boolean | null>(solved?.correct ?? null);
	const [last, setLast] = useState<{ correct: boolean; day: string } | null>(null);
	const name = useId();
	useEffect(() => {
		setLive(true);
		// 이 문항(현재 rev)의 가장 최근 기록. 다시 방문했을 때 이미 푼 문항인지 보이게 한다.
		async function load() {
			const now = Date.now();
			const mine = (await attempts()).filter((a) => a.questionId === q.key && a.rev === q.rev);
			if (!mine.length) return setLast(null);
			const a = mine.reduce((x, y) => (effectiveTime(y, now) >= effectiveTime(x, now) ? y : x));
			setLast({ correct: a.correct, day: seoulDay(effectiveTime(a, now)) });
		}
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, [q.key, q.rev]);

	const options: { value: number | boolean; num: string; html: string }[] =
		q.type === 'ox'
			? [
					{ value: true, num: 'O', html: '참' },
					{ value: false, num: 'X', html: '거짓' },
				]
			: q.choicesHtml.map((html, i) => ({ value: i, num: String(i + 1), html }));

	const given = q.type === 'blank' ? text : pick;
	const ready = q.type === 'blank' ? text.trim() !== '' : pick !== null;

	async function submit(e: React.FormEvent) {
		e.preventDefault();
		if (!ready || result !== null) return;
		const ok = isCorrect(q, given as number | boolean | string);
		setResult(ok);
		await record(q.key, q.rev, ok, given); // 기록 키(과목 접두, src/lib/subject.ts)
	}

	function retry() {
		setResult(null);
		setAgain(true);
		setPick(null);
		setText('');
	}

	return (
		<form className="quiz" id={`q-${q.key}`} data-qid={q.key} onSubmit={submit} aria-labelledby={`${name}-p`}>
			<p className="quiz-meta">
				{/* 번호 위에(본문 중간 문항은 유형 이름 옆에) 빨간 색연필로 채점한다. 결과 글은 아래 해설이 알린다 */}
				<span className={`quiz-no${index !== undefined ? ' is-num' : ''}`}>
					{index !== undefined ? (
						<>
							<span className="sr-only">문제 </span>
							{index + 1}
						</>
					) : (
						TYPE_LABEL[q.type]
					)}
					{result !== null && <PenMark ok={result} still={!!solved && !again} />}
				</span>
				{index !== undefined && <span>{TYPE_LABEL[q.type]}</span>}
				{live && last && result === null && !solved && (
					<span className={`quiz-last ${last.correct ? 'ok' : 'no'}`}>
						이전에 풂: {last.correct ? '정답' : '오답'}({koDay(last.day)})
					</span>
				)}
			</p>
			<div id={`${name}-p`} className="quiz-prompt" dangerouslySetInnerHTML={{ __html: q.promptHtml }} />
			{q.code && (
				<pre className="quiz-code" tabIndex={0}>
					<code>{q.code}</code>
				</pre>
			)}
			{q.type === 'blank' ? (
				<label className="quiz-blank">
					<span>답</span>
					<input value={text} onChange={(e) => setText(e.target.value)} disabled={result !== null} autoComplete="off" autoCapitalize="none" autoCorrect="off" spellCheck={false} maxLength={200} />
				</label>
			) : (
				<fieldset className="quiz-choices" disabled={result !== null}>
					<legend className="sr-only">보기</legend>
					{options.map((o, i) => {
						const state =
							result === null ? '' : o.value === q.answer ? 'is-answer' : o.value === pick ? 'is-wrong' : '';
						return (
							<label key={i} className={`quiz-choice ${state}`}>
								<input type="radio" name={name} checked={pick === o.value} onChange={() => setPick(o.value)} />
								<span className="quiz-num">{o.num}</span>
								<span>
									{state && <b className="choice-status">{state === 'is-wrong' ? '내 답' : pick === o.value ? '내 답 · 정답' : '정답'}</b>}
									<span dangerouslySetInnerHTML={{ __html: o.html }} />
								</span>
							</label>
						);
					})}
				</fieldset>
			)}
			{live ? (
				<>
					<div aria-live="polite">
						{result !== null && (
							<div className={`quiz-feedback ${result ? 'ok' : 'no'}`}>
								<p className="quiz-verdict">
									{result ? '정답이다.' : `틀렸다. 정답: ${answerLabel(q)}`}
								</p>
								<div dangerouslySetInnerHTML={{ __html: q.explanationHtml }} />
								{q.docs && (
									<p>
										<a href={q.docs}>공식 문서</a>
									</p>
								)}
							</div>
						)}
					</div>
					<div className="quiz-actions">
						{result === null ? (
							<button type="submit" disabled={!ready}>
								채점하기
							</button>
						) : (
							<button type="button" onClick={retry}>
								다시 풀기
							</button>
						)}
					</div>
				</>
			) : (
				<details className="quiz-static">
					<summary>정답과 해설</summary>
					<p className="quiz-verdict">정답: {answerLabel(q)}</p>
					<div dangerouslySetInnerHTML={{ __html: q.explanationHtml }} />
				</details>
			)}
		</form>
	);
}
