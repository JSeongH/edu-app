// 실습 08. 생성자 실행 시점
// 실행 함수에서 C, 동기 코드에서 S, then에서 M을 붙인다.
let trace = '';
// === 문제 ===
trace = /* TODO */ '';
// === 해설 ===
const p = new Promise((resolve) => { trace += 'C'; resolve(); });
const done = p.then(() => { trace += 'M'; });
trace += 'S';
await done;
// === 끝 ===
await check('실행 시점', trace, 'CSM');
