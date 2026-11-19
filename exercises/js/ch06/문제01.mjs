// scope()가 반환할 세 값을 먼저 예측하고 배열에 적는다.

function scope() {
  if (true) { var inner = 2; const block = 3; }
  function nested() { var hidden = 5; return hidden; }
  nested();
  return [typeof inner, typeof block, typeof hidden];
}

// === 문제 ===
const predicted = /* TODO */ undefined;
// === 해설 ===
const predicted = ['number', 'undefined', 'undefined'];
// === 끝 ===

await check('스코프 예측', predicted, scope());
