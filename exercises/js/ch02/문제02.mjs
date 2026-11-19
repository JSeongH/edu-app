// 실습 02. 빈 코드 검사
// 빈 할인 코드가 입력되지 않았음을 불리언으로 표시한다.

const coupon = '';

// === 문제 ===
const missing = /* TODO */ false;
// === 해설 ===
const missing = !coupon;
// === 끝 ===

await check('빈 코드', missing, true);
