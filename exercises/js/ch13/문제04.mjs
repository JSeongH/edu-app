// 실습 04. id로 완료 표시
// id 2인 항목만 완료로 바꾼다.
const items = [{ id: 1, done: false }, { id: 2, done: false }];
// === 문제 ===
/* TODO */
// === 해설 ===
const target = items.find((item) => item.id === 2);
if (target) target.done = true;
// === 끝 ===
await check('두 번째만 완료', items.map((item) => item.done), [false, true]);
