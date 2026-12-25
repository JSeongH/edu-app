// 장을 스크롤하면 지금 읽는 절(h2·h3)의 앵커를 기억한다. 이어서 읽기가 그 절로 간다.
// 스크롤하기 전에는 쓰지 않는다. 장을 열기만 해도 쓰면 전에 읽던 위치가 지워진다.
import { savePosition } from './store';

const WAIT = 500;
const MAX = 200; // 서버의 last_position 길이 제한(0002_limits.sql)

// 화면 위쪽 선을 이미 지난 마지막 제목. 첫 제목보다 위면 null(장 맨 위)
export function sectionAt(headings: { id: string; top: number }[], line: number): string | null {
	const passed = headings.filter((h) => h.top <= line && h.id.length <= MAX);
	return passed.length ? passed[passed.length - 1].id : null;
}

export function trackPosition(chapter: string): () => void {
	let t: ReturnType<typeof setTimeout> | undefined;
	const save = () => {
		clearTimeout(t);
		t = undefined;
		// 앵커로 왔을 때 제목이 멈추는 자리(고정 머리글 아래)보다 조금 아래까지 지난 것으로 본다
		const line = (parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0) + 40;
		const heads = [...document.querySelectorAll<HTMLElement>('.sl-markdown-content :is(h2, h3)[id]')];
		savePosition(chapter, sectionAt(heads.map((h) => ({ id: h.id, top: h.getBoundingClientRect().top })), line)).catch(() => {});
	};
	const onScroll = () => {
		clearTimeout(t);
		t = setTimeout(save, WAIT);
	};
	// 스크롤하자마자 떠나도 남긴다
	const onHide = () => {
		if (t !== undefined && document.visibilityState === 'hidden') save();
	};
	window.addEventListener('scroll', onScroll, { passive: true });
	document.addEventListener('visibilitychange', onHide);
	return () => {
		clearTimeout(t);
		window.removeEventListener('scroll', onScroll);
		document.removeEventListener('visibilitychange', onHide);
	};
}
