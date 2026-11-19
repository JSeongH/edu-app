// 실습 01. 생성자로 대여권 만들기
// new로 이름과 일수가 서로 다른 대여권을 만들고 a의 일수만 1로 바꾼다.
class Pass {
  constructor(holder, days) { this.holder = holder; this.days = days; }
}

// === 문제 ===
const a = /* TODO */ {};
const b = /* TODO */ {};
// === 해설 ===
const a = new Pass('유진', 2);
const b = new Pass('지호', 5);
a.days = 1;
// === 끝 ===

await check('첫 대여권', [a.holder, a.days], ['유진', 1]);
await check('둘째 대여권', [b.holder, b.days], ['지호', 5]);
