// 설정 화면의 로그인·동기화.
import { useEffect, useState } from 'react';
import { attempts, CHANGED } from '../lib/store';
import { resolveSession, signIn, signOut, syncEnabled, syncNow } from '../lib/sync';

export default function Account() {
	const [user, setUser] = useState<string | null>(null);
	const [msg, setMsg] = useState('');
	const [count, setCount] = useState(0);

	useEffect(() => {
		async function load() {
			setCount((await attempts()).length);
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

	return (
		<div className="account not-content">
			<p>이 기기의 풀이 기록: {count}건</p>
			{!syncEnabled() ? (
				<p>동기화 설정이 없어 이 기기에만 저장한다.</p>
			) : user ? (
				<p className="account-actions">
					<span>GitHub 계정으로 로그인됨</span>
					<button type="button" onClick={sync}>
						지금 동기화
					</button>
					<button type="button" onClick={() => signOut().then(() => setUser(null))}>
						로그아웃
					</button>
				</p>
			) : (
				<p className="account-actions">
					<button type="button" onClick={signIn}>
						GitHub으로 로그인
					</button>
					<span>로그인하면 다른 기기와 기록을 맞춘다. 처음 로그인한 계정에 이 기기가 연결된다.</span>
				</p>
			)}
			<p className="account-actions">
				<button type="button" onClick={exportJson}>
					기록 내보내기(JSON)
				</button>
			</p>
			<p role="status">{msg}</p>
		</div>
	);
}
