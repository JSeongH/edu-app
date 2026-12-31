CELLS = [
    ("md", """# 17장 실습 · 로그로 탐지하고 평가하기

17장의 실험에서 모은 것과 같은 모양의 JSON 로그와 SYN 기록으로 탐지 규칙을 만들고, 오탐과 미탐을 센다. 기록은 아래 셀에 문자열로 들어 있다. 실험망, Docker, 네트워크 접속은 쓰지 않는다. 표준 라이브러리만 쓴다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 처음부터 모두 실행한다."""),
    ("run", """import json

# t는 실험 시작부터 지난 초다. 넷째 줄은 일부러 깨 두었다.
LOG = '''{"t": 0, "src": "10.77.17.4", "event": "login", "user": "alice", "result": "failure"}
{"t": 2, "src": "10.77.17.4", "event": "login", "user": "alice", "result": "success"}
{"t": 10, "src": "10.77.17.5", "event": "login", "user": "alice", "result": "failure"}
{"t": 11, "src": "10.77.17.5", "event": "login", "user": "alice", "result": "fail
{"t": 12, "src": "10.77.17.5", "event": "login", "user": "alice", "result": "failure"}
{"t": 13, "src": "10.77.17.5", "event": "login", "user": "alice", "result": "failure"}
{"t": 14, "src": "10.77.17.5", "event": "login", "user": "alice", "result": "failure"}
{"t": 15, "src": "10.77.17.5", "event": "login", "user": "alice", "result": "failure"}
{"t": 30, "src": "10.77.17.6", "event": "login", "user": "bob", "result": "failure"}
{"t": 400, "src": "10.77.17.6", "event": "login", "user": "bob", "result": "failure"}
{"t": 800, "src": "10.77.17.6", "event": "login", "user": "bob", "result": "failure"}
{"t": 1200, "src": "10.77.17.6", "event": "login", "user": "bob", "result": "failure"}
{"t": 1600, "src": "10.77.17.6", "event": "login", "user": "bob", "result": "failure"}
{"t": 40, "src": "10.77.17.4", "event": "request", "path": "/", "status": 404}'''

SYNS = [("10.77.17.3", p) for p in range(1, 101)] + [("10.77.17.3", 8080)] \\
     + [("10.77.17.4", 8080), ("10.77.17.4", 8080), ("10.77.17.5", 8080)] \\
     + [("10.77.17.7", p) for p in (22, 80, 443)]
print('준비 완료')"""),
    ("md", """## 1. JSON 로그 줄 읽기

`LOG`처럼 한 줄에 JSON 하나가 든 문자열을 받아 사전의 목록을 반환한다. 해석할 수 없는 줄은 건너뛰고, 건너뛴 줄 수도 함께 `(사건 목록, 건너뛴 수)`로 반환한다.

<details><summary>힌트</summary>

`json.loads(line)`이 `json.JSONDecodeError`를 내면 그 줄을 센다. 빈 줄도 건너뛴다.

</details>"""),
    ("todo", """def parse_lines(text):
    events, bad = [], 0
    ...
    return events, bad""", """def parse_lines(text):
    events, bad = [], 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            bad += 1
    return events, bad"""),
    ("run", """EVENTS, BAD = parse_lines(LOG)
assert BAD == 1 and len(EVENTS) == 13
assert EVENTS[0]['src'] == '10.77.17.4' and EVENTS[-1]['event'] == 'request'
print('통과')"""),
    ("sol", """깨진 줄 하나 때문에 전체 분석이 멈추면 안 된다. 다만 건너뛴 수는 남겨 둔다. 깨진 줄이 갑자기 많아지는 것도 로그 삽입이나 장애의 신호일 수 있다."""),
    ("md", """## 2. 출발지별 로그인 실패 세기

사건 목록에서 `event`가 `login`이고 `result`가 `failure`인 것만 골라 출발지별로 센 사전을 반환한다.

<details><summary>힌트</summary>

`e.get('result')`를 쓰면 `request` 사건처럼 칸이 없는 사전에서도 오류가 나지 않는다.

</details>"""),
    ("todo", """def failures_by_src(events):
    counts = {}
    ...
    return counts""", """def failures_by_src(events):
    counts = {}
    for e in events:
        if e.get('event') == 'login' and e.get('result') == 'failure':
            counts[e['src']] = counts.get(e['src'], 0) + 1
    return counts"""),
    ("run", """assert failures_by_src(EVENTS) == {'10.77.17.4': 1, '10.77.17.5': 5, '10.77.17.6': 5}
print('통과')"""),
    ("sol", """17-4절의 `grep ... | sort | uniq -c`와 같은 일이다. 성공 줄과 요청 줄은 세지 않는다."""),
    ("md", """## 3. 시간 창 안의 대입 탐지

"`window`초 안에 실패가 `threshold`번 이상"인 출발지의 집합을 반환한다. 출발지마다 실패 시각을 정렬한 뒤, 연속한 `threshold`개의 첫 시각과 마지막 시각의 차가 `window` 미만인 곳이 있으면 걸린다.

<details><summary>힌트</summary>

시각 목록 `ts`가 정렬되어 있으면 `ts[i + threshold - 1] - ts[i] < window`인 i가 있는지 본다.

</details>"""),
    ("todo", """def brute_force(events, window, threshold):
    times = {}
    for e in events:
        if e.get('event') == 'login' and e.get('result') == 'failure':
            times.setdefault(e['src'], []).append(e['t'])
    found = set()
    ...
    return found""", """def brute_force(events, window, threshold):
    times = {}
    for e in events:
        if e.get('event') == 'login' and e.get('result') == 'failure':
            times.setdefault(e['src'], []).append(e['t'])
    found = set()
    for src, ts in times.items():
        ts.sort()
        for i in range(len(ts) - threshold + 1):
            if ts[i + threshold - 1] - ts[i] < window:
                found.add(src)
                break
    return found"""),
    ("run", """assert brute_force(EVENTS, 600, 5) == {'10.77.17.5'}
assert brute_force(EVENTS, 2000, 5) == {'10.77.17.5', '10.77.17.6'}
assert brute_force(EVENTS, 600, 2) == {'10.77.17.5', '10.77.17.6'}
assert brute_force(EVENTS, 600, 6) == set()
print('통과')"""),
    ("sol", """`10.77.17.6`은 실패가 5번이지만 400초 간격으로 흩어져 10분(600초) 창에는 2번까지만 든다. 2번 함수처럼 전체 수만 세면 둘 다 5번으로 같아 보인다. 창을 넓히면 느린 대입도 잡지만, 그만큼 오래전 실패를 모아 정상 사용자도 잡기 쉽다."""),
    ("md", """## 4. 스캔 탐지

`(출발지, 목적지 포트)` 목록 `syns`에서 서로 다른 포트를 `min_ports`개 이상 두드린 출발지를 정렬한 목록으로 반환한다.

<details><summary>힌트</summary>

출발지마다 포트를 `set`에 모으면 같은 포트를 두 번 세지 않는다.

</details>"""),
    ("todo", """def scan_sources(syns, min_ports):
    ...""", """def scan_sources(syns, min_ports):
    ports = {}
    for src, port in syns:
        ports.setdefault(src, set()).add(port)
    return sorted(src for src, ps in ports.items() if len(ps) >= min_ports)"""),
    ("run", """assert scan_sources(SYNS, 20) == ['10.77.17.3']
assert scan_sources(SYNS, 3) == ['10.77.17.3', '10.77.17.7']
assert scan_sources(SYNS, 2) == ['10.77.17.3', '10.77.17.7']
print('통과')"""),
    ("sol", """`10.77.17.4`는 SYN이 두 개지만 포트는 8080 하나라 걸리지 않는다. 17-4절에서 `sort -u` 뒤에 센 것과 같다. 기준을 3으로 내리면 포트 셋에 접속한 `10.77.17.7`도 걸린다. 그 출발지가 정상인지는 기록만으로 알 수 없다."""),
    ("md", """## 5. 탐지·오탐·미탐 세기

경보를 낸 출발지 집합 `alerts`, 실제 공격 출발지 집합 `attackers`, 판정 대상 전체 `everyone`이 주어진다. `(탐지, 오탐, 미탐, 정상 통과)` 수를 반환한다.

<details><summary>힌트</summary>

집합 연산 `&`(교집합)과 `-`(차집합)을 쓴다.

</details>"""),
    ("todo", """def confusion(alerts, attackers, everyone):
    return ...""", """def confusion(alerts, attackers, everyone):
    tp = len(alerts & attackers)
    fp = len(alerts - attackers)
    fn = len(attackers - alerts)
    tn = len(everyone - alerts - attackers)
    return tp, fp, fn, tn"""),
    ("run", """everyone = {'10.77.17.4', '10.77.17.5', '10.77.17.6'}
attackers = {'10.77.17.5', '10.77.17.6'}
assert confusion(brute_force(EVENTS, 600, 5), attackers, everyone) == (1, 0, 1, 1)
assert confusion(brute_force(EVENTS, 600, 1), attackers, everyone) == (2, 1, 0, 0)
assert confusion(set(), attackers, everyone) == (0, 0, 2, 1)
print('통과')"""),
    ("sol", """기준 1번은 공격을 모두 잡지만 오타 한 번 낸 직원까지 잡는다(오탐 1). 기준 5번, 10분 창은 오탐이 없지만 느린 대입을 놓친다(미탐 1). 17-7절의 표와 같은 갈림길이다."""),
    ("md", """## 6. 로그에 넣기 전에 비밀값 가리기

사건 사전 `event`에서 `secret_keys`에 든 칸의 값을 `'***'`로 바꾼 **새 사전**을 반환한다. 원래 사전은 바꾸지 않는다.

<details><summary>힌트</summary>

`{k: ('***' if k in secret_keys else v) for k, v in event.items()}`처럼 새로 만든다.

</details>"""),
    ("todo", """def redact(event, secret_keys=('password', 'session', 'token')):
    return ...""", """def redact(event, secret_keys=('password', 'session', 'token')):
    return {k: ('***' if k in secret_keys else v) for k, v in event.items()}"""),
    ("run", """raw = {'src': '10.77.17.5', 'user': 'alice', 'password': 'letmein', 'session': 'abc123'}
safe = redact(raw)
assert safe == {'src': '10.77.17.5', 'user': 'alice', 'password': '***', 'session': '***'}
assert raw['password'] == 'letmein'
assert json.dumps(safe).count('letmein') == 0
print('통과')"""),
    ("sol", """OWASP는 비밀번호, 세션 식별 값, 접근 토큰을 로그에 그대로 남기지 말라고 한다. 가장 좋은 방법은 17-2절의 앱처럼 처음부터 로그 칸에 넣지 않는 것이다. 가리기는 그렇게 할 수 없을 때의 안전장치다."""),
]
