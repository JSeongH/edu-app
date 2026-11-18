// 실습 06. 기본 목록의 응답 확인
// ok를 확인하고 JSON으로 읽은 기본 목록을 반환한다.
const response = new Response('["복습"]');
// === 문제 ===
async function read(response) { return /* TODO */ []; }
// === 해설 ===
async function read(response) {
  if (!response.ok) throw new Error('HTTP ' + response.status);
  return await response.json();
}
// === 끝 ===
await check('읽은 목록', await read(response), ['복습']);
