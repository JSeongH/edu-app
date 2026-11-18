// 실습 04. 마이크로태스크와 타이머
// 동기 S, Promise M, 타이머 T를 등록해 순서를 확인한다.
let trace = '';
// === 문제 ===
trace = /* TODO */ '';
// === 해설 ===
await new Promise((resolve) => {
  setTimeout(() => { trace += 'T'; resolve(); }, 0);
  Promise.resolve().then(() => { trace += 'M'; });
  trace += 'S';
});
// === 끝 ===
await check('실행 순서', trace, 'SMT');
