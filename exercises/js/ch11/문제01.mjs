// 실습 01. 호출 순서 기록
// 안쪽 작업을 호출해 시작·포장·끝 순으로 기록한다.
let trace = '';
function pack() { trace += '포장 '; }
// === 문제 ===
trace = /* TODO */ '';
// === 해설 ===
trace += '시작 ';
pack();
trace += '끝';
// === 끝 ===
await check('로그 순서', trace, '시작 포장 끝');
