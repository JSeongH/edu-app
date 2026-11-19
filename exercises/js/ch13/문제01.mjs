// 실습 01. 공백 정리
// 입력에 trim을 적용해 text에 담는다.
const raw = '  복습  ';
// === 문제 ===
const text = /* TODO */ raw;
// === 해설 ===
const text = raw.trim();
// === 끝 ===
await check('정리한 입력', text, '복습');
