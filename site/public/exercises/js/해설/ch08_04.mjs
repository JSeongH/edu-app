// 실습 04. 실패 이유를 호출한 곳에서 표시하기
// showRequest에서 requireDays를 호출한다. 성공하면 '접수 2'처럼 표시하고
// 오류가 나면 '거부: 양수만 입력하세요.'처럼 에러의 메시지를 뒤에 붙인다.
function requireDays(n) {
  if (n < 1) throw new RangeError('양수만 입력하세요.');
  return n;
}

function showRequest(n) {
  try {
    return '접수 ' + requireDays(n);
  } catch (error) {
    return '거부: ' + error.message;
  }
}

await check('성공한 요청', showRequest(2), '접수 2');
await check('거부한 요청', showRequest(0), '거부: 양수만 입력하세요.');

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
