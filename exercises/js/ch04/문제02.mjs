// 실습 02. 주문 추가와 취소
// 배열 끝에 접수 수량을 넣고, 새 길이와 바로 취소한 수량을 배열로 반환한다.

// === 문제 ===
function addThenCancel(quantities, n) {
  return /* TODO */ [];
}
// === 해설 ===
function addThenCancel(quantities, n) {
  const count = quantities.push(n);
  const canceled = quantities.pop();
  return [count, canceled];
}
// === 끝 ===

const quantities = [2, 5];
const result = addThenCancel(quantities, 4);
await check('추가할 때의 길이, 취소 수량, 끝난 뒤 주문 목록', [result, quantities], [[3, 4], [2, 5]]);
