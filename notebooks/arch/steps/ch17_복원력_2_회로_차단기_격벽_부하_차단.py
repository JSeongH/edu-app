CELLS = [
    ("md", """# 17장 실습 · 복원력 2: 회로 차단기, 격벽, 부하 차단

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 시간 단위는 초다. 난수는 본문처럼 `random.Random(시드).random()`만 쓰고, 시각은 모두 가짜 시계(인수로 받는 수)로 다룬다. 실제 서버는 쓰지 않는다. 표준 라이브러리만 쓴다."""),
    ("run", """import heapq, math, random

def exp_sample(rng, rate):
    \"\"\"평균이 1/rate인 지수 분포 값. rng.random()만 쓴다.\"\"\"
    return -math.log(1.0 - rng.random()) / rate

def arrivals(seed, rates, seconds):
    \"\"\"종류별 초당 도착률로 seconds초 동안 온 (도착 시각, 종류)를 시각 순으로 돌려준다.\"\"\"
    rng, reqs = random.Random(seed), []
    for kind, rate in rates.items():
        t = exp_sample(rng, rate)
        while t < seconds:
            reqs.append((t, kind))
            t += exp_sample(rng, rate)
    return sorted(reqs)

print('준비 완료')"""),
    ("md", """## 1. 느린 의존이 붙잡는 작업자 수

- `held_workers(rate, wait)`: 초당 `rate`건이 오고 한 건이 작업자를 `wait`초 붙잡을 때, 리틀의 법칙으로 어림한 평균 작업자 수.
- `max_rate(size, wait)`: 작업자 `size`개인 묶음에서 평균 붙잡는 수가 `size`와 같아지는 도착률. 이보다 많이 오면 평균만으로 묶음이 꽉 찬다.

<details><summary>힌트</summary>

L = λW다. `max_rate`는 같은 식을 λ에 대해 푼다.

</details>"""),
    ("todo", """def held_workers(rate, wait):
    return ...

def max_rate(size, wait):
    return ...""", """def held_workers(rate, wait):
    return rate * wait

def max_rate(size, wait):
    return size / wait"""),
    ("run", """assert held_workers(4, 2.0) == 8.0          # 본문 17-2절
assert held_workers(3, 5) == 15
assert round(held_workers(12, 0.04), 2) == 0.48
assert max_rate(8, 2.0) == 4.0
assert max_rate(8, 0.08) == 100.0           # 결제가 정상이면 주문 초당 100건까지
print('통과')"""),
    ("sol", """같은 작업자 8개라도 결제가 0.08초에 끝나면 주문 초당 100건을 견디지만, 2초를 기다리면 초당 4건에서 꽉 찬다. 의존이 느려지는 것은 그 의존을 부르는 쪽의 용량이 줄어드는 것과 같다."""),
    ("md", """## 2. 묶음별 작업자 시뮬레이터

본문 17-2절의 `run(reqs, duration, pool_of, sizes)`를 만든다. 요청은 `pool_of[종류]` 묶음의 작업자 하나를 `duration(t, 종류)`초 동안 쓰고, 그 묶음에 빈 작업자가 없으면 거절된다. 종류별 거절 비율을 `"26.2%"` 같은 문자열로 담은 딕셔너리를 돌려준다.

<details><summary>힌트</summary>

묶음마다 일이 끝나는 시각의 힙을 둔다. 요청이 오면 그 묶음의 힙에서 `t` 이하인 시각을 `heappop`으로 빼고, 남은 수가 `sizes[묶음]`보다 작으면 `heappush(힙, t + duration(t, kind))`, 아니면 거절을 센다. 비율은 `f"{거절 / 온 수:.1%}"`.

</details>"""),
    ("todo", """def run(reqs, duration, pool_of, sizes):
    return ...""", """def run(reqs, duration, pool_of, sizes):
    busy = {p: [] for p in sizes}
    count = {}
    for t, kind in reqs:
        p = pool_of[kind]
        while busy[p] and busy[p][0] <= t:
            heapq.heappop(busy[p])
        c = count.setdefault(kind, [0, 0])
        c[0] += 1
        if len(busy[p]) < sizes[p]:
            heapq.heappush(busy[p], t + duration(t, kind))
        else:
            c[1] += 1
    return {k: f"{r / n:.1%}" for k, (n, r) in count.items()}"""),
    ("run", """REQS = arrivals(1, {"검색": 12, "주문": 4}, 600)

def payment_slow(t, kind):
    return 0.04 if kind == "검색" else 2.0

SHARED = ({"검색": "공용", "주문": "공용"}, {"공용": 8})
SPLIT = ({"검색": "검색용", "주문": "결제용"}, {"검색용": 4, "결제용": 4})
shared, split = run(REQS, payment_slow, *SHARED), run(REQS, payment_slow, *SPLIT)
print(shared, split)
assert shared == {"검색": "26.2%", "주문": "26.6%"}      # 본문 17-3절
assert split == {"검색": "0.2%", "주문": "58.1%"}
three = run(REQS, payment_slow, {"검색": "검색용", "주문": "결제용"}, {"검색용": 5, "결제용": 3})
assert float(three["주문"][:-1]) > float(split["주문"][:-1])   # 결제용을 줄이면 주문 거절이 는다
print('통과')"""),
    ("sol", """격벽은 검색을 26.2%에서 0.2%로 지키는 대신 주문의 거절을 늘린다. 결제용을 3개로 더 줄이면 주문 거절은 더 늘지만, 결제가 느린 동안 받아들인 주문도 어차피 시간 초과로 실패한다. 묶음의 크기는 평소 피크에 그 묶음이 붙잡는 수(1번 문제의 L)에 여유를 더해 정한다."""),
    ("md", """## 3. 가짜 시계로 도는 회로 차단기

본문 17-4절의 `CircuitBreaker`에서 `allow(now)`와 `record(ok, now)`를 채운다.

- `allow`: 열림이고 열린 지 `reset_after`초 이상이면 반열림으로 바꾼다. 닫힘이면 `True`, 반열림이고 시험 호출이 아직 없으면 시험 호출을 표시하고 `True`, 그 밖에는 `False`.
- `record`: 반열림의 시험 호출 결과면, 성공은 실패 수를 0으로 하고 닫힘, 실패는 열린 시각을 `now`로 하고 열림. 그 밖에는 성공이면 실패 수를 0으로, 실패면 실패 수를 하나 늘리고 닫힘에서 기준에 닿으면 열림.
- 상태를 바꿀 때는 반드시 `self._move(새 상태, now)`를 부른다.

<details><summary>힌트</summary>

본문 코드와 같다. `self.trial`이 반열림에서 시험 호출이 나가 있는지를 기억한다.

</details>"""),
    ("todo", """class CircuitBreaker:
    def __init__(self, threshold, reset_after):
        self.threshold, self.reset_after = threshold, reset_after
        self.state, self.failures, self.opened_at, self.trial = "닫힘", 0, 0.0, False
        self.log = []

    def _move(self, state, now):
        self.state = state
        self.log.append((round(now, 1), state))

    def allow(self, now):
        return ...

    def record(self, ok, now):
        return ...""", """class CircuitBreaker:
    def __init__(self, threshold, reset_after):
        self.threshold, self.reset_after = threshold, reset_after
        self.state, self.failures, self.opened_at, self.trial = "닫힘", 0, 0.0, False
        self.log = []

    def _move(self, state, now):
        self.state = state
        self.log.append((round(now, 1), state))

    def allow(self, now):
        if self.state == "열림" and now - self.opened_at >= self.reset_after:
            self._move("반열림", now)
        if self.state == "닫힘":
            return True
        if self.state == "반열림" and not self.trial:
            self.trial = True
            return True
        return False

    def record(self, ok, now):
        if self.state == "반열림" and self.trial:
            self.trial = False
            if ok:
                self.failures = 0
                self._move("닫힘", now)
            else:
                self.opened_at = now
                self._move("열림", now)
        elif ok:
            self.failures = 0
        else:
            self.failures += 1
            if self.state == "닫힘" and self.failures >= self.threshold:
                self.opened_at = now
                self._move("열림", now)"""),
    ("run", """cb = CircuitBreaker(3, 10)
seen = []
for now, ok in [(0, False), (1, False), (2, True), (3, False), (4, False), (5, False),
                (6, False), (15, False), (16, True), (25, True), (26, True)]:
    if cb.allow(now):
        cb.record(ok, now)
        seen.append("성공" if ok else "실패")
    else:
        seen.append("빠른 실패")
print(seen)
assert seen[5:8] == ["실패", "빠른 실패", "실패"] and seen[8] == "빠른 실패"
assert cb.log == [(5, '열림'), (15, '반열림'), (15, '열림'), (25, '반열림'), (25, '닫힘')]   # 본문 17-4절
b = CircuitBreaker(1, 5)
b.record(False, 0)
assert b.allow(5) is True and b.allow(5.5) is False     # 반열림의 시험 호출은 한 건만
b.record(True, 6)
assert b.state == "닫힘" and b.allow(6.1) is True
print('통과')"""),
    ("sol", """반열림은 시험 호출 한 건만 내보내고, 그 결과가 돌아오기 전에는 다른 호출을 막는다. 그래서 시험 호출이 시간 제한을 채우는 동안에도 아픈 의존에 한 건만 간다. 15초처럼 반열림과 열림이 같은 시각에 찍힌 기록은 시험 호출이 곧바로 실패했다는 뜻이다."""),
    ("md", """## 4. 주문 몫을 남기는 부하 차단

본문 17-5절의 `shed(reqs, duration, limit, reserve)`를 만든다. 서버 안 요청이 `limit`개면 모두 거절한다. 검색은 `limit - reserve`개부터 거절해 주문 몫 `reserve`개를 남긴다. 돌려주는 값은 2번 문제와 같은 꼴이다.

<details><summary>힌트</summary>

힙 하나로 서버 안 요청의 끝나는 시각을 센다. 받아들일 수 있는 상한이 종류에 따라 `limit - reserve`(검색)와 `limit`(그 밖)로 다를 뿐이다.

</details>"""),
    ("todo", """def shed(reqs, duration, limit, reserve):
    return ...""", """def shed(reqs, duration, limit, reserve):
    busy, count = [], {}
    for t, kind in reqs:
        while busy and busy[0] <= t:
            heapq.heappop(busy)
        c = count.setdefault(kind, [0, 0])
        c[0] += 1
        if len(busy) < (limit - reserve if kind == "검색" else limit):
            heapq.heappush(busy, t + duration(t, kind))
        else:
            c[1] += 1
    return {k: f"{r / n:.1%}" for k, (n, r) in count.items()}"""),
    ("run", """def search_db_slow(t, kind):
    return 0.8 if kind == "검색" else 0.08

reqs = arrivals(2, {"검색": 12, "주문": 4}, 600)
r0, r3 = shed(reqs, search_db_slow, 10, 0), shed(reqs, search_db_slow, 10, 3)
print(r0, r3)
assert r0 == {"주문": "20.3%", "검색": "20.7%"} and r3 == {"주문": "0.0%", "검색": "41.1%"}   # 본문 17-5절
calm = shed(arrivals(2, {"검색": 12, "주문": 4}, 60), lambda t, k: 0.04, 10, 3)
assert calm == {"주문": "0.0%", "검색": "0.0%"}          # 과부하가 아니면 아무것도 버리지 않는다
print('통과')"""),
    ("sol", """부하 차단은 용량을 늘리지 않는다. 주문 몫을 남기면 주문 거절이 20.3%에서 0.0%로 주는 대신 검색 거절이 41.1%로 는다. 과부하가 아닐 때는 주문 몫이 있어도 검색이 거절되지 않으므로, 평소의 비용은 없다."""),
    ("md", """## 5. 캐시에 남은 결과로 저하된 검색 응답

`search_view(q, db_ok, stale)`를 만든다.

- `db_ok`가 참이면 `(200, {"results": ["b1", "b3", "b7"]})`.
- 아니고 `q`가 `stale`(캐시에 남은 결과 딕셔너리)에 있으면 `(200, {"results": stale[q], "degraded": True})`.
- 둘 다 아니면 `(503, {"title": "검색을 잠시 쓸 수 없다", "retry_after": 10})`.

<details><summary>힌트</summary>

본문 17-6절의 함수에서 차단기 대신 `db_ok` 값을 받는다.

</details>"""),
    ("todo", """def search_view(q, db_ok, stale):
    return ...""", """def search_view(q, db_ok, stale):
    if db_ok:
        return 200, {"results": ["b1", "b3", "b7"]}
    if q in stale:
        return 200, {"results": stale[q], "degraded": True}
    return 503, {"title": "검색을 잠시 쓸 수 없다", "retry_after": 10}"""),
    ("run", """stale = {"아키텍처": ["b1", "b7"]}
assert search_view("아키텍처", True, stale) == (200, {"results": ["b1", "b3", "b7"]})
code, body = search_view("아키텍처", False, stale)
assert code == 200 and body["degraded"] is True and body["results"] == ["b1", "b7"]
code, body = search_view("설계", False, stale)
assert code == 503 and body["retry_after"] == 10
assert "degraded" not in search_view("설계", True, stale)[1]   # 정상 응답에는 저하 표시가 없다
print('통과')"""),
    ("sol", """저하된 응답은 정상 응답과 같은 200이지만 `degraded` 표시로 손님 화면이 "잠시 전 결과"임을 알린다. 남은 결과조차 없으면 거짓 결과를 만들지 않고 503과 다시 해 볼 시각을 준다. 이 경로는 평소에 쓰이지 않으므로 이런 점검으로 늘 시험해 둔다."""),
    ("md", """## 6. 중복 구성의 가용성과 단일 장애 지점

- `parallel(*a)`: 장애가 독립이고 장애 조치가 바로 될 때 중복 구성의 가용성 1 − Π(1 − Aᵢ).
- `weakest(parts)`: `parts`는 `{이름: (한 대의 가용성, 대수)}`다. 이름마다 그 대수를 중복 구성한 가용성을 계산해, 가장 낮은 이름을 돌려준다. 직렬로 이어진 전체의 중단은 대부분 여기서 온다.

<details><summary>힌트</summary>

`math.prod(1 - x for x in a)`. `weakest`는 `parallel(*[가용성] * 대수)`를 이름마다 구해 `min(…, key=…)`.

</details>"""),
    ("todo", """def parallel(*a):
    return ...

def weakest(parts):
    return ...""", """def parallel(*a):
    return 1 - math.prod(1 - x for x in a)

def weakest(parts):
    return min(parts, key=lambda name: parallel(*[parts[name][0]] * parts[name][1]))"""),
    ("run", """assert round(parallel(0.999, 0.999), 6) == 0.999999
assert round(parallel(0.99, 0.99), 4) == 0.9999
assert parallel(0.999) == 0.999
bookstore = {"웹 앱": (0.999, 2), "데이터베이스": (0.999, 1), "부하 분산기": (0.9999, 1)}
assert weakest(bookstore) == "데이터베이스"
bookstore["데이터베이스"] = (0.999, 2)
assert weakest(bookstore) == "부하 분산기"           # 고치면 다음으로 약한 곳이 드러난다
print('통과')"""),
    ("sol", """웹 앱을 두 대로 둔 책방에서 가장 약한 곳은 데이터베이스 한 대다. 데이터베이스를 중복 구성하면(복제가 필요하다) 그다음 약한 곳은 부하 분산기 한 대다. 13장의 병목처럼, 가용성도 가장 약한 곳부터 고치고 고친 뒤에는 다음 약한 곳을 다시 찾는다."""),
]
