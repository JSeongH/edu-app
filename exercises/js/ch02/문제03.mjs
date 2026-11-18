// 실습 03. 경계 수량 분류
// 수량 10을 묶음 주문으로 분류한다. 일반 주문은 1 이상, 나머지는 확인 요청이다.

const quantity = 10;
let label;

// === 문제 ===
label = /* TODO */ '미분류';
// === 해설 ===
if (quantity >= 10) {
  label = '묶음';
} else if (quantity >= 1) {
  label = '일반';
} else {
  label = '확인';
}
// === 끝 ===

await check('수량 10', label, '묶음');
