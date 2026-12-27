# 터미널과 Git 작업 기록

## 2026-12-01

### 작성 및 연결

- 과정 설계와 학습 지도 00~10장을 작성했다.
- 00장 「과정 안내와 작업 환경」과 01장 「터미널과 경로」를 게시 원고 위치에 연결했다.
- 두 장에 절 중간 확인과 장 끝 문제 25개를 넣고 잠금 해시를 만들었다.
- 용어집에 터미널, 셸, 커밋, 브랜치, 원격 저장소, 현재 작업 폴더, 절대 경로, 상대 경로를 등록했다.
- 과목 ID는 terminal-git, 코드 언어는 bash로 연결했다.
- 본문 Bash 블록은 실행하지 않고 Bash 문법만 검사하도록 검사기를 추가했다.
- 출력 예측은 작은따옴표 문자열 인수만 사용하는 printf 명령으로 제한해 임시 폴더에서 실행하도록 했다.
- 과목 홈 소개, 퀴즈 출력 보기, 빈칸 답의 대소문자 구분, PDF 출력 경로를 연결했다.
- 02장 「파일과 폴더 다루기」와 12개 문항을 작성했다. 연습 폴더에서 파일 생성·복사·이동·삭제를 다루며, 삭제 예제는 파일 하나와 빈 디렉터리로 제한했다.
- 예측 문항의 코드·출력 선택지와 본문 예제를 맞췄고, 장별 퀴즈 잠금 메타데이터를 갱신했다.
- 03장 「파일 읽기와 찾기」, 04장 「파이프와 명령 결과」 및 각 장의 12개 문항을 작성했다. 이름 검색과 내용 검색, 표준 입출력 흐름, 종료 상태를 다룬다.
- README와 과정 설계의 현재 작성 범위를 00~04장으로 맞췄다.
- 05장 「저장소와 변경 상태」와 06장 「변경을 비교하고 기록하기」를 작성하고 각 장에 12개 문항을 추가했다. 저장소 초기화부터 스테이징된 변경 검토와 커밋까지의 흐름을 연결했다.
- README와 과정 설계의 현재 작성 범위를 00~06장으로 맞췄다.
- 07장 「안전하게 되돌리기」와 08장 「브랜치와 병합」을 작성하고 각 장에 12개 문항을 추가했다. 복구 전 확인, 스테이징 취소, revert, 브랜치 병합과 충돌 표시 해결을 다룬다.
- README와 과정 설계의 현재 작성 범위를 00~08장으로 맞췄다.
- 09장 「원격 저장소와 협업」과 10장 「종합 실습」을 작성하고 각 장에 12개 문항을 추가했다. 원격 공유는 선택으로 남겨 계정 없이 로컬 병합까지 종합 실습을 끝낼 수 있게 했다.
- 용어집에 디렉터리, 와일드카드, 표준 출력·오류, 스테이징 영역, 작업 트리, 저장소, 충돌을 추가하고 과정 작성 범위를 00~10장으로 갱신했다.
- 실제 장별 읽기·실습 시간을 합산해 예상 학습량을 약 10시간 25분으로 수정했다. 검사기는 본문 코드를 재현 실행하는 것이 아니라 Bash 문법을 확인하고 제한된 printf 예측 문제만 실행한다는 점을 설계 문서에 명시했다.
- Claude 독립 검수를 실행했다. 결과는 [독립 검수 보고서](issues/2026-12-01_독립_검수.md)에 기록했다. 원본 저장소는 수정하지 않고 임시 clone에서만 검사했다.
- 검수 P0/P1 대응: ch10 YAML 제목, printf 실행기 셸 파싱, 퀴즈 유형·근거 비교, 정답 보기 위치, main 브랜치, restore·충돌·실습 흐름을 수정했다. terminal-git을 빌드·퀴즈·E2E 대상에 포함했다.
- 2차 독립 검수: 전체 빌드와 PDF 11개, terminal-git fast gate는 통과했다. E2E는 186 통과·16 실패했다. 실패는 새 terminal-git 선택자 12건, subject fixture의 고정 rev 2건, 360/390px 확대 글자 넘침 2건으로 재현됐다. checker의 HTML 태그 제거가 C/AI/JS 인라인 비교 연산자를 삭제해 다른 과목 28건 회귀도 보고됐다.
- 2차 지적 수정: 근거 비교는 `<code>` 태그만 제거하도록 바꾸고, E2E 선택자는 과목별 key를 사용한다. seed rev는 문항 원본에서 읽으며, 예측 코드 줄바꿈과 ch05/ch10 오래된 Git 대체 명령, ch08 merge 설명, ch07 staged 선행 조건, ch09 원격 주소 예제를 고쳤다. terminal-git checker 재통과. 최신 전체 재검수는 Claude 5시간 사용량 제한에 걸려 최종 결과 전 종료됐다. Playwright 산출물에서 브라우저 퀴즈 버튼 hydration 대기 부족을 확인해 테스트를 보완했다. ch05/ch10 저장소 초기화는 버전별 분기 없이 `git init` + `git symbolic-ref`를 사용하도록 바꿨다. 이 변경 이후 E2E 전체 재실행은 대기 상태다.

### 아직 확인하지 않은 항목

- Claude 환경에서 Bash 문법 11장 통과, 검사기 셸 주입 우회 재현, 퀴즈 게이트 41건 실패, 잠금 133개 일치, master 기본 브랜치에서 병합 흐름 오류를 확인했다.
- 임시 clone에서 전체 검사 시 제목을 고친 뒤 빌드·PDF는 통과했지만 용어·퀴즈가 실패했고, 화면 검사는 146 통과·2 시간 초과·31 건너뜀이었다. 원본 ch10 YAML 오류는 전체 사이트 빌드를 차단한다.
- macOS/Linux, 원격 인증·push, 대화형 터미널, 브라우저에서 terminal-git 페이지 직접 확인은 남아 있다.
- 현재 수정본은 아직 재검사 전이다. Claude가 현재 작업 트리에서 퀴즈·용어·Bash 검사와 전체 빌드·E2E·PDF를 다시 실행하고, 잔여 지적을 확인해야 한다. 과정 완료로 표시하지 않는다.

다음 작업은 Claude가 Bash가 설치된 환경에서 검사기와 사이트 통합을 검증하고, 00~10장 독립 내용 검수와 정답을 가린 퀴즈 풀이 지적을 남기는 것이다. 지적을 반영하기 전까지 과정 완료로 표시하지 않는다.

## 2026-12-26 3차 독립 검수 (Claude)

- 가린 풀이 133/133 일치. 본문 명령을 00~10장 순서대로 Windows Git Bash에서 실행했다.
- 19건을 지적했다(높음 5, 중간 7, 낮음 7). 내용은 [3차 검수](issues/2026-12-26_3차_독립_검수.md)에 있다.
- 19건을 모두 반영했다. 바뀐 문항은 32개다.
- 고친 뒤 확인: 이름·이메일이 없는 상태에서 00~10장 명령을 끝까지 실행했다. 퀴즈·용어·Bash 문법 검사, 빌드 231쪽, 단위 테스트 94개를 통과했다. 화면 검사는 297개 통과, 3개 실패, 32개 건너뜀이다. 실패 2개는 검사용 포트가 달라서 생기는 `seo.spec.ts`이고, 1개(`a11y-states.spec.ts`의 성공 알림)는 따로 6번 돌려 모두 통과했다.
- 확인하지 못함: macOS·Linux, 실제 원격 서비스 인증, 사람이 쓰는 편집기 화면.
- 판정: [재풀이](Codex_재풀이_요청.md)를 마칠 때까지 완료 보류.

## 2026-12-26 4차 내용 검수와 팀 협업 보강 (Claude)

- 00~10장 원고와 133문항, 품질기준을 다시 읽었다. 3차 검수(19건) 반영분은 다시 고치지 않았다.
- **사실 수정:** 00장 설치 링크를 git-scm.com의 현재 주소(`/install/windows`, `/install/mac`)로 바꿨다. 옛 `/downloads/win`은 이동 안내 페이지다. macOS 기본 셸이 Zsh라는 점, Xcode Command Line Tools 안내, PowerShell과의 차이를 적었다. 09장의 모호하던 "자동 제안 옵션" 문장을 실제 동작으로 바꿨다. 통합 방식을 정하지 않은 `git pull`은 갈라진 이력에서 멈추고 `pull.rebase`·`pull.ff` 설정을 안내한다(Git 2.43에서 재현). 9-4의 인증 안내를 구체화했다. GitHub는 2021-08-13부터 Git 작업에 비밀번호를 받지 않고, GitLab은 2단계 인증 계정의 HTTPS에 토큰이 필요하다. SSH 키는 공개 키만 등록한다. 첫 push의 upstream 오류 문구도 재현해 맞췄다.
- **보강:** 05장 `init.defaultBranch`와 Git 3.0의 `main` 기본값 예고, 팀 `.gitignore`와 `git rm --cached`. 06장 커밋 메시지 규칙. 07장 reset과 revert 비교, 7-5 `git stash`, 7-6 `git commit --amend`·`git reflog`·`git bisect` 소개. 08장 `checkout`과 `switch`·`restore`의 관계, 충돌 해결 단계별 출력, 8-5 rebase 실습과 공유 브랜치 금지 규칙, cherry-pick. 09장 push 거절과 `--force-with-lease`, 9-5 기능 브랜치 MR 흐름(로컬 bare 원격으로 push → 동료 폴더에서 병합 → 정리까지 실행 가능), 9-6 비밀값을 커밋했을 때(폐기·재발급이 먼저). 10장 점검표에 MR 항목을 넣었다. 07~09장은 목표를 하나씩 늘리고 읽기와 따라 하기를 각각 10분 늘렸다.
- **퀴즈:** 새 문항 19개(ch05-e09·e10, ch06-e09, ch07-i05·i06·e09~e11, ch08-i05·e09~e12, ch09-i05·i06·e09~e12). 기존 문항은 바꾸지 않았다. 객관식 정답 위치는 28·28·29, OX는 23·23이다. 용어집에 리베이스, 개인 액세스 토큰을 추가했다.
- **확인:** 임시 HOME에서 01·05~10장 Bash 블록을 원고 순서대로 실행했다(Linux, Git 2.43.0, Bash 5.2). 실패는 의도한 3건(저장소 밖 `git status` 2건, 8-4 충돌)뿐이다. 새 출력 예시는 그 실행 결과에서 옮겼다. Bash 문법 11장, 용어, 그림, 퀴즈 검사를 통과했다.
- **근거:** https://git-scm.com/docs/BreakingChanges, https://git-scm.com/docs/git-pull, https://git-scm.com/docs/git-stash, https://git-scm.com/docs/git-reflog, https://git-scm.com/book/en/v2/Git-Branching-Rebasing, https://github.blog/changelog/2021-08-12-git-password-authentication-is-shutting-down/, https://docs.gitlab.com/user/profile/account/two_factor_authentication.html, https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository
- **확인하지 못함:** macOS·Windows 실행, 실제 GitHub·GitLab 인증과 MR 화면, 빌드·E2E. `review/terminal-git/design/프로젝트_설계.md`의 예상 학습량(약 10시간 25분)은 이번에 늘린 60분을 반영하지 않았다. 새 문항은 가린 풀이를 거치지 않았다.

## 2026-12-27 11~13장 신설 (Claude)

- AI 38·47·50장이 전제하는 셸 기초를 더했다. 11장 환경 변수와 PATH(셸 변수와 export, 명령 하나에만 값 주기, PATH 순서와 command not found, 설정 파일, `read -rs`와 `.env`·`.gitignore`·`git check-ignore`). 12장 프로세스와 포트(PID, `&`·jobs·kill·Ctrl+C·Ctrl+Z, `python3 -m http.server`, Address already in use와 `lsof`·`netstat`·`taskkill //PID`, 127.0.0.1과 0.0.0.0, nohup). 13장 ssh(지문과 known_hosts, 키 로그인과 authorized_keys, 에이전트, `~/.ssh/config`와 `ssh -G`, 원격 명령, scp, `-L` 포트 전달, 원격 nohup과 `< /dev/null`).
- 퀴즈 47문항(장마다 절 중간 7~8, 장 끝 8). 객관식 정답 위치를 고르게 맞췄다. 용어 8개. 00장 과정 순서와 과목 소개 문구에 새 장을 적고, AI 38·47·50장에서 링크했다.
- **확인:** Linux(Bash 5.2, Git 2.43, OpenSSH 9.6)에서 임시 폴더로 11·12장 명령을 실행해 출력 블록을 옮겼다. 13장은 이 환경에 127.0.0.1:2222로 연습 sshd와 사용자를 만들어 키 로그인, `ssh -G`, 원격 명령, scp 왕복, `-L` 전달로 원격 http.server 열기, `< /dev/null` 없이 원격 nohup을 띄우면 ssh가 돌아오지 않는 것을 재현했다. 퀴즈·용어·Bash 문법 검사 통과.
- **확인하지 못함:** Windows Git Bash(`taskkill //PID`, `netstat -ano`, 설정 파일 위치)와 macOS(Zsh, `lsof` 출력), 실제 외부 서버의 첫 접속 질문 문구(OpenSSH 판에 따라 조금 다를 수 있다), 새 문항 격리 풀이, 그림.
