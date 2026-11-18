// 실습 07. 요청 실패 뒤 원래 상태
// 404로 응답하면 상태 문구를 바꾸고 기존 목록은 유지한다.
const items = ['복습'];
const response = new Response('없음', { status: 404 });
let status = '';
// === 문제 ===
status = /* TODO */ '';
// === 해설 ===
if (!response.ok) status = 'HTTP ' + response.status;
else items.push(...await response.json());
// === 끝 ===
await check('실패 안내와 목록 보존', [status, items], ['HTTP 404', ['복습']]);
