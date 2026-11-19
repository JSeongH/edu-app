// 실습 06. JSON 본문 읽기
// JSON 응답에서 quantity를 읽어 n에 둔다.
const response = new Response(JSON.stringify({ quantity: 3 }));
// === 문제 ===
const n = /* TODO */ 0;
// === 해설 ===
const body = await response.json();
const n = body.quantity;
// === 끝 ===
await check('JSON 수량', n, 3);
