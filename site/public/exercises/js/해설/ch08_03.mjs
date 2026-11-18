// 실습 03. 일수의 종류와 범위 검사하기
// 숫자가 아니면 TypeError, 1 이상의 정수가 아니면 RangeError를 던진다.
// 검사를 통과하면 전달받은 일수를 반환한다.
function requireDays(n) {
  if (typeof n !== 'number') throw new TypeError('숫자로 입력하세요.');
  if (!Number.isInteger(n) || n < 1) throw new RangeError('1 이상의 정수를 입력하세요.');
  return n;
}

function resultOf(n) {
  try {
    return requireDays(n);
  } catch (error) {
    return error.name;
  }
}
await check('숫자 3', resultOf(3), 3);
await check('문자열 3', resultOf('3'), 'TypeError');
await check('숫자 0', resultOf(0), 'RangeError');
await check('소수 1.5', resultOf(1.5), 'RangeError');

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
