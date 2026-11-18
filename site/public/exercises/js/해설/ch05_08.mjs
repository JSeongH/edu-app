// 실습 08. 받은 주문을 수정해 다시 보내기
// 수신한 JSON을 객체로 바꾼다. 바꾼 도시와 원래 도시를 비교하기 위해 주문을 복사한다. 원래 도시와 수정 주문의 JSON 문자열을 배열로 반환한다.

function forwardOrder(text, city) {
  const order = JSON.parse(text);
  const draft = structuredClone(order);
  draft.delivery.city = city;
  return [order.delivery.city, JSON.stringify(draft)];
}

const text = '{"product":"연필","delivery":{"city":"서울"}}';
await check('원래 도시와 수정 주문이 담긴 JSON', forwardOrder(text, '대전'), ['서울', '{"product":"연필","delivery":{"city":"대전"}}']);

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
