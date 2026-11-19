// 실습 01. 비교 전에 숫자로 변환
// 문자열 수량을 숫자로 바꿔 숫자 2와 엄격하게 비교한다.

const raw = '2';

// === 문제 ===
const matches = /* TODO */ false;
// === 해설 ===
const matches = Number(raw) === 2;
// === 끝 ===

await check('수량이 2인가', matches, true);
