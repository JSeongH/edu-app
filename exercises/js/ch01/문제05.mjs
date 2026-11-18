// 실습 05. 수량을 문장에 넣기
// 두 이름으로 연필 2자루라는 문구를 만든다.

const product = '연필';
const quantity = 2;

// === 문제 ===
const line = /* TODO */ undefined;
// === 해설 ===
const line = `${product} ${quantity}자루`;
// === 끝 ===

await check('주문 문구', line, '연필 2자루');
