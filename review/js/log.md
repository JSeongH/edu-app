# JS 과목 검수 기록

날짜 | 장 | 검수 종류 | 대상 | 지적 수(수용/부분/기각) | 결과
---|---|---|---|---|---
2026-11-18 | J3 | 코드 검수(Codex high, 위험도 높음) | 작업 트리 diff(사이트 다과목·0004 마이그레이션) | 2(2/0/0) | REQUEST_CHANGES → 수정
2026-11-18 | J3 | 재검수(Codex high) | sync.ts·quiz.ts 등 수정분 | 0 | PASS
| 2026-11-18 | ch00 | Pilot chapter verification | 13 sections, 18 quiz items, 8 exercise pairs, and 3 figures | Node 24.21.0. Three snippet outputs, three predict outputs and eight exercise pairs passed. The temporary Astro build served 18 unique quizzes and 16 downloads. PDF parity passed. | Ready for user review. Independent quiz review is pending. |
| 2026-11-18 | ch06 | Pilot chapter verification | 14 sections, 20 quiz items, 10 exercise pairs, 4 figures, and 6 interactive call cases | Node 24.21.0 verified 14 outputs, 7 prediction items, 10 exercise pairs, and 18 comparison results. Browser and print checks passed. | Independent quiz review pending. |
| 2026-11-18 | ch00·ch06 | 격리 독립 풀이 | 정답을 가린 문제지와 원고 | 답 38/38 일치 | Node 버전의 두 명령은 이미 허용. 콘솔 표기, typeof, map과 스프레드의 본문 근거 보강. |
| 2026-11-18 | ch01 | 원고·실습·격리 풀이·웹·인쇄 | 값·변수·자료형 | 예제 8개, 실습 8쌍, 독립 풀이 18/18, 그림 3개, 다운로드 16개 | 통과. 360·390·768·1440px, 라이트·다크 axe, JS 없이 문항 표시, PDF 대조 확인. 템플릿 리터럴 보기의 수식 오인 렌더링을 코드 표기로 수정해 재확인. |
| 2026-11-18 | ch02 | 원고·실습·격리 풀이·웹·인쇄 | 연산자·조건·반복 | 예제 9개, 실습 9쌍, 독립 풀이 19/19, 그림 3개, 다운로드 18개 | 통과. 네 화면 폭, 두 테마 axe, JS 없이 문항 표시, PDF 대조 확인. 독립 검수에서 짚은 근거는 원고에 보강했다. |
| 2026-11-18 | ch03 | 원고·실습·격리 풀이·웹·인쇄 | 함수 | 예제 9개, 실습 8쌍, 독립 풀이 18/18, 그림 3개, 다운로드 16개 | 통과. 4개 화면 폭, 두 테마 axe, JS 없이 문항 표시, PDF 대조, 사이트 단위 시험 73개 확인. |
| 2026-11-19 | ch04 | 원고·실습·격리 풀이·웹·인쇄 | 배열 | 독립 풀이 18/18, 실습 8쌍, 그림 3개 | 통과. Node 예제와 배열 정렬, 네 화면 폭, 두 테마 접근성, JS 없이 문항 표시, 다운로드, PDF 대조 확인. |
| 2026-11-19 | ch05 | 원고·실습·격리 풀이·웹·인쇄 | 객체와 JSON | 독립 풀이 18/18, 실습 8쌍, 그림 3개 | 통과. Node 예제와 JSON 왕복, 네 화면 폭, 두 테마 접근성, JS 없이 문항 표시, 다운로드, PDF 대조 확인. |
| 2026-11-19 | ch07 | 원고·실습·격리 풀이·웹·인쇄 | 클래스와 프로토타입 | 독립 풀이 17/17, 실습 8쌍, 그림 3개 | 통과. Node 예제와 프로토타입 접근, 네 화면 폭, 두 테마 접근성, JS 없이 문항 표시, 다운로드, PDF 대조 확인. |
| 2026-11-19 | ch08 | 원고·실습·격리 풀이·웹·인쇄 | 에러 처리와 모듈 | 독립 풀이 17/17, 실습 8쌍, 그림 3개 | 통과. Node 예제와 두 모듈 파일 묶음, 네 화면 폭, 두 테마 접근성, JS 없이 문항 표시, 다운로드, PDF 대조 확인. |
| 2026-11-19 | ch09 | 원고·실습·격리 풀이·웹·인쇄 | DOM | 독립 풀이 17/17, 실습 8쌍, 그림 3개 | 통과. DOM 예제 7개, 네 화면 폭, 두 테마 접근성, JS 없이 문항 표시, 다운로드, PDF 대조 확인. |
| 2026-11-19 | ch10 | 원고·실습·격리 풀이·웹·인쇄 | 이벤트 | 독립 풀이 17/17, 실습 8쌍, 그림 3개 | 통과. DOM 이벤트 예제 7개, 네 화면 폭, 두 테마 접근성, JS 없이 문항 표시, 다운로드, PDF 대조 확인. |
| 2026-11-19 | ch11 | 원고·실습·격리 풀이·웹·인쇄 | 이벤트 루프와 Promise | 독립 풀이 18/18, 실습 8쌍, 그림 3개 | 통과. Node 타이머와 Promise 순서, 네 화면 폭, 두 테마 접근성, JS 없이 문항 표시, 다운로드, PDF 대조 확인. |
| 2026-11-19 | ch12 | 원고·실습·격리 풀이·웹·인쇄 | async/await와 fetch | 독립 풀이 18/18, 실습 8쌍, 그림 3개 | 통과. Node 로컬 HTTP 서버와 fetch, 네 화면 폭, 두 테마 접근성, JS 없이 문항 표시, 다운로드, PDF 대조 확인. |
| 2026-11-19 | ch13 | 원고·실습·격리 풀이·웹·인쇄 | 종합 할 일 목록 앱 | 독립 풀이 18/18, 실습 8쌍, 그림 3개 | 통과. DOM 예제와 앱 추가·완료·삭제·저장·실패 후 재시도, 네 화면 폭, 두 테마 접근성, JS 없이 문항 표시, 다운로드, PDF 대조 확인. |
