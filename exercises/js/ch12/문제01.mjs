// 실습 01. async 함수 결과
// async 함수가 3의 두 배를 반환하도록 고친다.

// === 문제 ===
async function total(n) { return /* TODO */ 0; }
// === 해설 ===
async function total(n) { return n * 2; }
// === 끝 ===
await check('이행 값', await total(3), 6);
