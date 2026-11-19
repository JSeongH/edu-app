// 실습 03. 일수의 종류와 범위 검사하기
// 숫자가 아니면 TypeError, 1 이상의 정수가 아니면 RangeError를 던진다.
// 검사를 통과하면 전달받은 일수를 반환한다.
// === 문제 ===
function requireDays(n) { return /* TODO */ undefined; }
// === 해설 ===
function requireDays(n) {
  if (typeof n !== 'number') throw new TypeError('숫자로 입력하세요.');
  if (!Number.isInteger(n) || n < 1) throw new RangeError('1 이상의 정수를 입력하세요.');
  return n;
}
// === 끝 ===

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
