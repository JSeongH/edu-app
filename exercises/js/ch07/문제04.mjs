// 실습 04. 연장 대여권 생성자
// 부모 생성자에게 기본 일수를 넘기고 연장 일수를 extraDays에 저장한다.
class Pass { constructor(days) { this.days = days; } }
class ExtendedPass extends Pass {
// === 문제 ===
  constructor(days, extraDays) { /* TODO */ }
// === 해설 ===
  constructor(days, extraDays) {
    super(days);
    this.extraDays = extraDays;
  }
// === 끝 ===

}
const pass = new ExtendedPass(5, 2);
await check('기본 일수', pass.days, 5);
await check('연장 일수', pass.extraDays, 2);
