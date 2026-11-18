# AI 과목 인계 (Claude, 최신 상태로 덮어쓴다)

양식: `Desktop\skills\common-workflow\references\handoff.md` 최소 양식. 운영 기준은 `docs/05_AI과목_운영_재설계.md`. 지난 상세 기록은 `docs/인계.md`, `review/ai/log.md`.

갱신: 2026-11-18

현재 작업: skills 공통 운영을 AI 과목에 적용(재설계 v1) 완료. 다음은 13장(RNN) 제작. 12~19장은 12장 시범 방식을 따른다.

작업 상태:
- 폴더 `Desktop\edu-app-ai`, 브랜치 `claude/ai-materials`. 기준 커밋은 `git log -1`로 확인한다(이 파일과 같은 커밋에 갱신).
- 완료: 재설계 문서(`docs/05_AI과목_운영_재설계.md`), ch00~12 구조 대조(5절). 13장 설계서 `review/ai/design/ch13.md`(개정 1판, `43e8a93`).
- 미커밋 변경: 없음. `master` worktree(`Desktop\edu-app`)에는 Claude 것이 아닌 미커밋 변경이 있다(재설계 6절 Q5). 건드리지 않는다.
- worktree에 `site/node_modules`·`site/.env` 없음(재설계 7절).

검증:
- 이번 작업은 문서만 바꿨다. AI 원고·퀴즈·노트북·그림은 `028c5b0` 뒤 바뀌지 않아 실행 검증은 생략했다.
- 미완료: AI 전체 검사 1회(12장 수정 뒤 메모리 부족으로 중단, 그 뒤 공용 검사 도구 변경). 재설계 7절 환경이 갖춰지면 `EDU_SKIP_PC=1 npm run check`.

결정:
- 승인 기준: `Desktop\edu-app\.team\approvals.md`(단계별 커밋·`master` 로컬 통합 허용, push는 사용자).
- 확정(2026-11-18 사용자): skills 우선. Claude worktree에서 작업 → `master` 로컬 통합. Codex는 호출하지 않는다. 모델은 작업마다 설계 때 배정하고 작으면 팀장이 전부. 인계는 이 파일.
- 대기: 재설계 6절 Q2(12장 시범을 13~19장 기준으로 확인, 분량 상한), Q3(G11-1 핵심 그림 기준), Q4(앞서 가는 참조 표기), Q5(`master` 미커밋 변경 소유), Q6(worktree 전체 검사 환경, PC 변경 포함).
- 보류할 의존 작업: 13장 원고·퀴즈·그림 제작(Q2 확인 전). 공용 검사 파일 수정(Q5·Q6 전).
- 계속할 독립 작업: 13장 설계서에 작업 배정 줄 추가, 문서 정리 목록(재설계 5절 끝) 준비.

다음 작업: Q2 확인 → 13장 작업 배정 → 원고·퀴즈·그림·노트북 → 독립 검수 → 검사 → 커밋·`master` 통합.

반영 상태: 재설계 v1은 `master`에 로컬 통합(`0ad31ee`). 이 갱신도 같은 방식으로 통합한다. 원격 반영(push)·배포는 사용자.
