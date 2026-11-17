// 설정 화면의 로그인·동기화·기록 내보내기·이 기기 기록 지우기.
import { useEffect, useState } from 'react';
import { attempts, CHANGED, unsentCount } from '../lib/store';
import { forgetDevice, resolveSession, signIn, signOut, syncEnabled, syncNow } from '../lib/sync';

export default function Account() {
	const [user, setUser] = useState<string | null>(null);
	const [msg, setMsg] = useState('');
	const [count, setCount] = useState(0);

	useEffect(() => {
		async function load() {
			setCount((await attempts()).length);
		}
		if (sessionStorage.getItem('edu:wiped')) {
			sessionStorage.removeItem('edu:wiped');
			setMsg('이 기기의 기록을 지웠다.');
		}
		resolveSession().then((r) => {
			setUser(r.user);
			if (r.error) setMsg(r.error);
		});
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, []);

	async function sync() {
		setMsg('동기화 중…');
		try {
			await syncNow();
			setMsg('동기화했다.');
		} catch (e) {
			setMsg(`동기화 실패: ${(e as Error).message}`);
		}
	}

	async function exportJson() {
		const blob = new Blob([JSON.stringify(await attempts(), null, 1)], { type: 'application/json' });
		const a = document.createElement('a');
		a.href = URL.createObjectURL(blob);
		a.download = `edu-기록-${new Date().toISOString().slice(0, 10)}.json`;
		a.click();
	}

	// 만 14세 미만은 계정 정보 수집에 법정대리인 동의가 필요하므로 로그인 전에 확인한다(개인정보 처리 안내)
	function login() {
		if (!confirm('만 14세 이상입니까?\n\n로그인하면 GitHub 계정 정보와 이후의 풀이 기록·진도가 서버(일본)에 저장된다. 만 14세 미만은 로그인하지 말고 기기 저장만으로 쓴다.')) return;
		signIn();
	}

	async function forget() {
		const unsent = await unsentCount();
		const warn = unsent ? `
아직 서버에 올리지 않은 풀이 ${unsent}건은 되살릴 수 없다.` : '';
		if (!confirm(`이 기기의 풀이 기록과 진도를 지우고 로그아웃한다.${warn}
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
						<div className="account-actions">
							<button type="button" className="btn-secondary" onClick={sync}>
								지금 동기화
							</button>
							<button type="button" className="btn-secondary" onClick={() => signOut().then(() => setUser(null))}>
								로그아웃
							</button>
						</div>
					) : (
						<>
							<div className="account-actions">
								<button type="button" className="btn-primary" onClick={login}>
									GitHub으로 로그인
								</button>
							</div>
							<p className="account-help">
								로그인하면 다른 기기와 기록을 맞춘다. 처음 로그인한 계정에 이 기기가 연결된다. 이 기기에 로그인 전에 푼 기록이 있으면 계정에 올릴지 묻는다.
								만 14세 미만은 로그인하지 않는다. <a href="/privacy/">개인정보 처리 안내</a>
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
					<button type="button" className="btn-secondary" onClick={exportJson}>
						JSON으로 내보내기
					</button>
				</div>
			</section>
			<section className="account-card" aria-labelledby="acc-forget">
				<h2 id="acc-forget">이 기기 기록 지우기</h2>
				<p className="account-help">
					공용 PC에서는 다 쓴 뒤 누른다. 로그아웃만 하면 풀이 기록이 이 기기에 남고, 이 기기는 처음 로그인한 계정에 연결된 채로 남는다.
					지우면 이 기기의 기록·진도·로그인이 사라지고 연결도 풀린다. 서버에 올라간 기록은 남는다.
				</p>
				<div className="account-actions">
					<button type="button" className="btn-secondary" onClick={forget}>
						이 기기 기록 지우기
					</button>
				</div>
			</section>
		</div>
	);
}
