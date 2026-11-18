// 실습 03. 프로토타입 연결 확인
// 인스턴스에서 바로 연결된 객체와 그 다음 객체를 순서대로 구한다.
class Pass {}
const pass = new Pass();

// === 문제 ===
const first = /* TODO */ undefined;
const second = /* TODO */ undefined;
// === 해설 ===
const first = Object.getPrototypeOf(pass);
const second = Object.getPrototypeOf(first);
// === 끝 ===

await check('인스턴스의 프로토타입', first === Pass.prototype, true);
await check('다음 프로토타입', second === Object.prototype, true);
