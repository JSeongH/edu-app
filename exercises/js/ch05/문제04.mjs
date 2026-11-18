// 실습 04. 수량만 바꾼 얕은 복사본 만들기
// 기존 속성을 펼친 새 객체에서 수량만 바꾼다. 원래 주문을 유지한다.

// === 문제 ===
function withQuantity(order, next) {
  return /* TODO */ { quantity: next };
}
// === 해설 ===
function withQuantity(order, next) {
  return { ...order, quantity: next };
}
// === 끝 ===

const order = { product: '연필', quantity: 3, delivery: { city: '서울' } };
const draft = withQuantity(order, 8);
await check('원래 수량, 수정 수량, 상품명, 얕게 복사한 배송 정보', [order.quantity, draft.quantity, draft.product, draft.delivery === order.delivery], [3, 8, '연필', true]);
