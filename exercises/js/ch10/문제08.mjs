// 실습 08. 남은 좌석에 맞는 수량 판정
// 앞뒤 공백을 뺀 값이 비어 있으면 false를 반환한다. 수로 바꾼 값이 정수이고 1 이상이며 남은 좌석 이하일 때만 true를 반환한다.

function allowed(text, remaining) {
// === 문제 ===
  return /* TODO */ undefined;
}
// === 해설 ===
  const cleaned = text.trim();
  if (cleaned === '') return false;
  const quantity = Number(cleaned);
  return Number.isInteger(quantity) && quantity >= 1 && quantity <= remaining;
}
// === 끝 ===

await check("공백 입력", allowed('   ', 2), false);
await check("소수 입력", allowed('1.5', 2), false);
await check("0석", allowed('0', 2), false);
await check("한도 초과", allowed('3', 2), false);
await check("신청 가능", allowed(' 2 ', 2), true);
