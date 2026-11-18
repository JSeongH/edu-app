// 실습 02. 항목 추가
// id 1, text 복습, done false인 항목을 추가한다.
const items = [];
// === 문제 ===
/* TODO */
// === 해설 ===
items.push({ id: 1, text: '복습', done: false });
// === 끝 ===
await check('추가한 항목', items, [{ id: 1, text: '복습', done: false }]);
