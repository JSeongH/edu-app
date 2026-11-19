// 실습 08. 받은 주문을 수정해 다시 보내기
// 수신한 JSON을 객체로 바꾼다. 바꾼 도시와 원래 도시를 비교하기 위해 주문을 복사한다. 원래 도시와 수정 주문의 JSON 문자열을 배열로 반환한다.

// === 문제 ===
function forwardOrder(text, city) {
  return /* TODO */ [];
}
// === 해설 ===
function forwardOrder(text, city) {
  const order = JSON.parse(text);
  const draft = structuredClone(order);
  draft.delivery.city = city;
  return [order.delivery.city, JSON.stringify(draft)];
}
// === 끝 ===

const text = '{"product":"연필","delivery":{"city":"서울"}}';
await check('원래 도시와 수정 주문이 담긴 JSON', forwardOrder(text, '대전'), ['서울', '{"product":"연필","delivery":{"city":"대전"}}']);
