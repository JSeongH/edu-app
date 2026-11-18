// 실습 01. 마지막 수량 읽기
// 길이가 한 개 이상인 배열에서 마지막 원소를 반환한다.

// === 문제 ===
function last(quantities) {
  return /* TODO */ undefined;
}
// === 해설 ===
function last(quantities) {
  return quantities[quantities.length - 1];
}
// === 끝 ===

await check('세 주문과 한 주문의 마지막 수량', [last([2, 5, 3]), last([7])], [3, 7]);
