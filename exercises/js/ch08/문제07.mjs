// 실습 07. 이름 있는 기능 가져오기
// Node 내장 모듈 'node:path'에서 이름 있는 basename을 가져온다.
// basename('reports/passes.mjs')는 마지막 경로 조각인 'passes.mjs'를 반환한다.
// === 문제 ===
const basename = /* TODO */ () => undefined;
// === 해설 ===
import { basename } from 'node:path';
// === 끝 ===

await check('대여권 파일 이름', basename('reports/passes.mjs'), 'passes.mjs');
await check('요청 파일 이름', basename('reports/requests.json'), 'requests.json');
