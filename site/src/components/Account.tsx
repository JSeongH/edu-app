// 설정 화면의 로그인·동기화 상태·기록 내보내기·이 기기 기록 지우기.
import { useEffect, useState } from 'react';
import GuestUpload from './GuestUpload';
import { requestSync, SYNC_FAILED, SYNCED } from '../lib/notice';
import { attempts, CHANGED, currentOwner, queued, unsentCount } from '../lib/store';
import { forgetDevice, resolveSession, signIn, signOut, syncEnabled, syncStatus } from '../lib/sync';

// 마지막 동기화 시각: 방금 → N분 전 → 오늘이면 HH:MM → 그 전이면 M월 D일 HH:MM
export function agoText(at: number | null, now = Date.now()): string {
	if (!at) return '아직 없음';
	const sec = Math.max(0, now - at) / 1000;
	if (sec < 60) return '방금';
	if (sec < 3600) return `${Math.floor(sec / 60)}분 전`;
	const d = new Date(at);
	const hm = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
	return d.toDateString() === new Date(now).toDateString() ? hm : `${d.getMonth() + 1}월 ${d.getDate()}일 ${hm}`;
}

export default function Account() {
	const [user, setUser] = useState<string | null>(null);
	const [msg, setMsg] = useState('');
	const [count, setCount] = useState(0);
	const [unsent, setUnsent] = useState(0);
	const [status, setStatus] = useState<{ at: number | null; error: string | null }>({ at: null, error: null });
	const [, rerender] = useState(0);
	// 버튼은 서버 렌더로 먼저 보인다. 동작이 붙기 전에 누른 것이 사라지지 않게 그때까지 눌리지 않게 한다.
	const [ready, setReady] = useState(false);

	useEffect(() => {
		setReady(true);
		async function load() {
			setCount((await attempts()).length);
			const o = await currentOwner();
			setUnsent(o === 'guest' ? 0 : (await queued(o)).length);
			setStatus(syncStatus());
		}
		if (sessionStorage.getItem('edu:wiped')) {
			sessionStorage.removeItem('edu:wiped');
			setMsg('이 기기의 기록을 지웠다.');
		}
		resolveSession().then((r) => {
			setUser(r.user);
			if (r.error) setMsg(r.error);
			load();
		});
		load();
		// "N분 전" 표시를 따라가게 30초마다 다시 그린다
		const t = setInterval(() => rerender((n) => n + 1), 30_000);
		window.addEventListener(CHANGED, load);
		window.addEventListener(SYNCED, load);
		window.addEventListener(SYNC_FAILED, load);
		return () => {
			clearInterval(t);
			window.removeEventListener(CHANGED, load);
			window.removeEventListener(SYNCED, load);
			window.removeEventListener(SYNC_FAILED, load);
		};
	}, []);

	async function exportJson() {
		const blob = new Blob([JSON.stringify(await attempts(), null, 1)], { type: 'application/json' });
		const a = document.createElement('a');
		a.href = URL.createObjectURL(blob);
		a.download = `edu-기록-${new Date().toISOString().slice(0, 10)}.json`;
		a.click();
	}

	async function forget() {
		const unsent = await unsentCount();
		const warn = unsent ? `
아직 서버에 올리지 않은 풀이 ${unsent}건은 되살릴 수 없다.` : '';
		if (!confirm(`이 기기의 풀이 기록과 진도, 채용 공고의 관심·지원 단계·메모를 지우고 로그아웃한다.${warn}
서버에 올라간 기록은 남는다.`)) return;
		setMsg('지우는 중…');
		await forgetDevice();
		// 화면 상태와 진행 중이던 동기화를 버리려고 새로고침한다. 알림은 새로 연 화면이 띄운다.
		sessionStorage.setItem('edu:wiped', '1');
		location.reload();
	}

	return (
		<div className="account not-content">
			<section className="account-card" aria-labelledby="acc-sync">
				<h2 id="acc-sync">계정과 동기화</h2>
				<p className="account-status">
					{!syncEnabled() ? '동기화 설정이 없어 이 기기에만 저장한다.' : user ? 'GitHub 계정으로 로그인됨' : '로그인하지 않음 · 이 기기에만 저장 중'}
					<span> · 이 기기의 풀이 기록 {count}건</span>
				</p>
				{syncEnabled() &&
					(user ? (
						<>
							<p className="account-sync">
								마지막 동기화: {agoText(status.at)} · 안 올라간 기록 {unsent}건{status.error && ` · 실패: ${status.error}`}
							</p>
							<div className="account-actions">
								{(unsent > 0 || status.error) && (
									<button type="button" className="btn-secondary" onClick={() => requestSync('동기화했다.')}>
										다시 시도
									</button>
								)}
								<button type="button" className="btn-secondary" onClick={() => signOut().then(() => setUser(null))}>
									로그아웃
								</button>
							</div>
							<GuestUpload detail />
						</>
					) : (
						<>
							<div className="account-actions">
								<button type="button" className="btn-primary" disabled={!ready} onClick={signIn}>
									GitHub으로 로그인
								</button>
							</div>
							<p className="account-help">
								로그인하면 기록이 서버에 저장되어 다른 기기에서도 이어 한다. 이 기기에 로그인 전에 푼 기록이 있으면 로그인할 때 계정에 올릴지 묻는다.{' '}
								<a href="/privacy/">개인정보 처리 안내</a>
							</p>
						</>
					))}
				<p className="account-msg" role="status">
					{msg}
				</p>
			</section>
			<section className="account-card" aria-labelledby="acc-export">
				<h2 id="acc-export">기록 내보내기</h2>
				<p className="account-help">이 기기의 풀이 기록을 JSON 파일로 저장한다.</p>
				<div className="account-actions">
					<button type="button" className="btn-secondary" disabled={!ready} onClick={exportJson}>
						JSON으로 내보내기
					</button>
				</div>
			</section>
			<section className="account-card" aria-labelledby="acc-view">
				<h2 id="acc-view">글자 크기와 테마</h2>
				<p className="account-help">화면 위쪽의 보기 설정에서 바꾼다. 휴대폰에서는 메뉴를 열면 아래쪽에 있다. 이 기기에만 저장된다.</p>
			</section>
			<section className="account-card" aria-labelledby="acc-forget">
				<h2 id="acc-forget">이 기기 기록 지우기</h2>
				<p className="account-help">
					공용 PC에서는 다 쓴 뒤 누른다. 로그아웃만 하면 풀이 기록이 이 기기에 남고, 이 기기는 처음 로그인한 계정에 연결된 채로 남는다.
					지우면 이 기기의 기록·진도·로그인과 채용 공고에 남긴 관심·지원 단계·메모가 사라지고 연결도 풀린다. 서버에 올라간 기록은 남는다.
				</p>
				<div className="account-actions">
					<button type="button" className="btn-danger" disabled={!ready} onClick={forget}>
						이 기기 기록 지우기
					</button>
				</div>
				<p className="account-help">
					다른 기기에 남은 기록은 그 기기에서 지운다. 서버에 올라간 기록과 계정까지 지우려면 로그인에 쓴 GitHub 계정으로{' '}
					<a href="https://github.com/JSeongH/edu-app/issues">GitHub Issues</a>에 "계정 삭제 요청"을 올린다. 운영자가 확인한 뒤 지운다. 자세한 내용은{' '}
					<a href="/privacy/">개인정보 처리 안내</a>에 있다.
				</p>
			</section>
		</div>
	);
}
