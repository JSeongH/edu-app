// 실습 07. while로 남은 수량 줄이기
// 남은 수량을 한 번에 하나씩 줄여 0에서 멈춘다.

let remaining = 3;

// === 문제 ===
remaining -= /* TODO */ 0;
// === 해설 ===
while (remaining > 0) {
  remaining -= 1;
}
// === 끝 ===

await check('포장 뒤 수량', remaining, 0);
