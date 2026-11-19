// 실습 09. 값이 없을 때만 대체
// 입력 수량이 0이면 유지하고, 코드가 없으면 길이 0을 쓰도록 한다.

const inputQuantity = 0;
const code = null;

// === 문제 ===
const quantity = /* TODO */ 1;
const length = /* TODO */ undefined;
// === 해설 ===
const quantity = inputQuantity ?? 1;
const length = code?.length ?? 0;
// === 끝 ===

await check('수량 0 유지', quantity, 0);
await check('없는 코드 길이', length, 0);
