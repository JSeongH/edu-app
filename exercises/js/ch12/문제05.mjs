// 실습 05. HTTP 오류 분기
// 404 응답에서 상태 번호를 포함하는 오류 표시를 만든다.
const response = new Response('없음', { status: 404 });
let message = '';
// === 문제 ===
message = /* TODO */ '';
// === 해설 ===
if (!response.ok) message = 'HTTP ' + response.status;
// === 끝 ===
await check('상태 안내', message, 'HTTP 404');
