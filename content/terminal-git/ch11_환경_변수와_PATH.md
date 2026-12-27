---
title: 환경 변수와 PATH
description: 셸 변수와 환경 변수를 구분하고, PATH로 명령을 찾는 규칙과 비밀값을 저장소 밖에 두는 방법을 익힌다.
chapter: 11
order: 11
minutes:
  read: 30
  practice: 30
prerequisites: [0, 1, 2, 3, 4, 5]
objectives:
  - text: 셸 변수와 환경 변수의 차이를 자식 프로세스로 확인한다.
    check: quiz
  - text: 명령 하나에만 값을 주고, 값을 확인하고 지운다.
    check: quiz
  - text: PATH가 명령을 찾는 순서를 읽고 새 폴더를 더한다.
    check: quiz
  - text: API 키 같은 비밀값을 화면, 기록, 저장소에 남기지 않고 넘긴다.
    check: quiz
---

AI 과목 38장은 `export ANTHROPIC_API_KEY="발급받은 키"`라는 한 줄로 API 키를 넘긴다. 50장은 서버를 띄우기 전에 관리 키를 같은 방식으로 정한다. 이 한 줄이 무엇을 하는지, 왜 키를 코드에 쓰지 않고 이렇게 넘기는지 이 장에서 확인한다. 명령을 쳤는데 `command not found`가 나올 때 무엇을 볼지도 여기서 다룬다. 연습은 `~/terminal-git-course` 안에서 한다. 읽기 30분, 따라 하기 30분을 잡는다.

![셸 변수 name은 셸 안에만 있고 export한 변수만 자식 프로세스에 전달된다. hello를 치면 PATH의 폴더를 앞에서부터 보고, 어디에도 없으면 command not found와 종료 상태 127이 나온다](/figures/terminal-git/ch11_env_path.svg)

**그림 설명.** 왼쪽은 11-1절의 핵심이다. 지금 셸이 가진 `name=연습`은 셸 안에만 있고, `export`한 `ANTHROPIC_API_KEY`만 파이썬이나 Git 같은 자식 프로세스에 전달된다. 오른쪽은 11-3절이다. `hello`를 치면 셸은 `PATH`의 폴더를 앞에서부터 차례로 보고 처음 찾은 곳에서 멈춘다. 어느 폴더에도 없으면 `command not found`와 종료 상태 127이 나온다.

## 11-1. 셸 변수와 환경 변수

셸에서 `이름=값`이라고 쓰면 변수가 생긴다. 등호 앞뒤에 공백을 넣지 않는다. 값을 읽을 때는 이름 앞에 `$`를 붙이고, 값에 공백이 있어도 하나로 다루도록 큰따옴표로 감싼다.

~~~bash
cd ~/terminal-git-course
name=연습
printf '%s\n' "$name"
~~~

~~~output
연습
~~~

`name = 연습`처럼 공백을 넣으면 셸은 `name`이라는 명령에 인수 `=`와 `연습`을 준 것으로 읽어 `command not found`를 낸다.

이 변수는 지금 셸 안에만 있다. 셸에서 실행한 프로그램은 셸의 **자식 프로세스**(child process)다. 자식은 부모가 **내보낸** 변수만 물려받는다. 내보낸 변수를 **환경 변수**(environment variable)라고 한다. `bash -c '…'`는 새 Bash를 자식으로 띄워 따옴표 안의 명령을 실행하므로 차이를 바로 볼 수 있다. `${name:-없음}`은 값이 없으면 `없음`을 대신 쓰라는 뜻이다.

~~~bash
bash -c 'printf "%s\n" "${name:-없음}"'
export name
bash -c 'printf "%s\n" "${name:-없음}"'
~~~

~~~output
없음
연습
~~~

`export`하기 전에는 자식이 `name`을 보지 못했다. 파이썬, Node, Git도 모두 셸의 자식으로 실행되므로, 프로그램이 읽을 값은 `export`해야 한다. 38장의 `export ANTHROPIC_API_KEY=…`가 바로 이 일을 한다. `export 이름=값`처럼 정하기와 내보내기를 한 줄에 써도 된다.

::quiz{id="ch11-i01"}

::quiz{id="ch11-i02"}

## 11-2. 값 확인하고, 한 번만 주고, 지우기

환경 변수는 셸이 처음부터 몇 개 가지고 있다. `HOME`은 홈 폴더, `PATH`는 명령을 찾을 폴더 목록(11-3절), `USER`나 `USERNAME`은 사용자 이름이다. `printenv 이름`은 환경 변수 하나를 보여 준다. `printenv`만 치면 모든 환경 변수가 나오므로, 비밀값이 있을 수 있는 화면에서는 쓰지 않는다(11-5절).

~~~bash
printenv HOME
~~~

명령 하나에만 값을 주려면 명령 앞에 `이름=값`을 붙인다. 그 명령의 환경에만 들어가고 지금 셸에는 남지 않는다.

~~~bash
GREETING=안녕 bash -c 'printf "%s\n" "$GREETING"'
printf '%s\n' "${GREETING:-비어 있음}"
~~~

~~~output
안녕
비어 있음
~~~

이 방식은 한 번만 다른 설정으로 실행해 볼 때 좋다. 예를 들어 50장의 서버를 다른 색인 파일로 띄워 볼 때 `RAG_DB_PATH=/tmp/test.db uvicorn app.main:app`처럼 쓴다. 다음 명령부터는 원래 값으로 돌아간다.

변수를 지울 때는 `unset 이름`을 쓴다. 셸 변수와 환경 변수 모두 지워진다. 셸 창을 닫아도 그 창에서 정한 변수는 사라진다.

~~~bash
unset name
printf '%s\n' "${name:-비어 있음}"
~~~

~~~output
비어 있음
~~~

::quiz{id="ch11-i03"}

## 11-3. PATH: 명령을 어디서 찾나

`git`이라고 치면 셸은 `git`이라는 실행 파일을 찾아 실행한다. 어디서 찾을까? 환경 변수 `PATH`에 적힌 폴더를 **앞에서부터** 차례로 본다. 폴더는 콜론(`:`)으로 나뉜다. 한 줄에 하나씩 보려면 콜론을 줄바꿈으로 바꾼다.

~~~bash
printf '%s\n' "$PATH" | tr ':' '\n'
command -v git
~~~

첫 명령은 폴더 목록을, 둘째는 실제로 실행될 `git`의 경로를 보여 준다. 컴퓨터마다 결과가 다르다. `command -v`는 셸에 들어 있는 명령(`cd`, `printf`처럼 실행 파일이 아닌 것)이면 이름만 보여 준다.

직접 확인해 보자. 연습 폴더 안에 `bin` 폴더를 만들고 짧은 스크립트를 넣는다. 첫 줄 `#!/usr/bin/env bash`는 이 파일을 Bash로 실행하라는 표시다. `chmod +x`는 실행할 수 있게 표시한다.

~~~bash
mkdir -p bin
printf '%s\n' '#!/usr/bin/env bash' 'printf "%s\n" "hello from bin"' > bin/hello
chmod +x bin/hello
hello
./bin/hello
~~~

`hello`는 `command not found`로 실패하고 종료 상태는 127이다(4-4절). `bin`이 `PATH`에 없어서다. 경로를 직접 적은 `./bin/hello`는 셸이 찾을 필요가 없으므로 실행된다. 이제 `bin`을 `PATH` 맨 앞에 더한다. 원래 값을 뒤에 붙여야 기존 명령을 잃지 않는다.

~~~bash
export PATH="$PWD/bin:$PATH"
hello
command -v hello
~~~

~~~output
hello from bin
~~~

`command -v hello`는 `bin/hello`의 절대 경로를 보여 준다. 홈 폴더 위치에 따라 앞부분이 다르다. `PATH="$PWD/bin"`처럼 원래 값을 빼고 덮어쓰면 `ls`, `git`도 찾지 못한다. 그런 실수를 했다면 터미널 창을 새로 열면 원래대로 돌아온다.

`command not found`가 나오면 다음 순서로 본다.

1. 이름을 바르게 쳤는가.
2. 프로그램이 설치되어 있는가. 설치 직후라면 터미널을 새로 열었는가(설치 프로그램이 바꾼 `PATH`는 새 창에서 읽는다).
3. `command -v 이름`이 아무것도 내지 않으면 그 폴더가 `PATH`에 없다. 가상환경을 쓰는 파이썬이라면 가상환경을 켰는지 본다. 켜기 명령이 그 가상환경의 폴더를 `PATH` 맨 앞에 더하기 때문이다.

같은 이름의 프로그램이 두 폴더에 있으면 앞 폴더의 것이 실행된다. “설치했는데 옛 버전이 나온다”면 `command -v`로 어느 파일이 실행되는지부터 확인한다.

::quiz{id="ch11-i04"}

::quiz{id="ch11-i05"}

## 11-4. 창을 닫아도 남기기

`export`는 그 터미널 창에만 적용된다. 창을 열 때마다 같은 값을 쓰고 싶다면 셸이 시작할 때 읽는 설정 파일에 적는다.

| 셸 | 설정 파일 |
|---|---|
| Linux의 Bash | `~/.bashrc` |
| Windows Git Bash | `~/.bashrc`(Git Bash가 처음 만들어 주는 `~/.bash_profile`이 읽어 들인다) |
| macOS의 Zsh | `~/.zshrc` |

~~~bash
printf '%s\n' 'export PATH="$HOME/terminal-git-course/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
~~~

`>>`로 덧붙였다(4-2절). `>` 하나로 쓰면 원래 설정이 모두 지워지므로 특히 조심한다. 작은따옴표로 감쌌기 때문에 `$HOME`과 `$PATH`는 지금 펼쳐지지 않고 글자 그대로 파일에 들어가, 창을 열 때마다 그때의 값으로 펼쳐진다. `source`는 파일을 지금 셸에서 다시 읽는다. 새 창을 열어도 된다.

설정 파일은 셸이 시작할 때마다 실행되므로, 여기에 비밀값을 적지 않는다. 설정 파일을 다른 사람에게 보여 주거나 저장소에 올리는 일이 생각보다 흔하다.

::quiz{id="ch11-i06"}

## 11-5. 비밀값은 환경 변수로, 파일은 저장소 밖으로

API 키를 코드에 쓰면 커밋할 때 함께 올라간다. 9-6절에서 본 것처럼 한 번 올라간 비밀값은 기록에서 지워도 이미 퍼졌다고 보고 폐기해야 한다. 그래서 키는 환경 변수로 넘기고, 프로그램은 환경 변수에서 읽는다. 그런데 `export ANTHROPIC_API_KEY="키"`를 그대로 치면 두 군데에 남는다.

- **명령 기록**: Bash는 친 명령을 `~/.bash_history`에 저장한다. 위쪽 화살표로 다시 불러올 수 있다는 것은 파일에 남는다는 뜻이다.
- **화면**: 화면을 공유하거나 터미널 내용을 복사해 질문할 때 함께 나간다.

`read -rs`는 화면에 보이지 않게 값을 입력받는다. 명령 자체에 키가 없으므로 기록에도 남지 않는다. 엔터를 누르면 입력이 끝난다.

~~~bash
read -rs ANTHROPIC_API_KEY
export ANTHROPIC_API_KEY
[ -n "$ANTHROPIC_API_KEY" ] && printf '%s\n' '키가 설정됨'
~~~

마지막 줄은 값을 보여 주지 않고 비어 있지 않은지만 확인한다. `printenv`나 `echo`로 키를 화면에 찍어 확인하지 않는다.

여러 값을 매번 입력하기 번거로우면 프로젝트 폴더에 `.env` 파일을 두고 한 줄에 하나씩 `이름=값`을 적는 방법을 많이 쓴다. 이때 반드시 `.gitignore`에 `.env`를 넣어 커밋되지 않게 한다(5장). 넣었는지는 `git check-ignore`로 확인한다.

~~~bash
cd ~/terminal-git-course
mkdir env-demo
cd env-demo
git init -b main
printf '%s\n' '.env' > .gitignore
printf '%s\n' 'RAG_ADMIN_KEY=연습용-값' > .env
git check-ignore -v .env
git status --short
~~~

~~~output
.gitignore:1:.env	.env
?? .gitignore
~~~

`git check-ignore -v`는 어느 파일의 몇째 줄 규칙 때문에 무시되는지 알려 준다. `git status`에 `.env`가 보이지 않으면 된다. 저장소에는 값을 비운 `.env.example`을 올려 어떤 이름이 필요한지만 알린다. `.env` 파일의 값을 지금 셸의 환경 변수로 읽으려면 `set -a`로 “정하는 변수마다 내보내기”를 켜고 파일을 읽은 뒤 끈다.

~~~bash
set -a
source .env
set +a
bash -c '[ -n "$RAG_ADMIN_KEY" ] && printf "%s\n" "자식도 읽음"'
~~~

~~~output
자식도 읽음
~~~

`source`는 파일을 셸 명령으로 실행하므로, 남이 준 `.env` 파일은 내용을 먼저 읽어 본다. 파이썬 프로그램이라면 `python-dotenv` 같은 도구로 프로그램 안에서 읽는 방법도 있다. 50장의 Docker Compose는 셸의 환경 변수를 그대로 받아 컨테이너에 넘긴다.

::quiz{id="ch11-i07"}

::quiz{id="ch11-i08"}
