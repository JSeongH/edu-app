// 실습 02. await로 값 받기
// 준비 작업의 이행 값을 받아 stored에 넣는다.
const job = Promise.resolve('완료');
// === 문제 ===
const stored = /* TODO */ job;
// === 해설 ===
const stored = await job;
// === 끝 ===
await check('문자열 준비 결과', [typeof stored, stored], ['string', '완료']);
