// 실습 06. 표시 게터
// days를 읽어 '남은 3일'과 같은 문구를 돌려준다.
class Pass {
  constructor(days) { this.days = days; }
  get label() { return '남은 ' + this.days + '일'; }

}
await check('일수 3', new Pass(3).label, '남은 3일');
await check('일수 0', new Pass(0).label, '남은 0일');

// ── 점검 도구(자동으로 넣은 코드, 고치지 마세요) ──
function __eduShow(v) {
	if (v === undefined) return 'undefined';
	if (typeof v === 'function') return '함수';
	if (v instanceof Map) return 'Map(' + __eduShow([...v]) + ')';
	if (v instanceof Set) return 'Set(' + __eduShow([...v]) + ')';
	try {
		const s = JSON.stringify(v);
		return s === undefined ? String(v) : s;
	} catch {
		return String(v);
	}
}
function __eduEq(a, b) {
	if (Object.is(a, b)) return true;
	if (typeof a !== 'object' || typeof b !== 'object' || a === null || b === null) return false;
	if (Object.getPrototypeOf(a) !== Object.getPrototypeOf(b)) return false;
	if (a instanceof Map || a instanceof Set) return __eduEq([...a], [...b]);
	const ka = Object.keys(a);
	const kb = Object.keys(b);
	return ka.length === kb.length && ka.every((k) => Object.prototype.hasOwnProperty.call(b, k) && __eduEq(a[k], b[k]));
}
async function check(name, actual, expected) {
	try {
		const v = typeof actual === 'function' ? await actual() : await actual;
		if (__eduEq(v, expected)) console.log('통과: ' + name);
		else console.log('실패: ' + name + ' — 기대 ' + __eduShow(expected) + ', 실제 ' + __eduShow(v));
	} catch (e) {
		console.log('실패: ' + name + ' — 오류 ' + (e && e.message ? e.message : String(e)));
	}
}
