// 실습 04. 나머지 수량 더하기
// 나머지 매개변수와 반복문으로 수량을 모두 더한다.



// === 문제 ===
function sum(...quantities) { return /* TODO */ undefined; }
// === 해설 ===
function sum(...quantities) {
  let result = 0;
  for (const quantity of quantities) result += quantity;
  return result;
}
// === 끝 ===

await check('수량 세 개', sum(2, 3, 4), 9);
await check('수량이 없을 때', sum(), 0);
