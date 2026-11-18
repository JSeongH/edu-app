// 메서드·분리·call·bind 후 call의 결과를 계산해서 순서대로 배열에 적는다.

const front = { label: '앞', read() { return this === undefined ? '없음' : this.label; } };
const back = { label: '뒤' };

// === 문제 ===
const predicted = /* TODO */ undefined;
// === 해설 ===
const predicted = ['앞', '없음', '뒤', '앞'];
// === 끝 ===

const fixed = front.read.bind(front);
const detached = front.read;
await check('호출 결과 네 개', predicted, [front.read(), detached(), detached.call(back), fixed.call(back)]);
