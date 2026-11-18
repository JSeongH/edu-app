// 첫 화면: 이어 하기, 오늘 복습할 문항 수, 진도. 로그인 뒤 아직 안 올린 로그인 전 기록이 있으면 위에 알린다.
// 과목이 여럿이면 진도와 복습 수를 과목마다 따로 보인다(기록 키의 과목으로 나눈다, src/lib/subject.ts).
import { useEffect, useState } from 'react';
import GuestUpload from './GuestUpload';
import { currentRevs } from '../lib/quiz';
import { computeStates, dueIds } from '../lib/srs';
import { attempts, CHANGED, lastPage, progress } from '../lib/store';
import { subjectOfKey } from '../lib/subject';

// 빌드에 올라간 과목(src/lib/catalog.ts의 builtSubjects에서 필요한 것만)
export interface DashSubject {
	id: string;
	label: string;
	home: string;
	first: string;
	chapters: number; // 웹에 올라간 장 수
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
	const [resume, setResume] = useState<string | null>(null);
	const [due, setDue] = useState<Count>(() => Object.create(null));
	const [done, setDone] = useState<Count>(() => Object.create(null));

	useEffect(() => {
		async function load() {
			setResume((await lastPage())?.path ?? null);
			setDue(countBy(dueIds(computeStates(await attempts(), currentRevs()))));
			setDone(countBy((await progress()).filter((p) => p.completed).map((p) => p.pageId)));
		}
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, []);

	const first = subjects[0];
	const ids = new Set(subjects.map((s) => s.id));
	const dueAll = Object.entries(due).reduce((n, [s, v]) => n + (ids.has(s) ? v : 0), 0);
	const startText = first?.id === 'ai' ? '0장 학습 안내부터' : `${first?.label ?? ''} 첫 장부터`;

	return (
		<div className="not-content">
			<GuestUpload />
			<div className="dashboard">
				<a className="dash-card dash-primary" href={resume ?? first?.first ?? '/'}>
					<span className="dash-label">{resume ? '이어 하기' : '처음 시작하기'}</span>
					<span className="dash-value">{resume ? '마지막으로 본 장으로' : startText}</span>
				</a>
				<a className="dash-card" href="/review/">
					<span className="dash-label">오늘 복습</span>
					<span className="dash-value">{dueAll}문항</span>
				</a>
				{subjects.length === 1 ? (
					<div className="dash-card">
						<span className="dash-label">진도</span>
						<span className="dash-value">
							{done[first.id] ?? 0} / {first.chapters}장 완료
						</span>
						<progress max={first.chapters} value={done[first.id] ?? 0} aria-label="완료한 장 비율" />
					</div>
				) : (
					subjects.map((s) => (
						<a className="dash-card" href={s.home} key={s.id} data-subject={s.id}>
							<span className="dash-label">진도 · {s.label}</span>
							<span className="dash-value">
								{done[s.id] ?? 0} / {s.chapters}장 완료
							</span>
							<progress max={s.chapters} value={done[s.id] ?? 0} aria-label={`${s.label} 완료한 장 비율`} />
							<span className="dash-label">오늘 복습 {due[s.id] ?? 0}문항</span>
						</a>
					))
				)}
			</div>
		</div>
	);
}
