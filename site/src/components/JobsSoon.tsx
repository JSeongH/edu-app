// 마감이 사흘 안으로 다가온 공고. 빌드한 날이 아니라 화면을 연 날(한국 시간)로 센다.
// 새 배포가 없는 날에도 D-day가 맞아야 하므로 브라우저에서 다시 계산한다.
import { useJobClock } from './useJobClock';
import { soonJobs, type TrackerJob } from '../lib/jobs';

interface Props { jobs: TrackerJob[]; builtOn: string; count?: boolean }

export default function JobsSoon({ jobs, builtOn, count = false }: Props) {
	const today = useJobClock(builtOn);
	const near = soonJobs(jobs, today);
	if (!near.length) return null;
	if (count) return <>, 사흘 안 마감 {near.length}건</>;
	return (
		<div className="daily-soon">
			<p className="daily-sub">마감 임박(사흘 안)</p>
			<ul>
				{near.map(({ j, x }) => (
					<li key={j.id}>
						<span className="daily-dday">{x.label}</span> {j.company} · {j.title} ({x.sub})
					</li>
				))}
			</ul>
		</div>
	);
}
