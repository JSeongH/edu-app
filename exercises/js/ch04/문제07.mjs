// 실습 07. 목록 첫머리 읽고 원소 펼치기
// 세 수량에서 구조분해로 첫 값과 나머지를 나눈다. 나머지를 add의 인수로 펼치고, 첫 값과 그 합을 배열로 반환한다.

function add(a, b) {
  return a + b;
}

// === 문제 ===
function summarize(quantities) {
  return /* TODO */ [];
}
// === 해설 ===
function summarize(quantities) {
  const [first, ...rest] = quantities;
  return [first, add(...rest)];
}
// === 끝 ===

await check('첫 수량과 뒤의 두 수량 합계', summarize([2, 5, 1]), [2, 6]);
