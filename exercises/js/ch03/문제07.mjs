// 실습 07. 콜백 사용
// 받은 action을 n으로 호출하고 그 결과를 돌려준다.

const double = (n) => n * 2;
const increment = (n) => n + 1;

// === 문제 ===
function apply(n, action) { return /* TODO */ undefined; }
// === 해설 ===
function apply(n, action) { return action(n); }
// === 끝 ===

await check('두 배 함수', apply(3, double), 6);
await check('하나 증가 함수', apply(3, increment), 4);
