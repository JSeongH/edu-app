// 실습 02. 호출 대상의 에러 이름 읽기
// action을 호출해 결과를 반환한다. 실패하면 받은 에러 이름을 반환한다.
// === 문제 ===
function tryCall(action) { return /* TODO */ undefined; }
// === 해설 ===
function tryCall(action) {
  try {
    return action();
  } catch (error) {
    return error.name;
  }
}
// === 끝 ===

await check('호출 가능', tryCall(() => '대여'), '대여');
await check('호출 불가', tryCall('대여'), 'TypeError');
