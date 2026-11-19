// 실습 05. 성공과 거부 후에 정리하기
// try와 catch에서 상태를 기록하고 finally에서 '정리'를 추가한다.
function processRequest(n) {
  const steps = [];
// === 문제 ===
  /* TODO */
// === 해설 ===
  try {
    if (n < 1) throw new RangeError('일수가 너무 작습니다.');
    steps.push('접수');
  } catch (error) {
    steps.push('거부');
  } finally {
    steps.push('정리');
  }
// === 끝 ===

  return steps;
}
await check('성공 뒤 정리', processRequest(2), ['접수', '정리']);
await check('거부 뒤 정리', processRequest(0), ['거부', '정리']);
