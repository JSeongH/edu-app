// 첫 화면: 오늘 할 공부(이어서 볼 장과 오늘의 복습)를 맨 위에, 그 아래 과목마다 장 칸으로 진도를 보여 준다. 로그인 뒤 아직 안 올린 로그인 전 기록이 있으면 위에 알린다.
// 진도와 복습 수는 과목마다 따로 센다(기록 키의 과목으로 나눈다, src/lib/subject.ts).
import { useEffect, useState } from 'react';
import GuestUpload from './GuestUpload';
import { currentRevs } from '../lib/quiz';
import { resumeFrom, type Resume } from '../lib/resume';
import { computeStates, dueIds, koDay, nextDue } from '../lib/srs';
import { attempts, CHANGED, lastPage, progress } from '../lib/store';
import { parseKey, subjectOfKey } from '../lib/subject';

// 빌드에 올라간 과목(src/lib/catalog.ts의 builtSubjects에서 필요한 것만)
export interface DashSubject {
	id: string;
	label: string;
	home: string;
	first: string;
	chapters: string[]; // 웹에 올라간 장
	titles: Record<string, string>; // ch04 → 장 제목
	blurb: string;
}

type Count = Record<string, number>;
const countBy = (keys: string[]): Count => {
	const c: Count = Object.create(null); // 과목 이름이 키라 상속 속성(constructor 등)과 부딪히지 않게
	for (const k of keys) {
		const s = subjectOfKey(k);
		if (s) c[s] = (c[s] ?? 0) + 1;
	}
	return c;
};

export default function Dashboard({ subjects }: { subjects: DashSubject[] }) {
	const [resume, setResume] = useState<Resume | null>(null);
	const [later, setLater] = useState<ReturnType<typeof nextDue>>(null);
	const [due, setDue] = useState<Count>(() => Object.create(null));
	const [done, setDone] = useState<Record<string, string[]>>(() => Object.create(null)); // 과목 → 마친 장(ch04 꼴)
	const [reading, setReading] = useState<Record<string, string>>(() => Object.create(null)); // 과목 → 읽는 중인 장
	const [solved, setSolved] = useState(false);

	useEffect(() => {
		async function load() {
			const prog = await progress();
			setResume(resumeFrom((await lastPage())?.path, prog, subjects));
			const all = await attempts();
			setSolved(all.length > 0);
			const states = computeStates(all, currentRevs());
			setDue(countBy(dueIds(states)));
			setLater(nextDue(new Map([...states].filter(([k]) => subjects.some((s) => s.id === subjectOfKey(k))))));
			// 과목마다 가장 최근에 본, 아직 안 끝난 장
			const open: Record<string, string> = Object.create(null);
			for (const p of prog.filter((p) => !p.completed).sort((a, b) => (a.updatedAt < b.updatedAt ? -1 : 1))) {
				const k = parseKey(p.pageId);
				if (k) open[k.subject] = k.local;
			}
			setReading(open);
			const fin: Record<string, string[]> = Object.create(null);
			for (const p of prog.filter((p) => p.completed)) {
				const k = parseKey(p.pageId);
				if (k) (fin[k.subject] ??= []).push(k.local);
			}
			setDone(fin);
		}
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, []);

	const first = subjects[0];
	const dueAll = subjects.reduce((n, s) => n + (due[s.id] ?? 0), 0);
	const at = resume && subjects.find((s) => s.id === resume.subject);
	const num = (ch: string) => Number(ch.slice(2));
	const doneOf = (s: DashSubject) => s.chapters.filter((ch) => done[s.id]?.includes(ch)).length;

	return (
		<div className="home not-content">
			<GuestUpload />
			<h2 className="home-h">오늘 할 공부</h2>
			<div className="home-today">
				<section className="today-card" aria-label="이어서 볼 곳">
					{resume && at ? (
						<>
							<p className="today-kicker">
								{resume.kind === 'reading'
									? `지난번에 읽던 곳 · ${at.label} ${num(resume.chapter)}장`
									: resume.kind === 'next'
										? `${at.label} ${num(resume.from)}장을 마쳤다 · 다음은 ${num(resume.chapter)}장`
										: `${at.label}의 모든 장을 마쳤다`}
							</p>
							<p className="today-title">
								{resume.kind === 'finished' ? (
									'복습하거나 다른 과목을 고른다'
								) : (
									<span className="edu-marker">{at.titles[resume.chapter]}</span>
								)}
							</p>
							<p className="today-meta">
								{at.label} {at.chapters.length}장 가운데 {doneOf(at)}장을 마쳤다.
							</p>
							<a className="edu-btn" href={resume.href}>
								{resume.kind === 'reading' ? '이어서 읽기' : resume.kind === 'next' ? '다음 장 읽기' : '복습하러 가기'}
							</a>
						</>
					) : (
						<>
							<p className="today-kicker">처음이라면</p>
							<p className="today-title">
								<span className="edu-marker">{first?.label} 첫 장부터</span>
							</p>
							<p className="today-meta">읽고, 바로 풀어 보고, 잊을 때쯤 다시 푸는 공부 노트다.</p>
							<a className="edu-btn" href={first?.first ?? '/'}>
								첫 장 열기
							</a>
						</>
					)}
				</section>
				<section className="today-review" aria-label="오늘의 복습">
					<p className="today-kicker">오늘의 복습</p>
					<p className="today-big">
						{dueAll > 0 ? (
							<>
								다시 풀 문제 <strong>{dueAll}개</strong>
							</>
						) : solved ? (
							'오늘 다시 풀 문제는 없다'
						) : (
							'아직 푼 문제가 없다'
						)}
					</p>
					<p className="today-meta">
						{dueAll > 0
							? '틀린 문제부터 다시 푼다.'
							: later
								? `다음 복습은 ${koDay(later.day)}, ${later.count}문항이다.`
								: '장 끝 확인 문제를 풀면 1·3·7·14·30일 뒤에 여기 다시 나온다.'}
					</p>
					<a href="/review/">{dueAll > 0 ? '복습하러 가기' : '오늘의 복습 열기'}</a>
				</section>
			</div>

			<nav className="home-daily" aria-label="오늘의 학습">
				<a href="/daily/">오늘의 학습</a>
				<span>매일 아침 올라오는 알고리즘, 경제 소식, 토익 단어, 채용 공고, AI 커뮤니티 소식</span>
			</nav>

			<div className="home-h-row">
				<h2 className="home-h">과목</h2>
				<p>칸 하나가 한 장이다. 채운 칸은 마친 장, 노란 칸은 읽는 중인 장이다.</p>
			</div>
			<ul className="subject-list">
				{subjects.map((s) => {
					const n = doneOf(s);
					const d = due[s.id] ?? 0;
					const r = reading[s.id];
					return (
						<li key={s.id}>
							<a className="subject-row" href={s.home} data-subject={s.id}>
								<span className="subject-head">
									<span className="subject-dot" aria-hidden="true" />
									<span className="subject-name">{s.label}</span>
									<span className="subject-count">
										{n > 0 ? `${n} / ${s.chapters.length}장 마침` : `${s.chapters.length}장`}
										{r && ` · ${num(r)}장 읽는 중`}
									</span>
								</span>
								<span className="subject-blurb">{s.blurb}</span>
								<span className="subject-cells" aria-hidden="true">
									{s.chapters.map((ch) => (
										<i key={ch} className={ch === r ? 'is-reading' : done[s.id]?.includes(ch) ? 'is-done' : undefined} />
									))}
								</span>
								{d > 0 && <span className="subject-due">오늘 복습 {d}문항</span>}
							</a>
						</li>
					);
				})}
			</ul>
		</div>
	);
}
