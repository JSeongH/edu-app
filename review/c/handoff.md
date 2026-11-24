# C 언어 과목 인계

00~04장은 로컬 master에 통합된 검토본이다. 독립 개념·문장 검수와 격리 풀이는 00~06장에 남아 있다.

05장 「배열」 초안은 배열 선언·초기화, 인덱스와 범위, sizeof 길이, 배열 매개변수와 길이 전달, 합계·최댓값을 다룬다. 본문은 content/c/ch05_배열.md, 퀴즈는 content/c/quiz/ch05.yaml, 설계는 design/ch05.md다.

06장 「문자열과 입력」 초안은 content/c/ch06_문자열과_입력.md, 퀴즈는 content/c/quiz/ch06.yaml, 설계는 design/ch06.md다. 문자 배열과 널 종료, %c·%s, fgets, strcspn으로 개행 제거, 버퍼 경계를 다룬다. 문제·해설 3쌍은 site/public/exercises/c/ch06/, 그림 원본 및 라이트·다크 파일은 figures/c/ch06_string_terminator.svg와 site/public/figures/c/에 있다.

용어 검사, 그림 검사, 단위 시험 77개, 통합 빌드, C 00~06장 PDF 대조가 통과했다. MSVC 19.16 기본 C 모드로 본문 C 코드 28개, 05·06장 predict 6개, 실습 해설 6개를 컴파일·실행해 출력이 일치했다. 엄격한 C17 checker 게이트는 여전히 미완료다. checker가 GCC·Clang만 지원하고 MSVC 19.16은 /std:c17을 무시한다.

전체 Playwright 156개 중 첫 실행에서 155개가 통과했다. 과목 홈 사이드바 단언을 실제 구조에 맞게 고쳤고 해당 단독 테스트는 통과했다. 전체 회귀 재실행은 필요하다. 다음에는 checker와 호환되는 C17 컴파일러로 검사기를 통과시키고, 전체 브라우저 회귀를 재실행한 뒤 독립 검수를 진행한다.

세부 진행 내역은 log.md를 따른다.
