// 실습 08. 기본 내보내기 가져오기
// Node 내장 모듈 'node:path'의 기본 내보내기를 paths라는 이름으로 가져온다.
// paths.extname('passes.mjs')는 확장자 '.mjs'를 반환한다.
// === 문제 ===
const paths = /* TODO */ {};
// === 해설 ===
import paths from 'node:path';
// === 끝 ===

await check('모듈 확장자', paths.extname('passes.mjs'), '.mjs');
await check('JSON 확장자', paths.extname('requests.json'), '.json');
