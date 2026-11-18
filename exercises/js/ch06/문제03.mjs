// 호출마다 독립적인 카운터를 만들고 한 번 부를 때마다 1을 더한다.

// === 문제 ===
function makeCounter(start) { return /* TODO */ () => start; }
// === 해설 ===
function makeCounter(start) {
  let count = start;
  return () => { count += 1; return count; };
}
// === 끝 ===

const a = makeCounter(10);
const b = makeCounter(0);
await check('독립적인 상태', [a(), a(), b(), a()], [11, 12, 1, 13]);
