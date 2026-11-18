// 실습 04. 응답 성공 상태
// 204 응답이 성공인지 ok로 확인한다.
const response = new Response(null, { status: 204 });
// === 문제 ===
const ok = /* TODO */ false;
// === 해설 ===
const ok = response.ok;
// === 끝 ===
await check('성공 상태', ok, true);
