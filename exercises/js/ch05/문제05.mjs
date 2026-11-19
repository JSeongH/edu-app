// 실습 05. 중첩 배송 정보 복사하기
// structuredClone으로 주문을 복사하고 복사본의 배송 도시를 변경해 반환한다.

// === 문제 ===
function changeCity(order, city) {
  return /* TODO */ order;
}
// === 해설 ===
function changeCity(order, city) {
  const draft = structuredClone(order);
  draft.delivery.city = city;
  return draft;
}
// === 끝 ===

const order = { quantity: 3, delivery: { city: '서울', note: '문 앞' } };
const draft = changeCity(order, '인천');
await check('도시와 배송 메모, 두 배송 객체의 비교', [order.delivery.city, draft.delivery.city, draft.delivery.note, order.delivery === draft.delivery], ['서울', '인천', '문 앞', false]);
