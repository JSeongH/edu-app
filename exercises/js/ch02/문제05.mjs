// 실습 05. 두 조건 결합
// 주소가 있고 수량이 1 이상일 때만 주문 가능을 true로 표시한다.

const hasAddress = true;
const quantity = 0;

// === 문제 ===
const canOrder = /* TODO */ true;
// === 해설 ===
const canOrder = hasAddress && quantity >= 1;
// === 끝 ===

await check('수량이 0일 때', canOrder, false);
