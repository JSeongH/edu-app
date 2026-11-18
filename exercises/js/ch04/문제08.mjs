// 실습 08. 접수 순서를 유지하며 정렬하기
// 스프레드로 새 배열을 만든 뒤 숫자 오름차순으로 정렬해 반환한다.

// === 문제 ===
function sortedQuantities(quantities) {
  return /* TODO */ [];
}
// === 해설 ===
function sortedQuantities(quantities) {
  return [...quantities].sort((a, b) => a - b);
}
// === 끝 ===

const quantities = [10, 3, 2];
const sorted = sortedQuantities(quantities);
await check('정렬된 배열과 접수 순서', [sorted, quantities], [[2, 3, 10], [10, 3, 2]]);
