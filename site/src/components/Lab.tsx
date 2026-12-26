import type { DashSubject } from './Dashboard';
import type { Resume } from '../lib/resume';
import '../styles/lab.css';

import { groups, hasLab } from '../lib/lab';

export default function Lab({ subjects, resume }: { subjects: DashSubject[]; resume: Resume | null }) {
	const catalog = new Map(subjects.map(s => [s.id, s]));
	const remaining = subjects.filter(s => !groups.some(g => g.ids.includes(s.id)));
	return (
		<nav className="lab" aria-label="과목별 연구실">
			<div className="lab-inner">
				<div className="lab-top">
					<strong>오늘은 무엇을 만들까요?</strong>
					<a href={resume?.href ?? '#subjects'} className="lab-action">
						{resume ? (resume.kind === 'finished' ? '복습하기' : '이어서 학습') : '과목 목록'}
					</a>
				</div>
				<div className="lab-groups">
					{groups.map(({ title, ids }) => {
						const courses = ids.flatMap(id => catalog.get(id) ?? []);
						if (!courses.length) return null;
						return (
							<section key={title} aria-label={title}>
								<div className={title === '공용 도구' ? 'sr-only' : 'lab-label'}>{title}</div>
								<div className="lab-models">
									{courses.map(s => (
										<a key={s.id} href={s.home} className="lab-item" title={s.blurb}>
											{hasLab(s.id) && <img src={'/lab/' + s.id + '.webp'} alt="" />}
											<span>{s.label}</span>
										</a>
									))}
								</div>
							</section>
						);
					})}
				</div>
				{remaining.map(s => <a className="lab-action" key={s.id} href={s.home}>{s.label}</a>)}
			</div>
		</nav>
	);
}
