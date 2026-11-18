// 실습 03. 거부 이유 읽기
// 거부된 작업을 기다리고 오류 message를 안내 문구에 담는다.
const job = Promise.reject(new Error('품절'));
let message = '';
// === 문제 ===
await job.catch(() => { /* TODO */ });
// === 해설 ===
try { await job; } catch (error) { message = error.message; }
// === 끝 ===
await check('실패 메시지', message, '품절');
