// 양옆 패널(왼쪽 메뉴, 오른쪽 목차) 열기·닫기. 메뉴는 기본 닫힘, 목차는 기본 펼침이고, 사용자가 바꾼 상태만 이 기기에 저장한다.
// 72rem보다 좁은 창(창 반쪽 등)에서 연 왼쪽 메뉴는 본문을 밀지 않는 임시 서랍이라 저장하지 않는다.
// 첫 그리기 전 복원은 Head.astro의 인라인 스크립트가 같은 키로 한다.
export type Panel = 'left' | 'right';
export const PANEL_KEY: Record<Panel, string> = { left: 'edu-panel-left', right: 'edu-panel-right' };
const wide = () => matchMedia('(min-width: 72rem)').matches;

function isOpen(panel: Panel) {
	return document.documentElement.dataset[panel] === 'on';
}

function sync() {
	for (const btn of document.querySelectorAll<HTMLButtonElement>('.panel-toggle')) {
		btn.setAttribute('aria-expanded', String(isOpen(btn.dataset.panel as Panel)));
	}
}

export function bindPanelToggles() {
	sync();
	for (const btn of document.querySelectorAll<HTMLButtonElement>('.panel-toggle:not([data-bound])')) {
		btn.dataset.bound = '';
		btn.addEventListener('click', () => {
			const panel = btn.dataset.panel as Panel;
			const next = isOpen(panel) ? 'off' : 'on';
			setPanel(panel, next, wide());
		});
	}
	if (!document.documentElement.dataset.panelKeys) {
		document.documentElement.dataset.panelKeys = '';
		// 서랍으로 연 메뉴는 Esc로 닫는다
		document.addEventListener('keydown', (e) => {
			if (e.key === 'Escape' && !wide() && isOpen('left')) setPanel('left', 'off', false);
		});
	}
}

function setPanel(panel: Panel, value: 'on' | 'off', save: boolean) {
	document.documentElement.dataset[panel] = value;
	if (save) {
		try {
			localStorage.setItem(PANEL_KEY[panel], value);
		} catch {}
	}
	sync();
}
