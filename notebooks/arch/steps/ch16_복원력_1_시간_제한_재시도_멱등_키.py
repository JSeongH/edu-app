CELLS = [
    ("md", """# 16장 실습 · 복원력 1: 시간 제한, 재시도, 멱등 키

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 시간 단위는 초다. 난수는 본문처럼 `random.Random(시드)`만 쓰고, 시각은 모두 가짜 시계(인수로 받는 수)로 다룬다. 실제 서버는 쓰지 않는다. 표준 라이브러리만 쓴다."""),
    ("run", """import math, random
from collections import deque

def percentile(values, p):
    \"\"\"최근접 순위 방식(2장 2-6절): 정렬해서 ⌈p × n / 100⌉번째 값.\"\"\"
    s = sorted(values)
    return s[math.ceil(p * len(s) / 100) - 1]

rng = random.Random(16)
PAY = [0.3 - 0.2 * math.log(1.0 - rng.random()) for _ in range(10_000)]   # 본문 16-2절의 응답 시간 표본(가정)
print('준비 완료')"""),
    ("md", """## 1. 거짓 시간 초과 비율로 시간 제한 고르기

- `false_timeout_rate(samples, timeout)`: 응답 시간 표본 가운데 `timeout`보다 긴 것의 비율(0~1). 상대는 정상인데 시간 제한에 걸리는 비율이다.
- `pick_timeout(samples, rate)`: 받아들일 거짓 시간 초과 비율 `rate`(예: 0.001)에 맞는 백분위 값. `rate`가 0.001이면 p99.9다.

<details><summary>힌트</summary>

비율은 `sum(x > timeout for x in samples) / len(samples)`. 백분위 p는 `100 * (1 - rate)`이고, 위의 `percentile`을 쓴다. 부동소수 오차를 피하려면 p를 `round(…, 6)`으로 다듬는다.

</details>"""),
    ("todo", """def false_timeout_rate(samples, timeout):
    return ...

def pick_timeout(samples, rate):
    return ...""", """def false_timeout_rate(samples, timeout):
    return sum(x > timeout for x in samples) / len(samples)

def pick_timeout(samples, rate):
    return percentile(samples, round(100 * (1 - rate), 6))"""),
    ("run", """assert false_timeout_rate(PAY, 2.0) == 0.0001          # 본문: 10,000건에 1건
assert false_timeout_rate([0.1, 0.2, 0.3, 0.4], 0.25) == 0.5
assert round(pick_timeout(PAY, 0.001), 2) == 1.61      # p99.9
assert round(pick_timeout(PAY, 0.01), 2) == 1.23       # p99
assert false_timeout_rate(PAY, pick_timeout(PAY, 0.01)) <= 0.01
print('통과')"""),
    ("sol", """시간 제한은 "정상 호출을 몇 % 버릴까"를 먼저 정한 뒤 그 백분위로 고른다. p99.9가 1.61초이므로 여유를 두어 2초로 두면 거짓 시간 초과가 0.01%다. 표본이 가정이므로 운영을 시작하면 실제 응답 시간으로 다시 고른다."""),
    ("md", """## 2. 남은 예산을 시간 제한으로 쓰는 마감 전파

- `attempt_limit(cap, deadline, now)`: 지금 시작하는 시도의 시간 제한. 상한 `cap`과 남은 예산 `deadline - now` 가운데 작은 쪽이다. 남은 예산이 0 이하이면 `None`(시작하지 않는다).
- `pay(works, deadline, start=0.0, cap=2.0)`: 본문 16-3절처럼 시도마다 결제 회사가 일하는 시간 `works`를 차례로 시도한다. 결과를 `("승인", 시각)`, `("시간 초과", 시각)`, `("시작 안 함", 시각)` 가운데 하나로 돌려준다. 시각은 마지막으로 일이 끝난 가짜 시계 값이다. `works`를 다 쓰고도 승인이 없으면 마지막 시간 초과를 돌려준다.

<details><summary>힌트</summary>

`pay`는 `now = start`에서 시작해 시도마다 `limit = attempt_limit(cap, deadline, now)`를 구한다. `None`이면 시작 안 함, `work <= limit`이면 `now += work` 뒤 승인, 아니면 `now += limit` 뒤 다음 시도.

</details>"""),
    ("todo", """def attempt_limit(cap, deadline, now):
    return ...

def pay(works, deadline, start=0.0, cap=2.0):
    return ...""", """def attempt_limit(cap, deadline, now):
    left = deadline - now
    return None if left <= 0 else min(cap, left)

def pay(works, deadline, start=0.0, cap=2.0):
    now, result = start, None
    for work in works:
        limit = attempt_limit(cap, deadline, now)
        if limit is None:
            return ("시작 안 함", round(now, 3))
        if work <= limit:
            return ("승인", round(now + work, 3))
        now += limit
        result = ("시간 초과", round(now, 3))
    return result"""),
    ("run", """assert round(attempt_limit(2.0, 5.0, 4.7), 6) == 0.3      # 남은 예산 0.3초
assert attempt_limit(2.0, 5.0, 1.0) == 2.0
assert attempt_limit(2.0, 5.0, 5.0) is None
assert pay([2.5, 2.5, 0.4], 4.0, start=0.1) == ("시작 안 함", 4.0)     # 본문 16-3절의 마감 전파
assert pay([2.5, 0.4], 6.0, start=0.1) == ("승인", 2.5)
assert pay([2.5, 2.5], 10.0) == ("시간 초과", 4.0)
print('통과')"""),
    ("sol", """마감을 전파하면 손님이 떠난 뒤의 시도를 시작하지 않는다. 다만 시간 초과로 포기한 시도가 결제 회사 쪽에서 나중에 승인될 수 있으므로, 결제 호출에는 주문 id로 만든 멱등 키를 함께 붙인다(16-7절)."""),
    ("md", """## 3. 재시도할지 정하는 규칙

`decide(method, outcome, has_key=False)`는 `"다시"`, `"기다렸다 다시"`, `"그만"` 가운데 하나를 돌려준다.

- 다시 해도 안전한 요청: 메서드가 GET·PUT·DELETE이거나 멱등 키가 있다.
- `"연결 거부"`: 요청이 서버에 닿지 않았으므로 늘 `"다시"`.
- `429`: `"기다렸다 다시"`(Retry-After).
- `"시간 초과"`와 5xx(500~599): 안전한 요청이면 `"다시"`, 아니면 `"그만"`.
- 그 밖(4xx 등): `"그만"`.

<details><summary>힌트</summary>

5xx는 `isinstance(outcome, int) and 500 <= outcome <= 599`로 가른다. 본문 16-4절의 `decide`와 같은 순서로 검사한다.

</details>"""),
    ("todo", """def decide(method, outcome, has_key=False):
    return ...""", """def decide(method, outcome, has_key=False):
    repeatable = method in ("GET", "PUT", "DELETE") or has_key
    if outcome == "연결 거부":
        return "다시"
    if outcome == 429:
        return "기다렸다 다시"
    if outcome == "시간 초과" or (isinstance(outcome, int) and 500 <= outcome <= 599):
        return "다시" if repeatable else "그만"
    return "그만\""""),
    ("run", """assert decide("GET", "시간 초과") == "다시"
assert decide("POST", "시간 초과") == "그만"                 # 처리됐는지 모른다
assert decide("POST", "시간 초과", has_key=True) == "다시"
assert decide("POST", "연결 거부") == "다시"
assert decide("POST", 502) == "그만" and decide("PUT", 502) == "다시"
assert decide("POST", 429) == "기다렸다 다시"
assert decide("POST", 422, has_key=True) == "그만"           # 키가 있어도 요청을 고쳐야 한다
assert decide("GET", 404) == "그만"
print('통과')"""),
    ("sol", """다시 할지는 "나을 수 있는가"와 "두 번 해도 되는가"를 함께 본다. 멱등 키는 둘째를 해결할 뿐 첫째를 바꾸지 않으므로, 422는 키가 있어도 그만둔다."""),
    ("md", """## 4. 지수 백오프와 지터의 재시도 시각

`retry_times(n, tries, jitter, seed=16, base=1.0, cap=8.0)`: 시각 0에 함께 실패한 요청 `n`개가 다시 시도하는 시각의 목록(요청 순서대로, 요청마다 `tries - 1`개). i번째 재시도(0부터)의 기다림 상한은 `min(cap, base * 2 ** i)`이고, `jitter`면 `rng.uniform(0, 상한)`, 아니면 상한 그대로 기다린다. 시각은 `round(t, 3)`으로 담는다. `rng`는 함수 안에서 `random.Random(seed)`로 만든다.

<details><summary>힌트</summary>

요청마다 `t = 0.0`에서 시작해 `t += 기다림`을 하고 `times.append(round(t, 3))`. 본문 16-5절과 같다.

</details>"""),
    ("todo", """def retry_times(n, tries, jitter, seed=16, base=1.0, cap=8.0):
    return ...""", """def retry_times(n, tries, jitter, seed=16, base=1.0, cap=8.0):
    rng, times = random.Random(seed), []
    for _ in range(n):
        t = 0.0
        for i in range(tries - 1):
            wait = min(cap, base * 2 ** i)
            t += rng.uniform(0, wait) if jitter else wait
            times.append(round(t, 3))
    return times"""),
    ("run", """from collections import Counter
plain, jittered = retry_times(50, 4, False), retry_times(50, 4, True)
assert plain[:3] == [1.0, 3.0, 7.0] and len(plain) == 150
assert retry_times(1, 7, False) == [1.0, 3.0, 7.0, 15.0, 23.0, 31.0]   # 상한 8초에서 멈춘다
assert len(jittered) == len(plain)                                    # 지터는 양을 줄이지 않는다
assert jittered == retry_times(50, 4, True)                           # 같은 시드면 같다
peak = lambda ts: Counter(int(t * 10) for t in ts).most_common(1)[0][1]
assert peak(plain) == 50 and peak(jittered) == 10                     # 본문 16-5절
print('통과')"""),
    ("sol", """지터는 함께 실패한 요청들이 같은 0.1초에 다시 몰리는 것을 50번에서 10번으로 줄였다. 그러나 재시도는 두 경우 모두 150번이다. 양을 줄이는 것은 다음 문제의 재시도 예산이다."""),
    ("md", """## 5. 최근 시도로 세는 재시도 예산

`RetryBudget(ratio=0.1, window=10.0)`는 부른 쪽(웹 앱 인스턴스) 하나의 재시도 예산이다.

- `record(now, is_retry)`: 시각 `now`에 보낸 시도를 적는다(첫 시도면 `is_retry=False`).
- `allow(now)`: 최근 `window`초(`now - window` 이상) 안의 재시도 수가 첫 시도 수 × `ratio`보다 적으면 `True`. 이때 창 밖의 기록은 지운다.

<details><summary>힌트</summary>

`self.recent = deque()`에 `(시각, is_retry)`를 넣고, `allow`에서 맨 앞이 `now - window`보다 이르면 `popleft()`한다. 재시도 수는 `sum(r for _, r in self.recent)`.

</details>"""),
    ("todo", """class RetryBudget:
    def __init__(self, ratio=0.1, window=10.0):
        self.ratio, self.window, self.recent = ratio, window, deque()

    def record(self, now, is_retry):
        return ...

    def allow(self, now):
        return ...""", """class RetryBudget:
    def __init__(self, ratio=0.1, window=10.0):
        self.ratio, self.window, self.recent = ratio, window, deque()

    def record(self, now, is_retry):
        self.recent.append((now, is_retry))

    def allow(self, now):
        while self.recent and self.recent[0][0] < now - self.window:
            self.recent.popleft()
        retries = sum(r for _, r in self.recent)
        return retries < self.ratio * (len(self.recent) - retries)"""),
    ("run", """b = RetryBudget()
for i in range(200):
    b.record(i * 0.05, False)          # 0~9.95초에 첫 시도 200번
for i in range(19):
    b.record(9.0 + i * 0.01, True)     # 재시도 19번
assert b.allow(9.99) is True           # 19 < 20
b.record(9.99, True)
assert b.allow(9.99) is False          # 20번이면 막는다
assert b.allow(25.0) is False          # 창 안에 첫 시도가 없으면 재시도도 없다
assert len(b.recent) == 0
print('통과')"""),
    ("sol", """재시도 예산은 의존이 멈춰 모든 시도가 실패할 때 재시도를 첫 시도의 10%로 묶는다. 그래서 부하가 세 배로 불지 않고 1.1배쯤에 머문다. 대가로 실패가 몰린 순간에는 나을 수 있는 실패도 재시도하지 않는다."""),
    ("md", """## 6. 멱등 키 저장소

`IdempotencyStore(lease=30.0, keep=86400.0)`는 본문 16-7절의 규칙을 딕셔너리로 만든 것이다. `begin(user, key, body, now)`는 요청을 받을 때 부르고, `(상태 코드, 본문)`이나 `None`을 돌려준다.

- `key`가 `None`이면 `(400, "키 없음")`.
- `(user, key)` 기록이 있고 기한(`expires`)이 `now` 이하이면 지우고 없는 것으로 본다.
- 기록의 본문이 `body`와 다르면 `(422, "다른 본문")`, 상태가 `"처리 중"`이면 `(409, "처리 중")`, 끝났으면 저장한 `(상태 코드, 본문)`.
- 기록이 없으면 `{"body": body, "state": "처리 중", "expires": now + lease}`를 넣고 `None`(새로 처리하라는 뜻).

`finish(user, key, code, resp, now)`는 처리가 끝나면 부르고, 기록을 `"완료"`로 바꿔 응답과 기한 `now + keep`을 적는다.

<details><summary>힌트</summary>

기록은 `self.rows[(user, key)]`에 딕셔너리로 둔다. 본문 비교는 지문 대신 `==`로 해도 된다.

</details>"""),
    ("todo", """class IdempotencyStore:
    def __init__(self, lease=30.0, keep=86400.0):
        self.lease, self.keep, self.rows = lease, keep, {}

    def begin(self, user, key, body, now):
        return ...

    def finish(self, user, key, code, resp, now):
        return ...""", """class IdempotencyStore:
    def __init__(self, lease=30.0, keep=86400.0):
        self.lease, self.keep, self.rows = lease, keep, {}

    def begin(self, user, key, body, now):
        if key is None:
            return (400, "키 없음")
        row = self.rows.get((user, key))
        if row and row["expires"] <= now:
            del self.rows[(user, key)]
            row = None
        if row and row["body"] != body:
            return (422, "다른 본문")
        if row and row["state"] == "처리 중":
            return (409, "처리 중")
        if row:
            return (row["code"], row["resp"])
        self.rows[(user, key)] = {"body": body, "state": "처리 중", "expires": now + self.lease}
        return None

    def finish(self, user, key, code, resp, now):
        row = self.rows[(user, key)]
        row.update(state="완료", code=code, resp=resp, expires=now + self.keep)"""),
    ("run", """s = IdempotencyStore()
cart = {"items": [["b1", 2]]}
assert s.begin("kim", "k-1", cart, 0) is None                  # 새 요청: 처리한다
assert s.begin("kim", "k-1", cart, 1) == (409, "처리 중")
s.finish("kim", "k-1", 201, {"order_id": "o001"}, 2)
assert s.begin("kim", "k-1", cart, 3) == (201, {"order_id": "o001"})
assert s.begin("kim", "k-1", {"items": [["b2", 1]]}, 4) == (422, "다른 본문")
assert s.begin("lee", "k-1", cart, 5) is None                  # 키는 손님마다 따로 센다
assert s.begin("kim", None, cart, 6) == (400, "키 없음")
assert s.begin("lee", "k-1", cart, 36) is None                 # 처리 중 기한 30초가 지났다
assert s.begin("kim", "k-1", cart, 2 + 86400) is None          # 보관 기한이 지나면 새 요청이 된다
print('통과')"""),
    ("sol", """같은 키의 재시도는 저장한 응답을 받고, 다른 본문은 422, 처리 중은 409를 받는다. 마지막 점검은 보관 기한이 지난 키로 다시 보내면 주문이 한 건 더 생길 수 있다는 것을 보인다. 그래서 손님 앱은 보관 기한보다 오래 된 키로 다시 보내지 않고, 처리 중 기한은 요청의 마감보다 길게 잡는다."""),
]
