// 실습 02. 주문 객체와 메서드 만들기
// product와 quantity는 단축 속성으로 담는다. format(count)는 수량에 개를 붙인 문구를 반환하는 메서드 단축 문법으로 만든다.

// === 문제 ===
function makeOrder(product, quantity) {
  return /* TODO */ {};
}
// === 해설 ===
function makeOrder(product, quantity) {
  return {
    product,
    quantity,
    format(count) {
      return `${count}개`;
    }
  };
}
// === 끝 ===

const order = makeOrder('연필', 3);
await check('상품명, 수량, 수량 문구', () => [order.product, order.quantity, order.format(order.quantity)], ['연필', 3, '3개']);
