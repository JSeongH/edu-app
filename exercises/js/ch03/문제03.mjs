// 실습 03. 기본 단가
// 단가를 생략했을 때는 500을 쓰고, 명시한 0은 그대로 쓴다.



// === 문제 ===
function total(n, price = /* TODO */ 1) { return /* TODO */ undefined; }
// === 해설 ===
function total(n, price = 500) { return n * price; }
// === 끝 ===

await check('생략한 단가', total(2), 1000);
await check('명시한 0원', total(2, 0), 0);
