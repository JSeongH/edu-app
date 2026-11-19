// 실습 04. 실패 이유를 호출한 곳에서 표시하기
// showRequest에서 requireDays를 호출한다. 성공하면 '접수 2'처럼 표시하고
// 오류가 나면 '거부: 양수만 입력하세요.'처럼 에러의 메시지를 뒤에 붙인다.
function requireDays(n) {
  if (n < 1) throw new RangeError('양수만 입력하세요.');
  return n;
}

// === 문제 ===
function showRequest(n) { return /* TODO */ undefined; }
// === 해설 ===
function showRequest(n) {
  try {
    return '접수 ' + requireDays(n);
  } catch (error) {
    return '거부: ' + error.message;
  }
}
// === 끝 ===

await check('성공한 요청', showRequest(2), '접수 2');
await check('거부한 요청', showRequest(0), '거부: 양수만 입력하세요.');
