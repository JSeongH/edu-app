// 실습 06. 묶음 배송 합계 구하기
// reduce를 사용해 수량을 모두 더한다. 빈 목록의 합계는 0이다.

// === 문제 ===
function total(quantities) {
  return /* TODO */ undefined;
}
// === 해설 ===
function total(quantities) {
  return quantities.reduce((sum, n) => sum + n, 0);
}
// === 끝 ===

await check('세 주문과 빈 목록의 합계', [total([7, 3, 2]), total([])], [12, 0]);
