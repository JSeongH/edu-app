// 실습 07. 문자열과 불리언 변환
// 24를 문자열로 바꾸고 rawLabel을 불리언으로 바꾼다.

const rawLabel = 'false';

// === 문제 ===
const text = /* TODO */ 24;
const hasLabel = /* TODO */ false;
// === 해설 ===
const text = String(24);
const hasLabel = Boolean(rawLabel);
// === 끝 ===

await check('문자열 표시', text, '24');
await check('글자 유무', hasLabel, true);
