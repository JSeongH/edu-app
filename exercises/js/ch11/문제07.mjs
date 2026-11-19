// 실습 07. 거부 후 복구
// catch에서 거부를 처리하고 재시도 문구를 반환한다.
const work = Promise.reject('수량 오류');
// === 문제 ===
const state = await work.catch(() => /* TODO */ '');
// === 해설 ===
const state = await work.catch(() => '다시 입력');
// === 끝 ===
await check('실패 안내', state, '다시 입력');
