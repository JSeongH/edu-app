// 실습 06. 반환하기 전에 정리하기
// try에서 '접수'를 반환하고 finally에서 steps에 '정리'를 추가한다.
function closeRequest(steps) {
// === 문제 ===
  /* TODO */
// === 해설 ===
  try {
    return '접수';
  } finally {
    steps.push('정리');
  }
// === 끝 ===

}
const steps = [];
steps.push(closeRequest(steps));
await check('정리와 반환 순서', steps, ['정리', '접수']);
