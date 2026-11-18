// 실습 08. 호출과 함수 선언 순서
// 이미 위에 있는 label 호출을 두고, 아래에 함수 선언을 작성한다.

const result = label(3);

// === 문제 ===
function label(n) { return /* TODO */ undefined; }
// === 해설 ===
function label(n) { return n + '개'; }
// === 끝 ===

await check('선언 앞에서 호출한 결과', result, '3개');
