// 안쪽에서 합계를 다시 선언하는 부분을 수정한다.

// === 문제 ===
function sumPositive(values) {
  let total = 0;
  for (const value of values) if (value > 0) { let total = value; /* TODO */ }
  return total;
}
// === 해설 ===
function sumPositive(values) {
  let total = 0;
  for (const value of values) if (value > 0) total += value;
  return total;
}
// === 끝 ===

await check('양수 합계 두 경우', [sumPositive([3, -1, 4]), sumPositive([9])], [7, 9]);
