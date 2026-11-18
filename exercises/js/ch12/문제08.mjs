// 실습 08. 여러 결과 중 실패 정리
// Promise.all의 거부를 받고 finally에서 처리 종료를 기록한다.
let result = '';
// === 문제 ===
result = /* TODO */ '';
// === 해설 ===
try {
  await Promise.all([Promise.resolve(3), Promise.reject('단가 없음')]);
} catch (reason) {
  result += reason;
} finally {
  result += ' / 끝';
}
// === 끝 ===
await check('실패와 정리 순서', result, '단가 없음 / 끝');
