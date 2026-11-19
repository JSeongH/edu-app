// 실습 02. 타이머 예약
// 타이머에서 문자열 끝에 T를 붙이고 그 전에 S를 붙인다.
let trace = '';
// === 문제 ===
await new Promise((resolve) => setTimeout(resolve, 0));
trace = /* TODO */ '';
// === 해설 ===
await new Promise((resolve) => {
  setTimeout(() => { trace += 'T'; resolve(); }, 0);
  trace += 'S';
});
// === 끝 ===
await check('예약 순서', trace, 'ST');
