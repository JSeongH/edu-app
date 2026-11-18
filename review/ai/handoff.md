# AI 과목 인계 (Claude, 최신 상태로 덮어쓴다)

양식: `Desktop\skills\common-workflow\references\handoff.md` 최소 양식. 운영 기준은 `docs/05_AI과목_운영_재설계.md`. 지난 상세 기록은 `docs/인계.md`, `review/ai/log.md`.

갱신: 2026-11-18

현재 작업: 재설계 결정 7건 모두 해결. 다음은 13장(RNN) 제작. 12장 시범 방식 그대로, 분량 제한 없음.

작업 상태:
- 폴더 `Desktop\edu-app-ai`, 브랜치 `claude/ai-materials`. 기준 커밋은 `git log -1`.
- 완료: 재설계 문서, ch00~12 구조 대조, `EDU_PORT` 포트 분리(`2eb7ffd`), `site/node_modules` 연결(junction).
- 미커밋 변경: 없음.
- `master` worktree(`Desktop\edu-app`)에는 Claude 것이 아닌 미커밋 변경이 있다(공용 파일 `site/scripts/check.mjs` 등). 건드리지 않는다.
- 데이터: `~/.cache/edu-app/data`에 Fashion-MNIST·NSMC를 받는 중이었다(허락된 자원). 다음 세션은 존재 여부를 확인한다.

검증:
- 포트 변경: 문법 확인, `EDU_PORT=4322`에서 Playwright 설정이 4322 서버를 쓰는 것 확인(시험 82개 목록). 기본값은 4321 그대로.
- 기존 AI 장: 내용이 바뀌지 않아 재검증하지 않음(사용자 결정). 미재검증으로 둔다.

결정:
- 승인 기준: `Desktop\edu-app\.team\approvals.md`(단계별 커밋·`master` 로컬 통합, push는 사용자).
- 확정(2026-11-18 사용자): skills 우선. Codex는 호출하지 않는다. 모델은 작업마다 설계 때 배정하고, 작으면 팀장이 전부 한다. 12장처럼 하고 분량 제한은 없다. G11-1 완화. 참조 표기 `개념(N장)`. 바뀐 것만 검증. 보고는 한국어, 코드 주석·내부 메모·테스트 로그는 영어, 교재·퀴즈는 한국어.
- 대기: `master`의 미커밋 변경이 정리돼야 `check.mjs`를 바꾼 커밋이 `master`에 통합된다.
- 보류할 의존 작업: `master` 통합(위 조건).
- 계속할 독립 작업: 13장 제작(브랜치에서 진행, 커밋은 계속).

다음 작업: 13장 설계서에 작업 배정 추가 → 원고·퀴즈·그림·노트북 → 독립 검수 → 13장 검사(`EDU_PORT=4322`) → 커밋 → `master` 통합.

반영 상태: `d2adb14`까지 `master`에 로컬 통합. 그 뒤 커밋은 위 대기 조건에 따른다. push·배포는 사용자.
