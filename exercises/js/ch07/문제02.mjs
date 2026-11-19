// 실습 02. 메서드 공유 확인
// 두 대여권에서 읽은 함수 값이 같은지 비교해서 shared에 저장한다.
class Pass { describe() { return '공구 대여권'; } }
const a = new Pass();
const b = new Pass();

// === 문제 ===
const shared = /* TODO */ undefined;
// === 해설 ===
const shared = a.describe === b.describe;
// === 끝 ===

await check('같은 함수 값', shared, true);
