# GitHub에서 Cloudflare Pages로 사이트 배포하기

정적 사이트를 새로 배포할 때 쓰는 실습 노트다. 기존 `edu-app`을 그대로 두고 새 저장소와 새 Pages 프로젝트를 하나씩 만든다. 서버에서 매 요청마다 Python이나 Node.js를 실행해야 한다면 아래 정적 빌드만으로는 서버 기능을 제공할 수 없다.

## 1. 내 컴퓨터에서 배포를 예행연습한다

개발 서버는 코드를 고치며 보는 용도다. 배포할 때는 Cloudflare가 GitHub에서 코드를 받아 빌드하고, **출력 폴더 안의 파일**을 방문자에게 제공한다. 그래서 내 컴퓨터를 꺼도 사이트가 열린다.

예를 들어 Vite 프로젝트라면 `package.json`의 scripts에서 build 명령을 확인하고 그 폴더에서 실행한다.

```powershell
npm ci
npm run build
npm run preview
```

`npm ci`는 package-lock.json이 있을 때 쓴다. 처음이라 없다면 `npm install`로 만들고 함께 커밋한다. preview 스크립트가 있다면 터미널에 나온 주소를 열어 첫 화면과 하위 페이지를 확인한다. Ctrl+C로 종료한다.

## 2. GitHub에 소스를 올린다

[빈 저장소 만들기](https://github.com/new)에서 README 자동 생성을 끈다. 새 프로젝트 루트의 .gitignore에 node_modules/, dist/, .env, .env.*를 추가한다. 다음 명령은 Git을 아직 설정하지 않은 경우에만 쓴다.

```powershell
git init
git add .
git status
```

올라갈 파일을 확인한다. 비밀 키나 개인 파일이 있으면 커밋 전에 제외한다. 아래 주소는 새 저장소에서 복사한 HTTPS 주소로 바꾼다.

```powershell
git commit -m "Initial site"
git branch -M main
git remote add origin https://github.com/USERNAME/REPOSITORY.git
git push -u origin main
```

## 3. 새 Pages 프로젝트를 연결한다

[Cloudflare 대시보드](https://dash.cloudflare.com/)에서 Workers & Pages → Create application → Get started 또는 Continue to Pages → Import an existing Git repository로 이동한다. GitHub에서 새 저장소에 접근을 허용하고 저장소 이름을 확인한다. 예전에 edu-app을 만들 때 Worker를 먼저 만든 적이 있다. 이번에는 Pages 화면인지 확인한다.

| 설정 | 새 Vite 또는 정적 Astro 예시 | 기존 edu-app |
|---|---|---|
| 프로젝트 이름 | 사용 가능한 새 이름 | edu-app |
| 운영 브랜치 | main | master |
| 빌드 시작 위치 | 저장소 루트(기본값) | 저장소 루트 |
| 빌드 명령 | `npm run build` | `npm --prefix site ci && npm --prefix site run build` |
| 출력 폴더 | `dist` | `site/dist` |

edu-app은 site 안에 package.json이 있고 바깥의 content도 읽는다. 루트에서 시작해 --prefix site로 npm을 실행한다. &&는 설치가 성공해야 빌드한다는 뜻이다. 시작 위치를 site로 바꿨다면 그 위치에서 본 출력 경로는 dist다. 순수 HTML 사이트는 빌드 없이 index.html이 들어 있는 공개용 폴더를 지정할 수 있다.

## 4. 환경변수를 넣고 공개한다

edu-app은 Production에 NODE_VERSION(실행 환경), SITE_URL(운영 주소), PUBLIC_SUPABASE_URL과 PUBLIC_SUPABASE_PUBLISHABLE_KEY(로그인과 동기화)를 등록했다. 새 사이트는 자체 설정만 넣는다. 공개 번들에 들어가는 값은 방문자가 볼 수 있으므로 관리자 키를 넣지 않는다. 로그인 기능이 있다면 인증 서비스에도 새 사이트의 실제 콜백 주소를 등록한다.

Save and Deploy를 누르고 빌드 로그에서 성공을 확인한다. 표시된 pages.dev 주소를 시크릿 창에서 열어 이미지, 하위 주소 직접 접속과 새로고침, 필요한 경우 로그인 복귀까지 시험한다.

## 5. 한 줄을 고쳐 자동 배포를 확인한다

운영 브랜치에서 제목을 바꾸고 저장한다. 아래 파일명은 실제 수정한 경로로 바꾼다.

```powershell
git status
git add -- index.html
git commit -m "Update page title"
git push
git log -1 --oneline
```

Deployments에서 방금 커밋과 Production 배포의 커밋이 같은지 확인한다. 예전 배포의 Retry deployment를 누르면 그때 커밋이 다시 빌드되므로 주의한다.

| 증상 | 먼저 확인할 것 |
|---|---|
| 저장소가 목록에 없다 | GitHub에서 Cloudflare 앱이 새 저장소에 접근 가능한가 |
| package.json을 못 찾는다 | 빌드 시작 폴더와 --prefix가 중복되지 않았는가 |
| 빌드는 성공했는데 첫 화면이 404다 | 출력 폴더 바로 아래 index.html이 있는가 |
| 변경이 보이지 않는다 | push한 브랜치와 운영 브랜치, 최근 성공 커밋이 일치하는가 |

**복습 문제**  저장소 루트에서 `npm --prefix web run build`를 실행했고 결과가 web/dist/index.html에 있다. 출력 폴더는 어디일까?

**정답**  `web/dist`. 경로는 빌드 시작 위치에서 계산한다.

공식 문서에서 [Git 연동 순서](https://developers.cloudflare.com/pages/get-started/git-integration/)와 [프레임워크별 빌드 설정](https://developers.cloudflare.com/pages/configuration/build-configuration/)을 확인할 수 있다.
