// 실습 04. 수량마다 금액 계산
// map을 사용해 각 수량에 단가를 곱한 배열을 반환한다.

// === 문제 ===
function prices(quantities, unitPrice) {
  return /* TODO */ [];
}
// === 해설 ===
function prices(quantities, unitPrice) {
  return quantities.map((n) => n * unitPrice);
}
// === 끝 ===

const quantities = [3, 1, 4];
await check('금액 목록과 원래 수량 목록', [prices(quantities, 500), quantities], [[1500, 500, 2000], [3, 1, 4]]);
