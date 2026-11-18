// 실습 07. 세터에서 최솟값 적용하기
// 받은 값이 음수이면 0을 저장하고 그 외에는 받은 값을 저장한다.
class Pass {
  constructor(days) { this.days = days; }
  get days() { return this.savedDays; }
// === 문제 ===
  set days(value) { /* TODO */ }
// === 해설 ===
  set days(value) {
    if (value < 0) this.savedDays = 0;
    else this.savedDays = value;
  }
// === 끝 ===

}
const pass = new Pass(-2);
await check('처음에 음수', pass.days, 0);
pass.days = 5;
await check('대입한 양수', pass.days, 5);
