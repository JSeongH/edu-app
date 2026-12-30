---
title: Docker Compose로 여러 서비스 띄우기
description: 웹 앱과 Redis 두 서비스를 compose.yaml 하나로 묶어 띄우고, 상태 확인·시작 순서·재시작 정책까지 명령 몇 개로 다룬다.
chapter: 6
order: 6
minutes:
  read: 35
  practice: 35
prerequisites: [0, 1, 2, 3, 4, 5]
objectives:
  - text: compose.yaml의 services, image와 build, ports, environment, volumes 항목을 읽고 뜻을 설명한다.
    check: quiz
  - text: 프로젝트 이름을 알고 up, ps, logs, exec, down, down -v로 여러 서비스를 다룬다.
    check: quiz
  - text: healthcheck와 depends_on의 condition으로 서비스가 준비된 뒤에 다음 서비스를 띄운다.
    check: quiz
  - text: restart 정책 네 가지를 구분하고 상황에 맞는 것을 고른다.
    check: quiz
---

방문 수를 세는 작은 웹 앱이 있다. 숫자는 Redis에 저장한다. 5장까지 배운 대로 띄우려면 네트워크를 만들고, 볼륨을 만들고, Redis 컨테이너를 띄우고, 이미지를 빌드하고, 웹 컨테이너를 띄운다. 명령 다섯 줄에 옵션이 잔뜩 붙는다. 내일 다시 띄울 때도, 팀원이 받아 띄울 때도 그 다섯 줄을 똑같이 쳐야 한다. 이 장에서는 그 내용을 `compose.yaml` 파일 하나에 적고 `docker compose up -d` 한 줄로 띄운다. [Docker 4장](/docker/ch04/)의 볼륨, [Docker 5장](/docker/ch05/)의 사용자 정의 네트워크와 이름으로 찾기가 그대로 쓰인다. [AI 과목 50장](/ai/ch50/)에서 써 본 compose.yaml도 이 장 끝에서 다시 읽는다. 연습은 `~/docker-course/visits` 폴더에서 한다. 읽기 35분, 따라 하기 35분을 잡는다.

![compose.yaml 하나로 visits 프로젝트가 생긴다. 프로젝트 안에는 visits_default 네트워크와 web, redis 두 컨테이너, visits_redis-data 볼륨이 있다. 이 컴퓨터의 127.0.0.1:8080이 web의 8000번으로 이어지고, web은 redis라는 이름으로 6379번에 접속한다. web은 redis가 healthy가 된 뒤에 시작한다](/figures/docker/ch06_compose_project.svg)

**그림 설명.** 왼쪽은 `compose.yaml`이다. `services` 아래에 web과 redis가 있고, 맨 아래 `volumes`에 볼륨 하나를 적었다. 오른쪽은 `docker compose up -d`가 만든 것이다. 폴더 이름을 딴 **visits** 프로젝트 안에 `visits_default` 네트워크가 생기고, 그 안에 `visits-web-1`과 `visits-redis-1` 컨테이너가 붙는다. redis 컨테이너의 `/data`에는 `visits_redis-data` 볼륨이 연결된다. 이 컴퓨터의 `127.0.0.1:8080`은 web의 8000번으로 이어진다. web은 `redis:6379`로 접속하고, redis는 포트를 밖에 열지 않는다. 점선 화살표는 시작 순서다. redis의 healthcheck가 healthy가 되어야 web이 시작한다(6-5절).

## 6-1. 명령 여러 줄을 파일 하나로

5장까지의 방법으로 방문 카운터를 띄우면 이렇다. 네트워크와 볼륨을 만들고, 컨테이너 두 개를 같은 네트워크에 붙인다.

~~~bash
docker network create visits-net
docker volume create visits-data
docker run -d --name visits-redis --network visits-net -v visits-data:/data redis:8 redis-server --appendonly yes
docker build -t visits-web .
docker run -d --name visits-web --network visits-net -e REDIS_HOST=visits-redis -p 127.0.0.1:8080:8000 visits-web
~~~

실제로 이대로 띄워 요청이 가는 것을 확인했다. 그런데 이 방식에는 문제가 셋 있다. 순서를 지켜야 하고(네트워크가 없으면 `docker run`이 실패한다), 옵션 하나를 빠뜨리기 쉽고, 끌 때도 컨테이너·네트워크·볼륨을 하나씩 지워야 한다.

**Docker Compose**는 이 내용을 YAML 파일 하나에 적어 두고 한꺼번에 만들고 지우는 도구다. 파일 이름은 기본으로 `compose.yaml`이다. `compose.yml`도 되고, 예전 이름 `docker-compose.yaml`·`docker-compose.yml`도 읽지만 새로 만들 때는 `compose.yaml`로 쓴다. 명령은 `docker compose`(띄어 쓴다)다. 인터넷의 옛 글에 나오는 `docker-compose`(하이픈)는 따로 설치하던 예전 도구 이름이다. 이 원고는 Docker Engine 29.10, Compose v5.8.1에서 실행했다. 판은 `docker compose version`으로 확인한다.

| `docker run` 옵션 | compose.yaml의 항목 |
|---|---|
| 이미지 이름 `redis:8` | `image: redis:8` |
| `docker build -t …` 후 실행 | `build: .` |
| `-p 127.0.0.1:8080:8000` | `ports:` |
| `-e REDIS_HOST=…` | `environment:` |
| `-v visits-data:/data` | `volumes:` |
| `--network visits-net` | 적지 않아도 된다. 기본 네트워크가 생긴다 |
| 이미지 뒤의 명령 | `command:` |

::quiz{id="ch06-i01"}

## 6-2. 예제 앱과 compose.yaml 읽기

연습 폴더를 만든다. 아래 세 파일을 편집기로 이 폴더에 만든다. 같은 파일이 저장소의 `exercises/docker/ch06/visits` 폴더에도 있다.

~~~bash
mkdir -p ~/docker-course/visits
cd ~/docker-course/visits
~~~

`app.py`는 파이썬 표준 라이브러리만 쓰는 웹 앱이다. `/`로 요청이 오면 Redis의 `INCR` 명령으로 방문 수를 하나 올려 돌려준다. `/health`는 Redis에 `PING`을 보내 살아 있는지 본다. 패키지를 설치하지 않으려고 Redis와 직접 TCP로 이야기한다. Redis는 명령을 **문자열 배열**로 받고, 정수 답은 `:`로, 간단한 문자열 답은 `+`로 시작한다. 처음 보는 사람은 `redis()` 함수가 “명령 하나 보내고 답 한 줄 받기”라는 것만 알면 된다.

~~~python
import json
import os
import signal
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))


def redis(*words):
    """Redis에 명령 하나를 보내고 답 한 줄을 돌려준다."""
    msg = f"*{len(words)}\r\n" + "".join(f"${len(w)}\r\n{w}\r\n" for w in words)
    with socket.create_connection((REDIS_HOST, REDIS_PORT), timeout=2) as s:
        s.sendall(msg.encode())
        return s.recv(1024).decode().strip()
~~~

~~~python
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = {"redis": redis("PING")}       # 정상이면 "+PONG"
        else:
            body = {"visits": int(redis("INCR", "visits")[1:])}  # ":3" -> 3
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)


# docker stop이 보내는 TERM 신호를 받으면 바로 끝낸다(PID 1은 기본 처리가 없다)
signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))
ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
~~~

위 두 블록을 이어 붙인 것이 `app.py` 하나다. 마지막 두 줄은 [Docker 2장](/docker/ch02/)의 신호 이야기와 이어진다. 컨테이너 안에서 PID 1로 도는 파이썬은 TERM 신호를 받아도 기본으로는 끝나지 않는다. 처리 함수를 달지 않으면 `docker compose down`이 10초를 기다렸다가 강제로 끈다. 이 원고를 쓸 때 실제로 그렇게 10초가 걸렸고, 이 줄을 넣은 뒤에는 바로 꺼졌다. `Dockerfile`은 2장에서 배운 그대로다.

~~~dockerfile
FROM python:3.12-slim
RUN useradd --create-home app
WORKDIR /app
COPY app.py .
ENV PYTHONUNBUFFERED=1
USER app
CMD ["python", "app.py"]
~~~

`compose.yaml`의 `services` 아래에는 **서비스**(service)를 적는다. 서비스는 같은 이미지와 설정으로 띄우는 컨테이너 묶음이고, 보통 서비스 하나에 컨테이너 하나다. 앞부분은 web 서비스다.

~~~compose
services:
  web:
    build: .
    ports:
      - "127.0.0.1:8080:8000"
    environment:
      REDIS_HOST: redis
      REDIS_PORT: "6379"
    depends_on:
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health')"]
      interval: 10s
      timeout: 3s
      retries: 3
      start_period: 5s
    restart: unless-stopped
~~~

이어서 redis 서비스와 맨 아래의 `volumes`다. 같은 파일에 위 블록 바로 아래에 붙인다.

~~~compose
  redis:
    image: redis:8
    command: ["redis-server", "--appendonly", "yes"]
    volumes:
      - redis-data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5
    restart: unless-stopped

volumes:
  redis-data:
~~~

YAML은 들여쓰기로 구조를 나타낸다. 탭 대신 공백을 쓰고, 같은 단계는 같은 칸에 맞춘다. 맨 위 단계에는 `services`와 `volumes`가 있다.

| 항목 | 뜻 |
|---|---|
| `build: .` | 이 폴더(빌드 컨텍스트)의 Dockerfile로 이미지를 만들어 쓴다 |
| `image: redis:8` | 이미 있는 이미지를 쓴다. 없으면 받아 온다 |
| `ports` | `"호스트주소:호스트포트:컨테이너포트"`. 따옴표로 감싼 문자열로 쓴다. `127.0.0.1:`을 빼면 모든 주소로 열린다 |
| `environment` | 컨테이너의 환경 변수. 값은 문자열이므로 숫자도 따옴표로 감싼다 |
| `volumes`(서비스 안) | `볼륨이름:컨테이너경로`. 이름 대신 `./`로 시작하는 경로를 쓰면 바인드 마운트다 |
| `volumes`(맨 위) | 이 프로젝트가 쓸 이름 있는 볼륨을 선언한다 |
| `command` | 이미지의 CMD 대신 실행할 명령. 여기서는 AOF 방식으로 쓰기 기록을 /data에 남기게 했다 |

web의 `REDIS_HOST`가 `redis`인 것을 보자. Compose는 프로젝트마다 네트워크 하나를 만들어 모든 서비스를 붙이고, **서비스 이름**을 내장 DNS에 올린다. 그래서 web은 `redis`라는 이름으로 Redis를 찾는다. 서비스끼리는 **컨테이너 포트**(6379)로 통신하므로 redis에는 `ports`가 없다. 바깥에서 Redis에 접속할 일이 없으니 열지 않는 편이 안전하다.

::quiz{id="ch06-i02"}

::quiz{id="ch06-i03"}

## 6-3. 띄우고 살펴보기: up, ps, logs

`compose.yaml`이 있는 폴더에서 띄운다. `-d`는 5장까지의 `docker run -d`처럼 뒤에서 실행한다는 뜻이다.

~~~bash
cd ~/docker-course/visits
docker compose up -d
~~~

처음에는 이미지 빌드 기록이 길게 나온다. 아래는 그 뒤의 줄만 남긴 것이다.

~~~sample
 Image visits-web Built 
 Network visits_default Creating 
 Volume visits_redis-data Creating 
 Volume visits_redis-data Created 
 Network visits_default Created 
 Container visits-redis-1 Created 
 Container visits-web-1 Created 
 Container visits-redis-1 Started 
 Container visits-redis-1 Waiting 
 Container visits-redis-1 Healthy 
 Container visits-web-1 Started 
~~~

(Creating, Starting 줄 몇 개도 줄였다.) 모든 이름 앞에 `visits`가 붙었다. 이것이 **프로젝트 이름**(project name)이다. 따로 정하지 않으면 compose.yaml이 있는 **폴더 이름**을 쓴다. 이름은 영문 소문자, 숫자, `-`, `_`만 쓸 수 있다. Compose는 이 이름으로 자기가 만든 것을 찾는다. 그래서 같은 compose.yaml도 프로젝트 이름이 다르면 다른 묶음으로 하나 더 생긴다.

| 만든 것 | 이름 규칙 | 이 예 |
|---|---|---|
| 네트워크 | `프로젝트_default` | `visits_default` |
| 볼륨 | `프로젝트_볼륨` | `visits_redis-data` |
| 컨테이너 | `프로젝트-서비스-번호` | `visits-web-1` |
| build로 만든 이미지 | `프로젝트-서비스` | `visits-web` |

프로젝트 이름을 직접 정하려면 `docker compose -p 이름 …`을 쓰거나, compose.yaml 맨 위에 `name: 이름`을 적는다. 둘 다 있으면 `-p`가 이긴다. 폴더 이름이 `app`이나 `project`처럼 흔하면 다른 프로젝트와 겹칠 수 있으니 `name:`을 적어 두면 좋다.

`docker compose ps`는 이 프로젝트의 컨테이너만 보여 준다.

~~~bash
docker compose ps
~~~

~~~sample
NAME             IMAGE        COMMAND                  SERVICE   CREATED         STATUS                                     PORTS
visits-redis-1   redis:8      "docker-entrypoint.s…"   redis     6 seconds ago   Up 5 seconds (healthy)                     6379/tcp
visits-web-1     visits-web   "python app.py"          web       6 seconds ago   Up Less than a second (health: starting)   127.0.0.1:8080->8000/tcp
~~~

STATUS 열의 괄호가 6-5절의 healthcheck 결과다. 몇 초 뒤 다시 보면 web도 `(healthy)`가 된다. 요청을 보내 본다.

~~~bash
curl -s http://127.0.0.1:8080/
curl -s http://127.0.0.1:8080/
~~~

~~~output
{"visits": 1}
{"visits": 2}
~~~

`docker compose logs`는 서비스들의 기록을 모아 보여 준다. 줄 앞에 서비스 이름이 붙는다. 서비스 이름을 주면 그 서비스만 보고, `-f`를 붙이면 새 줄이 생길 때마다 계속 보여 준다. `-f`는 Ctrl+C로 보기만 멈춘다. 컨테이너는 그대로 돈다.

~~~bash
docker compose logs --tail 2 web
docker compose logs -f
~~~

~~~sample
web-1  | 172.19.0.1 - - [27/Dec/2026 22:20:58] "GET / HTTP/1.1" 200 -
web-1  | 172.19.0.1 - - [27/Dec/2026 22:20:58] "GET / HTTP/1.1" 200 -
~~~

10초마다 `GET /health` 줄도 생긴다. healthcheck가 컨테이너 안에서 보내는 요청이다.

::quiz{id="ch06-i04"}

::quiz{id="ch06-i05"}

## 6-4. 안으로 들어가기, 바꾸기, 내리기

`docker compose exec 서비스 명령`은 실행 중인 서비스 컨테이너 안에서 명령을 실행한다. 1장의 `docker exec`와 같지만 컨테이너 이름 대신 **서비스 이름**을 쓴다.

~~~bash
docker compose exec redis redis-cli GET visits
docker compose exec web python -c "import socket; print(socket.gethostbyname('redis'))"
~~~

~~~sample
2
172.19.0.2
~~~

첫 줄은 Redis에 저장된 방문 수, 둘째 줄은 web 컨테이너가 `redis`라는 이름에서 찾은 IP 주소다. IP는 실행마다 다를 수 있다. 그래서 설정에는 IP가 아니라 서비스 이름을 쓴다.

compose.yaml을 고친 뒤에는 다시 `docker compose up -d`를 실행한다. Compose는 설정이 바뀐 서비스의 컨테이너만 지우고 새로 만든다. 바뀌지 않은 서비스는 그대로 둔다. 아래는 web의 `environment`에 한 줄을 더한 뒤 실행한 결과다.

~~~sample
 Container visits-redis-1 Running 
 Container visits-web-1 Recreate 
 Container visits-web-1 Recreated 
 Container visits-web-1 Started 
~~~

(Waiting, Healthy, Starting 줄은 줄였다.) 주의할 것이 있다. **app.py나 Dockerfile을 고친 것은 설정 변경이 아니다.** 이미지를 다시 만들어야 하므로 `docker compose up -d --build`로 실행한다. `--build`를 빼면 예전 이미지로 띄운다.

다 쓰면 `docker compose down`으로 내린다.

~~~bash
docker compose down
docker volume ls --filter name=visits
~~~

`down`은 컨테이너와 네트워크를 지운다. 기록을 보면 의존하는 web을 먼저 멈추고 지운 뒤 redis를, 마지막으로 `visits_default` 네트워크를 지운다. 이어진 `docker volume ls`의 결과는 이렇다.

~~~output
DRIVER    VOLUME NAME
local     visits_redis-data
~~~
 **이름 있는 볼륨은 남는다.** 그래서 다시 `up -d`로 띄우고 요청하면 숫자가 이어진다. 실제로 이 원고를 쓸 때 down 직전 3이던 값이 다시 띄운 뒤 첫 요청에서 `{"visits": 4}`가 되었다.

볼륨까지 지우려면 `docker compose down -v`를 쓴다. 맨 위 `volumes`에 선언한 볼륨이 지워지고, 다시 띄우면 `{"visits": 1}`부터 센다. 데이터베이스 볼륨이라면 데이터가 모두 사라지므로 연습할 때만 쓴다.

| 명령 | 컨테이너 | 네트워크 | 이름 있는 볼륨 |
|---|---|---|---|
| `docker compose stop` | 멈춤(남음) | 남음 | 남음 |
| `docker compose down` | 지움 | 지움 | 남음 |
| `docker compose down -v` | 지움 | 지움 | 지움 |

::quiz{id="ch06-i06"}

::quiz{id="ch06-i07"}

## 6-5. 준비될 때까지 기다리기: healthcheck와 depends_on

`Started`는 프로세스가 시작됐다는 뜻이지 요청을 받을 준비가 됐다는 뜻이 아니다. 데이터베이스는 시작한 뒤에도 파일을 읽고 접속을 받기까지 몇 초가 걸린다. 이 원고를 쓸 때도 web이 `Started`가 된 바로 그 순간 보낸 요청은 아무 응답도 받지 못했다. 그 사이 web이 Redis에 접속하면 실패한다.

**헬스체크**(healthcheck)는 컨테이너 안에서 정해진 명령을 주기적으로 실행해 “준비됐는가”를 판단한다. 명령이 0으로 끝나면 성공이다. 6-2절 redis 서비스의 healthcheck는 5초마다 `redis-cli ping`을 실행한다.

| 키 | 뜻 |
|---|---|
| `test` | 실행할 명령. 목록의 첫 칸이 `CMD`면 셸 없이 바로, `CMD-SHELL`이면 `/bin/sh`로 실행한다. 문자열 하나로 쓰면 `CMD-SHELL`과 같다 |
| `interval` | 검사 간격 |
| `timeout` | 한 번의 검사가 이 시간을 넘으면 실패로 본다 |
| `retries` | 이만큼 연달아 실패하면 `unhealthy` |
| `start_period` | 시작 직후 이 시간 동안의 실패는 셈하지 않는다. 느리게 뜨는 앱에 준다 |

상태는 `health: starting` → `healthy` 또는 `unhealthy`로 바뀐다. 검사 명령은 **컨테이너 안에** 있어야 한다. `python:3.12-slim`에는 curl이 없어서 web의 검사는 파이썬의 urllib로 썼다.

그다음 web의 `depends_on`에 `redis: condition: service_healthy`처럼 조건을 단다(6-2절의 web 블록).

| condition | Compose가 web을 띄우기 전에 기다리는 것 |
|---|---|
| `service_started`(서비스 이름만 적은 짧은 문법과 같다) | redis 컨테이너가 시작되기만 하면 된다 |
| `service_healthy` | redis의 healthcheck가 healthy가 될 때까지 |
| `service_completed_successfully` | redis가 끝까지 실행되고 성공(0)으로 끝날 때까지. 데이터베이스 준비 작업 같은 일회성 서비스에 쓴다 |

검사가 끝내 성공하지 못하면 어떻게 될까. 일부러 redis의 검사를 없는 포트(`redis-cli -p 6390 ping`)로 바꾸고 띄워 보았다.

~~~bash
docker compose up -d
~~~

~~~output
 Container visits-redis-1 Error dependency redis failed to start
 Container visits-web-1 not started: condition "service_healthy" of service "redis" not met 
dependency failed to start: container visits-redis-1 is unhealthy
~~~

(앞의 Creating·Started 줄은 줄였다.) 5초 간격으로 5번 실패하는 데 약 25초가 걸렸고, web은 `Created` 상태로 남았다. 이럴 때는 `docker compose ps -a`로 어느 서비스가 `unhealthy`인지 보고 그 서비스의 `logs`를 읽는다. 확인한 뒤 검사 명령을 되돌린다.

`docker compose up -d --wait`는 서비스들이 running이나 healthy가 될 때까지 기다렸다가 끝난다. 스크립트에서 띄우자마자 요청을 보내야 할 때 쓴다.

~~~bash
docker compose up -d --wait
~~~

`depends_on`은 시작할 때의 순서만 정한다. 실행 중에 Redis가 다시 시작되면 web은 그 사이 요청에서 실패할 수 있다. 실제 앱은 접속이 실패하면 잠시 뒤 다시 시도하도록 만든다. 이 예제 앱은 요청마다 새로 접속하므로 Redis가 돌아오면 다음 요청부터 다시 된다.

::quiz{id="ch06-i08"}

::quiz{id="ch06-i09"}

## 6-6. restart 정책

`restart`에는 **재시작 정책**(restart policy)을 적는다. 컨테이너의 프로세스가 끝났을 때 Docker가 다시 켤지 정하는 규칙이다.

| 값 | 동작 |
|---|---|
| `no` | 기본값. 다시 켜지 않는다 |
| `always` | 컨테이너를 지울 때까지 늘 다시 켠다 |
| `on-failure[:최대횟수]` | 오류 종료 코드(0이 아님)로 끝났을 때만 다시 켠다. 횟수를 정할 수 있다 |
| `unless-stopped` | 종료 코드와 관계없이 다시 켠다. 단 사람이 멈추거나 지운 뒤에는 켜지 않는다 |

앱이 스스로 죽는 상황을 흉내 내 보자. web 컨테이너 안에서 PID 1(파이썬)에 Ctrl+C와 같은 INT 신호를 보내면 파이썬이 `KeyboardInterrupt`로 끝난다.

~~~bash
docker compose exec web sh -c 'kill -INT 1'
docker compose ps --format 'table {{.Service}}\t{{.Status}}'
docker inspect -f '{{.RestartCount}}' visits-web-1
~~~

~~~sample
SERVICE   STATUS
redis     Up 53 seconds (healthy)
web       Up 2 seconds (health: starting)
1
~~~

web이 2초 전에 다시 켜졌고 재시작 횟수가 1이 되었다. 이번에는 사람이 멈춘다.

~~~bash
docker compose stop web
docker compose ps -a --format 'table {{.Service}}\t{{.Status}}'
~~~

~~~sample
SERVICE   STATUS
redis     Up 54 seconds (healthy)
web       Exited (0) Less than a second ago
~~~

`unless-stopped`이므로 사람이 멈춘 web은 다시 켜지 않는다. `docker compose start web`으로 다시 켠다. 이 원고를 쓸 때 `docker compose kill web`으로 강제 종료한 경우도 사람이 멈춘 것으로 보아 다시 켜지 않았다. 재시작을 시험할 때는 위처럼 앱이 스스로 끝나게 한다. 또 재시작 정책은 컨테이너가 한 번 제대로 시작한 뒤(10초 이상 돈 뒤)부터 적용된다. 시작하자마자 죽는 컨테이너가 끝없이 다시 켜지는 것을 막으려는 규칙이다.

`always`와 `unless-stopped`는 Docker 데몬이 다시 시작될 때(컴퓨터를 다시 켤 때 등) 차이가 난다. `always`는 사람이 멈춰 둔 컨테이너도 다시 켜고, `unless-stopped`는 멈춰 둔 것은 그대로 둔다. 서버에서 상시 도는 서비스에는 보통 `unless-stopped`를 쓴다. 한 번 실행하고 끝나는 작업에는 `no`나 `on-failure`를 쓴다. 이 원고를 쓴 환경에서는 데몬을 다시 시작해 보지 않았다. 이 부분은 공식 문서와 대조했다.

::quiz{id="ch06-i10"}

## 6-7. AI 과목 50장의 compose.yaml 다시 읽기

[AI 과목 50장](/ai/ch50/) 50-8절의 compose.yaml을 이 장의 눈으로 다시 읽어 보자.

~~~compose
services:
  api:
    build: .
    ports:
      - "127.0.0.1:8000:8000"
    environment:
      RAG_ADMIN_KEY: ${RAG_ADMIN_KEY:?set RAG_ADMIN_KEY first}
    volumes:
      - rag-data:/data
    restart: unless-stopped
volumes:
  rag-data:
~~~

| 줄 | 이 장에서 배운 뜻 |
|---|---|
| `api:` | 서비스가 하나다. 그래서 depends_on이 없다 |
| `build: .` | 폴더의 Dockerfile로 이미지를 만든다. 코드를 고치면 `up -d --build` |
| `"127.0.0.1:8000:8000"` | 이 컴퓨터에서만 8000번으로 접속한다 |
| `${RAG_ADMIN_KEY:?…}` | 셸의 값을 가져오는 변수 치환이다. 값이 없으면 시작하지 않는다(→7장) |
| `rag-data:/data` | 색인 파일을 이름 있는 볼륨에 둔다. `down`해도 남고 `down -v`하면 사라진다 |
| `restart: unless-stopped` | 서버가 죽으면 다시 켜고, 사람이 멈추면 그대로 둔다 |

50장에 데이터베이스(pgvector)를 더한다면 db 서비스에 `pg_isready`로 검사하는 healthcheck를 두고, api에 `depends_on: db: condition: service_healthy`를 단다. 비밀번호를 어디에 둘지는 7장에서 다룬다(→7장).

## 6-8. 자주 나는 문제

| 증상(실제 오류 문구) | 원인 | 해결 |
|---|---|---|
| `no configuration file provided: not found` | compose.yaml이 없는 폴더에서 실행했다 | `cd`로 compose.yaml이 있는 폴더로 가거나 `-f 경로`를 준다 |
| `Bind for 127.0.0.1:8080 failed: port is already allocated` | 다른 컨테이너(다른 프로젝트 포함)가 그 포트를 쓰고 있다 | `docker ps`로 찾아 내리거나 `ports`의 호스트 쪽 번호를 바꾼다 |
| `dependency failed to start: container visits-redis-1 is unhealthy` | 의존하는 서비스의 healthcheck가 계속 실패했다 | `docker compose logs redis`, 검사 명령이 컨테이너 안에 있는지 확인 |
| 코드를 고쳤는데 그대로다 | 예전 이미지로 띄웠다 | `docker compose up -d --build` |
| `down` 뒤 데이터가 사라졌다 | `down -v`를 썼거나 볼륨 없이 컨테이너 안에 저장했다 | 데이터 폴더를 이름 있는 볼륨에 둔다. `-v`는 연습 때만 |
| `down`이 서비스마다 10초씩 걸리고 `Exited (137)`이 남는다 | PID 1 앱이 TERM 신호를 처리하지 않아 10초 뒤 강제 종료됐다 | 앱에서 TERM을 처리하거나 서비스에 `init: true`를 준다. init 프로세스가 신호를 앱에 전해 준다 |

같은 compose.yaml을 `-p` 없이 다른 폴더 이름으로 복사해 띄우면 프로젝트가 하나 더 생긴다. 이 원고를 쓸 때 `docker compose -p visits-copy up -d`로 두 번째 프로젝트를 띄우자 redis는 떴지만 web은 위의 `port is already allocated`로 실패했다. 다 쓴 프로젝트는 `docker compose ls`로 확인하고 내린다.

## 6-9. 공식 문서와 참고 자료

- Docker Docs, How Compose works(애플리케이션 모델): <https://docs.docker.com/compose/intro/compose-application-model/>
- Docker Docs, Compose file reference: <https://docs.docker.com/reference/compose-file/>
- Docker Docs, Services(restart 정책): <https://docs.docker.com/reference/compose-file/services/>
- Docker Docs, Workload specification(healthcheck, depends_on, ports): <https://docs.docker.com/reference/compose-file/workload-spec/>
- Docker Docs, Container specification(environment, volumes, init, stop_grace_period): <https://docs.docker.com/reference/compose-file/container-spec/>
- Docker Docs, Version and name: <https://docs.docker.com/reference/compose-file/version-and-name/>
- Docker Docs, Start containers automatically(재시작 정책 세부 규칙): <https://docs.docker.com/engine/containers/start-containers-automatically/>
- Docker Docs, Control startup and shutdown order: <https://docs.docker.com/compose/how-tos/startup-order/>
- Docker Docs, Networking in Compose: <https://docs.docker.com/compose/how-tos/networking/>
- Docker Docs, Pre-defined environment variables(COMPOSE_PROJECT_NAME): <https://docs.docker.com/compose/how-tos/environment-variables/envvars/>
- Docker Docs, docker compose up: <https://docs.docker.com/reference/cli/docker/compose/up/>
- Docker Docs, docker compose down: <https://docs.docker.com/reference/cli/docker/compose/down/>
- Redis Docs, Redis serialization protocol specification: <https://redis.io/docs/latest/develop/reference/protocol-spec/>
- Redis Docs, Redis persistence: <https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/>
