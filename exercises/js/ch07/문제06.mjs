// 실습 06. 표시 게터
// days를 읽어 '남은 3일'과 같은 문구를 돌려준다.
class Pass {
  constructor(days) { this.days = days; }
// === 문제 ===
  get label() { return /* TODO */ undefined; }
// === 해설 ===
  get label() { return '남은 ' + this.days + '일'; }
// === 끝 ===

}
await check('일수 3', new Pass(3).label, '남은 3일');
await check('일수 0', new Pass(0).label, '남은 0일');
