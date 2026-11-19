// 실습 07. 주문을 JSON 문자열로 만들기
// JSON.stringify로 주문을 JSON 문자열로 변환한다. 숫자와 null은 JSON에서도 같은 모양으로 적힌다.

// === 문제 ===
function serialize(order) {
  return /* TODO */ order;
}
// === 해설 ===
function serialize(order) {
  return JSON.stringify(order);
}
// === 끝 ===

const order = { product: '연필', quantity: 3, note: null };
await check('주문 JSON 문자열', serialize(order), '{"product":"연필","quantity":3,"note":null}');
