---
title: 관측 가능성과 SLO
description: 로그·메트릭·추적을 구분하고, 로컬 서버 사슬에 추적 문맥을 넘겨 한 요청의 기록을 모은다. 스팬으로 시간이 쓰인 곳을 찾고, 주문 API의 SLI·SLO·오류 예산을 요청 기준으로 정해, 시드 고정 한 달 기록으로 소진 속도 경보의 잘못된 호출과 감지 시간을 비교한다.
chapter: 18
order: 18
minutes:
  read: 50
  practice: 50
prerequisites: [10, 11, 17]
objectives:
  - {text: "로그·메트릭·추적을 구분하고, 로그에서 메트릭을 뽑을 때 얻는 것과 잃는 것을 말한다", check: quiz}
  - {text: "상관 ID와 추적 문맥을 서비스 사이로 넘겨, 섞인 로그에서 한 요청의 기록을 모은다", check: quiz}
  - {text: "스팬의 부모 관계로 추적을 다시 세우고, 자기 시간으로 느린 곳을 찾는다", check: quiz}
  - {text: "SLI·SLO·SLA를 구분하고, 시간 기준과 요청 기준 가용성을 계산해 비교한다", check: quiz}
  - {text: "오류 예산과 소진 속도를 계산하고, 예산이 바닥났을 때의 정책을 말한다", check: quiz}
  - {text: "증상 중심 경보를 설계하고, 창 길이에 따른 잘못된 경보와 감지 시간을 비교한다", check: quiz}
  - {text: "관측 결정을 ADR로 적는다", check: quiz}
  - {text: "실습 노트북 18을 끝낸다", check: notebook}
---

**주문 오류가 늘었다는 것을 손님의 항의 메일보다 먼저 알 수 있을까? 그리고 안 뒤에는, 느린 곳이 ordering인지 결제 회사인지 어떻게 가릴까?** 앞 장들은 숫자를 많이 남겼다. [14장](/arch/ch14/)의 캐시 적중률, [17장](/arch/ch17/)의 차단기가 열린 횟수, [10장](/arch/ch10/)의 `/v1`을 아직 쓰는 손님이 모두 "운영을 시작하면 잰다"로 끝났다. [11장](/arch/ch11/)은 이벤트 흐름이 코드에 드러나지 않는다고 했고, [15장](/arch/ch15/)의 사가는 주문 하나를 여러 맥락에 나눠 놓았다. [16장](/arch/ch16/)과 17장의 장치는 실패를 줄이지만, 실패가 얼마나 남았는지는 알려 주지 않는다. 이 장은 그 숫자를 모으는 방법과, 모은 숫자로 "지금 사람이 나서야 하나"를 정하는 방법을 다룬다. 앞쪽은 기록(로그, 메트릭, 추적)이고 뒤쪽은 목표(SLI, SLO, 오류 예산, 경보)다. 서버 사슬은 [10장](/arch/ch10/)처럼 한 프로세스 안의 로컬 서버로 만들고, 한 달의 기록은 시드를 고정한 시뮬레이션으로 만든다. 설계 6단계의 ⑥ 검증을 운영으로 이어 가는 장이다. 읽기 50분, 실습 50분을 잡는다.

![가로축 1~30일, 세로축 남은 오류 예산(%)인 꺾은선 그래프. 9일의 15분 장애에서 예산이 100%에서 73%로 떨어지고, 20~23일의 느린 실패에서 계속 줄어 23일에 0% 아래로 내려간다. 위에는 경보가 시작된 시각이 표시되어 있다](/figures/arch/ch18_error_budget_burn.svg)

**그림 설명.** 18-6절과 18-7절의 한 달 시뮬레이션(시드 1)을 그렸다. 주문 API 요청은 하루 1,000건(3장 가정)이고 SLO는 30일 99.9%다. 가로축은 1일부터 30일까지, 세로축은 남은 오류 예산으로 100%에서 −20%까지다. 파란 실선이 남은 예산이다. 9일 14\:00의 빨간 세로 띠는 결제 회사가 15분 동안 멈춘 사고 A로, 예산이 100%에서 73%로 한 번에 떨어진다. 20일부터 23일까지의 노란 띠는 새 판의 버그로 요청의 0.5%가 실패한 사고 B로, 예산이 66%에서 천천히 줄어 23일 11시에 0%를 지나고 30일 끝에 −18%가 된다. 그래프 위의 표시는 경보가 시작된 시각이다. 빨간 삼각형은 6시간 창 긴급 경보로, 사고 A의 5분 뒤에 한 번 시작되었고, 사고 B 동안에는 약 8시간 뒤부터 켜졌다 꺼지기를 되풀이해 14번 시작되었다. 사고 밖에서는 울리지 않았다. 그 위 회색 막대는 1시간 창 긴급 경보가 사고 밖에서 울린 네 번(11일, 18일, 27일, 28일)이다. 수치는 모두 가정과 시뮬레이션 값이다.

## 18-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 로그·메트릭·추적을 구분하고, 로그에서 메트릭을 뽑을 때 얻는 것과 잃는 것을 말한다 | 요청 로그 2,000줄에서 경로·상태별 요청 수와 캐시 적중률을 뽑고, 메트릭으로 답할 수 없는 질문을 고른다 |
| 상관 ID와 추적 문맥을 서비스 사이로 넘겨, 섞인 로그에서 한 요청의 기록을 모은다 | 로컬 서버 셋에 `traceparent`를 넘기고, 섞인 로그에서 실패한 주문의 원인 서비스를 찾는다 |
| 스팬의 부모 관계로 추적을 다시 세우고, 자기 시간으로 느린 곳을 찾는다 | 주문 한 건의 스팬 여섯 개로 나무를 그리고 자기 시간이 가장 긴 스팬을 찾는다 |
| SLI·SLO·SLA를 구분하고, 시간 기준과 요청 기준 가용성을 계산해 비교한다 | 같은 43분 장애가 새벽과 피크에 날 때 두 가용성을 계산한다 |
| 오류 예산과 소진 속도를 계산하고, 예산이 바닥났을 때의 정책을 말한다 | 한 달 기록에서 허용 실패 수와 예산이 바닥난 날을 찾고, 1시간에 예산 2%를 쓰는 소진 속도를 계산한다 |
| 증상 중심 경보를 설계하고, 창 길이에 따른 잘못된 경보와 감지 시간을 비교한다 | 세 경보 규칙의 사고 밖 경보 수와 사고별 감지 시간을 비교한다 |
| 관측 결정을 ADR로 적는다 | ADR-0016을 4장 `check_adr`에 넣어 `[]`를 얻는다 |
| 실습 노트북 18을 끝낸다 | 모든 점검 셀이 `통과`를 출력한다 |

## 18-2. 관측 가능성과 세 신호

운영 중인 책방에 "지금 검색 캐시는 몇 %나 맞나", "`/v1`을 아직 누가 쓰나"라고 물으면, 코드를 고치지 않고 답할 수 있어야 한다. 시스템 밖에서 시스템에 질문을 던져 안을 이해할 수 있는 정도를 **관측 가능성**(observability)이라고 한다. OpenTelemetry의 입문 문서는 관측 가능성을 "lets you understand a system from the outside by letting you ask questions about that system"이라고 설명한다. [AI 기초 41장](/ai/ch41/)의 41-8절은 같은 성질을 관측성이라고 불렀다. 질문에 답하려면 시스템이 자기 일을 밖으로 내보내야 한다. 시스템과 그 동작에서 나오는 데이터를 **텔레메트리**(telemetry)라고 하고, 코드가 텔레메트리를 내보내게 만드는 일을 **계측**(instrumentation)이라고 한다. 텔레메트리는 흔히 세 갈래로 나눈다.

- **로그**(log): 시각이 붙은 사건 기록 한 줄. OpenTelemetry는 "a timestamped message emitted by services or other components"라고 적는다. 요청마다 한 줄을 남기면 요청 하나하나를 되짚을 수 있다.
- **메트릭**(metric): 시간에 따라 모은 수. 경로·상태별 요청 수, 캐시 적중 수처럼 사건을 세거나 합친 값이다.
- **추적**(trace): 한 요청이 여러 구성 요소를 지나간 길 전체. 18-3절과 18-4절에서 다룬다.

로그 한 줄은 [네트워크 보안 17장](/netsec/ch17/)의 17-5절처럼 JSON으로 남긴다. 줄바꿈을 넣은 입력이 가짜 줄을 만들지 못하고, 기계가 칸을 읽을 수 있기 때문이다. 그러면 같은 로그에서 메트릭을 뽑을 수 있다. 웹 앱 한 시간의 요청 로그 2,000줄을 시드 고정으로 만든다. 손님 종류, 판, 상태, 캐시 적중 비율은 모두 가정이다. 먼저 예측해 보자. 로그 2,000줄을 메트릭으로 줄이면 값은 몇 개나 남을까?

```python
import json, random
from collections import Counter

def request_log(seed, n):
    """웹 앱 한 시간의 요청 기록(가정). 요청 하나가 JSON 한 줄이다."""
    rng, lines = random.Random(seed), []
    for i in range(n):
        client = rng.choices(["web", "app", "partner-a", "partner-b"], weights=[60, 30, 8, 2])[0]
        old = client == "partner-b" or (client == "partner-a" and rng.random() < 0.3)
        kind = rng.choices(["books", "orders"], weights=[95, 5])[0]
        event = {"req": i, "client": client, "route": f"/{'v1' if old else 'v2'}/{kind}",
                 "status": 503 if rng.random() < 0.004 else 200}
        if kind == "books":
            event["cache"] = "hit" if rng.random() < 0.8 else "miss"
        lines.append(json.dumps(event))
    return lines

LINES = request_log(18, 2000)
events = [json.loads(line) for line in LINES]
requests = Counter((e["route"], e["status"]) for e in events)   # 메트릭: 경로·상태별 요청 수
cache = Counter(e["cache"] for e in events if "cache" in e)      # 메트릭: 캐시 적중·실패 수
print(LINES[0])
print(sorted(requests.items()))
print("캐시 적중률", f"{cache['hit'] / (cache['hit'] + cache['miss']):.1%}")
print("/v1 손님", sorted(Counter(e["client"] for e in events if e["route"].startswith("/v1/")).items()))
print("로그", sum(len(line) + 1 for line in LINES), "바이트, 메트릭", len(requests) + len(cache), "개 값")
```

```output
{"req": 0, "client": "web", "route": "/v2/books", "status": 200, "cache": "hit"}
[(('/v1/books', 200), 69), (('/v1/books', 503), 1), (('/v1/orders', 200), 6), (('/v2/books', 200), 1833), (('/v2/books', 503), 7), (('/v2/orders', 200), 84)]
캐시 적중률 79.7%
/v1 손님 [('partner-a', 43), ('partner-b', 33)]
로그 166995 바이트, 메트릭 8 개 값
```

약 167KB의 로그 2,000줄이 값 8개로 줄었다. 캐시 적중률은 14장이 운영에서 다시 재겠다고 한 숫자이고, `/v1` 손님 목록은 10장이 `/v1`을 닫을 때를 정하는 데 필요하다고 한 숫자다. 메트릭은 작아서 오래 두고, 분마다 그리고, 경보 규칙에 넣기 좋다. 대신 합치면서 사건 하나하나를 잃는다. "503을 받은 요청은 어느 손님의 몇 번째 요청인가"는 `requests`로는 답할 수 없고 로그로만 답할 수 있다. 17장의 차단기 열림 횟수와 결제용 자리 사용 수도 같은 방식으로 센다. 차단기가 상태를 바꿀 때 로그 한 줄을 남기고, 그 줄을 세면 메트릭이 된다. 메트릭에 칸을 하나 더하면 값의 개수는 그 칸이 가질 수 있는 값의 수만큼 곱해진다. 위 메트릭에 손님 종류(4가지)를 더하면 값이 최대 4배가 되지만, 사용자 id(하루 활성 사용자 20,000명, 3장 가정)를 더하면 최대 20,000배가 되어 로그와 다를 바가 없다. 그래서 메트릭의 칸은 값의 종류가 적은 것(경로, 상태, 판, 손님 종류)만 두고, 사용자나 요청 번호는 로그에 둔다. 규칙으로 정리한다. 로그는 사건을 잃지 않지만 크고, 메트릭은 작지만 사건을 합쳐 잃는다. 같은 사건을 로그로 남기고 메트릭은 그 로그를 세어 만들면, 두 기록이 서로 어긋나지 않는다.

| 신호 | 얻는 것 | 포기하는 것 | 쓰지 않는 편이 나은 경우 |
|---|---|---|---|
| 로그 | 사건 하나하나를 되짚는다 | 저장량이 요청 수에 비례한다. 개인 정보와 비밀값이 섞이지 않게 관리해야 한다 | 분마다 그릴 추세나 경보 규칙. 메트릭으로 센다 |
| 메트릭 | 작아서 오래 두고 빨리 묻는다 | 어느 사건이었는지 잃는다 | 사용자 id처럼 값의 종류가 많은 칸 |
| 추적 | 여러 구성 요소를 지난 한 요청의 길과 시간을 본다 | 모든 코드가 문맥을 넘겨야 한다 | 구성 요소가 하나뿐이고 호출 사슬이 없을 때 |

::quiz{id="ch18-i01"}

## 18-3. 상관 ID: 한 요청의 기록을 모은다

[9장](/arch/ch09/) 이후 주문 한 건은 ordering, inventory, payment를 지나고, 15장처럼 맥락을 서비스로 나누면 각자 따로 로그를 남긴다. 로그 수집기에는 여러 서비스의 줄이 도착한 순서대로 쌓이고, 요청이 동시에 오면 줄이 섞인다. 실패한 주문 하나의 줄만 골라내려면 어떻게 해야 할까? 먼저 예측해 보자.

줄마다 같은 요청에서 나왔다는 표시가 있어야 한다. 한 요청에 딸린 기록을 묶으려고 모든 기록에 함께 싣는 식별자를 **상관 ID**(correlation ID)라고 한다. 맨 앞 서비스가 ID를 정하고, 아래 서비스를 부를 때 요청 머리에 실어 넘긴다. 아래 서비스는 받은 ID를 자기 로그에 적고 또 아래로 넘긴다. 머리 이름과 모양은 W3C Trace Context 권고안(2021)의 `traceparent`를 따른다. 권고안은 이 머리가 추적 시스템 안에서 들어오는 요청을 가리키고, 네 칸(`version`, `trace-id`, `parent-id`, `trace-flags`)을 붙임표로 잇는다고 적는다. `trace-id`는 16바이트(16진수 32자리)이고 모두 0이면 잘못된 값이다. `parent-id`는 8바이트(16진수 16자리)로, 권고안의 말로 "the ID of this request as known by the caller", 곧 부른 쪽이 아는 이 요청의 ID다. [10장](/arch/ch10/)의 규칙대로 로컬 서버를 띄운다. ordering이 inventory와 payment를 차례로 부른다. 각 서비스는 받은 `traceparent`가 있으면 그 추적을 잇고, 없으면 새 추적을 연다. 자기 일 하나에 새 ID를 붙여, 아래를 부를 때 그 ID를 `parent-id`로 넘긴다. 이 장은 출력이 같도록 ID를 차례 번호로 만들고, 로그에는 끝 몇 자리만 적는다. Python 문서대로 `Request`의 `headers` 딕셔너리는 `add_header()`를 부른 것처럼 머리에 들어가고, 받는 쪽은 `self.headers`로 읽는다.

```python
import itertools, threading, urllib.error, urllib.request
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 프록시를 거치지 않는다
TRACE_IDS, SPAN_IDS = itertools.count(1), itertools.count(1)           # 출력이 같도록 차례 번호
LOGS = []                                                               # 로그 수집기 모형

def call(url, header=None):
    req = urllib.request.Request(url, headers={"traceparent": header} if header else {})
    try:
        with OPENER.open(req, timeout=2) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        e.close()
        return e.code

def make_handler(name, downstream, state):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            got = self.headers.get("traceparent")
            if got:                                           # 부른 쪽의 추적을 잇는다
                _, trace_id, parent, _ = got.split("-")
            else:                                             # 맨 앞 서비스가 새 추적을 연다
                trace_id, parent = f"{next(TRACE_IDS):032x}", None
            span = f"{next(SPAN_IDS):016x}"
            status = 503 if state.get("down") else 200
            for url in downstream:
                if status == 200 and call(url, f"00-{trace_id}-{span}-01") != 200:
                    status = 503
            LOGS.append(json.dumps({"trace": trace_id[-2:], "span": span[-2:],
                                    "parent": parent and parent[-2:], "svc": name, "status": status}))
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, format, *args):               # 시각이 붙은 로그를 stderr에 쓰지 않는다
            pass
    return Handler

@contextmanager
def services():
    """ordering이 inventory와 payment를 차례로 부른다. (ordering 주소, 상태표)를 내준다."""
    servers, states = [], {}
    def start(name, downstream=()):
        states[name] = {}
        srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(name, downstream, states[name]))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}/"
    try:
        below = [start("inventory"), start("payment")]
        yield start("ordering", below), states
    finally:
        for srv in servers:
            srv.shutdown()
            srv.server_close()

with services() as (url, states):
    for i in range(3):
        states["payment"]["down"] = (i == 1)                 # 두 번째 주문 때만 결제가 실패한다
        print("주문", i + 1, call(url))
print(LOGS[3:6])
```

```output
주문 1 200
주문 2 503
주문 3 200
['{"trace": "02", "span": "05", "parent": "04", "svc": "inventory", "status": 200}', '{"trace": "02", "span": "06", "parent": "04", "svc": "payment", "status": 503}', '{"trace": "02", "span": "04", "parent": null, "svc": "ordering", "status": 503}']
```

두 번째 주문만 503이다. 로그의 `trace`는 세 서비스에서 같고, inventory와 payment 줄의 `parent`는 ordering 줄의 `span`이다. 이제 줄을 섞는다. 실제 수집기에서 줄이 섞이는 모습을 시드 고정 뒤섞기로 흉내 내고, `trace`로 다시 묶는다. 실패한 추적에서 원인은 실패한 줄 가운데, 그 줄을 부모로 둔 실패 줄이 없는 것이다.

```python
mixed = LOGS[:]
random.Random(4).shuffle(mixed)
by_trace = {}
for line in mixed:
    e = json.loads(line)
    by_trace.setdefault(e["trace"], []).append(e)
for trace, es in sorted(by_trace.items()):
    failed = [e for e in es if e["status"] != 200]
    cause = [e["svc"] for e in failed if not any(c["parent"] == e["span"] for c in failed)]
    print(trace, len(es), "줄", "원인:", cause or "없음")
```

```output
01 3 줄 원인: 없음
02 3 줄 원인: ['payment']
03 3 줄 원인: 없음
```

상관 ID가 없었다면 섞인 아홉 줄 가운데 payment의 503이 어느 주문의 것인지 시각으로 짐작할 수밖에 없다. 요청이 초당 수십 건이면 그 짐작은 틀린다. 메시지도 같다. [11장](/arch/ch11/)이 메시지에 `order_id`를 실은 것처럼, ordering이 아웃박스에 "주문됨" 메시지를 적을 때 그 요청의 `trace-id`를 메시지에 함께 적는다. 그러면 나중에 notification이 남긴 줄도 같은 추적으로 묶인다. 규칙으로 정리한다. 상관 ID는 맨 앞에서 한 번 정하고 모든 호출과 메시지에 실어 넘긴다. 사슬의 한 곳이라도 넘기지 않으면 그 아래의 기록은 따로 떨어진다.

::quiz{id="ch18-i02"}

## 18-4. 추적과 스팬

상관 ID로 줄을 묶으면 "어디서 실패했나"는 안다. "주문이 왜 2초나 걸렸나"에 답하려면 각 일의 시작과 끝 시각이 필요하다. 추적 안에서 일 하나를 나타내는 기록을 **스팬**(span)이라고 한다. OpenTelemetry는 스팬을 "a single unit of work or operation"이라고 적고, 예시의 스팬마다 이름, 문맥(추적 ID와 스팬 ID), 부모 ID, 시작과 끝 시각, 속성을 둔다. 부모가 없는 스팬이 **루트 스팬**(root span)으로, 문서의 말로 전체 작업의 시작과 끝을 나타낸다. 18-3절의 로그 줄은 시각만 빠진 스팬이었다. 여러 구성 요소를 지나는 요청의 스팬을 모아 한 추적으로 보는 일을 **분산 추적**(distributed tracing)이라고 한다. [AI 기초 41장](/ai/ch41/)은 같은 생각으로 모델 호출과 도구 실행을 스팬으로 남겼다.

느린 주문 한 건의 스팬 여섯 개가 모였다고 하자. 시각은 가짜 시계의 ms다. 먼저 예측해 보자. 루트 스팬 2,140ms 가운데 가장 많은 시간을 쓴 곳은 어디일까?

```python
SPANS = [   # (스팬 ID, 부모 ID, 이름, 시작 ms, 끝 ms) — 주문 한 건의 추적(가짜 시계)
    ("01", None, "POST /v2/orders", 0, 2140),
    ("02", "01", "ordering 대기 주문 저장", 2, 14),
    ("03", "01", "inventory 재고 예약", 14, 58),
    ("04", "01", "payment 결제", 58, 2120),
    ("05", "04", "가짜 결제 회사 승인", 61, 2115),
    ("06", "01", "ordering 주문 확정", 2120, 2138),
]

def show(spans):
    """부모 관계로 나무를 세워 걸린 시간과 자기 시간(자식에 쓴 시간을 뺀 것)을 보인다."""
    children = {}
    for s in spans:
        children.setdefault(s[1], []).append(s)
    selfs = {}
    def walk(span, depth):
        sid, _, name, start, end = span
        kids = children.get(sid, [])
        selfs[name] = (end - start) - sum(k[4] - k[3] for k in kids)
        print("  " * depth + f"{name} {end - start}ms (자기 {selfs[name]}ms)")
        for k in kids:
            walk(k, depth + 1)
    walk(children[None][0], 0)
    return max(selfs, key=selfs.get)

print("자기 시간이 가장 긴 곳:", show(SPANS))
```

```output
POST /v2/orders 2140ms (자기 4ms)
  ordering 대기 주문 저장 12ms (자기 12ms)
  inventory 재고 예약 44ms (자기 44ms)
  payment 결제 2062ms (자기 8ms)
    가짜 결제 회사 승인 2054ms (자기 2054ms)
  ordering 주문 확정 18ms (자기 18ms)
자기 시간이 가장 긴 곳: 가짜 결제 회사 승인
```

payment 결제는 2,062ms이지만 그 가운데 2,054ms는 가짜 결제 회사를 기다린 시간이다. 자기 시간으로 보면 시간을 쓴 곳은 결제 회사이고, ordering과 payment 자신은 빠르다. 걸린 시간만 보면 루트와 payment가 먼저 눈에 띄지만, 그 둘은 자식을 기다렸을 뿐이다. 메트릭은 "주문 p95가 2초를 넘었다"를 알려 주고, 추적은 그 2초가 어디에 있는지 알려 준다. 17장의 결제용 자리와 차단기를 어디에 둘지도 이런 추적에서 근거를 얻는다. 스팬에도 비용이 있다. 요청마다 스팬이 여럿 생기므로, 요청 하나에 한 줄인 요청 로그보다 저장량이 크다. 규칙으로 정리한다. 스팬은 부모 ID로 나무를 이룬다. 느린 곳은 걸린 시간이 아니라 자기 시간이 긴 스팬이다.

::quiz{id="ch18-i03"}

## 18-5. SLI, SLO, SLA

기록이 있으면 "잘 돌고 있나"를 숫자로 물을 수 있다. 그 숫자를 무엇으로 정할지가 이 절이다. Google SRE 책 4장은 세 용어를 이렇게 정의한다.

- **서비스 수준 지표**(service level indicator, SLI): "a carefully defined quantitative measure of some aspect of the level of service that is provided", 곧 제공하는 서비스 수준의 한 측면을 주의 깊게 정의한 정량 척도다.
- **서비스 수준 목표**(service level objective, SLO): "a target value or range of values for a service level that is measured by an SLI", 곧 SLI로 잰 서비스 수준의 목표값이나 범위다.
- **서비스 수준 협약**(service level agreement, SLA): SLO를 지키거나 어겼을 때의 결과가 들어 있는 사용자와의 명시적·암묵적 계약이다. 같은 장은 명시적인 결과가 없다면 거의 틀림없이 SLO라고 적는다.

SRE 워크북의 "Implementing SLOs"는 SLI를 좋은 사건 수를 전체 사건 수로 나눈 비율로 다루라고 권한다. 그러면 SLI는 0%(아무것도 안 됨)에서 100%(아무것도 안 깨짐) 사이에 놓인다. 책방의 주문 API에서 좋은 사건은 10장의 정의대로 5xx가 아닌 응답이다. 응답이 아예 없던 요청은 서버 로그에 남지 않을 수 있으므로, 부하 분산기처럼 요청이 서버에 닿기 전의 자리에서 센다. [10장](/arch/ch10/)은 가용성을 정상으로 응답한 시간의 비율로 정했다. 요청 수로 세면 무엇이 달라질까? 30일 동안 43분짜리 장애가 한 번 났다고 하자. 시간 기준으로는 허용 중단 43.2분 안이다. 먼저 예측해 보자. 그 43분이 새벽 3시일 때와 저녁 피크일 때 요청 기준 가용성은 같을까? 3장의 가정대로 하루 주문 요청 1,000건 가운데 20%가 저녁 피크 1시간에 오고, 나머지는 다른 23시간에 고르게 온다고 둔다.

```python
import math

MONTH = 30 * 24 * 60                                   # 분
DAY_ORDERS = 1000                                      # 하루 주문 요청(3장 가정)

def per_minute(peak):
    """분당 평균 주문 요청. 피크 1시간에 하루의 20%, 나머지 23시간에 80%(3장 가정)."""
    return DAY_ORDERS * (0.2 if peak else 0.8 / 23) / 60

def availability(outage_minutes, peak):
    time_based = 1 - outage_minutes / MONTH
    request_based = 1 - outage_minutes * per_minute(peak) / (30 * DAY_ORDERS)
    return f"시간 기준 {time_based:.3%}, 요청 기준 {request_based:.3%}"

print("새벽 43분 장애:", availability(43, peak=False))
print("피크 43분 장애:", availability(43, peak=True))
```

```output
새벽 43분 장애: 시간 기준 99.900%, 요청 기준 99.917%
피크 43분 장애: 시간 기준 99.900%, 요청 기준 99.522%
```

시간 기준으로는 둘 다 99.900%다. 요청 기준으로는 새벽 장애가 99.9%를 넘고, 피크 장애는 99.5%대로 떨어진다. 피크에 멈춘 43분 동안 실패한 손님이 훨씬 많기 때문이다. SRE 책 3장도 Google은 가동 시간 비율 대신 요청 성공률로 가용성을 정의한다고 적는다. 손님이 겪은 실패를 세려면 요청 기준이 맞다. 반대로 요청이 거의 없는 서비스는 실패 한 건이 비율을 크게 흔든다. 그 문제는 18-7절에서 다시 본다.

2장의 검색 목표 "피크 시간 p95 300ms 이하"도 비율로 바꿀 수 있다. 2장의 최근접 순위 방식에서 p95가 300ms 이하라는 것은, 300ms 안에 끝난 요청이 95% 이상이라는 것과 같을까? 지연 목록을 1,000번 만들어 두 판정이 어긋나는지 센다.

```python
def p95(xs):                                           # 2장 최근접 순위 방식
    return sorted(xs)[math.ceil(0.95 * len(xs)) - 1]

rng, agree = random.Random(2), Counter()
for _ in range(1000):
    xs = [rng.expovariate(1 / rng.uniform(80, 120)) for _ in range(rng.randint(20, 200))]
    agree[(p95(xs) <= 300, sum(x <= 300 for x in xs) / len(xs) >= 0.95)] += 1
print(sorted(agree.items()))
```

```output
[((False, False), 464), ((True, True), 536)]
```

두 판정은 한 번도 어긋나지 않았다. 300ms 이하인 요청이 k개이면, p95 ≤ 300은 k가 ⌈0.95n⌉ 이상이라는 뜻이고, k는 정수이므로 k ≥ 0.95n과 같다. 그래서 검색 SLI를 "피크 시간 검색 요청 가운데 300ms 안에 성공한 요청의 비율", SLO를 95%로 둘 수 있다. 비율로 적으면 주문과 검색의 목표를 같은 방식으로 재고, 같은 방식으로 경보를 만든다. 규칙으로 정리한다. SLI는 좋은 사건 ÷ 전체 사건으로 정의하고, 세는 자리와 좋은 사건의 조건을 함께 적는다. SLO는 그 비율의 목표이고, SLA는 결과가 붙은 약속이다.

::quiz{id="ch18-i04"}
::quiz{id="ch18-i05"}

## 18-6. 오류 예산

SLO 99.9%는 거꾸로 읽으면 "30일 동안 요청의 0.1%는 실패해도 된다"다. SRE 워크북은 SLO가 목표 백분율이면 **오류 예산**(error budget)은 100%에서 SLO를 뺀 것이라고 적는다. 주문 요청이 30일에 30,000건이면 허용 실패는 30건이다. 같은 문서는 4주 동안 요청 300만 건을 받은 서비스가 SLO 99.9%에서 오류 3,000건(0.1%)의 예산을 가졌다는 예를 든다.

예산을 얼마나 썼는지 보려고 한 달의 주문 요청을 시드 고정으로 만든다. 요청은 하루 1,000건의 일정한 속도로 오고(이 절은 피크를 빼고 단순하게 둔다), 평소에는 0.02%가 실패한다. 사고가 둘 있다. 사고 A는 9일 14\:00부터 15분 동안 결제 회사가 멈춰 모든 주문이 실패한다. 사고 B는 20일부터 나흘 동안 새 판의 버그로 주문의 0.5%가 실패한다. 먼저 예측해 보자. 15분의 A와 나흘의 B 가운데 예산을 더 많이 쓰는 쪽은 어느 것일까?

```python
DAY = 24 * 60
SLO = 0.999
INCIDENTS = {"A": (8 * DAY + 14 * 60, 8 * DAY + 14 * 60 + 15),   # 9일 14:00부터 15분
             "B": (19 * DAY, 23 * DAY)}                           # 20일 0시부터 나흘

def exp_sample(rng, rate):
    """평균이 1/rate인 지수 분포 값. 13장처럼 rng.random()만 쓴다."""
    return -math.log(1.0 - rng.random()) / rate

def fail_prob(t):
    if INCIDENTS["A"][0] <= t < INCIDENTS["A"][1]:
        return 1.0                                     # 결제 회사가 멈췄다
    if INCIDENTS["B"][0] <= t < INCIDENTS["B"][1]:
        return 0.005                                   # 새 판의 버그
    return 0.0002                                      # 평소

def month_of_orders(seed):
    """30일 동안의 주문 요청 (분 단위 도착 시각, 실패 여부). 하루 1,000건(가정)."""
    rng, reqs = random.Random(seed), []
    t = exp_sample(rng, DAY_ORDERS / DAY)
    while t < MONTH:
        reqs.append((t, rng.random() < fail_prob(t)))
        t += exp_sample(rng, DAY_ORDERS / DAY)
    return reqs

REQS = month_of_orders(1)
budget = (1 - SLO) * len(REQS)
print("요청", len(REQS), "실패", sum(f for _, f in REQS), "허용 실패", round(budget, 1))
for name, (s, e) in INCIDENTS.items():
    print("사고", name, "실패", sum(f for t, f in REQS if s <= t < e))
used = 0
for t, failed in REQS:
    used += failed
    if used > budget:
        print(f"예산이 바닥난 때: {int(t) // DAY + 1}일 {int(t) % DAY // 60:02d}시")
        break
for day in (8, 9, 19, 30):
    print(f"{day}일 끝 남은 예산 {1 - sum(f for t, f in REQS if t < day * DAY) / budget:.0%}")
```

```output
요청 29653 실패 35 허용 실패 29.7
사고 A 실패 8
사고 B 실패 23
예산이 바닥난 때: 23일 11시
8일 끝 남은 예산 100%
9일 끝 남은 예산 73%
19일 끝 남은 예산 66%
30일 끝 남은 예산 -18%
```

15분의 A가 예산의 4분의 1을 한 번에 썼고, 나흘의 B는 그보다 많은 실패를 천천히 쌓아 23일에 예산을 바닥냈다. 한 달 끝에는 예산이 0% 아래다. 이 장의 핵심 그림이 이 결과다. 이 모형은 달이 끝난 뒤의 전체 요청 수로 예산을 정했다. 실제로는 지난 30일처럼 창을 굴리며 그날까지의 요청으로 계산한다. SRE 워크북은 일반적인 창으로 4주 굴림 창을 권한다. 예산은 숫자로 끝나지 않는다. SRE 책 3장은 SLO 위반이 잦아 예산을 다 쓰면 출시를 잠시 멈추고, 시험과 개선에 힘을 돌린다고 적는다. SRE 워크북은 예산이 바닥났을 때 무엇을 할지 적은 정책이 있어야 예산을 쓸 수 있다고 한다. 이것을 **오류 예산 정책**(error budget policy)이라고 한다. 책방의 정책은 ADR-0016에 적는다. 예산이 남아 있으면 새 판을 내보내는 위험을 감수할 수 있고, 바닥나면 고치는 변경만 낸다. 새 판을 일부에게만 보내고 오류율로 되돌리는 카나리(→19장)도 이 SLI를 판마다 나눠 잰 값으로 판정한다.

::quiz{id="ch18-i06"}

## 18-7. 소진 속도와 증상 중심 경보

예산이 바닥난 것을 월말에 알면 늦다. 예산이 줄어드는 빠르기를 보고 그 자리에서 사람을 불러야 한다. SRE 워크북 "Alerting on SLOs"는 **소진 속도**(burn rate)를 SLO에 견주어 서비스가 오류 예산을 쓰는 빠르기라고 정의한다. 소진 속도 1은 30일 창의 예산을 딱 30일에 다 쓰는 빠르기다. 문서의 예대로 SLO 99.9%에서 오류율이 계속 0.1%이면 소진 속도가 1이다. 그래서 어떤 창에서 잰 소진 속도는 그 창의 실패 비율 ÷ (1 − SLO)다. 모든 요청이 실패하면 소진 속도는 1,000이고, 같은 문서의 표대로 43분이면 30일 예산이 다 준다.

사람에게 알려 나서게 하는 알림을 **경보**(alert)라고 한다. 워크북은 사람을 바로 부르는 경보와 나중에 처리할 **티켓**(ticket)을 나눈다. 이 장은 사람을 바로 부르는 경보를 **긴급 경보**(page)라고 부른다. 문서가 권하는 규칙은 SLO 99.9%에서 다음 셋이다. 긴 창의 소진 속도와 그 12분의 1인 짧은 창의 소진 속도가 모두 기준을 넘을 때 울린다. 짧은 창은 사고가 끝난 뒤 경보가 빨리 그치게 한다.

| 종류 | 긴 창 | 짧은 창 | 소진 속도 | 긴 창에서 쓴 예산 |
|---|---|---|---|---|
| 긴급 경보 | 1시간 | 5분 | 14.4 | 2% |
| 긴급 경보 | 6시간 | 30분 | 6 | 5% |
| 티켓 | 3일 | 6시간 | 1 | 10% |

14.4는 "1시간에 예산의 2%"에서 나온다. 30일은 720시간이므로 0.02 × 720 ÷ 1 = 14.4다. 같은 식으로 6시간에 5%는 0.05 × 720 ÷ 6 = 6이다. 이 규칙을 18-6절의 한 달에 돌린다. 워크북은 경보를 정밀도(감지한 사건 가운데 의미 있는 사건의 비율), 재현율(의미 있는 사건 가운데 감지한 비율), 감지 시간, 그친 뒤까지 울리는 시간으로 평가한다. 여기서는 사고 밖에서 울린 경보 수(정밀도의 반대쪽)와 사고가 시작된 뒤 처음 울리기까지의 시간을 센다. 먼저 예측해 보자. 하루 1,000건인 주문 API에서 가장 빠른 1시간 규칙은 잘 맞을까?

```python
def burn_series(reqs, window):
    """분마다 지난 window분의 소진 속도 = 실패 비율 / (1 - SLO)."""
    total, bad = [0] * (MONTH + 1), [0] * (MONTH + 1)
    for t, failed in reqs:
        total[int(t) + 1] += 1
        bad[int(t) + 1] += failed
    for m in range(1, MONTH + 1):                      # 누적 수로 바꾼다
        total[m] += total[m - 1]
        bad[m] += bad[m - 1]
    out = []
    for m in range(1, MONTH + 1):
        n = total[m] - total[max(0, m - window)]
        out.append((bad[m] - bad[max(0, m - window)]) / n / (1 - SLO) if n else 0.0)
    return out

RULES = {"긴급 1시간": (60, 5, 14.4), "긴급 6시간": (360, 30, 6), "티켓 3일": (3 * DAY, 360, 1)}

def evaluate(reqs, long_w, short_w, threshold):
    """두 창이 모두 기준을 넘는 순간 경보가 시작된다. (사고 밖 경보 수, 사고별 감지까지 분)."""
    long_b, short_b = burn_series(reqs, long_w), burn_series(reqs, short_w)
    outside, detected, firing = 0, {}, False
    for m in range(MONTH):
        fire = long_b[m] >= threshold and short_b[m] >= threshold
        if fire and not firing:
            hit = [k for k, (s, e) in INCIDENTS.items() if s <= m <= e + long_w]
            if hit:
                detected.setdefault(hit[0], m - INCIDENTS[hit[0]][0])
            else:
                outside += 1
        firing = fire
    return outside, detected

for name, rule in RULES.items():
    print(name, evaluate(REQS, *rule),
          "시드 1~10의 사고 밖 경보", [evaluate(month_of_orders(s), *rule)[0] for s in range(1, 11)])
```

```output
긴급 1시간 (4, {'A': 1, 'B': 227}) 시드 1~10의 사고 밖 경보 [4, 5, 5, 11, 3, 3, 3, 3, 6, 0]
긴급 6시간 (0, {'A': 5, 'B': 466}) 시드 1~10의 사고 밖 경보 [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
티켓 3일 (0, {'A': 6, 'B': 466}) 시드 1~10의 사고 밖 경보 [0, 0, 1, 16, 0, 0, 1, 0, 0, 0]
```

1시간 규칙은 사고 A를 1분 만에 잡았지만, 사고가 없는데도 이 달에 네 번 울렸다. 시드 열 달 가운데 아홉 달이 그랬다. 주문 API는 1시간에 약 42건을 받으므로 평소의 실패 한 건만으로 1시간 실패 비율이 2%를 넘고, 소진 속도 14.4를 넘는다. 5분 창에는 서너 건뿐이라 그 한 건이 짧은 창도 넘긴다. 6시간 규칙은 사고 A를 5분 만에 잡고 사고 밖에서는 열 달 내내 울리지 않았다. 사고 B는 소진 속도가 5라 6보다 낮지만, 평소 실패와 겹친 시각에 약 8시간 만에 울렸다. 그 뒤로도 30분 창에 주문이 스무 건 남짓이라 실패가 창을 빠져나갈 때마다 꺼졌다가 다시 켜진다(핵심 그림의 빨간 삼각형). 같은 사고의 경보는 하나로 묶어 알려야 한다. 티켓 규칙은 대체로 조용했으나, 평소 실패가 유난히 많았던 넷째 달에는 사고 없이 16번 울렸다.

워크북에도 요청이 적은 서비스의 절이 따로 있다. 이 방식이 요청이 적은 시스템에서 문제를 일으킬 수 있다고 적고, 가짜 요청을 만들어 보내기, 여러 서비스의 요청을 한 묶음으로 합치기, 클라이언트가 백오프와 지터로 재시도하게 고치기, SLO 낮추기, 경보의 창 늘리기를 대책으로 든다. 책방은 창을 늘리는 쪽을 고른다. 1시간 규칙을 빼면 사고 A를 1분이 아니라 5분 만에 안다. 그 4분 동안 주문 약 3건이 더 실패하는 대신, 한 달에 네 번쯤 사람을 깨우던 경보가 사라진다. 주문이 늘어 1시간에 수백 건이 되면 다시 본다.

경보를 무엇에 거느냐도 정해야 한다. SRE 책 6장은 감시 시스템이 "무엇이 깨졌나"와 "왜"에 답해야 하고, 앞의 것이 **증상**(symptom), 뒤의 것이 (중간일 수도 있는) 원인이라고 적는다. 손님이 겪는 실패, 곧 SLI가 나빠진 것에 거는 경보를 **증상 중심 경보**(symptom-based alert)라고 한다. CPU 사용률이나 데이터베이스 연결 수 같은 원인에 건 경보는 손님이 아무 실패도 겪지 않을 때 울릴 수 있고, 처음 보는 원인으로 난 실패에는 울리지 않는다. 같은 장은 긴급 경보마다 할 수 있는 일이 있어야 하고, 울릴 때마다 급하게 움직일 수 있어야 한다고 적는다. 같은 장이 감시할 것으로 드는 네 가지 황금 신호(지연, 트래픽, 오류, 포화) 가운데 지연과 오류는 손님이 겪는 증상이고, 포화는 원인 쪽에 가깝다. 원인 지표는 경보가 울린 뒤 18-3·18-4절의 추적과 함께 "왜"를 찾는 데 쓴다. [11장](/arch/ch11/)의 죽은 편지 큐는 어떨까? 메시지가 큐에 들어온 것은 손님의 주문이 실패한 것이 아니라, 누군가 고쳐서 다시 넣어야 할 일이 생긴 것이다. 그래서 긴급 경보가 아니라 티켓으로 둔다. 다만 배송 알림이 늦어지는 것도 손님이 겪는 일이므로, 큐에 머문 메시지의 나이를 재어 하루를 넘기면 긴급 경보로 올린다. 규칙으로 정리한다. 경보는 SLI의 소진 속도에 건다. 긴 창과 짧은 창을 함께 쓰고, 요청이 적으면 창을 늘린다. 할 일이 없는 경보는 긴급 경보로 두지 않는다.

| 소진 속도 경보 | 내용 |
|---|---|
| 얻는 것 | 손님이 겪는 실패를 예산에 견주어 급한 정도를 나눈다. 원인을 미리 몰라도 울린다 |
| 포기하는 것 | 기준값과 창을 정하고 고쳐야 한다. 요청이 적으면 잘못 울리거나, 창을 늘린 만큼 늦게 안다 |
| 쓰지 않는 편이 나은 경우 | SLO가 아직 없거나, 요청이 너무 적어 창을 며칠로 늘려도 실패 한두 건이 비율을 정할 때. 가짜 요청을 보내거나 실패 건수로 경보한다 |

::quiz{id="ch18-i07"}
::quiz{id="ch18-i08"}

## 18-8. 결정 기록 실습

이 장의 결정은 주문 API의 SLI·SLO와 경보, 그리고 추적 문맥을 싣는 규칙이다. [4장](/arch/ch04/)의 양식으로 적고, 17장처럼 4장 4-6절의 검사 규칙을 한 함수로 옮긴 `check_adr`로 확인한다. 이 기록은 10장의 가용성 정의나 ADR-0015의 장치를 바꾸지 않고, 그것을 재고 경보하는 방법을 더한다. 그 관계를 맥락 칸에 적는다.

```python
def check_adr(text):                 # 4장 4-6절의 검사 규칙을 짧게 옮겼다(17장과 같다)
    title, sec, current = "", {}, None
    for line in text.strip().splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            current = line[3:].strip()
            sec[current] = ""
        elif current is not None and line.strip():
            sec[current] += line.strip() + " "
    problems = [] if title.startswith("ADR-") else ["제목에 번호가 없다"]
    problems += [f"빈 항목: {n}" for n in ("상태", "맥락", "결정", "검토한 대안", "결과") if not sec.get(n)]
    status = sec.get("상태", "").strip()
    word = (status.replace(":", " ").split() or [""])[0]
    if status and word not in ("제안", "채택", "폐기", "대체"):
        problems.append(f"알 수 없는 상태: {status}")
    if word == "대체" and "ADR-" not in status:
        problems.append("대체한 기록의 번호가 없다")
    return problems

ADR_0016 = """
# ADR-0016: 주문 API는 요청 기준 SLO와 6시간 창 소진 속도로 경보하고, 모든 요청과 메시지에 추적 문맥을 싣는다

## 상태
채택

## 맥락
주문 API의 목표는 월 가용성 99.9%다(2장). 10장은 가용성을 정상 응답 시간의 비율로 정했다. 이 기록은 그 정의를 바꾸지 않고, 손님이 겪은 실패를 세는 요청 기준 SLI를 함께 잰다.
같은 43분 장애라도 피크에 나면 요청 기준 가용성이 99.5%대로 떨어진다(18-5절).
주문 요청은 하루 약 1,000건(가정)이라 1시간에 약 42건이다. 워크북의 1시간 창 규칙은 시드 열 달 가운데 아홉 달에 사고 없이 울렸고, 6시간 창 규칙은 한 번도 그러지 않고 15분 장애를 5분 만에 잡았다(18-7절).
ADR-0015의 차단기와 결제용 자리, ADR-0012의 캐시, 10장의 /v1은 운영 숫자가 있어야 다시 볼 수 있다. 이 기록은 그 장치들을 바꾸지 않는다.

## 결정
주문 API SLI는 부하 분산기에서 센 주문 요청 가운데 5xx가 아닌 응답의 비율이고, SLO는 30일 굴림 창 99.9%다. 검색 SLI는 피크 시간 검색 요청 가운데 300ms 안에 성공한 비율이고, SLO는 95%다.
6시간 창과 30분 창의 소진 속도가 모두 6 이상이면 긴급 경보, 3일 창과 6시간 창이 모두 1 이상이면 티켓을 연다. 죽은 편지 큐에 메시지가 들어오면 티켓, 큐에 하루 넘게 머문 메시지가 있으면 긴급 경보다.
30일 예산이 바닥나면 고치는 변경만 배포한다.
모든 HTTP 요청과 메시지에 traceparent를 싣는다. 로그는 JSON 한 줄에 trace와 span을 적는다. 메트릭은 로그를 세어 만들고, 칸에는 경로, 상태, 판, 손님 종류만 둔다. 사용자 id는 로그에만 둔다.

## 검토한 대안
(가) 시간 기준 가용성만 잰다: 피크 장애와 새벽 장애를 같게 센다(18-5절).
(나) 워크북 표의 1시간 창 규칙까지 쓴다: 사고 A를 1분 만에 알지만 사고 없는 긴급 경보가 거의 매달 난다(18-7절). 주문이 1시간에 수백 건이 되면 다시 검토.
(다) CPU와 연결 수 같은 원인에 경보를 건다: 손님이 실패를 겪지 않아도 울리고, 처음 보는 원인은 놓친다(18-7절).

## 결과
좋아지는 것: 손님이 겪은 실패를 예산에 견주어 급한 정도를 나눈다. 실패한 주문 하나의 기록을 모든 서비스와 메시지에서 모은다. 앞 장들이 미뤄 둔 적중률, 차단기 열림, /v1 손님 수를 잰다.
나빠지는 것: 15분 장애를 1분이 아니라 5분 만에 안다. 모든 호출과 메시지 코드가 추적 문맥을 넘겨야 하고, 한 곳이라도 빠지면 그 아래 기록이 떨어진다. 로그 저장량이 요청 수에 비례해 는다. 기준값(6, 1, 하루, 95%)은 가정에서 나온 값이다.
다시 볼 신호: 사고 없는 긴급 경보가 한 달에 한 번을 넘거나, 손님 항의가 경보보다 먼저 오거나, 주문 요청이 1시간에 수백 건을 넘으면 다시 본다.
"""
print(check_adr(ADR_0016))
```

```output
[]
```

맥락 칸에는 이 기록이 바꾸지 않는 앞 결정(10장의 정의, ADR-0012, ADR-0015)과의 관계를 적었다. 바꾸지 않으므로 그 기록들의 상태는 그대로 "채택"이다. 검토한 대안 (나)는 버린 것이 아니라 요청이 늘면 다시 볼 대안이라 조건을 붙였다. 경보의 기준값은 사실이 아니라 결정이므로 결정 칸에 두고, 그것이 가정에서 나왔다는 점은 나빠지는 것에 적었다.

**과제.** 책방이 협력사(partner-a)와 "주문 API 월 가용성 99.5%를 지키지 못하면 그달 수수료의 10%를 돌려준다"는 계약을 맺기로 했다고 하자. 18-5절의 용어로 이것이 SLI·SLO·SLA 가운데 무엇인지 정하고, `과제용: 협력사 계약의 가용성 약속을 내부 SLO와 떼어 둔다`라는 제목으로 새 ADR의 맥락과 결정 칸을 적는다. 결정 칸에는 계약의 99.5%와 내부 SLO 99.9%를 어떻게 함께 두는지, 그리고 계약 위반을 어떤 SLI로 셀지를 적는다. 이 기록이 ADR-0016을 바꾸는지도 맥락 칸 첫 줄에 적는다. 번호가 없으니 `check_adr`에는 "제목에 번호가 없다" 하나만 나와야 한다.

::quiz{id="ch18-i09"}

## 18-9. 실습과 문제

[문제 노트북](/notebooks/arch/문제/ch18_관측_가능성과_SLO.ipynb)을 열고 위에서부터 푼다. 다 푼 뒤에 [해설 노트북](/notebooks/arch/해설/ch18_관측_가능성과_SLO.ipynb)과 비교한다. 로컬 서버는 쓰지 않고, 한 달 시뮬레이션 셀은 몇 초 안에 끝난다.

| 번호 | 내용 | 관련 절 |
|---|---|---|
| 1 | JSON 로그에서 경로·상태별 요청 수와 캐시 적중률 메트릭 만들기 | 18-2 |
| 2 | `traceparent` 만들기와 읽기, 잘못된 값 거르기 | 18-3 |
| 3 | 섞인 로그를 추적으로 묶고 실패의 원인 서비스 찾기 | 18-3 |
| 4 | 스팬 나무의 자기 시간 계산 | 18-4 |
| 5 | 시간 기준과 요청 기준 가용성, 남은 오류 예산 | 18-5, 18-6 |
| 6 | 두 창 소진 속도 경보 규칙 | 18-7 |

## 18-10. 자주 나는 문제

| 증상 | 원인 | 해결 |
|---|---|---|
| 한 서비스 아래의 로그가 추적에서 떨어져 나온다 | 그 서비스가 받은 `traceparent`를 아래 호출이나 메시지에 넘기지 않았다 | 호출과 메시지를 만드는 한곳에서 문맥을 싣는다(18-3절) |
| 메트릭 저장소가 갑자기 느려지고 비용이 는다 | 메트릭 칸에 사용자 id나 요청 번호를 넣어 값의 수가 폭증했다 | 값의 종류가 많은 칸은 로그에만 둔다(18-2절) |
| 대시보드의 가용성은 99.9%인데 손님 항의가 많다 | 시간 기준으로 재서 피크 장애를 적게 센다. 또는 서버에 닿지 못한 요청을 서버 로그로 셌다 | 요청 기준 SLI를 부하 분산기에서 센다(18-5절) |
| 느린 주문을 추적했더니 루트와 payment가 가장 오래 걸렸다 | 걸린 시간에는 자식을 기다린 시간이 들어 있다 | 자기 시간이 긴 스팬을 찾는다(18-4절) |
| 새벽에 긴급 경보가 울렸는데 볼 것이 없다 | 요청이 적은 API에 짧은 창 규칙을 썼다. 또는 원인 지표에 경보를 걸었다 | 창을 늘리거나 요청을 묶고, 증상에 경보를 건다(18-7절) |
| 예산이 바닥났는데 아무 일도 바뀌지 않는다 | 예산이 바닥났을 때의 정책이 없다 | 오류 예산 정책을 ADR에 적는다(18-6절) |

## 18-11. 공식 문서와 참고 자료

- OpenTelemetry, Observability primer(관측 가능성, 텔레메트리, 로그와 스팬의 정의, SLI·SLO): <https://opentelemetry.io/docs/concepts/observability-primer/>
- OpenTelemetry, Traces(스팬의 이름·문맥·부모 ID·시각·속성, 루트 스팬): <https://opentelemetry.io/docs/concepts/signals/traces/>
- W3C, Trace Context(2021 권고안, `traceparent`의 네 칸, `trace-id`·`parent-id`의 길이, 모두 0인 값): <https://www.w3.org/TR/trace-context/>
- Google SRE 책 3장, "Embracing Risk"(요청 성공률로 정의한 가용성, 예산이 바닥나면 출시를 멈춘다): <https://sre.google/sre-book/embracing-risk/>
- Google SRE 책 4장, "Service Level Objectives"(SLI·SLO·SLA의 정의, 백분위를 쓰는 이유): <https://sre.google/sre-book/service-level-objectives/>
- Google SRE 책 6장, "Monitoring Distributed Systems"(증상과 원인, 네 가지 황금 신호, 긴급 경보의 조건): <https://sre.google/sre-book/monitoring-distributed-systems/>
- Google SRE 워크북, "Implementing SLOs"(좋은 사건 ÷ 전체 사건, 오류 예산, 4주 굴림 창, 오류 예산 정책): <https://sre.google/workbook/implementing-slos/>
- Google SRE 워크북, "Alerting on SLOs"(소진 속도, 경보의 네 평가 기준, 여러 창·여러 소진 속도 규칙의 표, 요청이 적은 서비스): <https://sre.google/workbook/alerting-on-slos/>
- Python 3.12, `http.server`(`BaseHTTPRequestHandler.headers`, `log_message`, 운영 환경에 권하지 않음): <https://docs.python.org/3.12/library/http.server.html>
- Python 3.12, `urllib.request`(`Request`의 `headers`, 빈 딕셔너리를 준 `ProxyHandler`): <https://docs.python.org/3.12/library/urllib.request.html>
