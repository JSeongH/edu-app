// 실습 06. 함수 별칭
// discount를 실행하지 않은 상태로 action에 담는다.

function discount(n) { return n - 100; }

// === 문제 ===
const action = /* TODO */ undefined;
// === 해설 ===
const action = discount;
// === 끝 ===

await check('같은 함수 값', action === discount, true);
