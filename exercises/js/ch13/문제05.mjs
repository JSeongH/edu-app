// 실습 05. JSON 왕복
// 배열을 문자열로 저장한 뒤 객체 배열을 복원한다.
const items = [{ id: 1, text: '복습', done: false }];
// === 문제 ===
const restored = /* TODO */ [];
// === 해설 ===
const written = JSON.stringify(items);
const restored = JSON.parse(written);
// === 끝 ===
await check('복원한 배열', restored, items);
