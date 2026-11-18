// 실습 05. 묶음 배송 대상 고르기
// filter를 사용해 최소 수량 이상인 주문의 수량 배열을 반환한다.

// === 문제 ===
function eligible(quantities, minimum) {
  return /* TODO */ [];
}
// === 해설 ===
function eligible(quantities, minimum) {
  return quantities.filter((n) => n >= minimum);
}
// === 끝 ===

const quantities = [3, 0, 6, 2];
await check('최소 3과 최소 7의 결과', [eligible(quantities, 3), eligible(quantities, 7)], [[3, 6], []]);
