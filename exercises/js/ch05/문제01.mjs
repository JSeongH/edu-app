// 실습 01. 변수로 정한 속성 읽기
// field에 담긴 속성 이름을 사용해 주문의 값을 반환한다.

// === 문제 ===
function readField(order, field) {
  return /* TODO */ undefined;
}
// === 해설 ===
function readField(order, field) {
  return order[field];
}
// === 끝 ===

const order = { product: '연필', quantity: 3, field: '고정값' };
await check('상품명, 수량, 없는 메모', [readField(order, 'product'), readField(order, 'quantity'), readField(order, 'note')], ['연필', 3, undefined]);
