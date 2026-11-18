// 실습 07. 병렬 결과 모으기
// 두 Promise의 순서대로 값을 받아 곱한다.
const first = Promise.resolve(3);
const second = Promise.resolve(500);
// === 문제 ===
const amount = /* TODO */ 0;
// === 해설 ===
const [n, price] = await Promise.all([first, second]);
const amount = n * price;
// === 끝 ===
await check('주문 합계', amount, 1500);
