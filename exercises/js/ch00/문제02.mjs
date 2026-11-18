// node -v의 출력에서 주 버전을 찾아 숫자로 적는다.

// === 문제 ===
const major = /* TODO */ undefined;
// === 해설 ===
const major = 24;
// === 끝 ===

await check('설치된 Node 주 버전', major, Number(process.versions.node.split('.')[0]));
await check('이 교재의 Node 주 버전', major, 24);
