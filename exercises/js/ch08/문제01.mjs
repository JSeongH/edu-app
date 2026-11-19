// 실습 01. 잘못된 JSON 처리하기
// parseDays에서 JSON을 읽고 days를 반환한다. 파싱에 실패하면 '입력 확인'을 반환한다.
// === 문제 ===
function parseDays(text) { return /* TODO */ undefined; }
// === 해설 ===
function parseDays(text) {
  try {
    return JSON.parse(text).days;
  } catch (error) {
    return '입력 확인';
  }
}
// === 끝 ===

await check('올바른 JSON', parseDays('{"days": 3}'), 3);
await check('잘못된 JSON', parseDays('{"days": 3'), '입력 확인');
