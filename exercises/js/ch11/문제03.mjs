// 실습 03. 성공한 결과 읽기
// 이행 값 접수를 then으로 받아 상태에 담는다.
const receipt = Promise.resolve('접수');
let state = '';
// === 문제 ===
await receipt;
state = /* TODO */ '';
// === 해설 ===
await receipt.then((value) => { state = value; });
// === 끝 ===
await check('접수 상태', state, '접수');
