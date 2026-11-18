// 실습 08. 비공개 필드와 사용 메서드
// #days가 양수일 때만 useDay에서 1을 뺀다.
class Pass {
  #days;
  constructor(days) { this.#days = days; }
  get days() { return this.#days; }
// === 문제 ===
  useDay() { /* TODO */ }
// === 해설 ===
  useDay() {
    if (this.#days > 0) this.#days -= 1;
  }
// === 끝 ===

}
const pass = new Pass(1);
pass.useDay();
await check('첫 사용', pass.days, 0);
pass.useDay();
await check('더 쓸 수 없음', pass.days, 0);
