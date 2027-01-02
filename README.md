# 복습 노트(edu-app): AI·JavaScript·C 언어 복습 사이트

- 배포 주소: https://edu-app.pages.dev
- 형태: 웹사이트 + 설치형 앱(PWA)
- 운영: 개인 1인, 운영비 0원

## 1. 개요

AI, JavaScript, C 언어 교육자료를 웹에서 읽고, 퀴즈로 확인하고, 간격 반복으로 복습하는 학습 사이트다. 처음에는 개인 복습용으로 시작했고, 포트폴리오로 쓰기 위해 누구나 가입해 쓸 수 있도록 공개했다.

**만든 이유**
- 교육자료가 원고(마크다운), 실습 노트북, 그림으로 흩어져 있어 복습하기 불편했다.
- 읽기만 해서는 남지 않아서, 읽는 중간에 확인하고 틀린 문항은 며칠 뒤 다시 풀게 하고 싶었다.
- 폰에서도 보고, 인터넷이 끊긴 곳에서도 열 수 있어야 했다.

**목표 품질**
- "배포할 수 있는 수준"을 기준으로 잡았다.
- 코드 출력, 퀴즈 정답, 접근성, 보안을 자동으로 검사한다.
- 내용은 작성과 독립 검수를 분리해 확인한다.

## 2. 구현 내용

| 기능 | 내용 |
|---|---|
| 본문 | AI 기초 교재, JavaScript 14장, C 언어 13장(00~12장, 초안 작성 완료·전체 검수 진행 중), 자료구조·알고리즘 13장, 터미널·Git 입문(00~10장 초안 작성 완료·독립 검수 후 수정 진행 중), Linux 서버 기초 10장(Ubuntu 24.04), Docker 10장(Engine 29·Compose v5). 실행 가능한 예제는 지정된 언어 검사기로 확인한다 |
| 퀴즈 | 객관식·OX·빈칸·코드 결과 예측. 절 중간 1~2문항, 장 끝 약 10문항. 문항마다 해설과 원고 근거 문장을 단다 |
| 간격 반복·오답노트 | 1·3·7·14·30일 간격으로 다시 출제한다. 틀린 문항은 오답노트에 쌓이고, 다른 날 두 번 연속 맞히면 빠진다. 복습 화면은 오늘 복습·오늘 푼 문제·오답노트 탭으로 나누고, 문항마다 장 링크를 단다 |
| 오프라인(PWA) | 홈 화면에 설치할 수 있다. 한 번 연 장은 그림까지 저장되어 오프라인에서도 열린다 |
| 로그인·동기화 | GitHub 로그인 시 풀이 기록과 진도를 기기 간에 자동으로 동기화하고, 설정에 마지막 동기화 시각과 안 올라간 기록 수를 보인다. 로그인하지 않으면 그 기기에만 저장한다. 로그인 전 기록은 로그인할 때 계정에 올릴지 묻고, 동의 없이는 올리지 않는다 |
| 실습 | AI는 문제·해설 노트북, JavaScript는 Node·브라우저용 문제·해설 파일 115쌍, C 언어는 로컬에서 빌드하는 `.c` 파일을 제공한다 |
| 그림 | 라이트·다크 SVG와 직접 조작할 수 있는 인터랙티브 그림을 제공한다 |
| 인쇄용 보기 | 장마다 인쇄용 페이지를 두어 브라우저에서 PDF로 저장할 수 있다. 정답은 부록에 모은다 |
| 편의 기능 | 한국어 전체 검색, 다크 모드, 글자 크기 4단계, 양옆 패널 접기 |

## 3. 기술 스택

| 영역 | 사용 기술 |
|---|---|
| 사이트 | Astro 7, Starlight 0.42, React 19(퀴즈·그림 등 상호작용 부분만) |
| 원고 변환 | unified(remark/rehype), remark-math, rehype-katex, remark-directive |
| 오프라인 | vite-plugin-pwa, Workbox, 직접 작성한 서비스 워커 |
| 기기 저장 | IndexedDB(idb-keyval) |
| 로그인·DB | Supabase(PostgreSQL, Row Level Security), GitHub OAuth(PKCE) |
| 검색 | Pagefind |
| 배포·분석 | Cloudflare Pages, Cloudflare Web Analytics |
| 검사 | Playwright, axe-core(WCAG 2.2 AA), Vitest, Lighthouse, Python 검사 도구 |
| 원고·실습 | Python 3.12, NumPy, pandas, scikit-learn, PyTorch, matplotlib |
| 개발 도구 | Claude Code(AI 과목), Codex(JS 과목) |

## 4. 저장소 구조

```
content/{ai,js,c,dsa,terminal-git,linux,docker,claude,netsec,cs,arch}/  과목별 장 원고와 퀴즈 YAML
daily/               오늘의 학습(토익 단어·알고리즘·경제 소식·채용 공고·AI 커뮤니티), 매일 예약 작업이 하루치씩 더한다
exercises/js/        JavaScript 실습 원본 → site/public/exercises/js/
site/public/exercises/c/  C 실습 원본과 다운로드
figures/ai/          그림 생성 코드 → site/public/figures/ai/
notebooks/ai/steps/  실습 노트북 원본 → site/public/notebooks/ai/
site/                Astro 사이트, 검사 스크립트, e2e·단위 시험
supabase/migrations/ 테이블·접근 권한(RLS) SQL
tools/               원고 코드·용어·퀴즈·링크 검사, 노트북 생성
docs/                설계, 품질 기준, 작업 절차, 인계 문서
review/              검수 기록(log.md), 장별 지적(issues/)
```

- 원고는 `content/<과목>/`에서 고친다.
- 사이트의 장 페이지는 빌드할 때 원고에서 자동으로 생성된다.

## 5. 개발 과정

작업 공간과 과목 분담은 [운영 기준](docs/05_AI과목_운영_재설계.md)을 따른다. JavaScript 교재는 [JS 제작 계획](review/js/design/첫적용_제작계획.md)을 참고한다.

**판단 기준**
- 근거의 우선순위는 실행 결과 > 공식 문서 > 반례 순이다.
- 두 AI의 의견이 같아도 실행으로 확인한 것만 사실로 기록했다.

**자동 검사(`npm run check`)**
- 원고 코드 블록을 실제로 실행해 적힌 출력과 비교한다.
- 용어 표기를 검사한다. 퀴즈는 형식, 정답, 근거 문장이 원고에 실제로 있는지를 확인한다.
- 노트북을 다시 생성해도 차이가 없는지, 끝까지 실행되는지 확인한다.
- 빌드 후 화면 검사 61개를 돌린다.
  - 반응형(360·390·768·1440px), 접근성, 오프라인
  - CSP 위반 0, 검색, 동기화 반복 여부
- 인쇄용 PDF의 그림·수식·문항 수가 웹과 같은지 확인한다.

## 6. 배포

**Cloudflare Pages 설정**: GitHub 저장소를 연결해 두어서, `master`에 push하면 자동으로 빌드·배포된다.

| 항목 | 값 |
|---|---|
| 빌드 명령 | `npm --prefix site ci && npm --prefix site run build` |
| 출력 폴더 | `site/dist` |
| 환경 변수(Production) | `NODE_VERSION=24.21.0`, `SITE_URL=https://edu-app.pages.dev`, `PUBLIC_SUPABASE_URL`, `PUBLIC_SUPABASE_PUBLISHABLE_KEY` |

**연동**
- Supabase 로그인 복귀 주소와 GitHub OAuth App 홈페이지 주소를 배포 주소로 등록했다.
- Google Search Console과 네이버 서치어드바이저에서 소유를 확인하고 사이트맵(`/sitemap-index.xml`)을 제출했다.
- 방문 통계는 Cloudflare Web Analytics로 수집한다. 쿠키를 쓰지 않는 방식이다.

**배포 후 검증**: 배포본을 대상으로 화면 검사를 다시 돌려 통과했다.

**비용(무료 한도 대비)**
| 서비스 | 무료 한도 | 현재 |
|---|---|---|
| Cloudflare Pages | 월 빌드 500회, 파일 2만 개, 파일당 25 MiB | 파일 234개, 19 MB |
| Supabase | DB 500 MB, 전송량 월 5 GB | 7일 동안 활동이 적으면 일시정지됨(대시보드에서 복원). 하루 두 번 자동 조회해 가능성을 줄인다(`.github/workflows/supabase-ping.yml`) |

## 7. 문제와 해결

| 구분 | 문제 | 원인 | 해결 |
|---|---|---|---|
| 개발 | 수식 플러그인이 동작하지 않음 | Astro 7부터 기본 마크다운 처리기가 바뀌어 remark/rehype 플러그인을 받지 않음 | `@astrojs/markdown-remark`의 unified 처리기를 직접 지정 |
| 개발 | CSP를 켜자 테마·사이드바 스크립트가 차단됨 | Astro CSP 기능이 Starlight 인라인 스크립트를 해시하지 않음 | 빌드 후 인라인 스크립트 해시를 CSP에 추가하는 통합을 작성 |
| 개발 | 그림을 고쳐도 옛 그림이 보임 | 서비스 워커가 저장본을 먼저 써서 이름이 같은 파일이 갱신되지 않음 | 기본 처리를 "네트워크 우선, 실패 시 저장본"으로 변경 |
| 개발 | 좁은 화면에서 퀴즈 보기가 넘침 | 긴 숫자 보기가 줄바꿈되지 않음 | 줄바꿈 규칙을 수정하고 반응형 검사에 추가 |
| 개발 | PDF 검사의 수식 개수가 틀림 | 부록 정답 줄의 수식을 중복 집계 | 집계 범위 수정 |
| 배포 | 설정 화면에 출력 폴더 항목이 없음 | Pages가 아닌 Worker 프로젝트로 생성함 | Pages 프로젝트로 다시 생성 |
| 배포 | 배포본에서 로그인·동기화가 꺼져 있음 | 환경 변수 이름을 `PUBLIC_` 대신 `PUBLISH_`로 입력함 | 이름을 고치고 재배포. 배포본 CSP에 Supabase 주소가 들어갔는지로 확인 |
| 배포 | 대표 주소(canonical)가 localhost로 나옴 | `SITE_URL` 미설정 | 환경 변수 추가 |
| 배포 | 재배포 후 인증 태그가 사라지고 통계 스크립트가 차단됨 | 옛 배포에서 Retry를 눌러 옛 버전이 운영본을 덮어씀 | 최신 커밋 배포에서 다시 Retry. Retry는 해당 줄의 커밋을 다시 빌드한다는 점을 확인 |
| 배포 | 방문 통계가 수집되지 않음 | CSP가 외부 스크립트를 막았고, 통계는 기능을 켠 뒤 배포부터 붙음 | CSP에 Cloudflare 통계 주소 2개를 허용하고 재배포 |
| 개발 | KaTeX를 0.19로 통일하자 긴 수식이 화면을 넘침 | 수식 HTML은 0.16, CSS는 0.19라 수식이 중간에서 꺾여 들어가고 있었음. 한 줄 `$$식$$`은 인라인으로 렌더됨 | 원고 13곳을 세 줄 블록으로 바꾸고 변환 때 막음. 줄보다 넓은 인라인 수식만 가로 스크롤 |
| 보안 | 로그인한 채 두면 DB 요청이 끝없이 반복됨 | 동기화 완료 신호가 다시 동기화를 예약함. 다 푼 장에서는 완료 기록과 화면 갱신이 서로를 계속 호출함 | 아래 3가지를 반영하고, 재현 검사 3개로 고치기 전 실패·고친 뒤 통과를 확인 |

마지막 문제의 해결 내용은 다음과 같다.
1. 신호를 "화면 갱신"과 "올릴 기록 있음"으로 분리했다.
2. 바뀐 내용이 없으면 기록하지 않게 했다.
3. 동기화 중에 새로 푼 문항은 동기화가 끝난 뒤 다시 올리게 했다.

## 8. 향후 계획

배포 검수에서 나온 보안·검색 노출 항목(DB 쓰기 제한, 1,000행 넘는 기록 받기, 로그인 복귀 경로 검증, 이 기기 기록 지우기, 페이지 캐시 제한, KaTeX 갱신, 사이트맵·noindex, 공유 이미지, 구조화 데이터)과 개인정보 처리 안내·라이선스 표시는 2026-11-17에 반영했다.

**운영**
- 비공개 문의 경로(전용 이메일) 마련 여부 결정
- 관리자 계정 2단계 인증 점검, Supabase 사용량 알림 확인, GitHub Dependabot 알림 켜기
- 준비한 SQL을 Supabase에서 실행: 사용자별 풀이 기록 전체 상한(`supabase/migrations/0003_total_limit.sql`), 다른 계정 교차 접근 확인(`supabase/tests/0001_rls_cross_check.sql`)
- 갤럭시 실기기 확인, 배포본 실제 로그인 왕복 확인
- GitHub 외 로그인 방식(이메일 등)이 켜져 있는지 확인

**콘텐츠**
- AI 과목 ch12~ch19 원고 추가, 다른 과목으로 확장
- 원고 중 교육 과정 내용을 바탕으로 한 부분의 공개 범위 확인 뒤 콘텐츠 라이선스 결정
- 일반 도메인(.com 등) 연결은 유료라 보류

## 9. 로컬 실행

필요한 것: Node 24, Python 3.12

```bash
python -m pip install -r requirements.txt -r tools/requirements-tools.txt   # 원고 코드·노트북 검사용
cd site
npm ci
npx playwright install chromium
cp .env.example .env        # Supabase 주소와 publishable 키(없으면 기기 저장만 함)
npm run build && npx astro preview --port 4321
```

| 명령(site 폴더) | 내용 |
|---|---|
| `npm run dev` | 개발 서버(서비스 워커 미동작) |
| `npm run check` | 전체 자동 검사 |
| `npm run check:fast` | 원고·퀴즈·단위 시험만 |
| `python -I -X utf8 ../tools/check_links.py` | 외부 링크 응답 검사 |

- 원고 코드 검사의 `pc` 블록은 작성 PC의 출력이다.
- 다른 PC에서는 `EDU_SKIP_PC=1 npm run check`로 실행한다.
- C 원고·퀴즈 검사는 `EDU_SUBJECT=c`를 설정한 뒤 `site`에서 `npm run check:fast`로 실행한다. `PATH`에 GCC나 Clang을 두거나 `EDU_C_COMPILER`로 실행 파일을 지정한다. [C 과목 커리큘럼 초안](review/c/design/커리큘럼.md)

## 10. 알려진 한계

- **접근 정책**: 남의 기록을 볼 수 없게 하는 정책은 SQL로 확인했지만, 계정 두 개로 직접 시험하지는 못했다. 시험용 사용자 둘로 확인하는 SQL(`supabase/tests/0001_rls_cross_check.sql`)은 만들었고 아직 실행하지 않았다.
- **맞춤법**: 한국어 맞춤법 자동 검사기가 없어 사전 검사와 AI 교차 검수로 대신했다. 오류 0건을 보장하지 않는다.
- **오프라인**: 오프라인에서는 검색되지 않고, 열어 본 장만 저장된다.
- **퀴즈 정답**: 정답이 화면 코드에 들어 있다. 학습용이라 받아들인 부분이다.
- **계정 삭제**: 앱 안에 서버 기록·계정 삭제 기능이 없다(기록 테이블은 추가 전용이고, 삭제를 열면 하루 쓰기 한도를 우회할 수 있다). GitHub Issues로 요청을 받아 운영자가 지운다.
- **키 관리**: 브라우저에는 publishable 키만 들어간다. service_role·secret 키는 어디에도 두지 않는다.

## 11. 라이선스

- 코드(`site/`, `tools/`, `supabase/`, `figures/`의 그림 생성 스크립트): [MIT](LICENSE)
- 원고(`content/`), 퀴즈, 그림, 실습 노트북: © 2026 JSeongH. 무단 전재 금지. 교육 과정 내용을 바탕으로 한 부분의 공개 범위를 확인하기 전까지 권리를 유보한다.
- 예외: AI 17장 원고에 실행 결과로 들어간 한국어 위키백과 문서 발췌는 위키백과 기여자들의 글이며 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)을 따른다. 문서별 출처와 판 번호는 17장 17-13절 "이 장이 쓴 위키백과 문서" 표에 있다. 이 발췌는 위의 권리 유보 대상이 아니다.
- 개인정보 처리: https://edu-app.pages.dev/privacy/
