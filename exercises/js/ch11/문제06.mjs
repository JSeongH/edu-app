// 실습 06. 반환된 Promise 기다리기
// 화살표 콜백이 prepare의 Promise를 반환하도록 고친다.
const prepare = () => Promise.resolve('완료');
// === 문제 ===
const state = await Promise.resolve().then(() => { /* TODO */ });
// === 해설 ===
const state = await Promise.resolve().then(() => prepare());
// === 끝 ===
await check('작업 상태', state, '완료');
