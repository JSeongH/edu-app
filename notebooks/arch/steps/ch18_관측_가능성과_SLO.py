CELLS = [
    ("md", """# 18장 실습 · 관측 가능성과 SLO

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 로컬 서버는 쓰지 않는다. 로그와 스팬은 본문처럼 손으로 만든 기록이고, 한 달 기록은 `random.Random(시드)`로 만든다. 표준 라이브러리만 쓴다."""),
    ("run", """import json, math, random
from collections import Counter

def request_log(seed, n):
    \"\"\"웹 앱 한 시간의 요청 기록(가정). 본문 18-2절과 같다.\"\"\"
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
print('준비 완료', len(LINES))"""),
    ("md", """## 1. 로그에서 메트릭 만들기

- `requests_metric(lines)`: JSON 줄마다 `(route, status)`를 세어 `Counter`로 돌려준다.
- `hit_rate(lines)`: `cache` 칸이 있는 줄 가운데 `"hit"`의 비율(0~1의 실수). `cache` 칸이 있는 줄이 없으면 `None`.
- `v1_clients(lines)`: 경로가 `/v1/`로 시작하는 요청을 보낸 손님 이름을 정렬한 목록(중복 없음).

<details><summary>힌트</summary>

`json.loads(line)`으로 딕셔너리를 얻는다. `Counter((e["route"], e["status"]) for e in events)`. 손님 목록은 `sorted({...})`.

</details>"""),
    ("todo", """def requests_metric(lines):
    return ...

def hit_rate(lines):
    return ...

def v1_clients(lines):
    return ...""", """def requests_metric(lines):
    return Counter((e["route"], e["status"]) for e in map(json.loads, lines))

def hit_rate(lines):
    marks = [e["cache"] for e in map(json.loads, lines) if "cache" in e]
    return marks.count("hit") / len(marks) if marks else None

def v1_clients(lines):
    return sorted({e["client"] for e in map(json.loads, lines) if e["route"].startswith("/v1/")})"""),
    ("run", """m = requests_metric(LINES)
assert m[("/v2/books", 503)] == 7 and m[("/v1/books", 200)] == 69      # 본문 18-2절
assert sum(m.values()) == 2000 and len(m) == 6
assert round(hit_rate(LINES), 3) == 0.797
assert v1_clients(LINES) == ["partner-a", "partner-b"]
assert hit_rate(['{"route": "/v2/orders", "status": 200}']) is None
print('통과')"""),
    ("sol", """메트릭 여섯 개로 2,000줄의 요청 수와 적중률을 요약했다. 그러나 `requests_metric`의 결과만 남기면 503을 받은 요청이 어느 손님의 몇 번째 요청인지는 다시 알 수 없다. `v1_clients`처럼 손님 종류를 센 메트릭은 값의 종류가 넷뿐이라 메트릭으로 두기 좋지만, 같은 방식으로 사용자 id를 세면 값이 사용자 수만큼 는다."""),
    ("md", """## 2. traceparent 만들기와 읽기

W3C Trace Context의 `traceparent`는 `버전-추적ID-부모ID-플래그`다. 버전은 `"00"`, 추적 ID는 16진수 소문자 32자리, 부모 ID는 16자리, 플래그는 2자리다. 모두 0인 추적 ID와 부모 ID는 잘못된 값이다.

- `make_traceparent(trace_id, span_id)`: `"00-{trace_id}-{span_id}-01"`을 돌려준다.
- `parse_traceparent(header)`: 올바르면 `(trace_id, parent_id)`, 그렇지 않으면(칸 수, 버전, 길이, 16진수 소문자, 모두 0) `None`을 돌려준다. `None`을 받은 서비스는 새 추적을 연다.

<details><summary>힌트</summary>

`header.split("-")`가 네 칸인지 본다. 16진수 소문자인지는 `all(ch in "0123456789abcdef" for ch in s)`로 본다. 모두 0인지는 `set(s) == {"0"}`.

</details>"""),
    ("todo", """def make_traceparent(trace_id, span_id):
    return ...

def parse_traceparent(header):
    return ...""", """HEX = set("0123456789abcdef")

def make_traceparent(trace_id, span_id):
    return f"00-{trace_id}-{span_id}-01"

def parse_traceparent(header):
    parts = header.split("-")
    if len(parts) != 4:
        return None
    version, trace_id, parent_id, flags = parts
    if version != "00" or len(trace_id) != 32 or len(parent_id) != 16 or len(flags) != 2:
        return None
    if not all(set(s) <= HEX for s in parts) or set(trace_id) == {"0"} or set(parent_id) == {"0"}:
        return None
    return trace_id, parent_id"""),
    ("run", """t, s = "4bf92f3577b34da6a3ce929d0e0e4736", "00f067aa0ba902b7"
assert make_traceparent(t, s) == "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
assert parse_traceparent(make_traceparent(t, s)) == (t, s)
assert parse_traceparent("00-" + "0" * 32 + "-00f067aa0ba902b7-01") is None     # 모두 0
assert parse_traceparent("00-4BF92F3577B34DA6A3CE929D0E0E4736-00f067aa0ba902b7-01") is None  # 대문자
assert parse_traceparent("00-4bf92f35-00f067aa0ba902b7-01") is None            # 짧은 추적 ID
assert parse_traceparent("order-42") is None
print('통과')"""),
    ("sol", """잘못된 머리를 받았을 때 그대로 넘기면 아래 서비스들이 엉뚱한 추적에 기록을 붙인다. 읽지 못하면 버리고 새 추적을 여는 편이 안전하다. 이 문제는 버전 00만 받는다. 권고안의 다른 버전 규칙은 다루지 않았다."""),
    ("md", """## 3. 섞인 로그를 추적으로 묶고 원인 찾기

`root_causes(lines)`: JSON 줄(`trace`, `span`, `parent`, `svc`, `status`)을 `trace`로 묶고, 추적마다 원인 서비스 목록을 담은 딕셔너리를 돌려준다. 원인은 상태가 200이 아닌 줄 가운데, 그 줄의 `span`을 `parent`로 둔 실패 줄이 없는 것이다. 실패가 없는 추적의 목록은 비어 있다. 목록은 서비스 이름 순으로 정렬한다.

<details><summary>힌트</summary>

본문 18-3절 두 번째 코드와 같다. `by_trace.setdefault(e["trace"], []).append(e)`로 묶는다.

</details>"""),
    ("todo", """def root_causes(lines):
    return ...""", """def root_causes(lines):
    by_trace = {}
    for line in lines:
        e = json.loads(line)
        by_trace.setdefault(e["trace"], []).append(e)
    out = {}
    for trace, es in by_trace.items():
        failed = [e for e in es if e["status"] != 200]
        out[trace] = sorted(e["svc"] for e in failed if not any(c["parent"] == e["span"] for c in failed))
    return out"""),
    ("run", """def line(trace, span, parent, svc, status):
    return json.dumps({"trace": trace, "span": span, "parent": parent, "svc": svc, "status": status})

logs = [line("01", "03", "02", "inventory", 200), line("02", "06", "04", "payment", 503),
        line("01", "02", None, "ordering", 200), line("02", "04", None, "ordering", 503),
        line("02", "05", "04", "inventory", 200), line("03", "08", "07", "inventory", 503),
        line("03", "09", "08", "catalog", 503), line("03", "07", None, "ordering", 503)]
random.Random(4).shuffle(logs)
assert root_causes(logs) == {"01": [], "02": ["payment"], "03": ["catalog"]}
logs.append(line("02", "0a", "04", "notification", 503))
assert root_causes(logs)["02"] == ["notification", "payment"]
print('통과')"""),
    ("sol", """추적 03에서는 ordering, inventory, catalog가 모두 503이지만 원인은 맨 아래의 catalog다. 위의 둘은 아래 서비스의 실패를 전했을 뿐이다. 같은 부모 아래 실패가 둘이면 원인도 둘이다. 이 규칙은 실패가 아래에서 위로 번진다는 가정에 기댄다. 위 서비스가 스스로 실패하고 아래를 부르지 않았다면, 원인은 그 위 서비스다."""),
    ("md", """## 4. 스팬 나무의 자기 시간

`self_times(spans)`: `spans`는 `(스팬 ID, 부모 ID, 이름, 시작 ms, 끝 ms)` 목록이다. 이름마다 자기 시간(걸린 시간 − 바로 아래 자식들의 걸린 시간 합)을 담은 딕셔너리를 돌려준다. `slowest(spans)`는 자기 시간이 가장 긴 스팬의 이름을 돌려준다.

<details><summary>힌트</summary>

먼저 부모 ID마다 자식들의 걸린 시간 합을 모은다. 손자는 빼지 않는다. 손자의 시간은 이미 자식의 걸린 시간 안에 있다.

</details>"""),
    ("todo", """def self_times(spans):
    return ...

def slowest(spans):
    return ...""", """def self_times(spans):
    child_sum = {}
    for sid, parent, name, start, end in spans:
        child_sum[parent] = child_sum.get(parent, 0) + (end - start)
    return {name: (end - start) - child_sum.get(sid, 0) for sid, parent, name, start, end in spans}

def slowest(spans):
    times = self_times(spans)
    return max(times, key=times.get)"""),
    ("run", """SPANS = [("01", None, "POST /v2/orders", 0, 2140), ("02", "01", "ordering 대기 주문 저장", 2, 14),
         ("03", "01", "inventory 재고 예약", 14, 58), ("04", "01", "payment 결제", 58, 2120),
         ("05", "04", "가짜 결제 회사 승인", 61, 2115), ("06", "01", "ordering 주문 확정", 2120, 2138)]
t = self_times(SPANS)
assert t["POST /v2/orders"] == 4 and t["payment 결제"] == 8 and t["가짜 결제 회사 승인"] == 2054   # 본문 18-4절
assert slowest(SPANS) == "가짜 결제 회사 승인"
search = [("a", None, "GET /v2/books", 0, 1000), ("b", "a", "catalog 검색", 0, 900),
          ("c", "b", "DB 조회", 10, 880), ("d", "a", "결과 정리", 900, 990)]
assert self_times(search) == {"GET /v2/books": 10, "catalog 검색": 30, "DB 조회": 870, "결과 정리": 90}
print('통과')"""),
    ("sol", """루트의 자기 시간 4ms는 자식들 사이의 빈틈이다. 빈틈이 크면 추적에 남지 않은 일(계측하지 않은 코드)이 있다는 신호다. 자기 시간이 가장 긴 스팬을 먼저 보고, 빈틈이 큰 스팬에는 계측을 더한다."""),
    ("md", """## 5. 시간 기준과 요청 기준 가용성, 남은 오류 예산

- `time_availability(outage_minutes, days=30)`: 1 − 중단 분 ÷ (days × 1440).
- `request_availability(failed, total)`: 1 − failed ÷ total.
- `remaining_budget(failed, total, slo)`: 남은 오류 예산의 비율. 허용 실패는 (1 − slo) × total이고, 1 − failed ÷ 허용 실패를 돌려준다. 다 쓰면 0, 넘기면 음수다.

<details><summary>힌트</summary>

세 함수 모두 한 줄이다.

</details>"""),
    ("todo", """def time_availability(outage_minutes, days=30):
    return ...

def request_availability(failed, total):
    return ...

def remaining_budget(failed, total, slo):
    return ...""", """def time_availability(outage_minutes, days=30):
    return 1 - outage_minutes / (days * 1440)

def request_availability(failed, total):
    return 1 - failed / total

def remaining_budget(failed, total, slo):
    return 1 - failed / ((1 - slo) * total)"""),
    ("run", """peak = 1000 * 0.2 / 60                      # 피크 분당 주문 요청(3장 가정)
night = 1000 * 0.8 / 23 / 60
assert f"{time_availability(43):.3%}" == "99.900%"
assert f"{request_availability(43 * night, 30000):.3%}" == "99.917%"      # 본문 18-5절
assert f"{request_availability(43 * peak, 30000):.3%}" == "99.522%"
assert round(remaining_budget(8, 29653, 0.999), 2) == 0.73                 # 본문 18-6절, 9일 끝
assert round(remaining_budget(35, 29653, 0.999), 2) == -0.18
assert round(remaining_budget(45, 45000, 0.999), 9) == 0
print('통과')"""),
    ("sol", """같은 43분이 시간 기준으로는 늘 99.900%이지만, 요청 기준으로는 언제 멈췄는지에 따라 99.917%와 99.522%로 갈린다. 남은 예산이 음수라는 것은 SLO를 이미 어겼다는 뜻이다. 오류 예산 정책은 예산이 0에 닿기 전에 무엇을 할지도 정해 두는 편이 낫다."""),
    ("md", """## 6. 두 창 소진 속도 경보

- `burn_rate(failed, total, slo)`: 창 안의 실패 비율 ÷ (1 − slo). 창에 요청이 없으면 0.0.
- `threshold(budget_fraction, window_hours, days=30)`: "window_hours 동안 30일 예산의 budget_fraction을 쓰면 경보"를 소진 속도 기준값으로 바꾼다. budget_fraction × (days × 24) ÷ window_hours.
- `page(long_window, short_window, limit, slo)`: 두 창은 각각 `(실패 수, 요청 수)`다. 두 창의 소진 속도가 모두 `limit` 이상이면 `True`.

<details><summary>힌트</summary>

본문 18-7절의 14.4 = 0.02 × 720 ÷ 1이 `threshold(0.02, 1)`이다.

</details>"""),
    ("todo", """def burn_rate(failed, total, slo):
    return ...

def threshold(budget_fraction, window_hours, days=30):
    return ...

def page(long_window, short_window, limit, slo):
    return ...""", """def burn_rate(failed, total, slo):
    return failed / total / (1 - slo) if total else 0.0

def threshold(budget_fraction, window_hours, days=30):
    return budget_fraction * days * 24 / window_hours

def page(long_window, short_window, limit, slo):
    return burn_rate(*long_window, slo) >= limit and burn_rate(*short_window, slo) >= limit"""),
    ("run", """assert round(burn_rate(3, 1000, 0.999), 6) == 3.0
assert burn_rate(0, 0, 0.999) == 0.0
assert round(threshold(0.02, 1), 6) == 14.4 and round(threshold(0.05, 6), 6) == 6.0
assert round(threshold(0.10, 72), 6) == 1.0
assert page((1, 42), (1, 4), 14.4, 0.999)            # 평소 실패 한 건이 1시간 규칙을 넘긴다(본문 18-7절)
assert not page((1, 250), (1, 21), 6, 0.999)         # 같은 한 건이 6시간 규칙은 넘기지 못한다
assert page((10, 250), (1, 21), 6, 0.999)
assert not page((10, 250), (0, 21), 6, 0.999)       # 짧은 창에 실패가 없으면 그친다
print('통과')"""),
    ("sol", """같은 실패 한 건이 1시간 창(42건)에서는 소진 속도 약 23.8로 14.4를 넘지만, 6시간 창(250건)에서는 4로 6에 못 미친다. 창을 늘리면 잘못된 경보가 줄고, 그만큼 늦게 안다. 짧은 창은 사고가 끝난 뒤 경보를 빨리 그치게 한다. 요청이 적은 서비스에서 창의 길이를 정할 때는 "창 안의 요청 수 × 실패 한 건"이 기준을 넘는지 먼저 계산해 본다."""),
]
