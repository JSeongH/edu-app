// 실습 08. for...of로 문자 세기
// 코드 글자를 순서대로 읽고 A의 개수를 센다.

const code = 'ABA';
let count = 0;

// === 문제 ===
count += /* TODO */ 0;
// === 해설 ===
for (const mark of code) {
  if (mark === 'A') count += 1;
}
// === 끝 ===

await check('A 개수', count, 2);
