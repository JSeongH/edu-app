import { useEffect, useState } from 'react';
import { nowKst } from '../lib/jobs';

export function useJobClock(builtOn: string) {
	const [now, setNow] = useState(builtOn);
	useEffect(() => {
		let timer: number;
		function sync() {
			window.clearTimeout(timer);
			const time = Date.now();
			setNow(nowKst(time));
			timer = window.setTimeout(sync, 60000 - time % 60000);
		}
		sync();
		document.addEventListener('visibilitychange', sync);
		window.addEventListener('pageshow', sync);
		return () => {
			window.clearTimeout(timer);
			document.removeEventListener('visibilitychange', sync);
			window.removeEventListener('pageshow', sync);
		};
	}, []);
	return now;
}
