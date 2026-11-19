// 생성자 함수 안에서 화살표로 tick을 정의해 메서드를 꺼내 호출해도 증가하도록 만든다.

// === 문제 ===
function Timer(label) {
  this.label = label;
  this.ticks = 0;
  this.tick = /* TODO */ () => 0;
}
// === 해설 ===
function Timer(label) {
  this.label = label;
  this.ticks = 0;
  this.tick = () => { this.ticks += 1; return this.ticks; };
}
// === 끝 ===

const timer = new Timer('A');
const tick = timer.tick;
await check('생성자와 바깥 this', [timer.label, timer.tick(), tick(), new Timer('B').tick()], ['A', 1, 2, 1]);
