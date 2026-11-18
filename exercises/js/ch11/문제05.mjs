// 실습 05. 체인에서 합계 만들기
// 첫 then으로 수량을 숫자로 바꾸고 다음 then에서 단가를 곱한다.
const raw = Promise.resolve('3');
// === 문제 ===
const total = /* TODO */ await raw;
// === 해설 ===
const total = await raw.then(Number).then((quantity) => quantity * 500);
// === 끝 ===
await check('합계', total, 1500);
