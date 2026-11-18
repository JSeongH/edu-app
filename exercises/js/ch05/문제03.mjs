// 실습 03. 같은 객체의 수량 바꾸기
// review에 order를 대입한 뒤 review.quantity를 바꾼다. 수량을 바꾼 review를 반환한다.

// === 문제 ===
function changeQuantity(order, next) {
  return /* TODO */ { quantity: next };
}
// === 해설 ===
function changeQuantity(order, next) {
  const review = order;
  review.quantity = next;
  return review;
}
// === 끝 ===

const order = { quantity: 3 };
const review = changeQuantity(order, 8);
await check('같은 객체인지와 양쪽 수량', [order === review, order.quantity, review.quantity], [true, 8, 8]);
