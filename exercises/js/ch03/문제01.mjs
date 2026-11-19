// 실습 01. 분류 함수
// 수량 10 이상이면 묶음, 그 외 수량 1 이상이면 일반, 나머지는 확인을 반환한다.



// === 문제 ===
function classify(n) { return /* TODO */ undefined; }
// === 해설 ===
function classify(n) {
  if (n >= 10) return '묶음';
  if (n >= 1) return '일반';
  return '확인';
}
// === 끝 ===

await check('수량 10', classify(10), '묶음');
await check('수량 1', classify(1), '일반');
await check('수량 0', classify(0), '확인');
