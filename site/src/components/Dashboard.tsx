// 첫 화면: 이어 하기, 오늘 복습할 문항 수, 진도. 로그인 뒤 아직 안 올린 로그인 전 기록이 있으면 위에 알린다.
import { useEffect, useState } from 'react';
import GuestUpload from './GuestUpload';
import { currentRevs } from '../lib/quiz';
import { computeStates, dueIds } from '../lib/srs';
import { attempts, CHANGED, lastPage, progress } from '../lib/store';

export default function Dashboard({ liveChapters, firstPath }: { liveChapters: number; firstPath: string }) {
	const [resume, setResume] = useState<string | null>(null);
	const [due, setDue] = useState(0);
	const [done, setDone] = useState(0);

	useEffect(() => {
		async function load() {
			setResume((await lastPage())?.path ?? null);
			setDue(dueIds(computeStates(await attempts(), currentRevs())).length);
			setDone((await progress()).filter((p) => p.completed).length);
		}
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, []);

	return (
		<div className="not-content">
			<GuestUpload />
			<div className="dashboard">
				<a className="dash-card dash-primary" href={resume ?? firstPath}>
					<span className="dash-label">{resume ? '이어 하기' : '처음 시작하기'}</span>
					<span className="dash-value">{resume ? '마지막으로 본 장으로' : '0장 학습 안내부터'}</span>
				</a>
				<a className="dash-card" href="/review/">
					<span className="dash-label">오늘 복습</span>
					<span className="dash-value">{due}문항</span>
				</a>
				<div className="dash-card">
					<span className="dash-label">진도</span>
					<span className="dash-value">
						{done} / {liveChapters}장 완료
					</span>
					<progress max={liveChapters} value={done} aria-label="완료한 장 비율" />
				</div>
			</div>
		</div>
	);
}
