// 채용 공고 트래커: 마감순 목록(D-day)·필터·관심과 지원 단계·지원 현황·월 달력.
// 공고는 daily/jobs/jobs.json(빌드 때 props로 받는다), 관심·지원 단계·메모는 이 기기의 localStorage에만 저장한다.
import { useEffect, useMemo, useState } from 'react';
import { useJobClock } from './useJobClock';
import { STAGES, TRACK_KEY as KEY, byDeadline, dinfo, isEntry, isOver, isUG, safeHref, type Stage, type TrackerJob } from '../lib/jobs';

interface Props { jobs: TrackerJob[]; categories: Record<string, string>; updated: string; builtOn: string }
interface Rec { fav?: boolean; stage?: Stage; memo?: string }
type Track = Record<string, Rec>;
type View = 'list' | 'board' | 'cal';

const OK_ID = /^[A-Za-z0-9_.~:@+-]{1,100}$/;

function loadTrack(): Track {
	try {
		const raw = JSON.parse(localStorage.getItem(KEY) ?? '{}');
		const out: Track = {};
		for (const [id, v] of Object.entries(raw ?? {})) {
			if (!OK_ID.test(id) || !v || typeof v !== 'object') continue;
			const r = v as Rec;
			out[id] = {
				fav: r.fav === true,
				stage: (STAGES as readonly string[]).includes(r.stage ?? '') ? r.stage : '',
				memo: typeof r.memo === 'string' ? r.memo.slice(0, 500) : '',
			};
		}
		return out;
	} catch {
		return {};
	}
}

const WEEK = ['일', '월', '화', '수', '목', '금', '토'];

export default function JobTracker({ jobs, categories, updated, builtOn }: Props) {
	const today = useJobClock(builtOn);
	const [track, setTrack] = useState<Track>({});
	const [view, setView] = useState<View>('list');
	const [cat, setCat] = useState('all');
	const [q, setQ] = useState('');
	const [f, setF] = useState({ entry: false, ug: false, hide: true, fav: false });
	const [month, setMonth] = useState('');

	useEffect(() => {
		setTrack(loadTrack());
		// 다른 탭에서 고치거나 "이 기기 기록 지우기"로 지우면 따라간다(이 탭의 옛 값이 지운 기록을 되살리지 않게)
		const sync = (e: StorageEvent) => {
			if (e.key === KEY || e.key === null) setTrack(loadTrack());
		};
		window.addEventListener('storage', sync);
		return () => window.removeEventListener('storage', sync);
	}, []);

	const patch = (id: string, ch: Rec) =>
		setTrack((t) => {
			const next = { ...t, [id]: { ...t[id], ...ch } };
			const r = next[id];
			if (!r.fav && !r.stage && !r.memo) delete next[id];
			try {
				localStorage.setItem(KEY, JSON.stringify(next));
			} catch {
				/* 저장 공간이 없으면 이번 화면에서만 유지 */
			}
			return next;
		});

	const rows = useMemo(() => {
		const words = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
		return jobs
			.map((j, i) => [j, i] as [TrackerJob, number])
			.filter(([j]) => cat === 'all' || j.cat === cat)
			.filter(([j]) => !f.entry || isEntry(j))
			.filter(([j]) => !f.ug || isUG(j))
			.filter(([j]) => !f.hide || !isOver(j, today))
			.filter(([j]) => !f.fav || track[j.id]?.fav)
			.filter(([j]) => {
				if (!words.length) return true;
				const hay = [j.title, j.company, j.level, j.desc, ...(j.tags ?? [])].join(' ').toLowerCase();
				return words.every((w) => hay.includes(w));
			})
			.sort(byDeadline(today))
			.map(([j]) => j);
	}, [jobs, cat, f, q, today, track]);

	const hidden = jobs.filter((j) => isOver(j, today)).length;
	const toggle = (k: keyof typeof f) => setF((v) => ({ ...v, [k]: !v[k] }));

	return (
		<div className="tracker not-content">
			<div className="review-tabs" role="group" aria-label="보기">
				{(
					[
						['list', '공고 목록'],
						['board', '지원 현황'],
						['cal', '달력'],
					] as [View, string][]
				).map(([v, label]) => (
					<button key={v} type="button" aria-pressed={view === v} onClick={() => setView(v)}>
						{label}
					</button>
				))}
			</div>

			{view !== 'board' && (
				<div className="tracker-filters">
					<label className="tracker-field">
						<span>직군</span>
						<select value={cat} onChange={(e) => setCat(e.target.value)}>
							<option value="all">전체</option>
							{Object.entries(categories).map(([k, v]) => (
								<option key={k} value={k}>
									{v}
								</option>
							))}
						</select>
					</label>
					<label className="tracker-field tracker-search">
						<span>검색</span>
						<input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="회사, 직무, 기술" />
					</label>
					<div className="tracker-checks" role="group" aria-label="거르기">
						<label><input type="checkbox" checked={f.entry} onChange={() => toggle('entry')} /> 신입 가능</label>
						<label><input type="checkbox" checked={f.ug} onChange={() => toggle('ug')} /> 학부 지원 가능</label>
						<label><input type="checkbox" checked={f.fav} onChange={() => toggle('fav')} /> ★ 관심만</label>
						<label><input type="checkbox" checked={f.hide} onChange={() => toggle('hide')} /> 마감 지난 공고 숨기기{hidden ? ` (${hidden}건)` : ''}</label>
					</div>
				</div>
			)}

			{view === 'list' && <List rows={rows} today={today} track={track} patch={patch} categories={categories} />}
			{view === 'board' && <Board jobs={jobs} today={today} track={track} patch={patch} />}
			{view === 'cal' && <Calendar rows={rows} today={today} month={month || today.slice(0, 7)} setMonth={setMonth} track={track} />}

			<p className="tracker-foot">
				공고 {jobs.length}건, {updated} 갱신. 관심·지원 단계·메모는 이 기기의 브라우저에만 저장된다(로그인 동기화 없음).
			</p>
		</div>
	);
}

function Badge({ job, today }: { job: TrackerJob; today: string }) {
	const x = dinfo(job, today);
	return (
		<span className={`tracker-dday ${x.tone}`}>
			<strong>{x.label}</strong>
			<span>{x.sub}</span>
		</span>
	);
}

function FavButton({ id, on, patch, title }: { id: string; on: boolean; patch: (id: string, ch: Rec) => void; title: string }) {
	return (
		<button type="button" className={`tracker-fav${on ? ' on' : ''}`} aria-pressed={on} aria-label={`관심: ${title}`} onClick={() => patch(id, { fav: !on })}>
			{on ? '★' : '☆'}
		</button>
	);
}

function List({ rows, today, track, patch, categories }: { rows: TrackerJob[]; today: string; track: Track; patch: (id: string, ch: Rec) => void; categories: Record<string, string> }) {
	if (!rows.length) return <p className="tracker-empty">조건에 맞는 공고가 없다. 거르기를 풀어 본다.</p>;
	return (
		<ol className="tracker-list">
			{rows.map((j) => {
				const t = track[j.id] ?? {};
				const href = safeHref(j.url);
				return (
					<li key={j.id} className={`tracker-card${isOver(j, today) ? ' over' : ''}`}>
						<div className="tracker-card-head">
							<Badge job={j} today={today} />
							<div className="tracker-card-title">
								<p className="tracker-company">
									{j.company} · {categories[j.cat] ?? j.cat}
								</p>
								<h3>
									{href ? (
										<a href={href} rel="noopener noreferrer" target="_blank">
											{j.title}
											<span className="sr-only"> (새 창)</span>
										</a>
									) : (
										j.title
									)}
								</h3>
							</div>
							<FavButton id={j.id} on={!!t.fav} patch={patch} title={j.title} />
						</div>
						{j.level && <p className="tracker-level">{j.level}</p>}
						{j.desc && <p className="tracker-desc">{j.desc}</p>}
						<p className="tracker-meta">
							{j.loc && <span>{j.loc}</span>}
							{j.opens && <span>접수 시작 {j.opens}</span>}
							{j.source && <span>출처 {j.source}</span>}
							{j.found && <span>찾은 날 {j.found}</span>}
						</p>
						{j.tags && j.tags.length > 0 && (
							<ul className="tracker-tags" aria-label="태그">
								{j.tags.map((g) => (
									<li key={g}>{g}</li>
								))}
							</ul>
						)}
						<div className="tracker-stages" role="group" aria-label={`지원 단계: ${j.title}`}>
							{(['', ...STAGES] as Stage[]).map((s) => (
								<button key={s || 'none'} type="button" aria-pressed={(t.stage ?? '') === s} onClick={() => patch(j.id, { stage: s })}>
									{s || '단계 없음'}
								</button>
							))}
						</div>
						<Memo title={j.title} memo={t.memo ?? ''} save={(memo) => patch(j.id, { memo })} />
					</li>
				);
			})}
		</ol>
	);
}

// 쓰는 대로 저장한다(칸을 벗어나지 않고 다른 페이지로 가도 남는다)
function Memo({ title, memo, save }: { title: string; memo: string; save: (memo: string) => void }) {
	const [open, setOpen] = useState<boolean | null>(null); // null: 아직 여닫지 않음. 메모가 있으면 펼친다
	return (
		<details className="tracker-memo" open={open ?? !!memo} onToggle={(e) => setOpen(e.currentTarget.open)}>
			<summary>메모</summary>
			<textarea aria-label={`메모: ${title}`} maxLength={500} rows={2} value={memo} onChange={(e) => save(e.target.value)} />
		</details>
	);
}

function Board({ jobs, today, track, patch }: { jobs: TrackerJob[]; today: string; track: Track; patch: (id: string, ch: Rec) => void }) {
	const cols: [string, (r: Rec) => boolean][] = [['★ 관심', (r) => !!r.fav], ...STAGES.map((s) => [s, (r: Rec) => r.stage === s] as [string, (r: Rec) => boolean])];
	const mine = jobs.filter((j) => track[j.id]?.fav || track[j.id]?.stage);
	if (!mine.length) return <p className="tracker-empty">공고 목록에서 ☆ 관심을 누르거나 지원 단계를 고르면 여기에 모인다.</p>;
	return (
		<div className="tracker-board">
			{cols.map(([label, has]) => {
				const list = mine.filter((j) => has(track[j.id] ?? {})).sort((a, b) => byDeadline(today)([a, 0], [b, 0]));
				return (
					<section key={label} aria-label={label}>
						<h3>
							{label} <span>{list.length}</span>
						</h3>
						{list.map((j) => (
							<div key={j.id} className="tracker-mini">
								<p>
									<strong>{j.title}</strong>
									<br />
									{j.company}
								</p>
								<Badge job={j} today={today} />
								<label>
									<span className="sr-only">지원 단계: {j.title}</span>
									<select value={track[j.id]?.stage ?? ''} onChange={(e) => patch(j.id, { stage: e.target.value as Stage })}>
										{(['', ...STAGES] as Stage[]).map((s) => (
											<option key={s || 'none'} value={s}>
												{s || '단계 없음'}
											</option>
										))}
									</select>
								</label>
							</div>
						))}
					</section>
				);
			})}
		</div>
	);
}

function Calendar({ rows, today, month, setMonth, track }: { rows: TrackerJob[]; today: string; month: string; setMonth: (m: string) => void; track: Track }) {
	const [y, m] = month.split('-').map(Number);
	const first = new Date(Date.UTC(y, m - 1, 1));
	const days = new Date(Date.UTC(y, m, 0)).getUTCDate();
	const lead = first.getUTCDay();
	const shift = (n: number) => {
		const d = new Date(Date.UTC(y, m - 1 + n, 1));
		setMonth(d.toISOString().slice(0, 7));
	};
	const events = new Map<string, { job: TrackerJob; kind: '마감' | '접수 시작' }[]>();
	const add = (date: string | undefined, job: TrackerJob, kind: '마감' | '접수 시작') => {
		if (!date || !date.startsWith(month)) return;
		events.set(date, [...(events.get(date) ?? []), { job, kind }]);
	};
	for (const j of rows) {
		const x = dinfo(j, today);
		if (x.kind === 'date') add(x.date, j, '마감');
		add(j.opens?.slice(0, 10), j, '접수 시작');
	}
	const cells = [...Array(lead).fill(null), ...Array.from({ length: days }, (_, i) => i + 1)];
	return (
		<div className="tracker-cal">
			<div className="tracker-cal-nav">
				<button type="button" onClick={() => shift(-1)} aria-label="이전 달">
					‹
				</button>
				<h3 aria-live="polite">
					{y}년 {m}월
				</h3>
				<button type="button" onClick={() => shift(1)} aria-label="다음 달">
					›
				</button>
				<button type="button" onClick={() => setMonth(today.slice(0, 7))}>
					이번 달
				</button>
			</div>
			<div className="tracker-cal-grid" role="list">
				{WEEK.map((w) => (
					<div key={w} className="tracker-cal-week" aria-hidden="true">
						{w}
					</div>
				))}
				{cells.map((d, i) => {
					if (d === null) return <div key={`e${i}`} className="tracker-cal-day empty" aria-hidden="true" />;
					const date = `${month}-${String(d).padStart(2, '0')}`;
					const ev = events.get(date) ?? [];
					return (
						<div key={date} role="listitem" className={`tracker-cal-day${date === today.slice(0, 10) ? ' today' : ''}`} aria-label={`${m}월 ${d}일${ev.length ? `, 일정 ${ev.length}개` : ''}`}>
							<span className="tracker-cal-num">{d}</span>
							{ev.map(({ job, kind }) => (
								<span key={job.id + kind} className={`tracker-cal-ev ${kind === '마감' ? 'due' : 'open'}${track[job.id]?.fav ? ' fav' : ''}`}>
									{track[job.id]?.fav ? '★ ' : ''}
									{kind === '마감' ? '' : '시작 '}
									{job.company}
								</span>
							))}
						</div>
					);
				})}
			</div>
			<p className="tracker-foot">달력은 위 거르기를 따른다. 마감일이 정해진 공고만 나온다.</p>
		</div>
	);
}
