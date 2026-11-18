// 실습 04. 배송 방법 고르기
// switch로 방문은 매장, 택배는 주소, 그 밖은 확인으로 표시한다.

const method = '택배';
let label;

// === 문제 ===
label = /* TODO */ '미분류';
// === 해설 ===
switch (method) {
  case '방문': label = '매장'; break;
  case '택배': label = '주소'; break;
  default: label = '확인';
}
// === 끝 ===

await check('택배 분기', label, '주소');
