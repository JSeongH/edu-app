// 실습 08. 주문 합계 구하기
// 문자열 수량을 숫자로 변환해 단가와 곱한다.

const rawQuantity = '3';
const unitPrice = 500;

// === 문제 ===
const total = /* TODO */ undefined;
// === 해설 ===
const total = Number(rawQuantity) * unitPrice;
// === 끝 ===

await check('주문 합계', total, 1500);
