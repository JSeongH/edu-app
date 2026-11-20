# C 언어 과목 인계

00~04장은 로컬 `master`에 통합된 검토본이다. 04장 「함수와 스코프」는 `Desktop/edu-app-c`의 `codex/c-materials`에서 자동 검증을 마쳤다.

04장에는 본문 예제 4개, 퀴즈 14개, 함수 인수와 반환 흐름 그림 및 라이트·다크 SVG, 실습 3쌍이 있다. [04장 설계](design/ch04.md)와 [검증 기록](log.md)을 참조한다. C17 실행, C `check:fast`, 세 과목 통합 빌드, C 브라우저 시험 10개, 04장 PDF 대조를 통과했다. 독립 개념·문장 검수와 격리 풀이는 남아 있다.

C 과목의 원고와 검사는 전용 worktree에서 관리한다. 이번 검증은 기본 worktree의 `review/tmp/c-toolchain/ziglang/zig.exe`를 사용했다. PDF는 `review/tmp/c-ch04/pdf/ch04.pdf`에 있다.

05장 「배열」 초안 산출물을 `codex/c-materials`에 작성했다. 설계는 [05장 설계](design/ch05.md), 본문은 `content/c/ch05_배열.md`, 퀴즈는 `content/c/quiz/ch05.yaml`이다. 배열 선언·초기화, 인덱스와 범위, `sizeof`를 이용한 길이, 배열 매개변수와 길이 전달, 합계·최댓값을 다룬다. 실습 문제·해설 3쌍은 `site/public/exercises/c/ch05/`, 배열 그림은 `figures/c/ch05_array_index.svg` 및 `site/public/figures/c/`에 있다.

05장 초안은 용어 검사와 그림 원본·라이트·다크 대조를 통과했다. 퀴즈 검사는 16문항과 predict 실행을 시작했지만 C 컴파일러가 없어 predict 3개 실행이 막혔다. `npm run check:fast`는 Python의 PyYAML 및 Vitest 모듈이 작업 환경에 없어 중단됐고, 사이트 빌드도 `unified` 모듈이 없어 시작하지 못했다. 자동 실행·브라우저·인쇄 검증, 독립 개념·문장 검수와 격리 풀이는 미완료다. 다음에는 도구 의존성을 준비하고 C17 코드 실행 및 전체 검증을 끝낸다.
