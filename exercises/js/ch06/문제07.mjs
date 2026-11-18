// 콜백을 실행할 때 객체를 유지하도록 반복기 호출을 고친다.

function repeat(times, fn) { for (let i = 0; i < times; i += 1) fn(); }
function makeCounter() {
  return { count: 0, increment() { this.count += 1; } };
}

// === 문제 ===
function runThree() {
  const counter = makeCounter();
  repeat(3, counter.increment); /* TODO */
  return counter.count;
}
// === 해설 ===
function runThree() {
  const counter = makeCounter();
  repeat(3, () => counter.increment());
  return counter.count;
}
// === 끝 ===

await check('세 번 증가', () => runThree(), 3);
