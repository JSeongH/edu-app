// 실습 06. 구조분해로 송장 내용 꺼내기
// quantity를 count라는 변수로 꺼낸다. note가 undefined이면 미입력을 쓰고 두 값을 배열로 반환한다.

// === 문제 ===
function invoice(order) {
  return /* TODO */ [];
}
// === 해설 ===
function invoice(order) {
  const { quantity: count, note = '미입력' } = order;
  return [count, note];
}
// === 끝 ===

await check('배송 메모가 없을 때와 null일 때', [invoice({ quantity: 5 }), invoice({ quantity: 2, note: null })], [[5, '미입력'], [2, null]]);
