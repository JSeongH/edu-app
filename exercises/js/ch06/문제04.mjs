// once가 반환한 함수는 fn을 한 번만 실행하고 다음 호출에는 처음 결과를 돌려준다.

// === 문제 ===
function once(fn) { /* TODO */ return fn; }
// === 해설 ===
function once(fn) {
  let called = false;
  let first;
  return (...args) => {
    if (!called) { first = fn(...args); called = true; }
    return first;
  };
}
// === 끝 ===

let calls = 0;
const first = once((a, b) => { calls += 1; return a + b; });
await check('첫 결과와 실행 횟수', [first(2, 3), first(10, 20), calls], [5, 5, 1]);
