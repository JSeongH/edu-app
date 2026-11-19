// 실습 08. 좌석 문구를 만드는 함수
// 남은 좌석이 양수면 구역과 남은 좌석 수를, 0이면 구역과 마감을 돌려준다.

function seatLabel(area, remaining) {
// === 문제 ===
  return /* TODO */ undefined;
}
// === 해설 ===
  return remaining > 0 ? area + ' ' + remaining + '석' : area + ' 마감';
}
// === 끝 ===

await check("자리가 남은 경우", seatLabel('서쪽', 3), "서쪽 3석");
await check("마감한 경우", seatLabel('북쪽', 0), "북쪽 마감");
