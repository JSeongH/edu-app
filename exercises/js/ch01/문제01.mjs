// 실습 01. 주문 수량 바꾸기
// 연필 두 자루로 시작한다. 주문을 갱신한 뒤 수량이 3이 되게 한다.

const product = '연필';
let quantity = 2;
console.log(product, quantity);

// === 문제 ===
quantity = /* TODO */ quantity;
// === 해설 ===
quantity = 3;
// === 끝 ===

console.log(product, quantity);
await check('갱신된 수량', quantity, 3);
