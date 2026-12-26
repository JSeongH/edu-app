// node -v의 출력에서 주 버전을 찾아 숫자로 적는다.
// 해설본의 24는 이 교재를 검증한 PC의 값이다. 내 PC의 node -v 결과로 바꿔 실행한다.

// === 문제 ===
const major = /* TODO */ undefined;
// === 해설 ===
const major = 24;
// === 끝 ===

await check('설치된 Node 주 버전', major, Number(process.versions.node.split('.')[0]));
await check('2026년 12월에 지원 중인 LTS 주 버전(22·24·26)', [22, 24, 26].includes(major), true);
