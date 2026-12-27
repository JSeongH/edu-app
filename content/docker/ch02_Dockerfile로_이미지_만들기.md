---
title: Dockerfile로 이미지 만들기
description: 파이썬 표준 라이브러리로 만든 메모 API를 Dockerfile로 이미지에 담고, 지시어마다 하는 일과 CMD의 두 형식이 신호 전달에 주는 차이를 익힌다.
chapter: 2
order: 2
minutes:
  read: 40
  practice: 40
prerequisites: [0, 1]
objectives:
  - text: 빌드 컨텍스트와 .dockerignore로 이미지에 들어갈 파일을 정한다.
    check: quiz
  - text: FROM, WORKDIR, COPY, RUN, ENV, ARG, USER, EXPOSE가 하는 일을 설명하고 Dockerfile을 쓴다.
    check: quiz
  - text: docker build -t로 이미지를 만들고 컨테이너로 실행해 확인한다.
    check: quiz
  - text: CMD와 ENTRYPOINT, exec 형식과 셸 형식의 차이를 신호 전달과 함께 설명한다.
    check: quiz
---

1장에서는 남이 만든 이미지(alpine, nginx)를 받아 실행했다. 내가 만든 API 서버를 동료와 서버에 같은 모습으로 건네려면 내 이미지가 필요하다. 이미지를 만드는 순서를 적은 파일이 **Dockerfile**이다. [AI 과목 50장](/ai/ch50/)에서 FastAPI 서비스의 Dockerfile을 이미 한 번 봤다. 이 장에서는 파이썬 표준 라이브러리만으로 만든 작은 메모 API를 처음부터 이미지로 만들며 줄마다 무엇을 하는지 확인한다. 50장의 Dockerfile에 있던 `useradd`, `USER`, 대괄호로 쓴 `CMD`의 이유도 여기서 직접 실험한다. [터미널과 Git 11장](/terminal-git/ch11/)의 환경 변수와 12장의 신호를 그대로 쓴다. 연습은 `~/docker-course/ch02-memo-api`에서 한다. 읽기 40분, 따라 하기 40분을 잡는다.

![빌드 컨텍스트 폴더에서 .dockerignore에 적은 파일을 뺀 나머지로 docker build가 이미지를 만들고, docker run으로 실행한 컨테이너의 PID 1은 python이다. exec 형식이면 docker stop의 신호를 python이 직접 받고, 셸 형식이면 10초 뒤 강제 종료된다](/figures/docker/ch02_dockerfile_build.svg)

**그림 설명.** 왼쪽은 빌드 컨텍스트다(2-3절). 폴더의 파일 가운데 `.dockerignore`에 적은 `.env`와 `server.log`는 빌더로 보내지 않는다(2-5절). 가운데는 `docker build`가 만든 이미지다. FROM, WORKDIR, COPY, RUN 네 줄이 빌드 단계로 실행되고 ENV, USER, EXPOSE, CMD는 이미지의 설정으로 붙는다(2-2·2-6·2-7절). 오른쪽은 `docker run`으로 띄운 컨테이너로, PID 1이 `python app.py`다. 아래는 2-9절의 실험 결과다. exec 형식 `CMD ["python", "app.py"]`는 `docker stop`의 TERM 신호를 python이 직접 받아 바로 끝난다. 셸 형식 `CMD python app.py`는 PID 1이 `/bin/sh -c`라서 신호가 python에 닿지 않고, 10초 뒤 KILL로 끝나 종료 코드 137이 남는다.

## 2-1. 예제 앱: 파이썬 표준 라이브러리 메모 API

연습 폴더를 만들고 `app.py`를 편집기로 만든다. 설치할 패키지가 없도록 파이썬에 들어 있는 `http.server`와 `json`만 쓴다.

~~~bash
mkdir -p ~/docker-course/ch02-memo-api
cd ~/docker-course/ch02-memo-api
~~~

앞부분은 요청을 처리한다. `/health`는 상태와 판, `/memos`는 메모 목록을 돌려주고, POST로 보낸 글은 메모로 저장한다.

```python
import json
import os
import signal
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

memos = []  # 메모는 메모리에만 둔다. 컨테이너가 끝나면 사라진다


class MemoHandler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"status": "ok", "version": os.environ.get("APP_VERSION", "dev")})
        elif self.path == "/memos":
            self.send_json(200, memos)
        else:
            self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/memos":
            return self.send_json(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length", 0))
        text = self.rfile.read(length).decode().strip()
        memos.append({"id": len(memos) + 1, "text": text})
        self.send_json(201, memos[-1])
```

뒷부분은 서버를 띄운다. 듣는 주소와 포트는 환경 변수 `HOST`, `PORT`로 바꿀 수 있고, 기본값은 `0.0.0.0`과 8000이다. `stop` 함수는 TERM 신호를 받으면 안내를 찍고 끝낸다. 이 두 줄이 왜 필요한지는 2-9절에서 실험한다.

```python
def stop(signum, frame):
    print("종료 신호를 받아 서버를 닫는다", signal.Signals(signum).name)
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), MemoHandler)
    print(f"메모 API가 {host}:{port}에서 듣는다")
    server.serve_forever()
```

두 블록을 이어 붙인 것이 `app.py` 전체다. Docker 없이 먼저 실행해 본다. 내 컴퓨터에서 직접 띄울 때는 [터미널과 Git 12-4절](/terminal-git/ch12/)처럼 `127.0.0.1`로 묶는다.

~~~bash
HOST=127.0.0.1 python3 app.py
~~~

새 터미널 창에서 요청을 보낸다. 서버 창에는 요청 기록이 한 줄씩 남는다. 확인이 끝나면 서버 창에서 Ctrl+C로 끈다.

~~~bash
curl -s http://127.0.0.1:8000/health
~~~

~~~output
{"status": "ok", "version": "dev"}
~~~

이 앱이 지금 내 컴퓨터에서 도는 것은 WSL Ubuntu에 파이썬 3이 설치되어 있기 때문이다(`python3: command not found`가 나오면 이 확인은 건너뛰어도 된다). 동료 컴퓨터나 서버에 파이썬이 없거나 판이 다르면 그대로 돌지 않는다. 이제 파이썬까지 이미지에 담는다.

::quiz{id="ch02-i01"}

## 2-2. 첫 Dockerfile

같은 폴더에 `Dockerfile`이라는 이름(확장자 없음)으로 파일을 만든다. 한 줄에 **지시어**(instruction) 하나를 쓰고, 위에서 아래로 실행된다. 지시어는 관례상 대문자로 쓴다.

```dockerfile
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY . .
RUN useradd --create-home --uid 10001 memo
USER memo
EXPOSE 8000
CMD ["python", "app.py"]
```

| 지시어 | 하는 일 |
|---|---|
| `FROM python:3.12-slim` | 어느 이미지 위에서 시작할지 정한다. 파이썬 3.12가 이미 설치된 공식 이미지의 작은 판이다. 주석 같은 몇 가지 예외를 빼면 Dockerfile은 FROM으로 시작한다 |
| `WORKDIR /app` | 이후 지시어와 컨테이너의 작업 폴더를 `/app`으로 정한다. 없으면 만든다. 셸의 `mkdir -p` 다음 `cd`와 비슷하다 |
| `ENV PYTHONUNBUFFERED=1` | 이미지에 환경 변수를 넣는다. 이 컨테이너에서 실행하는 모든 프로그램이 이 값을 본다(2-4절) |
| `COPY . .` | 빌드 컨텍스트(2-3절)의 파일을 이미지의 현재 작업 폴더(`/app`)로 복사한다. 앞의 `.`은 컨텍스트, 뒤의 `.`은 이미지 안 위치다 |
| `RUN useradd …` | 빌드하는 동안 이미지 안에서 명령을 실행하고 그 결과를 이미지에 남긴다. 여기서는 앱을 실행할 일반 사용자 `memo`를 만든다 |
| `USER memo` | 이후 지시어와 컨테이너의 실행 사용자를 `memo`로 정한다(2-7절) |
| `EXPOSE 8000` | 이 앱이 8000번 포트를 쓴다고 **적어 둔다**. 포트를 열지는 않는다(2-7절) |
| `CMD ["python", "app.py"]` | 컨테이너를 시작할 때 실행할 기본 명령이다(2-8·2-9절) |

`RUN`과 `CMD`를 헷갈리기 쉽다. `RUN`은 **빌드할 때** 한 번 실행되어 결과가 이미지에 남는다. `CMD`는 빌드할 때는 실행되지 않고 **컨테이너를 시작할 때마다** 실행된다. 패키지 설치와 사용자 만들기는 `RUN`, 서버 실행은 `CMD`다.

## 2-3. docker build와 빌드 컨텍스트

연습용으로 비밀값처럼 보이는 파일 하나를 함께 둔다. 실제 비밀값이 아니라 2-5절의 실험을 위한 가짜 값이다. 그다음 이미지를 만든다.

~~~bash
printf 'MEMO_TOKEN=example-only\n' > .env
docker build -t memo-api:1.0 .
~~~

~~~sample
[+] Building 0.3s (9/9) FINISHED                                 docker:default
 => [internal] load build definition from Dockerfile                       0.0s
 => [internal] load metadata for docker.io/library/python:3.12-slim        0.0s
 => [internal] load .dockerignore                                          0.0s
 => [1/4] FROM docker.io/library/python:3.12-slim@sha256:df5f432ededef71d  0.0s
 => [internal] load build context                                          0.0s
 => CACHED [2/4] WORKDIR /app                                              0.0s
 => [3/4] COPY . .                                                         0.0s
 => [4/4] RUN useradd --create-home --uid 10001 memo                       0.2s
 => exporting to image                                                     0.1s
...
~~~

`=> =>`로 시작하는 세부 줄과 이미지를 내보내는 마지막 줄 몇 개는 `...`로 줄였다. 이 출력은 이 원고의 환경에서 같은 Dockerfile을 캐시 없이(`--no-cache`) 다시 빌드할 때 얻은 것이다. 시간은 컴퓨터마다 다르다. `-t memo-api:1.0`은 만든 이미지에 이름과 태그를 붙인다. 붙이지 않으면 ID로만 부를 수 있어 불편하다. 이름에는 소문자만 쓴다.

맨 끝의 `.`이 **빌드 컨텍스트**(build context)다. 빌드가 읽을 수 있는 파일 묶음을 말하며, 여기서는 현재 폴더 전체다. `docker build`는 이 폴더를 빌더에 보내고, `COPY`는 이 안의 파일만 복사할 수 있다. 컨텍스트 밖의 파일(`../other.txt` 등)은 COPY로 가져올 수 없다. Dockerfile은 기본으로 컨텍스트 안의 `Dockerfile`을 쓰고, 다른 이름이면 `-f 파일이름`으로 고른다.

출력의 `[1/4]`~`[4/4]`를 보면 FROM, WORKDIR, COPY, RUN만 단계로 실행되었다. ENV, USER, EXPOSE, CMD는 이미지의 설정 정보만 바꾸므로 따로 단계로 나오지 않는다. `CACHED`는 앞서 같은 단계를 실행한 결과를 다시 썼다는 뜻이다. 이 원리는 3장에서 다룬다(→3장).

~~~bash
docker images memo-api
~~~

~~~sample
IMAGE            ID             DISK USAGE   CONTENT SIZE   EXTRA
memo-api:1.0     f7e4a8d8e0a0        178MB         43.3MB
~~~

::quiz{id="ch02-i02"}

## 2-4. 이미지를 컨테이너로 실행해 확인하기

만든 이미지는 1장의 이미지와 똑같이 실행한다. 내 컴퓨터의 브라우저나 curl로 컨테이너 안의 8000번에 닿으려면 `-p 127.0.0.1:8000:8000`으로 포트를 공개한다. “이 컴퓨터의 `127.0.0.1:8000`으로 온 연결을 컨테이너의 8000번으로 넘긴다”는 뜻이다. 자세한 문법은 5장에서 다룬다(→5장). 8000번을 다른 프로그램이 쓰고 있으면 앞의 숫자를 8001처럼 바꾼다.

~~~bash
docker run -d --name memo-api-run -p 127.0.0.1:8000:8000 memo-api:1.0
curl -s http://127.0.0.1:8000/health
curl -s -X POST --data '우유 사기' http://127.0.0.1:8000/memos
curl -s http://127.0.0.1:8000/memos
~~~

~~~sample
402f073746333b3e2207f7f14922872f2c9c45e8bae0a22cc6b75a5b9c24724d
{"status": "ok", "version": "dev"}
{"id": 1, "text": "우유 사기"}
[{"id": 1, "text": "우유 사기"}]
~~~

이 컴퓨터에 파이썬이 없어도 같은 결과가 나온다. 파이썬은 이미지 안에 있다. 서버 기록은 `docker logs`로 본다.

~~~bash
docker logs memo-api-run
~~~

~~~sample
메모 API가 0.0.0.0:8000에서 듣는다
172.17.0.1 - - [27/Dec/2026 22:33:58] "GET /health HTTP/1.1" 200 -
172.17.0.1 - - [27/Dec/2026 22:33:58] "POST /memos HTTP/1.1" 201 -
172.17.0.1 - - [27/Dec/2026 22:33:58] "GET /memos HTTP/1.1" 200 -
~~~

컨테이너 안에서는 `0.0.0.0`으로 들어야 한다. 바깥(호스트)에서 온 연결은 컨테이너 입장에서 다른 주소(`172.17.0.1`)에서 오기 때문이다. 컨테이너 안에서 `127.0.0.1`로만 들으면 `-p`를 붙여도 `curl: (56) Recv failure: Connection reset by peer`로 실패한다. 이 원고의 환경에서 실제로 그랬다.

`ENV PYTHONUNBUFFERED=1`이 하는 일도 확인해 두자. 파이썬은 출력이 터미널이 아니면 `print`한 내용을 모아 두었다가 한꺼번에 내보낸다. 이 값이 없으면 서버가 시작했는데도 `docker logs`에 첫 줄이 한참 안 보인다. 이 원고의 환경에서 `print("시작")` 뒤 30초를 기다리는 컨테이너를 띄우고 2초 뒤 로그를 봤더니, 이 값이 없으면 빈 화면이었고 `-e PYTHONUNBUFFERED=1`을 주면 `시작`이 바로 보였다. 확인이 끝나면 `docker stop memo-api-run`과 `docker rm memo-api-run`으로 정리한다.

::quiz{id="ch02-i03"}

## 2-5. .dockerignore로 넣지 않을 파일 고르기

`COPY . .`은 편하지만 폴더에 있는 것을 전부 복사한다. 이미지 안을 보자.

~~~bash
docker run --rm memo-api:1.0 ls -a /app
~~~

~~~output
.
..
.env
Dockerfile
app.py
~~~

`.env`가 이미지에 들어갔다. 이미지를 레지스트리에 올리거나 동료에게 건네면 이 파일도 함께 간다. 이미지 안의 파일은 누구나 꺼내 볼 수 있다. 빌드 컨텍스트의 맨 위 폴더에 `.dockerignore` 파일을 두면, 빌드 도구가 그 파일에 적힌 것을 컨텍스트에서 빼고 보낸다. 형식은 Git의 `.gitignore`와 비슷하다.

```text
# 이미지에 넣지 않을 파일
.env
.git
__pycache__
*.log
Dockerfile
.dockerignore
```

| 줄 | 뜻 |
|---|---|
| `#`으로 시작 | 주석 |
| `.env`, `.git` | 그 이름의 파일이나 폴더 |
| `*.log` | 맨 위 폴더에서 `.log`로 끝나는 파일. 아래 폴더까지 모두 빼려면 `**/*.log` |
| `!이름` | 앞에서 뺀 것 가운데 다시 넣을 예외 |

실행에 필요 없는 `Dockerfile`과 `.dockerignore` 자신도 뺐다. 로그 파일을 하나 만들어 두고 다시 빌드해 본다.

~~~bash
echo 'debug' > server.log
docker build -t memo-api:1.1 .
docker run --rm memo-api:1.1 ls -a /app
~~~

~~~output
.
..
app.py
~~~

폴더에는 `.env`와 `server.log`가 그대로 있지만 이미지에는 `app.py`만 들어갔다. `.dockerignore`는 비밀값이 새는 것을 막고, 빌더로 보내는 파일을 줄여 빌드를 빠르게 한다. 다만 이것은 실수를 줄이는 장치일 뿐이다. 비밀값을 다루는 올바른 방법은 7장에서 다룬다(→7장).

::quiz{id="ch02-i04"}

## 2-6. ENV와 ARG: 실행할 때의 값, 빌드할 때의 값

`ENV`로 넣은 값은 이미지에 남아 컨테이너에서도 보인다. `ARG`는 **빌드할 때만** 쓰는 변수다. `docker build --build-arg 이름=값`으로 바꿀 수 있고, 주지 않으면 Dockerfile에 적은 기본값을 쓴다. 공식 문서는 ARG가 ENV와 달리 이미지에 들어가지 않는다고 밝힌다. 판 번호를 빌드할 때 정하고, 그 값을 ENV로 옮겨 앱이 읽게 한다. 완성한 Dockerfile은 이렇다.

```dockerfile
FROM python:3.12-slim
ARG APP_VERSION=dev
WORKDIR /app
ENV PYTHONUNBUFFERED=1 APP_VERSION=$APP_VERSION
COPY . .
RUN useradd --create-home --uid 10001 memo
USER memo
EXPOSE 8000
CMD ["python", "app.py"]
```

~~~bash
docker build --build-arg APP_VERSION=1.2 -t memo-api:1.2 .
docker run --rm memo-api:1.2 printenv APP_VERSION
~~~

~~~output
1.2
~~~

이 이미지로 서버를 띄우면 `/health`가 `{"status": "ok", "version": "1.2"}`를 돌려준다. `--build-arg`를 빼고 빌드하면 기본값 `dev`가 들어간다. ENV로 옮기지 않은 ARG는 컨테이너 안에서 비어 있다. 이 원고의 환경에서 `ARG`만 쓰고 `CMD`에서 그 변수를 출력하게 한 이미지를 실행했더니 빈 값이 나왔다.

| | `ENV` | `ARG` |
|---|---|---|
| 쓰이는 때 | 빌드 중 + 컨테이너 실행 중 | 빌드 중(선언한 줄부터) |
| 바꾸는 법 | `docker run -e 이름=값` | `docker build --build-arg 이름=값` |
| 이미지에 남나 | 남는다(`docker inspect`로 보인다) | 값 자체는 남지 않는다 |

둘 다 비밀번호나 API 키를 넣는 곳이 아니다. 공식 문서는 빌드 인수로 비밀값을 넘기지 말라고 하며, 빌드 인수는 `docker history`로 보인다고 경고한다(→7장).

::quiz{id="ch02-i05"}

## 2-7. USER와 EXPOSE

`USER`를 적지 않으면 컨테이너 안의 프로그램은 root로 돈다. 1장에서 alpine 셸의 프롬프트가 `#`이었던 것도 그래서다. 서버에 버그가 있어 누군가 컨테이너 안에서 명령을 실행하게 되더라도 root가 아니면 할 수 있는 일이 줄어든다. 그래서 `RUN useradd`로 일반 사용자를 만들고 `USER`로 바꾼다.

~~~bash
docker run --rm memo-api:1.2 id
~~~

~~~output
uid=10001(memo) gid=10001(memo) groups=10001(memo)
~~~

`USER` 뒤의 `RUN`, `CMD`, 그리고 `docker exec`까지 이 사용자로 실행된다. 그래서 사용자를 만드는 `RUN useradd`는 `USER`보다 앞에 둔다. 사용자 ID와 권한은 [Linux 2장](/linux/ch02/)에서, 컨테이너 보안은 7장에서 더 다룬다(→7장).

`EXPOSE 8000`은 문서일 뿐이다. 공식 문서도 EXPOSE가 실제로 포트를 공개하지는 않는다고 적는다. `-p` 없이 실행하면 EXPOSE가 있어도 바깥에서 닿지 않는다.

~~~bash
docker run -d --name memo-api-nop memo-api:1.2
curl -sS http://127.0.0.1:8000/health
docker ps --filter name=memo-api-nop --format '{{.Names}}  {{.Ports}}'
~~~

~~~output
curl: (7) Failed to connect to 127.0.0.1 port 8000 after 0 ms: Couldn't connect to server
memo-api-nop  8000/tcp
~~~

`PORTS` 열의 `8000/tcp`는 EXPOSE가 남긴 표시다. 1장의 nginx에 보이던 `80/tcp`도 같다. 공개된 포트는 `127.0.0.1:8000->8000/tcp`처럼 화살표가 붙는다. 그래도 EXPOSE를 적는 이유는 이미지를 쓰는 사람에게 “이 포트로 연결하라”고 알려 주기 위해서다. 확인이 끝나면 `docker rm -f memo-api-nop`으로 지운다.

::quiz{id="ch02-i06"}

## 2-8. CMD와 ENTRYPOINT

`CMD`는 컨테이너를 시작할 때 실행할 **기본값**이다. `docker run 이미지` 뒤에 명령을 적으면 CMD 대신 그 명령이 실행된다. 1장에서 `docker run --rm alpine:3.21 cat /etc/alpine-release`가 alpine의 기본 명령(sh) 대신 cat을 실행한 것이 이것이다. CMD는 Dockerfile에 하나만 둔다. 이 원고의 환경에서 CMD를 두 줄 적었더니 마지막 줄만 실행되었다.

~~~bash
docker run --rm memo-api:1.2 python --version
~~~

~~~output
Python 3.12.16
~~~

`ENTRYPOINT`는 항상 실행할 프로그램을 정한다. ENTRYPOINT와 CMD를 함께 쓰면 CMD는 ENTRYPOINT에 붙는 기본 인수가 되고, `docker run` 뒤에 적은 것은 CMD를 대신한다. 작은 이미지로 확인해 본다. 새 폴더 `~/docker-course/ch02-greet`에 다음 Dockerfile을 만든다.

```dockerfile
FROM alpine:3.21
ENTRYPOINT ["echo", "안녕,"]
CMD ["student"]
```

~~~bash
cd ~/docker-course/ch02-greet
docker build -t ch02-greet:1.0 .
docker run --rm ch02-greet:1.0
docker run --rm ch02-greet:1.0 도커
~~~

~~~output
안녕, student
안녕, 도커
~~~

| 적은 것 | `docker run 이미지` | `docker run 이미지 도커` |
|---|---|---|
| CMD만 `["echo", "안녕,"]` | `안녕,` | `도커`라는 프로그램을 실행하려다 실패(종료 코드 127) |
| ENTRYPOINT `["echo", "안녕,"]` + CMD `["student"]` | `안녕, student` | `안녕, 도커` |

이미지를 명령 하나처럼 쓰고 싶을 때(인수만 바꿔 가며 실행) ENTRYPOINT를 쓴다. 웹 서버처럼 기본 동작이 하나면 CMD만으로 충분하다. ENTRYPOINT도 실행할 때 `docker run --entrypoint 프로그램 이미지`로 바꿀 수 있다.

::quiz{id="ch02-i07"}

## 2-9. exec 형식과 셸 형식: 신호가 닿는가

CMD와 ENTRYPOINT는 두 가지로 쓸 수 있다.

| | 쓰는 법 | 실행 방식 |
|---|---|---|
| **exec 형식**(exec form) | `CMD ["python", "app.py"]` | JSON 배열. 셸을 거치지 않고 프로그램을 바로 실행한다. 큰따옴표만 쓴다 |
| **셸 형식**(shell form) | `CMD python app.py` | `/bin/sh -c "python app.py"`로 셸을 거쳐 실행한다. `$HOME` 같은 변수가 풀린다 |

차이는 `docker stop`에서 드러난다. 1장에서 본 것처럼 stop은 컨테이너의 PID 1에 TERM 신호를 보내고, 10초 안에 끝나지 않으면 KILL로 강제로 끝낸다. 셸 형식으로 바꾼 이미지 `memo-api:shell`을 만들어 비교한다. Dockerfile의 마지막 줄만 `CMD python app.py`로 바꾸고 `docker build -t memo-api:shell .`로 빌드한 뒤 실행한다.

~~~bash
docker run -d --name memo-api-shell memo-api:shell
docker top memo-api-shell -o pid,args
time docker stop memo-api-shell
~~~

~~~sample
e9b93754359cc4d128fe1e25cf15538db0c077232a31cd9e0db5a26847ce6bc6
PID                 COMMAND
11325               /bin/sh -c python app.py
11341               python app.py
memo-api-shell

real	0m10.155s
user	0m0.013s
sys	0m0.017s
~~~

`docker top`은 컨테이너 안의 프로세스를 호스트에서 본 PID로 보여 준다. 첫 줄이 컨테이너의 PID 1이다. PID 1이 python이 아니라 `/bin/sh -c`다. 공식 문서의 말대로 `/bin/sh -c`는 받은 신호를 자식에게 전하지 않는다. python은 TERM을 받지 못했고, stop은 꼬박 10초를 기다린 뒤 KILL을 보냈다. `docker ps -a`의 상태는 `Exited (137)`이었다. 137은 KILL로 끝났다는 뜻이다(→9장). 앱이 마지막 기록을 남기거나 연결을 정리할 기회를 잃었다.

exec 형식 이미지 `memo-api:1.2`로 같은 실험을 하면 다르다.

~~~bash
docker run -d --name memo-api-run memo-api:1.2
time docker stop memo-api-run
docker logs --tail 1 memo-api-run
~~~

~~~sample
dee8b3f5aa2c56e5a3f3622040060d36a9316f58cb7488ec158af036d0036913
memo-api-run

real	0m0.144s
user	0m0.023s
sys	0m0.012s
종료 신호를 받아 서버를 닫는다 SIGTERM
~~~

PID 1이 python이라 TERM을 직접 받았고, 2-1절의 `stop` 함수가 실행되어 0.1초 만에 `Exited (0)`으로 끝났다.

한 가지 더 있다. Linux는 PID 1에게 특별하게 군다. PID 1이 처리 함수를 등록하지 않은 신호는 같은 컨테이너 안에서든 바깥에서든 보내도 무시된다(KILL은 바깥에서 보내면 예외). 그래서 exec 형식이어도 앱이 TERM 처리 함수를 두지 않으면 stop이 10초를 기다린다. 이 원고의 환경에서 처리 함수가 없는 `python -m http.server`를 exec 형식으로 띄웠더니 10.15초 뒤 137로 끝났다. 정리하면 **exec 형식으로 쓰고, 앱이 TERM을 처리하게 한다**. nginx처럼 널리 쓰는 서버는 대개 TERM 처리가 들어 있다. 1장의 nginx 컨테이너도 stop하자 바로 `Exited (0)`으로 끝났다. [AI 과목 50장](/ai/ch50/)의 `CMD ["uvicorn", …]`가 대괄호였던 이유가 이것이다.

연습이 끝나면 `docker rm memo-api-shell memo-api-run`으로 지운다.

::quiz{id="ch02-i08"}

::quiz{id="ch02-i09"}

## 2-10. 자주 나는 문제

| 증상(실제 오류 문구) | 원인 | 해결 |
|---|---|---|
| `ERROR: docker: 'docker buildx build' requires 1 argument` | 빌드 컨텍스트(끝의 `.`)를 빠뜨렸다 | `docker build -t memo-api:1.0 .`처럼 끝에 `.`을 붙인다 |
| `failed to read dockerfile: open Dockerfile: no such file or directory` | 현재 폴더에 `Dockerfile`이 없다(이름 오타, `Dockerfile.txt`로 저장) | `ls`로 이름을 확인한다. 다른 이름이면 `-f`로 고른다 |
| `failed to compute cache key: … "/nope.txt": not found` | COPY할 파일이 컨텍스트에 없거나 `.dockerignore`로 뺐다 | 파일 위치와 `.dockerignore`를 확인한다 |
| `invalid tag "Memo-API:1.0": repository name must be lowercase` | 이미지 이름에 대문자를 썼다 | 소문자로 쓴다 |
| `curl: (56) Recv failure: Connection reset by peer` | 컨테이너 안의 서버가 `127.0.0.1`로만 듣는다 | 서버가 `0.0.0.0`으로 듣게 한다 |
| `curl: (7) Failed to connect to 127.0.0.1 port 8000` | `-p`를 빠뜨렸다(EXPOSE만으로는 열리지 않음) | `-p 127.0.0.1:8000:8000`을 붙여 다시 실행한다 |
| `docker stop`이 10초 걸리고 `Exited (137)` | 셸 형식 CMD이거나 앱이 TERM을 처리하지 않는다 | exec 형식으로 쓰고 TERM 처리 함수를 둔다 |

모든 문구는 이 원고를 쓴 환경(Docker Engine 29.10.2, Buildx v0.39.1)에서 실제로 재현했다.

## 2-11. 공식 문서와 참고 자료

- Dockerfile reference: <https://docs.docker.com/reference/dockerfile/>
- Build context(.dockerignore 포함): <https://docs.docker.com/build/concepts/context/>
- docker container stop: <https://docs.docker.com/reference/cli/docker/container/stop/>
- docker container exec: <https://docs.docker.com/reference/cli/docker/container/exec/>
- pid_namespaces(7)(PID 1과 신호): <https://man7.org/linux/man-pages/man7/pid_namespaces.7.html>
