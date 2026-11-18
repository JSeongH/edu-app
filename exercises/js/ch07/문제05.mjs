// 실습 05. 부모 안내 덧붙이기
// 부모 describe의 반환값 뒤에 ' + 연장'을 붙인다.
class Pass {
  constructor(holder) { this.holder = holder; }
  describe() { return this.holder + ' 대여권'; }
}
class ExtendedPass extends Pass {
// === 문제 ===
  describe() { return /* TODO */ undefined; }
// === 해설 ===
  describe() { return super.describe() + ' + 연장'; }
// === 끝 ===

}
await check('이름 유진', new ExtendedPass('유진').describe(), '유진 대여권 + 연장');
await check('이름 지호', new ExtendedPass('지호').describe(), '지호 대여권 + 연장');
