// 실습 03. 주문 수량 교체
// 지정한 인덱스의 수량을 바꾸고, splice의 반환값에 들어 있는 이전 수량을 반환한다.

// === 문제 ===
function replaceQuantity(quantities, index, next) {
  return /* TODO */ undefined;
}
// === 해설 ===
function replaceQuantity(quantities, index, next) {
  const removed = quantities.splice(index, 1, next);
  return removed[0];
}
// === 끝 ===

const quantities = [2, 5, 3];
const previous = replaceQuantity(quantities, 1, 4);
await check('이전 수량과 교체 후 목록', [previous, quantities], [5, [2, 4, 3]]);
