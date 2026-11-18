// 실습 08. 남은 좌석에 맞는 수량 판정
// 앞뒤 공백을 뺀 값이 비어 있으면 false를 반환한다. 수로 바꾼 값이 정수이고 1 이상이며 남은 좌석 이하일 때만 true를 반환한다.

function allowed(text, remaining) {
  const cleaned = text.trim();
  if (cleaned === '') return false;
  const quantity = Number(cleaned);
  return Number.isInteger(quantity) && quantity >= 1 && quantity <= remaining;
}

await check("공백 입력", allowed('   ', 2), false);
await check("소수 입력", allowed('1.5', 2), false);
await check("0석", allowed('0', 2), false);
await check("한도 초과", allowed('3', 2), false);
await check("신청 가능", allowed(' 2 ', 2), true);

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
