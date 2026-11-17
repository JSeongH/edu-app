// 로그인했는데 이 기기에 아직 계정에 안 올린 로그인 전 기록이 있으면 알린다(첫 화면·설정).
// 누를 때만 올린다. 동의 없이 기기 기록을 서버로 보내지 않는다. 올리기 전까지 로그인 전 기록은 그대로 둔다.
import { useEffect, useState } from 'react';
import { requestSync } from '../lib/notice';
import { CHANGED, currentOwner, guestSummary, mergeGuestInto } from '../lib/store';
import { syncEnabled } from '../lib/sync';

export default function GuestUpload({ detail = false }: { detail?: boolean }) {
	const [user, setUser] = useState<string | null>(null);
	const [guest, setGuest] = useState({ attempts: 0, chapters: 0 });

	useEffect(() => {
		async function load() {
			const o = await currentOwner();
			setUser(o === 'guest' ? null : o);
			setGuest(await guestSummary());
		}
		load();
		window.addEventListener(CHANGED, load);
		return () => window.removeEventListener(CHANGED, load);
	}, []);

	const n = guest.attempts + guest.chapters;
	if (!syncEnabled() || !user || n === 0) return null;

	async function upload() {
		if (!user) return;
		await mergeGuestInto(user);
		requestSync(`로그인 전 기록 ${n}건을 계정에 올렸다.`);
	}

	return (
		<div className="guest-upload" role="region" aria-label="로그인 전 기록">
			<p>
				아직 계정에 안 올린 로그인 전 기록 {n}건{detail && `(풀이 ${guest.attempts}건, 진도 ${guest.chapters}장)`}이 이 기기에 있다. 계정에 올리면 다른
				기기에서도 이어 한다.
			</p>
			<button type="button" onClick={upload}>
				계정에 올리기
			</button>
		</div>
	);
}
