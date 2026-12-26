// 첫 화면: 이어서 볼 장, 오늘 복습할 문항 수, 과목 목록. 로그인 뒤 아직 안 올린 로그인 전 기록이 있으면 위에 알린다.
// 진도와 복습 수는 과목마다 따로 센다(기록 키의 과목으로 나눈다, src/lib/subject.ts).
import { useEffect, useState } from 'react';
import GuestUpload from './GuestUpload';
import Lab from './Lab';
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
	const [done, setDone] = useState<Count>(() => Object.create(null));
	const [reading, setReading] = useState<Count>(() => Object.create(null)); // 과목 → 읽는 중인 장 번호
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
			const open: Count = Object.create(null);
			for (const p of prog.filter((p) => !p.completed).sort((a, b) => (a.updatedAt < b.updatedAt ? -1 : 1))) {
				const k = parseKey(p.pageId);
				if (k) open[k.subject] = Number(k.local.slice(2));
			}
			setReading(open);
			setDone(countBy(prog.filter((p) => p.completed).map((p) => p.pageId)));
		}
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, []);

	const first = subjects[0];
	const dueAll = subjects.reduce((n, s) => n + (due[s.id] ?? 0), 0);
	const at = resume && subjects.find((s) => s.id === resume.subject);
	const num = (ch: string) => Number(ch.slice(2));

	return (
		<div className="home not-content">
			<GuestUpload />
			<Lab subjects={subjects} resume={resume} />
			<div className="home-next">
				{resume && at ? (
					<>
						<div>
							<p>
								{resume.kind === 'reading'
									? `지난번에 읽던 곳, ${at.label} ${num(resume.chapter)}장`
									: resume.kind === 'next'
										? `${at.label} ${num(resume.from)}장을 마쳤다. 다음은 ${num(resume.chapter)}장`
										: `${at.label}의 모든 장을 마쳤다`}
							</p>
							<p className="home-title">
								{resume.kind === 'reading' ? (
									<span className="edu-marker">{at.titles[resume.chapter]}</span>
								) : resume.kind === 'next' ? (
									at.titles[resume.chapter]
								) : (
									'복습하거나 다른 과목을 고른다'
								)}
							</p>
						</div>
						<a className="edu-btn" href={resume.href}>
							{resume.kind === 'reading' ? '이어서 읽기' : resume.kind === 'next' ? '다음 장 읽기' : '복습하러 가기'}
						</a>
					</>
				) : (
					<>
						<div>
							<p>읽고, 바로 풀어 보고, 잊을 때쯤 다시 푸는 공부 노트다.</p>
							<p className="home-title">처음이라면 {first?.label} 첫 장부터</p>
						</div>
						<a className="edu-btn" href={first?.first ?? '/'}>
							첫 장 열기
						</a>
					</>
				)}
			</div>
			{(solved || dueAll > 0) && (
				<p className="home-review">
					{dueAll > 0 ? (
						<>
							<span>
								오늘 다시 풀 문제가 <strong>{dueAll}개</strong> 있다.
							</span>
							<a href="/review/">복습하러 가기</a>
						</>
					) : (
						<span>오늘 다시 풀 문제는 없다.{later && ` 다음 복습은 ${koDay(later.day)}(${later.count}문항)이다.`}</span>
					)}
				</p>
			)}

			<h2 id="subjects">과목</h2>
			<ul className="subject-list">
				{subjects.map((s) => {
					const n = done[s.id] ?? 0;
					const d = due[s.id] ?? 0;
					return (
						<li key={s.id}>
							<a className="subject-row" href={s.home} data-subject={s.id}>
								<span className="subject-name">{s.label}</span>
								<span className="subject-count">{n > 0 ? `${n} / ${s.chapters.length}장 완료` : `${s.chapters.length}장`}</span>
								<span className="subject-blurb">{s.blurb}</span>
								<span className="subject-side">
									{n > 0 && <progress className="edu-progress" max={s.chapters.length} value={n} aria-label={`${s.label} 완료한 장 비율`} />}
									{reading[s.id] !== undefined && <span className="subject-reading">{reading[s.id]}장 읽는 중</span>}
									{d > 0 && <span className="subject-due">오늘 복습 {d}문항</span>}
								</span>
							</a>
						</li>
					);
				})}
			</ul>
		</div>
	);
}
