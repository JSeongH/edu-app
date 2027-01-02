---
title: 동기 통신과 API 설계
description: 로컬 서버 셋을 잇는 호출 사슬로 지연이 더해지고 가용성이 곱해지는 것을 재고, 메서드의 안전성과 멱등성, 상태 코드와 오류 형식, 자원과 커서 페이지 나누기, 계약의 역호환성과 버전 관리를 책방 주문 API에 적용한다.
chapter: 10
order: 10
minutes:
  read: 50
  practice: 50
prerequisites: [9]
objectives:
  - {text: "동기 요청-응답이 부르는 쪽과 불리는 쪽을 시간으로 묶는 것을 로컬 서버로 관찰하고 설명한다", check: quiz}
  - {text: "호출 사슬에서 지연이 더해지고 느린 호출을 만날 확률이 커지는 것을 계산한다", check: quiz}
  - {text: "가용성을 정의하고, 장애가 독립이라는 가정 아래 직렬 사슬의 가용성을 곱으로 계산한다", check: quiz}
  - {text: "메서드의 안전성과 멱등성으로 응답을 잃었을 때 다시 보내도 되는 요청을 가린다", check: quiz}
  - {text: "상황에 맞는 상태 코드를 고르고 오류를 문제 상세 형식으로 돌려준다", check: quiz}
  - {text: "자원 중심으로 경로를 설계하고, 목록을 커서로 나눈다", check: quiz}
  - {text: "계약 변경이 역호환인지 판정하고 다음 버전 번호를 정한다", check: quiz}
  - {text: "API의 모양과 호출 구조를 정한 결정을 ADR로 적는다", check: quiz}
  - {text: "실습 노트북 10을 끝낸다", check: notebook}
---

**주문 한 건이 서비스 셋을 차례로 거친다면, 주문 API는 세 서비스 가운데 가장 약한 것보다 튼튼할 수 있을까?** [9장](/arch/ch09/)까지 책방 서비스의 모듈은 한 프로세스 안에서 함수로 서로를 불렀다. 모듈을 따로 띄운 서비스로 나누면 그 함수 호출이 네트워크 너머의 요청과 응답이 된다. 부른 쪽은 답이 올 때까지 기다리고, 불린 쪽이 멈추면 부른 쪽도 실패한다. 이 장은 먼저 그 대가를 숫자로 잰다. 로컬 서버 셋을 사슬로 잇고, 지연이 더해지고 가용성이 곱해지는 것을 본다. 이어서 바깥에 여는 주문 API의 모양을 정한다. 어떤 요청을 다시 보내도 되는지, 어떤 상태 코드를 돌려줄지, 목록을 어떻게 나눌지, 나중에 API를 바꿀 때 무엇이 기존 클라이언트를 깨뜨리는지다. HTTP 메시지의 문법(요청 줄, 머리, 빈 줄, 본문)은 [네트워크 보안 4장](/netsec/ch04/)의 4-5절, 쿠키와 세션은 4-6절에서 봤으므로 다시 설명하지 않는다. 읽기 50분, 실습 50분을 잡는다.

![클라이언트가 ordering을 부르고 ordering이 payment와 inventory를 차례로 부르는 실선 화살표 그림이며, 아래 띠 셋에 지연의 합 110ms, 가용성의 곱 99.70%, 느린 호출을 만날 확률 11.5%를 적었다](/figures/arch/ch10_call_chain.svg)

**그림 설명.** 이 장의 호출 사슬이다. 클라이언트가 ordering(주문 API)을 부르고, ordering이 payment를 부른 뒤 답을 받아 inventory를 부른다(①, ②). 4장 표기대로 서비스는 [컨테이너: Python HTTP 서비스], 클라이언트는 회색 바깥 시스템이고, 실선 화살표는 동기 관계로 이름과 [HTTP/JSON]을 달았다. 부른 쪽이 응답을 기다린다. 서비스마다 일하는 시간(20ms, 60ms, 30ms)과 월 가용성 99.9%는 가정값이다. 첫 띠는 지연의 합 110ms다(10-3절). 둘째 띠는 가용성의 곱 99.70%이고, 30일 허용 중단이 43.2분에서 129.5분으로 늘어난다(10-4절). 이 곱은 장애가 서로 독립일 때만 맞는다. 셋째 띠는 서비스마다 4%인 느린 호출을 사슬이 한 번 이상 만날 확률 11.5%다(10-3절). 맨 아래 빨간 줄은 inventory 하나가 멈추면 실패가 ordering을 거쳐 클라이언트까지 전해지는 것을 보여 준다(10-4절).

## 10-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 동기 요청-응답이 부르는 쪽과 불리는 쪽을 시간으로 묶는 것을 로컬 서버로 관찰하고 설명한다 | 불리는 서버를 닫은 뒤 같은 호출이 어떻게 실패하는지 말한다 |
| 호출 사슬에서 지연이 더해지고 느린 호출을 만날 확률이 커지는 것을 계산한다 | 서비스마다 4%가 느릴 때 세 단계 사슬의 확률 11.5%를 계산한다 |
| 가용성을 정의하고, 장애가 독립이라는 가정 아래 직렬 사슬의 가용성을 곱으로 계산한다 | 99.9% 셋의 사슬이 30일에 허용하는 중단 129.5분을 구하고, 가정이 깨지는 경우를 든다 |
| 메서드의 안전성과 멱등성으로 응답을 잃었을 때 다시 보내도 되는 요청을 가린다 | 같은 PUT·POST·DELETE를 세 번 보낸 뒤의 상태를 예측한다 |
| 상황에 맞는 상태 코드를 고르고 오류를 문제 상세 형식으로 돌려준다 | 재고 부족과 수량 0을 서로 다른 코드로 나누고 근거를 말한다 |
| 자원 중심으로 경로를 설계하고, 목록을 커서로 나눈다 | 새 주문이 끼어든 뒤 오프셋 방식이 겹쳐 주는 항목을 찾는다 |
| 계약 변경이 역호환인지 판정하고 다음 버전 번호를 정한다 | 필드 추가·삭제·이름 바꾸기를 판정기로 가른다 |
| API의 모양과 호출 구조를 정한 결정을 ADR로 적는다 | ADR-0008을 4장 `check_adr`에 넣어 `[]`를 얻는다 |
| 실습 노트북 10을 끝낸다 | 모든 점검 셀이 `통과`를 출력한다 |

## 10-2. 요청-응답과 그 결합

**동기 통신**(synchronous communication)은 부른 쪽이 응답을 받을 때까지 기다리는 통신이다. 요청 하나를 보내고 응답 하나를 받는 방식을 **요청-응답**(request-response)이라고 한다. 함수 호출도 요청-응답이다. 다른 점은 네트워크다. [컴퓨터 공학 23장](/cs/ch23/)의 23-2절에서 본 대로, 네트워크 너머의 상대는 느리거나 멈출 수 있고 부른 쪽은 그 이유를 모른다. 그러면 불리는 서버를 닫은 뒤 같은 주소를 부르면 어떻게 될까? 먼저 예측해 보자.

이 장부터 로컬 서버가 나온다. 서버는 `http.server`로 `127.0.0.1`의 빈 포트에 띄우고, 같은 프로세스에서 요청한다. 실행마다 같은 출력을 내고 프로세스가 멈추지 않도록 다섯 가지를 지킨다. 서버 스레드는 `daemon=True`로 띄우고, 끝날 때 `finally`에서 `shutdown()`과 `server_close()`를 부른다. 요청은 `ProxyHandler({})`로 만든 오프너로 보낸다. Python 문서대로 빈 딕셔너리를 주면 환경 변수의 프록시 설정을 읽지 않는다. 요청마다 stderr에 시각을 쓰는 `log_message`를 덮어쓰고, 포트 번호는 출력하지 않는다. Python 문서는 `http.server`를 운영 환경에 권하지 않으므로 실험용으로만 쓴다.

```python
import json, threading, time, urllib.error, urllib.request
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # 프록시를 거치지 않는다

def call(url, timeout=2):
    """GET을 보내 (상태 코드, JSON 본문)을 돌려준다. 4xx·5xx도 예외 대신 값으로 돌려준다."""
    try:
        with OPENER.open(url, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read()
        e.close()
        return e.code, json.loads(body)

def make_handler(name, delay, downstream, state):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            time.sleep(delay)                       # 이 서비스가 일하는 시간(가정)
            if state.get("down"):
                status, body = 503, {"title": f"{name} 응답 불가"}
            else:
                status, body = 200, {"path": [name]}
                for url in downstream:              # 아래 서비스를 차례로 부르고 답을 기다린다
                    try:
                        code, got = call(url)
                    except (urllib.error.URLError, TimeoutError):   # 연결 실패나 시간 초과도 503으로 알린다
                        code, got = None, {"title": "응답 없음"}
                    if code != 200:
                        status, body = 503, {"title": f"{name}: 아래 서비스 실패", "cause": got["title"]}
                        break
                    body["path"] += got["path"]
            data = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format, *args):       # 시각이 붙은 로그를 stderr에 쓰지 않는다
            pass
    return Handler

@contextmanager
def chain(specs):
    """specs = [(이름, 지연 초), ...]. 맨 앞 서비스가 나머지를 순서대로 부른다. (맨 앞 주소, 상태표)를 내준다."""
    servers, states = [], {}
    def start(name, delay, downstream):
        states[name] = {}
        srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(name, delay, downstream, states[name]))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}/"
    try:
        below = [start(name, delay, []) for name, delay in specs[1:]]   # 불리는 쪽을 먼저 띄워 주소를 안다
        yield start(*specs[0], below), states
    finally:
        for srv in servers:
            srv.shutdown()
            srv.server_close()

with chain([("inventory", 0)]) as (url, states):
    print(call(url))
    states["inventory"]["down"] = True
    print(call(url))
try:
    call(url)
except urllib.error.URLError as e:
    print("연결 실패:", type(e).__name__)
```

```output
(200, {'path': ['inventory']})
(503, {'title': 'inventory 응답 불가'})
연결 실패: URLError
```

`chain`은 서비스 이름과 일하는 시간의 목록을 받아 서버를 띄우고, 맨 앞 서비스가 나머지를 순서대로 부르게 한다. 지금은 inventory 하나뿐이다. 첫 줄은 정상 응답이다. 둘째 줄은 서버가 살아 있지만 일을 못 한다고 답한 경우로, 503과 이유가 온다. 셋째 줄은 `with`를 나와 서버를 닫은 뒤다. 연결할 상대가 없어 응답이 아예 없고, `urllib`은 `URLError`를 낸다. 부른 쪽은 503처럼 이유를 적은 답을 받을 수도 있고, 아무 답도 못 받을 수도 있다.

규칙으로 정리한다. 동기 호출은 두 쪽을 시간으로 묶는다. 이것을 **시간 결합**(temporal coupling)이라고 부른다. 부른 쪽이 일을 마치려면 그 순간 불린 쪽이 살아 있고 제때 답해야 한다. [5장](/arch/ch05/)의 결합도는 연결이 두 모듈을 얼마나 강하게 묶는지였고, 강할수록 한쪽을 바꿀 때 다른 쪽도 바뀌어야 할 가능성이 컸다. 시간 결합은 한쪽이 멈출 때 다른 쪽도 멈추는 정도다. 그래서 처리기는 아래 서비스에 연결하지 못하거나 시간이 넘은 경우도 잡아 503으로 알린다. 잡지 않으면 처리기가 죽어 stderr에 트레이스백이 남는다.

| 동기 요청-응답 | 내용 |
|---|---|
| 얻는 것 | 결과를 바로 안다(결제가 승인됐는지 그 자리에서 사용자에게 보여 준다). 흐름을 코드 순서대로 읽을 수 있다 |
| 포기하는 것 | 불린 쪽이 느리면 부른 쪽도 느리고, 멈추면 함께 실패한다 |
| 쓰지 않는 편이 나은 경우 | 결과를 바로 알 필요가 없는 일(배송 알림 보내기)이나 오래 걸리는 일. 메시지로 맡기는 비동기 메시징(→11장)이 맞다 |

::quiz{id="ch10-i01"}

## 10-3. 호출 사슬의 지연

이제 서버 셋을 잇는다. 요청 하나를 마치려고 여러 서비스를 동기 호출로 차례차례 거치는 것을 **호출 사슬**(call chain)이라고 한다. 책방 서비스의 모듈을 서비스로 나눴다고 가정한다. ordering이 payment를 부르고, 답을 받은 뒤 inventory를 부른다(1장 `place_order`의 결제 → 재고 순서, 5장 ADR-0003의 방향). 일하는 시간은 20ms, 60ms, 30ms로 가정한다. 클라이언트가 기다리는 시간은 얼마일까? 먼저 예측해 보자. 가장 느린 60ms일까, 합인 110ms일까?

```python
SPECS = [("ordering", 0.020), ("payment", 0.060), ("inventory", 0.030)]
with chain(SPECS) as (url, states):
    spent = []
    for _ in range(20):
        start = time.perf_counter()
        status, body = call(url)
        spent.append((time.perf_counter() - start) * 1000)
print(status, body)
print("20번 평균", round(sum(spent) / len(spent), 1), "ms, 가장 느린 것", round(max(spent), 1), "ms")
print("일하는 시간의 합", round(sum(d for _, d in SPECS) * 1000), "ms")
```

```sample
200 {'path': ['ordering', 'payment', 'inventory']}
20번 평균 116.3 ms, 가장 느린 것 117.2 ms
일하는 시간의 합 110 ms
```

첫 줄의 `path`는 요청이 지나간 서비스 순서다. 시간은 실행하는 컴퓨터마다 다르다. 작성 환경에서는 평균이 합 110ms보다 조금 컸다. 차이는 연결을 맺고 JSON을 주고받는 데 든 시간이다. 클라이언트는 ordering을, ordering은 두 서비스의 답을 차례로 기다리므로 지연이 더해진다. 가장 느린 서비스 하나가 아니라 모두의 합이다.

평균만 더해지는 것이 아니다. 실제 서비스는 대부분 빠르다가 가끔 크게 느려진다. 그런 느린 호출이 사슬에서는 얼마나 자주 나타날까? 실제 서버로 1만 번을 재면 오래 걸리므로, 시드를 고정한 시뮬레이션으로 본다. 서비스마다 평소에는 기준 시간의 0.8~1.2배, 4%의 확률로 10배가 걸린다고 가정한다. p50·p95는 [2장](/arch/ch02/)의 최근접 순위 방식으로 계산한다.

```python
import random

def pct(values, p):
    """최근접 순위 방식(2장 2-6절). p는 1~100의 정수."""
    v = sorted(values)
    return v[(p * len(v) + 99) // 100 - 1]

def latency(rng, base):
    """평소에는 base의 0.8~1.2배, 4%의 확률로 base의 10배가 걸린다고 가정한다."""
    if rng.random() < 0.04:
        return base * 10
    return base * rng.uniform(0.8, 1.2)

rng = random.Random(10)
BASES = {"ordering": 20, "payment": 60, "inventory": 30}
each = {name: [] for name in BASES}
total, any_slow = [], 0
for _ in range(10_000):
    parts = {name: latency(rng, base) for name, base in BASES.items()}
    for name, ms in parts.items():
        each[name].append(ms)
    total.append(sum(parts.values()))
    any_slow += any(parts[n] > BASES[n] * 2 for n in BASES)
for name, values in each.items():
    print(f"{name:9} p50 {pct(values, 50):5.0f}  p95 {pct(values, 95):5.0f}")
print(f"{'chain':9} p50 {pct(total, 50):5.0f}  p95 {pct(total, 95):5.0f}")
print("느린 호출을 하나라도 만난 비율", any_slow / 10_000, "이론값", round(1 - 0.96 ** 3, 4))
```

```output
ordering  p50    20  p95    24
payment   p50    60  p95    72
inventory p50    30  p95    36
chain     p50   111  p95   385
느린 호출을 하나라도 만난 비율 0.1109 이론값 0.1153
```

서비스 하나하나의 p95는 기준 시간의 1.2배쯤이다. 느린 호출 4%가 p95 바깥에 있기 때문이다. 세 p95를 더하면 132ms다. 그런데 사슬 전체의 p95는 385ms다. 요청 하나가 세 서비스를 모두 지나므로, 셋 중 하나라도 느리면 그 요청은 느리다. 느리지 않을 확률이 서비스마다 0.96이고 셋이 서로 독립이면, 하나 이상 느릴 확률은 $1 - 0.96^3 = 0.1153$이다. 11.5%는 5%보다 크므로 사슬의 p95는 느린 요청 쪽에 떨어진다. 시뮬레이션 값 0.1109는 이론값과 가깝다.

규칙으로 정리한다. 사슬의 지연은 각 단계 지연의 합이고, 느린 호출을 만날 확률은 단계가 늘수록 커진다. 그래서 서비스마다 p95 목표를 지켜도 사슬 전체의 p95는 목표를 넘을 수 있다. 2장의 검색 목표(p95 300ms 이하) 같은 지연 목표를 여러 서비스를 거치는 요청에 적용할 때는 단계별 목표를 따로 나눠 정해야 한다. 느린 호출이 대기열에서 왜 생기고 어떻게 줄이는지는 꼬리 지연(→13장)에서 다룬다.

::quiz{id="ch10-i02"}

## 10-4. 가용성과 직렬 사슬의 곱

2장과 3장은 가용성을 "한 달 중 정상 응답한 시간의 비율"로 잠정해 썼다. 이 장에서 정의를 정한다. **가용성**(availability)은 정해 둔 측정 구간 가운데 서비스가 정상으로 응답한 시간의 비율이다. 이 과목은 측정 구간을 한 달(30일)로 두고, 2장 시나리오대로 계획된 점검 시간도 중단으로 센다. 책방의 주문 가용성에서 정상 응답은 5xx가 아닌 응답이다. 4xx로 고칠 것을 알리는 것은 정상이고, 5xx와 응답 없음은 중단으로 센다. 이 정의는 2장이 적어야 한다고 한 곳, 곧 시나리오의 응답 측정 칸에 적는다. 요청 수로 세는 방식(성공한 요청의 비율)도 있다. 그 방식은 서비스 수준 지표(→18장)에서 다룬다.

앞 절의 사슬에서 inventory 하나가 멈추면 클라이언트는 무엇을 받을까? 예측해 보자.

```python
with chain(SPECS) as (url, states):
    states["inventory"]["down"] = True
    print(call(url))
```

```output
(503, {'title': 'ordering: 아래 서비스 실패', 'cause': 'inventory 응답 불가'})
```

ordering과 payment는 멀쩡하지만 주문은 실패한다. 사슬은 모든 단계가 정상일 때만 정상이다. 한 달 중 어느 순간이든 서비스 i가 정상일 확률이 $A_i$이고 서비스끼리 장애가 서로 독립이면, 사슬이 정상일 확률은 곱 $A_1 \times A_2 \times \cdots \times A_n$이다. 여기서 $A_i$는 아래 서비스 탓이 아닌, 그 서비스 자체의 가용성이다. 아래 서비스 탓인 503까지 넣어 재면 같은 장애를 두 번 센다. 독립이란 한 서비스가 멈췄다는 사실이 다른 서비스가 멈출 확률을 바꾸지 않는다는 뜻이다. 셋 이상이면 어느 서비스들이 멈췄다는 사실도 나머지가 멈출 확률을 바꾸지 않아야 한다.

```python
import math

def serial(*availabilities):
    """직렬 사슬의 가용성. 장애가 서로 독립이라는 가정에서만 맞다."""
    return math.prod(availabilities)

MONTH = 30 * 24 * 60
a = serial(0.999, 0.999, 0.999)
print("사슬 가용성", round(a, 6), "허용 중단", round(MONTH * (1 - a), 1), "분")
for n in (1, 3, 5, 10):
    print(n, "단계:", f"{serial(*[0.999] * n):.4%}", f"{serial(*[0.9999] * n):.4%}")
```

```output
사슬 가용성 0.997003 허용 중단 129.5 분
1 단계: 99.9000% 99.9900%
3 단계: 99.7003% 99.9700%
5 단계: 99.5010% 99.9500%
10 단계: 99.0045% 99.9000%
```

세 서비스가 모두 주문 API의 목표인 99.9%를 지켜도 사슬은 99.70%다. 30일에 허용되는 중단은 서비스 하나일 때 43.2분(2-7절)에서 129.5분으로 세 배쯤 늘어난다. 마지막 열은 서비스마다 99.99%일 때다. 10단계 사슬이 99.9%를 지키려면 단계마다 99.99%가 필요하다.

독립 가정이 깨지면 어떻게 될까? 30일을 1분씩 나눠, 분마다 각 서비스가 0.1%의 확률로 멈춘다고 가정하고 시뮬레이션한다. 한 번은 서비스가 따로 멈추고, 한 번은 같은 기계나 같은 데이터베이스를 써서 셋이 한꺼번에 멈춘다.

```python
def simulate(p_down, n=3, shared=False, seed=7):
    """30일을 1분씩 나눠 분마다 서비스가 멈췄는지 뽑는다. shared면 셋이 한꺼번에 멈춘다."""
    rng = random.Random(seed)
    minutes = [[rng.random() < p_down] * n if shared else [rng.random() < p_down for _ in range(n)]
               for _ in range(MONTH)]
    each = [sum(not m[i] for m in minutes) / MONTH for i in range(n)]
    chain_up = sum(not any(m) for m in minutes) / MONTH
    return [round(a, 4) for a in each], round(chain_up, 4), round(math.prod(each), 4)

print("독립:", simulate(0.001))
print("공통:", simulate(0.001, shared=True))
```

```output
독립: ([0.9989, 0.9989, 0.999], 0.9968, 0.9968)
공통: ([0.9989, 0.9989, 0.9989], 0.9989, 0.9967)
```

튜플은 차례로 서비스별 가용성, 잰 사슬 가용성, 서비스별 값을 곱한 값이다. 독립일 때는 잰 값과 곱이 같다. 한꺼번에 멈출 때는 사슬 가용성이 서비스 하나와 같은 0.9989이고, 곱 0.9967보다 높다. 멈추는 시간이 겹치기 때문이다. 장애가 늘 겹치면 사슬은 가장 약한 서비스와 같다. 반대로 전혀 겹치지 않으면 사슬 가용성은 $1 - \sum(1 - A_i)$로 곱보다 조금 낮다(99.9% 셋이면 0.997, 곱은 0.997003). 가용성이 높을 때 두 값은 거의 같으므로, 곱은 독립이거나 겹침이 없을 때의 어림으로 쓸 수 있다. 규칙으로 정리한다. 직렬 사슬의 가용성은 장애가 서로 독립일 때 각 가용성의 곱이다. 곱은 단계가 늘수록 작아지므로, 모듈을 네트워크 너머의 서비스로 나누는 일은 가용성 목표를 더 어렵게 만든다. 같은 장애 원인을 나눠 쓰면 곱이 맞지 않는다. 장애 원인이 겹치는 것은 직렬 사슬에서는 곱보다 나은 결과를 내지만, 같은 서버를 여러 대 두는 중복 구성(→17장)에서는 거꾸로 해가 된다.

::quiz{id="ch10-i03"}
::quiz{id="ch10-i04"}

## 10-5. 메서드의 안전성과 멱등성

10-2절에서 부른 쪽이 아무 답도 못 받는 경우를 봤다. 요청이 서버에 닿기 전에 사라졌는지, 처리된 뒤 답만 사라졌는지 부른 쪽은 모른다. 그러면 같은 요청을 다시 보내도 될까? 답은 메서드가 약속하는 성질에 달려 있다.

MDN은 서버의 상태를 바꾸지 않는, 곧 읽기만 하는 메서드를 **안전한 메서드**(safe method)라고 설명하고, GET, HEAD, OPTIONS를 예로 든다. 서버가 요청을 기록하거나 통계를 내는 것은 상관없다. 클라이언트가 상태 변경을 요청하지 않는다는 뜻이다. 한 번 보낸 것과 똑같은 요청을 여러 번 보낸 것의 의도한 효과가 같으면 **멱등 메서드**(idempotent method)다. 멱등의 일반 정의는 [컴퓨터 공학 23장](/cs/ch23/)의 23-2절에 있다. MDN의 메서드 표에서 다섯을 옮기면 다음과 같다(HEAD와 OPTIONS는 GET처럼 안전하고 멱등이다).

| 메서드 | 안전 | 멱등 | 책방의 예 |
|---|---|---|---|
| GET | 예 | 예 | 책 검색, 주문 조회 |
| PUT | 아니요 | 예 | 장바구니의 한 책 수량을 2로 정하기 |
| DELETE | 아니요 | 예 | 장바구니에서 한 책 빼기 |
| POST | 아니요 | 아니요 | 주문 만들기 |
| PATCH | 아니요 | 아니요 | 주문 배송지 일부 고치기 |

안전한 메서드는 모두 멱등이지만, 멱등인 메서드가 모두 안전하지는 않다. PUT과 DELETE가 그 예다. 응답을 잃어 같은 요청을 세 번 보냈다고 하자. 각 메서드 뒤의 상태를 예측해 보자. 메모리 위의 작은 API로 확인한다.

```python
CARTS, ORDERS = {}, []

def handle(method, path, body=None):
    """메모리 위의 작은 API. 상태 코드만 돌려준다."""
    parts = path.strip("/").split("/")
    if parts[0] == "carts" and method == "PUT":        # /carts/{user}/items/{book_id}
        CARTS.setdefault(parts[1], {})[parts[3]] = body["qty"]
        return 200
    if parts[0] == "carts" and method == "DELETE":
        return 204 if CARTS.get(parts[1], {}).pop(parts[3], None) is not None else 404
    if parts == ["orders"] and method == "POST":
        ORDERS.append(dict(body, order_id=f"o{len(ORDERS) + 1:03d}"))
        return 201
    return 405

print("PUT   ", [handle("PUT", "/carts/kim/items/b1", {"qty": 2}) for _ in range(3)], CARTS)
print("POST  ", [handle("POST", "/orders", {"user": "kim"}) for _ in range(3)], len(ORDERS), "건")
print("DELETE", [handle("DELETE", "/carts/kim/items/b1") for _ in range(3)], CARTS)
```

```output
PUT    [200, 200, 200] {'kim': {'b1': 2}}
POST   [201, 201, 201] 3 건
DELETE [204, 404, 404] {'kim': {}}
```

PUT은 "수량을 2로 정한다"는 요청이라 몇 번 보내도 수량은 2다. "수량을 하나 늘린다"를 PUT으로 만들면 이 약속이 깨진다. POST는 보낼 때마다 주문이 하나씩 생겨 세 건이 되었다. 책방의 "주문 중복 0건" 목표를 어긴다. DELETE는 응답 코드가 204에서 404로 바뀌었지만 서버 상태는 같다. MDN도 DELETE의 응답은 달라질 수 있어도 멱등이라고 적는다. 멱등은 응답이 아니라 서버 상태에 대한 약속이다.

규칙으로 정리한다. 응답을 잃었을 때 그대로 다시 보내도 되는 요청은 멱등 메서드의 요청이다. POST 같은 요청을 중복 없이 다시 보내려면 요청마다 고유 번호를 붙여 서버가 중복을 거르게 해야 한다. 그 방법은 멱등 키(→16장)에서 다룬다. 메서드의 약속은 서버 코드가 지켜야 한다. GET 처리기가 상태를 바꾸면 메서드 이름만으로는 아무것도 보장되지 않는다.

::quiz{id="ch10-i05"}

## 10-6. 상태 코드와 오류 형식

상태 코드는 클라이언트가 다음에 할 일을 정하게 해 준다. 첫 자리로 다섯 갈래가 나뉜다. 1xx 정보, 2xx 성공, 3xx 다른 곳으로 안내, 4xx 클라이언트 오류, 5xx 서버 오류다. 책방 주문 API에서 흔한 상황을 코드에 대 보자. 재고가 모자란 주문과 수량이 0인 주문은 같은 코드일까? 먼저 예측해 보자.

| 상황 | 코드 | MDN의 설명(요약) | 클라이언트가 할 일 |
|---|---|---|---|
| 주문을 만들었다 | 201 | 요청이 성공해 새 자원이 생겼다. 보통 POST 뒤에 보낸다 | 성공 |
| 장바구니 항목을 지웠다 | 204 | 보낼 본문이 없다 | 성공 |
| 본문이 JSON이 아니다 | 400 | 문법이 틀린 요청처럼 클라이언트 오류로 보인다 | 요청을 고친다 |
| `GET /v1/books/b99`처럼 경로가 가리키는 책이 없다 | 404 | 요청한 자원을 찾지 못했다 | 요청을 고친다 |
| 주문 본문의 `book_id`가 없는 책이다 | 422 | 형식은 맞지만 뜻에 오류가 있어 따를 수 없다 | 요청을 고친다 |
| 재고가 모자라다 | 409 | 요청이 서버의 지금 상태와 충돌한다 | 수량을 줄이는 등 요청을 바꾼다 |
| 수량이 0이다 | 422 | 형식은 맞지만 뜻에 오류가 있어 따를 수 없다 | 요청을 고친다 |
| 결제 서비스가 응답하지 않는다 | 503 | 서버가 처리할 준비가 안 된 일시적 상태. 가능하면 `Retry-After` 머리로 회복 예상 시간을 알린다 | 나중에 다시 해 본다 |

재고 부족과 수량 0은 다른 코드다. 수량 0은 언제 보내도 틀린 요청이라 422다. 재고 부족은 같은 요청이라도 창고에 책이 있었다면 성공했을 것이다. 서버의 지금 상태와 충돌하므로 409다. 규칙으로 정리한다. 요청 자체가 규칙을 어기면 400이나 422다. 본문을 JSON으로 읽을 수 없으면 400, 읽었지만 값의 형이나 범위가 규칙을 어기면 422다. 경로가 가리키는 자원이 없으면 404이고, 본문이 가리키는 값이 없으면 요청의 뜻이 틀린 것이므로 422다. 서버의 지금 상태 때문에 못 하면 409다. 서버 쪽 사정으로 잠시 못 하면 503이다. 502·504는 프록시나 게이트웨이로 일하는 서버가 쓰는 코드다. ordering은 게이트웨이가 아니라 제 일을 못 하는 응용 서버이므로 503을 쓴다. 4xx는 클라이언트가 요청을 고치거나 바꿔서 보내야 하고, 503처럼 일시적이라고 밝힌 5xx는 같은 요청을 시간을 두고 다시 해 볼 수 있다. 다만 다시 보내도 되는지는 10-5절의 멱등성이 정한다. 상태 코드를 200 하나로 통일하고 본문에 성공 여부를 적으면, 이 구분을 클라이언트마다 본문을 읽어 다시 만들어야 한다.

상태 코드만으로는 무엇이 틀렸는지 다 말하지 못한다. 오류 본문의 형식도 정해 두자. RFC 9457은 HTTP API의 오류를 담는 **문제 상세**(problem details) 형식을 정한다. JSON으로 적을 때 형식 이름은 `application/problem+json`이다. RFC는 필드 다섯을 정의한다. `type`은 문제 종류를 가리키는 URI 참조로 클라이언트가 문제를 가리는 주된 이름이고, 없으면 `about:blank`로 본다. RFC는 가능하면 절대 URI를 쓰라고 권한다. 아래 예는 짧게 보이려고 상대 참조를 썼다. `title`은 문제 종류의 짧은 요약, `status`는 상태 코드, `detail`은 이번 일에 대한 설명, `instance`는 이번 일을 가리키는 URI 참조다. `status`와 `detail`은 있을 때의 뜻을 적는다(3.1절). 문제 종류마다 필드를 더할 수 있고, 클라이언트는 모르는 필드를 무시해야 한다.

```python
def problem(status, type_, title, detail, **extra):
    """RFC 9457 문제 상세. 형식 이름표와 JSON 본문을 돌려준다."""
    body = {"type": type_, "title": title, "status": status, "detail": detail, **extra}
    return "application/problem+json", json.dumps(body, ensure_ascii=False)

ctype, text = problem(409, "/problems/out-of-stock", "재고 부족",
                      "b7은 1권 남았는데 2권을 주문했다.", book_id="b7", available=1)
print(ctype)
print(text)
```

```output
application/problem+json
{"type": "/problems/out-of-stock", "title": "재고 부족", "status": 409, "detail": "b7은 1권 남았는데 2권을 주문했다.", "book_id": "b7", "available": 1}
```

클라이언트는 `type`을 보고 "재고 부족"을 가려 수량을 줄이라고 안내하고, 더한 필드 `available`로 남은 권수를 보여 줄 수 있다. 사람이 읽는 `detail` 문장을 코드가 잘라 읽지 않아도 된다.

::quiz{id="ch10-i06"}
::quiz{id="ch10-i07"}

## 10-7. 자원 설계와 커서 페이지 나누기

API 경로는 무엇을 중심으로 지을까? HTTP는 메서드가 동작을 맡으므로, 경로는 동작의 대상인 **자원**(resource)을 이름으로 가리키게 짓는다. 책방 주문 API의 자원은 다음과 같다. 주 버전 `/v1`은 10-9절에서 설명한다.

| 요청 | 뜻 | 성공 코드 |
|---|---|---|
| `GET /v1/books?q=파이썬` | 책 목록(검색) | 200 |
| `GET /v1/books/b7` | 책 한 권 | 200 |
| `PUT /v1/carts/kim/items/b7` | 장바구니의 b7 수량을 정한다 | 200 |
| `DELETE /v1/carts/kim/items/b7` | 장바구니에서 b7을 뺀다 | 204 |
| `POST /v1/orders` | 주문을 만든다 | 201 |
| `GET /v1/orders/o011` | 주문 하나 | 200 |

이 과목은 모음을 복수 명사(`books`, `orders`)로, 그 안의 하나를 모음 뒤의 id로 적는다. `POST /placeOrder`처럼 경로에 동사를 넣으면 메서드의 약속(10-5절)과 경로가 따로 놀고, 동작마다 경로가 늘어난다. 자원의 경계는 [6장](/arch/ch06/)의 경계 맥락을 따른다. 장바구니는 cart, 주문은 ordering이 주인이다.

주문 목록은 길어진다. 한 번에 다 주지 않고 쪽으로 나누어 준다. 흔한 방법은 둘이다. **오프셋 페이지 나누기**(offset pagination)는 "앞에서 몇 개를 건너뛰고 몇 개"를 준다. **커서 페이지 나누기**(cursor pagination)는 앞 쪽의 마지막 항목을 가리키는 표식, 곧 **커서**(cursor)를 받아 "그다음부터 몇 개"를 준다. 주문 목록은 새 주문이 앞에 오도록 id의 내림차순으로 정렬한다. 사용자가 1쪽을 본 사이 새 주문이 하나 들어오면 2쪽은 어떻게 될까? 먼저 예측해 보자.

```python
import base64

ORDER_IDS = [f"o{i:03d}" for i in range(10, 0, -1)]     # 새 주문이 앞(o010, o009, ...)

def page_by_offset(items, offset, limit):
    return items[offset:offset + limit]

def encode_cursor(last_id):
    return base64.urlsafe_b64encode(json.dumps({"before": last_id}).encode()).decode()

def page_by_cursor(items, cursor, limit):
    """items는 id의 내림차순. cursor가 가리키는 id보다 작은 것부터 limit개를 준다."""
    before = json.loads(base64.urlsafe_b64decode(cursor))["before"] if cursor else None
    rest = [i for i in items if before is None or i < before]
    page = rest[:limit]
    return page, (encode_cursor(page[-1]) if len(rest) > limit else None)

first = page_by_offset(ORDER_IDS, 0, 3)
page, cursor = page_by_cursor(ORDER_IDS, None, 3)
print("1쪽", first, page, cursor)
ORDER_IDS.insert(0, "o011")                              # 1쪽을 본 뒤 새 주문이 들어왔다
print("2쪽 오프셋", page_by_offset(ORDER_IDS, 3, 3))
print("2쪽 커서  ", page_by_cursor(ORDER_IDS, cursor, 3)[0])
```

```output
1쪽 ['o010', 'o009', 'o008'] ['o010', 'o009', 'o008'] eyJiZWZvcmUiOiAibzAwOCJ9
2쪽 오프셋 ['o008', 'o007', 'o006']
2쪽 커서   ['o007', 'o006', 'o005']
```

1쪽은 두 방식이 같다. 새 주문 o011이 앞에 끼자 모든 항목이 한 칸씩 밀렸다. 오프셋 방식의 2쪽은 1쪽에서 본 o008을 다시 준다. 반대로 항목이 지워지면 하나를 건너뛴다. 커서 방식은 "o008보다 작은 것부터"라서 끼어든 주문과 상관없이 o007부터 준다. 커서는 `{"before": "o008"}`을 URL에 넣을 수 있는 Base64로 옮긴 것이다. Python 문서대로 `urlsafe_b64encode`는 `+` 대신 `-`, `/` 대신 `_`를 쓴다. 클라이언트는 커서를 열어 보지 않고 그대로 돌려보내기로 약속한다. 그래서 서버는 나중에 커서 안의 내용을 바꿀 수 있다. Base64는 암호가 아니므로 서버는 받은 커서를 검사하고, 읽을 수 없으면 400으로 답한다. 위의 `page_by_cursor`는 이 검사를 줄였다. 이 모형은 id가 같은 자릿수라 문자열 비교가 순서와 같다고 가정한다.

| 방식 | 얻는 것 | 포기하는 것 | 쓰지 않는 편이 나은 경우 |
|---|---|---|---|
| 오프셋 | 만들기 쉽다. "7쪽으로 바로 가기"가 된다 | 읽는 사이 항목이 더해지거나 지워지면 겹치거나 빠진다 | 새 항목이 계속 쌓이는 목록(주문, 알림) |
| 커서 | 끼어든 항목에 흔들리지 않는다 | 임의의 쪽으로 건너뛸 수 없다. 정렬 기준이 유일하고 변하지 않아야 한다 | 항목이 거의 안 바뀌고 쪽 번호가 필요한 목록(책 50,000권의 관리자 화면) |

::quiz{id="ch10-i08"}

## 10-8. 계약과 역호환성

API를 열면 클라이언트가 그 모양에 기대어 코드를 짠다. 요청과 응답의 모양(필드 이름, 형, 필수 여부, 상태 코드의 뜻)에 대한 약속을 **계약**(contract)이라고 한다. [AI 기초 50장](/ai/ch50/)의 50-4절은 FastAPI로 요청·응답 모양을 정하고, 50-7절은 그 약속을 시험한다. [8장](/arch/ch08/)의 계약 시험이 포트의 약속을 확인했다면, 여기의 계약은 네트워크 너머 클라이언트와의 약속이다. 계약을 바꾼 새 서버에서도 옛 클라이언트가 그대로 동작하면 그 변경은 **역호환성**(backward compatibility)을 지킨다. 옛 클라이언트를 깨뜨리는 변경은 **깨지는 변경**(breaking change)이다. 응답에 필드를 더하는 것, 필드를 지우는 것, 이름을 바꾸는 것 가운데 무엇이 깨지는 변경일까? 먼저 예측해 보자.

판정기를 만든다. 계약은 요청 필드(형, 필수 여부)와 응답 필드(형)의 딕셔너리로 적는다.

```python
V1 = {"request": {"book_id": ("str", True), "qty": ("int", True)},
      "response": {"order_id": "str", "total": "int", "title": "str"}}

def breaking_changes(old, new):
    """old 계약을 쓰는 클라이언트가 new 서버에서 깨지는 변경 목록. 빈 목록이면 역호환이다."""
    problems = []
    for name, kind in old["response"].items():
        if name not in new["response"]:
            problems.append(f"응답 필드 삭제: {name}")
        elif new["response"][name] != kind:
            problems.append(f"응답 필드 형 바뀜: {name}")
    for name, (kind, required) in new["request"].items():
        before = old["request"].get(name)
        if before is None and required:
            problems.append(f"필수 요청 필드 추가: {name}")
        elif before is not None and before[0] != kind:
            problems.append(f"요청 필드 형 바뀜: {name}")
        elif before is not None and required and not before[1]:
            problems.append(f"선택 요청 필드가 필수로: {name}")
    return problems

def change(base, part, **fields):
    """base를 복사해 part(request 또는 response)의 필드를 바꾼다. 값이 None이면 지운다."""
    new = {k: dict(v) for k, v in base.items()}
    new[part] = {k: v for k, v in {**new[part], **fields}.items() if v is not None}
    return new

CASES = {
    "응답에 필드 추가(currency)": change(V1, "response", currency="str"),
    "응답 필드 삭제(title)": change(V1, "response", title=None),
    "이름 바꾸기(title -> book_title)": change(V1, "response", title=None, book_title="str"),
    "선택 요청 필드 추가(coupon)": change(V1, "request", coupon=("str", False)),
    "필수 요청 필드 추가(address)": change(V1, "request", address=("str", True)),
    "형 바꾸기(total: int -> str)": change(V1, "response", total="str"),
}
for label, new in CASES.items():
    print(f"{label}: {breaking_changes(V1, new) or '역호환'}")
```

```output
응답에 필드 추가(currency): 역호환
응답 필드 삭제(title): ['응답 필드 삭제: title']
이름 바꾸기(title -> book_title): ['응답 필드 삭제: title']
선택 요청 필드 추가(coupon): 역호환
필수 요청 필드 추가(address): ['필수 요청 필드 추가: address']
형 바꾸기(total: int -> str): ['응답 필드 형 바뀜: total']
```

이름 바꾸기는 옛 이름을 지우고 새 이름을 더한 것과 같아서 깨지는 변경이다. 옛 클라이언트는 `title`을 찾는다. 필수 요청 필드를 더하면 옛 클라이언트의 요청이 모두 422를 받는다. 응답에 필드를 더하는 것과 선택 요청 필드를 더하는 것만 역호환이다.

응답 필드 추가가 역호환인 데는 조건이 하나 있다. 클라이언트가 모르는 필드를 무시해야 한다. 응답의 필드 집합이 `V1`과 정확히 같아야 한다고 검사하는 클라이언트는 `currency` 하나에 깨진다. 필요한 세 필드만 꺼내 읽는 클라이언트는 그대로 동작한다. 10-6절의 RFC 9457이 클라이언트에게 모르는 필드를 무시하라고 요구하는 것도 같은 이유다. 규칙으로 정리한다. 서버는 지우지 말고 더하기만 하고, 새로 받는 요청 필드는 선택으로 둔다. 클라이언트는 필요한 필드만 읽고 나머지는 무시한다. 두 약속이 함께 있어야 계약을 고쳐도 옛 클라이언트가 산다. 바꾼 뒤에는 판정기 같은 검사를 변경마다 돌린다.

::quiz{id="ch10-i09"}

## 10-9. 버전 관리

깨지는 변경이 꼭 필요할 때도 있다. 예를 들어 `total`을 원 단위 정수에서 통화가 붙은 금액 객체로 바꾸는 경우다. 그러면 옛 클라이언트를 어떻게 살릴까? 먼저 예측해 보자. 새 판을 낼 때 버전 번호의 어느 자리를 올려야 할까?

Semantic Versioning 2.0.0이 정한 **의미적 버전**(semantic versioning)은 버전을 `주.부.수` 세 자리로 적는다. 호환되지 않는 API 변경이면 주 버전을, 역호환되게 기능을 더하면 부 버전을, 역호환되는 버그 수정이면 수 버전을 올린다. 10-8절의 판정기와 잇는다.

```python
def next_version(version, problems, adds_feature):
    major, minor, patch = map(int, version.split("."))
    if problems:
        return f"{major + 1}.0.0"
    if adds_feature:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"

print(next_version("1.4.2", breaking_changes(V1, CASES["응답에 필드 추가(currency)"]), True))
print(next_version("1.4.2", breaking_changes(V1, CASES["이름 바꾸기(title -> book_title)"]), False))
print(next_version("1.4.2", [], False))
```

```output
1.5.0
2.0.0
1.4.3
```

부 버전과 수 버전의 변경은 옛 클라이언트를 깨뜨리지 않으므로, 경로로 판을 나눌 필요가 있는 것은 주 버전뿐이다. 부 버전의 새 기능을 쓰는 클라이언트는 문서의 판 기록으로 확인한다. 그래서 경로에는 주 버전만 넣는다(`/v1/orders`). semver는 주 버전이 0인 0.y.z를 처음 개발 단계로 보고 무엇이든 바뀔 수 있다고 한다. 이 과목의 판정기는 0.y.z에도 같은 규칙을 적용한다. 주 버전이 오르면 `/v1`과 `/v2`를 한동안 함께 운영하고, 옛 클라이언트가 옮겨 갈 기간을 알린다. 안쪽 코드는 하나로 두고 바깥 모양만 판마다 옮기는 번역 함수를 두면 중복이 적다. 번역을 한 곳에 가둔다는 점에서 [6장](/arch/ch06/)의 부패 방지 계층과 닮았다. 다만 방향이 반대라, 여기서는 우리 모형을 옛 바깥 모양으로 옮겨 내보낸다. `/v1`을 언제 닫을지는 누가 아직 쓰는지 재야 정할 수 있다. 그 측정은 관측 가능성(→18장)에서 다룬다.

| 방식 | 얻는 것 | 포기하는 것 | 쓰지 않는 편이 나은 경우 |
|---|---|---|---|
| 경로에 주 버전(`/v1/`) | 주소만 봐도 판이 보인다. 기록과 시험이 쉽다 | 주 버전이 오를 때마다 경로 전체가 늘어난다 | 클라이언트가 우리 팀 코드 하나뿐이라 한꺼번에 바꿀 수 있을 때 |
| 머리로 판을 고른다 | 경로가 바뀌지 않는다 | 주소만으로 판을 알 수 없어 기록을 읽기 어렵다 | 판을 사람이 자주 확인해야 하는 공개 API |
| 판 없이 역호환만 | 운영할 판이 하나다 | 깨지는 변경이 필요할 때 옮겨 갈 길이 없다 | 바깥 클라이언트가 많고 오래 사는 API |

::quiz{id="ch10-i10"}

## 10-10. 결정 기록 실습

이 장의 관찰은 한 결정으로 모인다. 주문 흐름을 서비스 사슬로 나누지 않고, 바깥에는 HTTP API 하나만 연다. [9장](/arch/ch09/)의 ADR-0007은 한 배포 단위 안에서 모듈 경계를 강제하기로 했다. ADR-0008은 그것을 대체하지 않고, 그 배포 단위가 바깥에 여는 API의 모양과 "모듈마다 서비스" 대안을 기각한 숫자를 더한다. 4장의 `parse_adr`와 `check_adr`를 9장처럼 줄여 옮겨 와 검사한다.

```python
REQUIRED = ["상태", "맥락", "결정", "검토한 대안", "결과"]
STATUSES = ("제안", "채택", "폐기", "대체")

def parse_adr(text):  # 4장 4-6절과 같다
    title, sections, current = "", {}, None
    for line in text.strip().splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current is not None and line.strip():
            sections[current].append(line.strip())
    return title, {k: " ".join(v) for k, v in sections.items()}

def check_adr(text):  # 4장 4-6절의 검사를 줄여 적었다. 검사하는 항목은 같다
    title, sec = parse_adr(text)
    status = sec.get("상태", "")
    word = (status.replace(":", " ").split() or [""])[0]
    return ((["제목에 번호가 없다"] if not title.startswith("ADR-") else [])
            + [f"빈 항목: {n}" for n in REQUIRED if not sec.get(n)]
            + ([f"알 수 없는 상태: {status}"] if status and word not in STATUSES else [])
            + (["대체한 기록의 번호가 없다"] if word == "대체" and "ADR-" not in status else []))

ADR_0008 = """
# ADR-0008: 주문 흐름은 한 프로세스 안에서 부르고, 바깥에는 /v1 HTTP API 하나만 연다
## 상태
채택
## 맥락
ADR-0001과 ADR-0007로 책방은 배포 단위 하나인 모듈러 모놀리스다. 주문 API의 목표는 월 가용성 99.9%, 30일 허용 중단 43.2분이다(2장, 가정).
ordering, payment, inventory를 각각 99.9%인 HTTP 서비스로 나누면 장애 독립 가정에서 그 셋의 몫은 99.70%, 허용 중단 129.5분이다(10-4절).
일하는 시간은 더해지고, 서비스마다 4%인 느린 호출이 사슬에서는 11.5%의 요청에 닿는다(10-3절).
한 프로세스 안에서는 셋이 함께 멈추므로 셋의 몫은 곱이 아니라 웹 앱 하나의 가용성(99.9%)이다(10-4절 공통 장애). 데이터베이스와 가짜 결제 회사 항은 두 안에 똑같이 곱해진다.
웹 화면과 앞으로 나올 앱이 같은 주문 기능을 쓴다. 개발자 3명(가정).
## 결정
모듈끼리는 9장의 공개 인터페이스를 함수로 부른다.
바깥 클라이언트에는 자원 중심 HTTP API 하나를 경로 `/v1/`로 연다.
같은 주 버전 안에서는 `breaking_changes`가 빈 목록인 변경만 한다. 오류는 RFC 9457 문제 상세로, 목록은 커서로 나눈다.
## 검토한 대안
(가) 모듈마다 HTTP 서비스: 같은 가정에서 주문 흐름에 99.9% 항이 둘 더 곱해져(0.999² ≈ 99.80%배) 목표에서 더 멀어지므로 기각. 서비스로 나누는 기준(→15장)에서 다시 본다.
(나) 판 없이 역호환만: 깨지는 변경이 필요할 때 옮겨 갈 길이 없어 기각.
(다) 머리로 판 고르기: 주소만으로 판을 알 수 없어 보류.
## 결과
좋아지는 것: 주문 흐름 안의 네트워크 단계가 클라이언트와 ordering 사이 하나로 줄어든다. 클라이언트는 고칠 것(4xx)과 기다릴 것(5xx)을 코드로 가린다.
나빠지는 것: payment나 inventory만 따로 배포하거나 늘릴 수 없다. 가짜 결제 회사 호출은 여전히 네트워크 너머라 시간 제한과 재시도(→16장)가 필요하다. `/v2`가 생기면 두 판을 함께 운영한다.
다시 볼 신호: 한 모듈만 따로 늘려야 할 부하가 생기거나, 깨지는 변경 요청이 한 분기에 둘 이상 쌓이면 다시 본다.
"""
print(check_adr(ADR_0008))
```

```output
[]
```

상태를 채택으로 둔 것은 팀이 10-6~10-9절의 규칙을 주문 API에 적용하기로 합의했다고 가정했기 때문이다. 대안 (가)는 숫자로 기각했다. 기각 이유가 "나누면 복잡하다" 같은 느낌이 아니라 99.70%와 129.5분이라서, 나중에 가용성 목표나 서비스 수가 바뀌면 같은 계산으로 다시 판단할 수 있다.

**과제.** 책방에 바깥 제휴 서점이 붙어 주문 API를 쓰기 시작했다고 하자. 제휴처는 주문 목록의 `total`을 통화가 붙은 금액으로 달라고 한다. 이 요구를 받아들이는 결정을 `과제용: …` 제목의 ADR로 적는다. 맥락에는 10-8절 판정기의 결과를, 결정에는 다음 버전 번호(10-9절)와 `/v1`을 얼마 동안 함께 둘지를, 결과에는 두 판을 함께 운영하는 비용을 적는다. 다 쓰면 `check_adr`로 확인한다. 번호가 없으니 "제목에 번호가 없다" 하나만 나오면 된다.

::quiz{id="ch10-i11"}

## 10-11. 실습과 문제

[문제 노트북](/notebooks/arch/문제/ch10_동기_통신과_API_설계.ipynb)을 열고 위에서부터 푼다. 다 푼 뒤에 [해설 노트북](/notebooks/arch/해설/ch10_동기_통신과_API_설계.ipynb)과 비교한다.

| 번호 | 내용 | 관련 절 |
|---|---|---|
| 1 | 사슬의 지연 합과 느린 호출을 만날 확률 | 10-3 |
| 2 | 직렬 사슬의 가용성과 30일 허용 중단 | 10-4 |
| 3 | 응답을 잃었을 때 다시 보내도 되는 요청 가리기 | 10-5 |
| 4 | 상황별 상태 코드와 문제 상세 본문 | 10-6 |
| 5 | 커서 페이지 나누기 | 10-7 |
| 6 | 역호환 변경 판정기 | 10-8 |
| 7 | 다음 버전 번호 정하기 | 10-9 |

## 10-12. 자주 나는 문제

| 증상 | 원인 | 해결 |
|---|---|---|
| 코드 블록은 "통과"했는데 프로세스가 끝나지 않는다 | 서버 스레드를 데몬으로 띄우지 않았거나 `shutdown()`을 부르지 않았다 | `daemon=True`로 띄우고 `finally`에서 `shutdown()`과 `server_close()`를 부른다(10-2절) |
| `127.0.0.1` 요청이 `URLError`나 프록시 오류로 실패한다 | 환경 변수의 프록시로 요청이 나갔다 | `build_opener(ProxyHandler({}))`로 만든 오프너를 쓴다(10-2절) |
| 서비스마다 p95를 지켰는데 주문 API의 p95가 목표를 넘는다 | 사슬에서는 느린 호출을 하나라도 만날 확률이 커진다 | 단계를 줄이거나 단계별 목표를 나눠 정한다(10-3절) |
| 다시 보낸 주문이 두 건으로 생겼다 | POST는 멱등이 아니다 | 멱등 키(→16장)를 붙이거나, 다시 보내기 전에 주문을 조회한다(10-5절) |
| 오프셋으로 넘긴 다음 쪽에 본 항목이 또 나온다 | 읽는 사이 앞에 항목이 끼었다 | 커서 방식으로 바꾼다(10-7절) |
| 응답 필드 하나를 더했는데 어떤 클라이언트가 깨졌다 | 클라이언트가 필드 집합 전체를 검사한다 | 클라이언트는 필요한 필드만 읽는다. 서버는 변경 전에 판정기를 돌린다(10-8절) |

## 10-13. 공식 문서와 참고 자료

- MDN, HTTP request methods(메서드별 안전·멱등·캐시 표): <https://developer.mozilla.org/docs/Web/HTTP/Reference/Methods>
- MDN, Safe (HTTP Methods)(안전한 메서드의 정의, 기록·통계는 상관없다는 설명): <https://developer.mozilla.org/docs/Glossary/Safe/HTTP>
- MDN, Idempotent(멱등의 정의, DELETE의 응답이 달라져도 멱등이라는 예): <https://developer.mozilla.org/docs/Glossary/Idempotent>
- MDN, HTTP response status codes(다섯 갈래, 201·204·400·404·409·422·503의 설명): <https://developer.mozilla.org/docs/Web/HTTP/Reference/Status>
- RFC 9457, Problem Details for HTTP APIs(`application/problem+json`, 다섯 필드, `about:blank`, 더한 필드를 무시하라는 요구): <https://www.rfc-editor.org/rfc/rfc9457.html>
- Semantic Versioning 2.0.0(주·부·수 버전을 올리는 기준): <https://semver.org/>
- Python 3.12, `http.server`(`ThreadingHTTPServer`, `log_message`, 운영 환경에 권하지 않는다는 경고): <https://docs.python.org/3.12/library/http.server.html>
- Python 3.12, `socketserver`(`serve_forever`, `shutdown`, `server_close`, `daemon_threads`): <https://docs.python.org/3.12/library/socketserver.html>
- Python 3.12, `urllib.request`(`ProxyHandler`에 빈 딕셔너리를 주면 자동 프록시를 끈다, `build_opener`): <https://docs.python.org/3.12/library/urllib.request.html>
- Python 3.12, `random`(같은 시드로 같은 수열을 재현한다는 설명): <https://docs.python.org/3.12/library/random.html>
- Python 3.12, `base64`(`urlsafe_b64encode`): <https://docs.python.org/3.12/library/base64.html>
