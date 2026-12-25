// 양옆 패널(왼쪽 메뉴, 오른쪽 목차) 열기·닫기. 메뉴는 기본 닫힘, 목차는 기본 펼침이고, 사용자가 바꾼 상태만 이 기기에 저장한다.
// 72rem보다 좁은 창(창 반쪽 등)에서 연 왼쪽 메뉴는 본문을 밀지 않는 임시 서랍이라 저장하지 않는다.
// 첫 그리기 전 복원은 Head.astro의 인라인 스크립트가 같은 키로 한다.
export type Panel = 'left' | 'right';
export const PANEL_KEY: Record<Panel, string> = { left: 'edu-panel-left', right: 'edu-panel-right' };
const wide = () => matchMedia('(min-width: 72rem)').matches;

function isOpen(panel: Panel) {
	return document.documentElement.dataset[panel] === 'on';
}

// 메뉴를 열면 지금 보는 장이 보이는 자리까지 내린다(뒤쪽 장은 목록 아래에 있어 열자마자 안 보인다)
function showCurrent() {
	const menu = document.getElementById('starlight__sidebar');
	const link = menu?.querySelector('a[aria-current="page"]');
	if (!menu || !link) return;
	const m = menu.getBoundingClientRect();
	const l = link.getBoundingClientRect();
	if (l.height && (l.top < m.top + 80 || l.bottom > Math.min(m.bottom, innerHeight))) menu.scrollTop += l.top - m.top - m.height / 2;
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
		// 좁은 화면의 메뉴는 popover로 열린다
		document.getElementById('starlight__sidebar')?.addEventListener('toggle', (e) => {
			if ((e as ToggleEvent).newState === 'open') showCurrent();
		});
		// 서랍으로 연 메뉴는 Esc로 닫는다
		document.addEventListener('keydown', (e) => {
			if (e.key === 'Escape' && !wide() && isOpen('left')) setPanel('left', 'off', false);
		});
	}
}

function setPanel(panel: Panel, value: 'on' | 'off', save: boolean) {
	document.documentElement.dataset[panel] = value;
	if (panel === 'left' && value === 'on') showCurrent();
	if (save) {
		try {
			localStorage.setItem(PANEL_KEY[panel], value);
		} catch {}
	}
	sync();
}
