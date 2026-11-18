// 콜백 목록을 숨기고 등록·전송·개수를 제공한다. logger.write는 객체를 유지하도록 등록한다.

function createNotifier() {
  const listeners = [];
  return {
    on(fn) { listeners.push(fn); },
    emit(message) { for (const fn of listeners) fn(message); },
    count() { return listeners.length; },
  };
}
function attach(notifier, logger) { notifier.on(logger.write.bind(logger)); }

await check('구독, 전송, 내부 목록', () => {
  const notifier = createNotifier();
  const logger = { lines: [], write(message) { this.lines.push(message); } };
  attach(notifier, logger);
  notifier.emit('첫째');
  notifier.emit('둘째');
  return [logger.lines, notifier.count(), 'listeners' in notifier];
}, [['첫째', '둘째'], 1, false]);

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
