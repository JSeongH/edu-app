// 채용 공고 트래커의 판정(마감·D-day·신입·학부). 서버와 브라우저가 함께 쓴다(Node 모듈을 쓰지 않는다).
// 공고 원본은 daily/jobs/jobs.json. 형식은 Claude 채용 트래커(artifact)의 JOBS를 그대로 이어받았다.

export interface TrackerJob {
	id: string; // 지원 기록(localStorage)의 키. 한 번 정하면 바꾸지 않는다
	cat: string; // ai | embedded | data | algo
	title: string;
	company: string;
	loc?: string;
	level?: string;
	desc?: string;
	tags?: string[];
	url?: string | null;
	source?: string;
	deadline?: string; // YYYY-MM-DD 또는 'YYYY-MM-DD HH:MM'
	opens?: string; // 접수 시작일
	entry?: boolean; // 신입 지원 가능
	undergrad?: boolean; // 학부(석사 아님)로 지원 가능
	closed?: string; // 그날 원문에서 마감을 확인했다
	found?: string; // 처음 찾은 날
}

export const STAGES = ['지원', '서류', '면접', '결과'] as const;
export type Stage = (typeof STAGES)[number] | '';

const pad = (n: number | string) => String(n).padStart(2, '0');
const dnum = (s: string) => {
	const [y, m, d] = s.split('-').map(Number);
	return Math.round(Date.UTC(y, m - 1, d) / 864e5);
};
function validYmd(s: string): boolean {
	const p = s.split('-').map(Number);
	if (p.length !== 3) return false;
	const d = new Date(Date.UTC(p[0], p[1] - 1, p[2]));
	return d.getUTCFullYear() === p[0] && d.getUTCMonth() === p[1] - 1 && d.getUTCDate() === p[2];
}

// 한국 시간 오늘(YYYY-MM-DD). 브라우저 시간대와 상관없이 같은 날을 쓴다.
export function todayKst(now = Date.now()): string {
	return new Date(now + 9 * 3600 * 1000).toISOString().slice(0, 10);
}

// 마감일: deadline이 있으면 그것을, 없으면 loc의 "마감 YYYY-MM-DD"를 읽는다
export function deadlineOf(j: TrackerJob): { date: string; time: string } | null {
	const src = j.deadline ? String(j.deadline) : String(j.loc ?? '');
	if (!j.deadline && !/마감/.test(src)) return null;
	const m = src.match(/(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{1,2}):(\d{2}))?/);
	if (!m || !validYmd(`${m[1]}-${m[2]}-${m[3]}`)) return null;
	const time = m[4] && Number(m[4]) < 24 && Number(m[5]) < 60 ? `${pad(m[4])}:${m[5]}` : '';
	return { date: `${m[1]}-${m[2]}-${m[3]}`, time };
}

export type DeadlineKind = 'date' | 'closed' | 'rolling' | 'unknown';
export interface DeadlineInfo { kind: DeadlineKind; label: string; sub: string; tone: '' | 'soon' | 'over' | 'roll'; d: number; date?: string }

export function dinfo(j: TrackerJob, today: string): DeadlineInfo {
	if (j.closed) {
		const c = String(j.closed).match(/(\d{4})-(\d{2})-(\d{2})/);
		return { kind: 'closed', label: '마감', sub: c ? `${Number(c[2])}/${Number(c[3])} 마감 확인` : '마감 확인', tone: 'over', d: -1 };
	}
	const dl = deadlineOf(j);
	if (dl) {
		const d = dnum(dl.date) - dnum(today);
		const md = `${Number(dl.date.slice(5, 7))}/${Number(dl.date.slice(8, 10))}`;
		return {
			kind: 'date',
			date: dl.date,
			d,
			label: d < 0 ? '마감' : d === 0 ? 'D-DAY' : `D-${d}`,
			sub: `${md}${dl.time ? ` ${dl.time}` : ''} 마감`,
			tone: d < 0 ? 'over' : d <= 7 ? 'soon' : '',
		};
	}
	if (/상시|수시|채용\s*시\s*마감|영입\s*종료|채용\s*완료/.test(String(j.loc ?? '')))
		return { kind: 'rolling', label: '상시·수시', sub: '마감일 없음', tone: 'roll', d: 0 };
	return { kind: 'unknown', label: '확인 필요', sub: '마감일 확인 필요', tone: 'roll', d: 0 };
}

export const isOver = (j: TrackerJob, today: string) => {
	const x = dinfo(j, today);
	return x.kind === 'closed' || (x.kind === 'date' && x.d < 0);
};

// 마감순: 남은 공고(가까운 순) → 상시 → 확인 필요 → 지난 공고 → 마감 확인
export function byDeadline(today: string) {
	const key = (j: TrackerJob, i: number): [number, number, number] => {
		const x = dinfo(j, today);
		if (x.kind === 'closed') return [4, 0, i];
		if (x.kind === 'date') return x.d >= 0 ? [0, x.d, i] : [3, -x.d, i];
		return [x.kind === 'rolling' ? 1 : 2, 0, i];
	};
	return (a: [TrackerJob, number], b: [TrackerJob, number]) => {
		const ka = key(...a);
		const kb = key(...b);
		return ka[0] - kb[0] || ka[1] - kb[1] || ka[2] - kb[2];
	};
}

// 신입·학부 필터: entry / undergrad가 있으면 그것을, 없으면 level 문구를 본다
export function isEntry(j: TrackerJob): boolean {
	if (typeof j.entry === 'boolean') return j.entry;
	return /신입|경력\s*무관|인턴|학부\s*재학|졸업\s*예정/.test(String(j.level ?? ''));
}
export function isUG(j: TrackerJob): boolean {
	if (typeof j.undergrad === 'boolean') return j.undergrad;
	const t = String(j.level ?? '');
	return !(/석사/.test(t) && !/석사[^·,]*(또는|준하는)/.test(t));
}

// 외부 링크는 http(s)만
export function safeHref(url: string | null | undefined): string | null {
	if (!url) return null;
	try {
		const u = new URL(url);
		return u.protocol === 'https:' || u.protocol === 'http:' ? u.href : null;
	} catch {
		return null;
	}
}
