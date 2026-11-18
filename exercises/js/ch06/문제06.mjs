// 각 함수가 자기 반복의 이름을 기억하도록 반복 변수 선언을 수정한다.

// === 문제 ===
function makeGreeters(names) {
  const results = [];
  for (var i = 0; i < names.length; i += 1) { results.push(() => '안녕 ' + names[i]); /* TODO */ }
  return results;
}
// === 해설 ===
function makeGreeters(names) {
  const results = [];
  for (let i = 0; i < names.length; i += 1) results.push(() => '안녕 ' + names[i]);
  return results;
}
// === 끝 ===

await check('각 반복의 이름', makeGreeters(['민지', '도윤']).map(fn => fn()), ['안녕 민지', '안녕 도윤']);
