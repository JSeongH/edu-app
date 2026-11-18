// 실습 07. 목록 첫머리 읽고 원소 펼치기
// 세 수량에서 구조분해로 첫 값과 나머지를 나눈다. 나머지를 add의 인수로 펼치고, 첫 값과 그 합을 배열로 반환한다.

function add(a, b) {
  return a + b;
}

function summarize(quantities) {
  const [first, ...rest] = quantities;
  return [first, add(...rest)];
}

await check('첫 수량과 뒤의 두 수량 합계', summarize([2, 5, 1]), [2, 6]);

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
