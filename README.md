# edu-app

AI 교육자료(ch00~ch11)를 웹사이트와 PWA로 만든 복습 도구다. 장마다 본문, 절 중간·장 끝 퀴즈, 실습 노트북, 인쇄용 보기(PDF)가 있고, 퀴즈 기록은 간격 반복과 오답노트로 이어진다. GitHub로 로그인하면 기록이 여러 기기에 동기화된다.

- 스택: Astro + Starlight, React 아일랜드, KaTeX, Pagefind, 서비스 워커(vite-plugin-pwa), Supabase(GitHub OAuth)
- 원고: `content/ai/`가 유일한 원본이다. 사이트의 장 페이지는 빌드할 때 원고에서 만든다.
- 설계·품질기준·작업절차: `docs/`. 검수 기록: `review/log.md`, `review/issues/`

## 폴더

| 경로 | 내용 |
|---|---|
| `content/ai/` | 장 원고 `chNN_*.md`, 퀴즈 `quiz/chNN.yaml`, 용어 사전 `../glossary.yaml` |
| `figures/ai/` | 그림 생성 코드(라이트·다크 SVG) |
| `notebooks/ai/steps/` | 실습 노트북 원본 |
| `site/` | Astro 사이트, 검사 스크립트, e2e·단위 시험 |
| `supabase/migrations/` | 테이블·RLS SQL |
| `tools/` | 원고 코드·용어·퀴즈·링크 검사, 노트북 생성 |

## 로컬 실행

Node 24, Python 3.12가 필요하다.

```bash
python -m pip install -r requirements.txt -r tools/requirements-tools.txt   # 원고 코드·노트북 검사용
cd site
npm ci
npx playwright install chromium
cp .env.example .env        # Supabase 주소와 publishable 키(없으면 기기 저장만 한다)
npm run build && npx astro preview --port 4321
```

| 명령(site 폴더) | 하는 일 |
|---|---|
| `npm run dev` | 개발 서버(서비스 워커는 동작하지 않음) |
| `npm run check` | 모든 자동 게이트(원고 코드, 용어, 퀴즈, 단위 시험, 노트북, 빌드, 화면, PDF) |
| `npm run check:fast` | 원고·퀴즈·단위 시험만 |
| `python -I -X utf8 ../tools/check_links.py` | 외부 링크 응답 검사(배포 전 1회) |

원고 코드 검사의 `pc` 블록은 작성 PC의 출력이다. 다른 PC에서는 `EDU_SKIP_PC=1 npm run check`로 돌린다.

## 배포 (Cloudflare Pages)

| 항목 | 값 |
|---|---|
| 빌드 위치 | 저장소 루트 |
| 빌드 명령 | `npm --prefix site ci && npm --prefix site run build` |
| 출력 폴더 | `site/dist` |
| 환경 변수 | `NODE_VERSION=24.21.0`, `SITE_URL=https://<프로젝트>.pages.dev`, `PUBLIC_SUPABASE_URL`, `PUBLIC_SUPABASE_PUBLISHABLE_KEY` |

배포 주소가 정해지면 다음 두 곳에 주소를 더한다.

- Supabase → Authentication → URL Configuration: Site URL을 배포 주소로, Redirect에 `https://<프로젝트>.pages.dev/auth/callback/`과 미리보기용 `https://*.<프로젝트>.pages.dev/auth/callback/`을 더한다(`http://localhost:4321/auth/callback/`은 유지).
- GitHub OAuth App: Homepage URL을 배포 주소로 바꾼다. 콜백은 Supabase 주소 그대로다.

브라우저에는 publishable 키만 들어간다. service_role·secret 키는 어디에도 두지 않는다.

## 기록 지우기 (수동)

앱에는 기록 전체 삭제·계정 삭제 기능이 없다(관리 권한이 필요하다).

1. 모든 기기에서 로그아웃하고 브라우저의 사이트 데이터를 지운다.
2. Supabase 대시보드에서 `attempts`·`progress`의 내 행과 Authentication의 사용자를 지운다.

## 비용

운영비 0원(무료 플랜만 쓴다).

- Cloudflare Pages Free: 월 빌드 500회, 사이트당 파일 2만 개, 파일당 25 MiB. 정적 파일 요청은 따로 세지 않는다.
- Supabase Free: 월 활성 사용자 5만, DB 500 MB, 전송량 5 GB. 한도를 넘으면 요금 대신 알림과 유예 기간이 있다. 7일 동안 활동이 적으면 일시정지되며 대시보드에서 복원한다. 정지되어도 기기 저장으로 학습은 계속된다.

## 알려진 한계와 미검증 항목

- 다른 계정 교차 RLS 시험(G9-4)은 계정이 하나라 미검증이다. 정책은 모두 `auth.uid() = user_id`이고, 로그인 없는 쓰기 거부는 확인했다.
- 설치한 PWA에서 OAuth가 앱으로 돌아오는지와 갤럭시 실기기 체크리스트(`docs/02_품질기준.md` 3절)는 배포 미리보기에서 확인한다.
- 한국어 자동 맞춤법 검사기가 없어 사전 검사와 두 회사 모델의 교차 검수로 대신한다. 오류 0건을 보증하지 않는다.
- 오프라인에서는 검색이 되지 않는다. 열어 본 장만 오프라인에 저장된다.
- 퀴즈 정답은 화면 코드에 들어 있다(본인 학습용이라 받아들인 한계).
- 원고 코드의 `pc` 출력(버전·GPU)은 작성 PC 값이다.
