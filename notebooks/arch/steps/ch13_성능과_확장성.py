CELLS = [
    ("md", """# 13장 실습 · 성능과 확장성

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 시간 단위는 따로 적지 않으면 평균 서비스 시간(1)이다. 난수는 본문처럼 `random.Random(시드).random()`만 쓴다. 시뮬레이션 셀은 몇 초 안에 끝나도록 요청 수를 줄여 두었다. 표준 라이브러리만 쓴다."""),
    ("run", """import math, random, statistics
from collections import deque

def exp_sample(rng, rate):
    \"\"\"평균이 1/rate인 지수 분포 값. rng.random()만 쓴다.\"\"\"
    return -math.log(1.0 - rng.random()) / rate

def workload(seed, lam, n, mu=1.0):
    \"\"\"요청 n개의 도착 시각과 서비스 시간(도착률 lam, 처리율 mu).\"\"\"
    rng, t, arrivals, services = random.Random(seed), 0.0, [], []
    for _ in range(n):
        t += exp_sample(rng, lam)
        arrivals.append(t)
        services.append(exp_sample(rng, mu))
    return arrivals, services

def fifo(arrivals, services):
    \"\"\"서버 하나, 먼저 온 요청부터. 요청마다 끝난 시각을 돌려준다.\"\"\"
    free_at, done = 0.0, []
    for a, s in zip(arrivals, services):
        free_at = max(a, free_at) + s
        done.append(free_at)
    return done

def percentile(values, p):          # 2장의 최근접 순위 방식
    s = sorted(values)
    return s[(p * len(s) + 99) // 100 - 1]

print('준비 완료')"""),
    ("md", """## 1. 요청 기록에서 지연 시간, 대기 시간, 처리량 계산

도착 시각과 서비스 시간 목록을 받아 `(지연 시간 목록, 대기 시간 목록, 처리량)`을 돌려주는 `summary(arrivals, services)`를 만든다. 값은 모두 소수 둘째 자리로 반올림한다. 처리량은 끝낸 요청 수를 마지막 요청이 끝난 시각으로 나눈 값이다(본문 13-2절과 같다).

<details><summary>힌트</summary>

`done = fifo(arrivals, services)`로 끝난 시각을 얻는다. 지연 시간은 `끝난 시각 − 도착 시각`, 대기 시간은 `지연 시간 − 서비스 시간`이다.

</details>"""),
    ("todo", """def summary(arrivals, services):
    return ...""", """def summary(arrivals, services):
    done = fifo(arrivals, services)
    latency = [round(d - a, 2) for d, a in zip(done, arrivals)]
    wait = [round(d - a - s, 2) for d, a, s in zip(done, arrivals, services)]
    return latency, wait, round(len(done) / done[-1], 2)"""),
    ("run", """lat, wait, thr = summary([0.0, 0.1, 0.2, 3.0, 3.1], [1.0] * 5)
assert lat == [1.0, 1.9, 2.8, 1.0, 1.9], lat
assert wait == [0.0, 0.9, 1.8, 0.0, 0.9], wait
assert thr == 1.0
lat, wait, thr = summary([0.0, 0.5, 4.0], [2.0, 1.0, 1.0])
assert lat == [2.0, 2.5, 1.0] and wait == [0.0, 1.5, 0.0] and thr == 0.6
print('통과')"""),
    ("sol", """지연 시간은 서비스 시간에 대기 시간을 더한 것이고, 대기 시간은 요청이 얼마나 몰려 오는지에 달려 있다. 두 번째 기록에서 서비스 시간 1인 요청이 2.5를 기다린 것은 앞 요청이 2를 잡고 있었기 때문이다."""),
    ("md", """## 2. 호출 사슬에서 느린 호출을 만날 확률

- `p_any_slow(p_slow, k)`: 서비스마다 느린 호출의 비율이 `p_slow`이고 호출끼리 독립일 때, k개를 지나는 요청이 느린 호출을 한 번이라도 만날 확률.
- `longest_chain(p_slow, limit)`: 그 확률이 `limit` 이하로 남는 가장 긴 사슬 길이(k ≥ 0). 예를 들어 `limit=0.05`이면 사슬 전체의 p95가 빠른 쪽에 남는 가장 긴 사슬이다.

<details><summary>힌트</summary>

한 번도 만나지 않을 확률이 `(1 - p_slow) ** k`다. `longest_chain`은 k를 0부터 하나씩 늘리며 확률이 `limit`을 넘기 직전의 k를 돌려준다.

</details>"""),
    ("todo", """def p_any_slow(p_slow, k):
    return ...

def longest_chain(p_slow, limit):
    return ...""", """def p_any_slow(p_slow, k):
    return 1 - (1 - p_slow) ** k

def longest_chain(p_slow, limit):
    k = 0
    while p_any_slow(p_slow, k + 1) <= limit:
        k += 1
    return k"""),
    ("run", """assert round(p_any_slow(0.01, 10), 3) == 0.096
assert round(p_any_slow(0.04, 3), 4) == 0.1153    # 10장 10-3절의 이론값
assert p_any_slow(0.05, 0) == 0
assert longest_chain(0.01, 0.05) == 5
assert longest_chain(0.02, 0.05) == 2
assert longest_chain(0.001, 0.05) == 51
print('통과')"""),
    ("sol", """느린 호출이 서비스마다 1%뿐이어도 여섯 개를 이으면 5%를 넘어 사슬 전체의 p95가 느린 쪽에 떨어진다. 2%면 셋부터다. 사슬이 길수록 서비스마다 훨씬 드문 느린 호출까지 줄여야 하므로, 사슬 전체의 목표를 먼저 정하고 단계마다 나눠 준다."""),
    ("md", """## 3. 리틀의 법칙으로 동시 요청 수 어림

- `in_system(rate, mean_time, capacity)`: 초당 도착률 `rate`, 평균 머문 시간 `mean_time`(초)으로 시스템 안의 평균 요청 수 L = λW를 돌려준다. 처리율 `capacity`(초당)보다 도착률이 같거나 크면 안정 상태가 아니므로 `ValueError`를 낸다.
- `workers_needed(rate, mean_time, capacity, factor)`: L에 여유 배수 `factor`를 곱해 올림한 작업자 수.

<details><summary>힌트</summary>

`if rate >= capacity: raise ValueError(...)`. 올림은 `math.ceil`이다. 부동소수 오차로 2.0000000001이 3이 되지 않도록 곱한 값을 `round(…, 9)`로 한 번 반올림한 뒤 올림한다.

</details>"""),
    ("todo", """def in_system(rate, mean_time, capacity):
    return ...

def workers_needed(rate, mean_time, capacity, factor):
    return ...""", """def in_system(rate, mean_time, capacity):
    if rate >= capacity:
        raise ValueError("도착률이 처리율 이상이면 안정 상태가 아니다")
    return rate * mean_time

def workers_needed(rate, mean_time, capacity, factor):
    return math.ceil(round(in_system(rate, mean_time, capacity) * factor, 9))"""),
    ("run", """assert round(in_system(11.2, 0.18, 15), 2) == 2.02     # 책방 피크(3장·2장 가정)
assert round(in_system(40, 0.15, 100), 2) == 6.0
assert workers_needed(11.2, 0.18, 15, 2) == 5
assert workers_needed(40, 0.15, 100, 1) == 6
try:
    in_system(16, 0.18, 15)
    raise AssertionError("과부하를 막지 못했다")
except ValueError:
    pass
print('통과')"""),
    ("sol", """평균 동시 요청이 2개 남짓이라는 것은 작업자가 2개 근처로 충분한지 200개가 필요한지를 가려 준다. 요청이 몰리는 순간에는 평균보다 많으므로 여유 배수를 둔다. 도착률이 처리율을 넘으면 L이 한 값에 머물지 않아 곱 자체가 뜻을 잃는다."""),
    ("md", """## 4. 예열 구간을 뺀 여러 시드 평균과 M/M/1 이론값

- `mm1_wait(rho)`: μ = 1인 M/M/1의 줄 대기 이론값 ρ/(1−ρ).
- `mean_wait(seed, rho, n, warmup)`: `workload(seed, rho, warmup + n)`로 요청을 만들고, 앞의 `warmup`건을 뺀 n건의 평균 줄 대기(끝난 시각 − 도착 시각 − 서비스 시간)를 돌려준다.

<details><summary>힌트</summary>

`waits = [d - a - s for d, a, s in zip(fifo(arr, svc), arr, svc)]`를 만들고 `statistics.mean(waits[warmup:])`.

</details>"""),
    ("todo", """def mm1_wait(rho):
    return ...

def mean_wait(seed, rho, n, warmup):
    return ...""", """def mm1_wait(rho):
    return rho / (1 - rho)

def mean_wait(seed, rho, n, warmup):
    arr, svc = workload(seed, rho, warmup + n)
    waits = [d - a - s for d, a, s in zip(fifo(arr, svc), arr, svc)]
    return statistics.mean(waits[warmup:])"""),
    ("run", """assert mm1_wait(0.5) == 1.0 and round(mm1_wait(0.9), 6) == 9.0
assert round(mean_wait(1, 0.9, 20000, 2000), 2) == 7.47        # 본문 13-5절의 시드 1
table = {}
for rho in (0.5, 0.7, 0.8):
    table[rho] = statistics.mean(mean_wait(s, rho, 10000, 1000) for s in range(1, 11))
    print(rho, round(mm1_wait(rho), 2), round(table[rho], 2))
assert table[0.5] < table[0.7] < table[0.8]                      # 이용률이 오르면 대기가 는다
assert table[0.8] - table[0.7] > table[0.7] - table[0.5]         # 점점 가파르게
assert all(abs(table[r] - mm1_wait(r)) / mm1_wait(r) < 0.1 for r in table)
print('통과')"""),
    ("sol", """여러 시드의 평균은 이론값 가까이에 모이고, 같은 0.1 간격인데도 0.7→0.8에서 늘어난 대기가 0.5→0.7에서 늘어난 것보다 크다. 정확한 배수는 시드와 요청 수에 따라 흔들리므로, 점검은 추세와 10% 안의 근접만 본다."""),
    ("md", """## 5. 단계별 이용률로 병목과 최대 처리량 찾기

`bottleneck(rate, stage_means)`를 만든다. 초당 도착률 `rate`와 단계별 평균 서비스 시간(초) 목록을 받아 `(단계별 이용률 목록, 병목 단계의 번호, 전체 최대 처리량)`을 돌려준다. 이용률은 소수 둘째 자리로 반올림하고, 최대 처리량은 가장 느린 단계의 처리율(1 / 평균 서비스 시간)을 소수 첫째 자리로 반올림한다. 이용률이 같으면 앞 번호를 고른다.

<details><summary>힌트</summary>

`util = [round(rate * m, 2) for m in stage_means]`, 병목 번호는 `util.index(max(util))`다.

</details>"""),
    ("todo", """def bottleneck(rate, stage_means):
    return ...""", """def bottleneck(rate, stage_means):
    util = [round(rate * m, 2) for m in stage_means]
    return util, util.index(max(util)), round(1 / max(stage_means), 1)"""),
    ("run", """assert bottleneck(12, [0.020, 0.065, 0.015]) == ([0.24, 0.78, 0.18], 1, 15.4)   # 본문 13-7절
assert bottleneck(12, [0.020, 0.0325, 0.015]) == ([0.24, 0.39, 0.18], 1, 30.8)
assert bottleneck(20, [0.010, 0.040, 0.030]) == ([0.2, 0.8, 0.6], 1, 25.0)
assert bottleneck(20, [0.010, 0.020, 0.030])[1] == 2                              # 병목이 옮겨 갔다
print('통과')"""),
    ("sol", """DB 조회를 두 배 빠르게 해도 병목은 여전히 DB 조회(0.39)이지만 최대 처리량은 초당 15.4건에서 30.8건으로 두 배가 된다. 마지막 예처럼 한 단계를 고치면 다음으로 이용률이 높은 단계가 새 병목이 된다."""),
    ("md", """## 6. 장바구니를 공유 저장소로 옮긴 상태 없는 인스턴스

`CartService`는 장바구니를 생성자로 받은 저장소(딕셔너리)에 둔다. `add(user, book_id)`는 책을 담고, `show(user)`는 담은 책 id 목록을 새 리스트로 돌려준다(없으면 빈 리스트). 인스턴스 자신은 장바구니처럼 잃으면 안 되는 상태를 갖지 않는다.

<details><summary>힌트</summary>

`self.store.setdefault(user, []).append(book_id)`, `list(self.store.get(user, []))`. 저장소를 바깥에서 받으므로 인스턴스 둘이 같은 딕셔너리를 나눠 쓸 수 있다.

</details>"""),
    ("todo", """class CartService:
    def __init__(self, store):
        ...

    def add(self, user, book_id):
        ...

    def show(self, user):
        return ...""", """class CartService:
    def __init__(self, store):
        self.store = store

    def add(self, user, book_id):
        self.store.setdefault(user, []).append(book_id)

    def show(self, user):
        return list(self.store.get(user, []))"""),
    ("run", """def round_robin_requests(instances, requests):
    seen = []
    for i, (op, user, book_id) in enumerate(requests):
        svc = instances[i % len(instances)]
        if op == "add":
            svc.add(user, book_id)
        else:
            seen.append(len(svc.show(user)))
    return seen

reqs = [("add", "u1", "b1"), ("add", "u1", "b2"), ("show", "u1", None), ("show", "u1", None)]
shared = {}
assert round_robin_requests([CartService(shared), CartService(shared)], reqs) == [2, 2]
assert round_robin_requests([CartService({}), CartService({})], reqs) == [1, 1]   # 따로 두면 깨진다
a, b = CartService(shared), CartService(shared)
a.show("u1").append("x")
assert b.show("u1") == ["b1", "b2"] and b.show("u9") == []
print('통과')"""),
    ("sol", """같은 저장소를 받은 인스턴스는 어느 쪽이 요청을 받아도 같은 장바구니를 본다. 그래서 인스턴스를 더하거나 빼도 데이터를 잃지 않는다. 그 대신 모든 요청이 그 저장소를 오가므로 저장소가 다음 병목 후보가 된다. `show`가 새 리스트를 돌려주게 한 것은 바깥에서 목록을 고쳐 저장소가 바뀌는 일을 막기 위해서다."""),
    ("md", """## 7. 최소 연결 고르기와, 서비스 시간이 고를 때의 비교

`balance`는 본문 13-10절과 같다. `least_connections(i, counts)`를 만든다. `counts`는 인스턴스별로 지금 맡고 있는 요청 수이고, 가장 적은 인스턴스의 번호를 돌려준다. 같으면 앞 번호다. 점검 셀은 서비스 시간이 고르지 않을 때와 모두 1일 때 두 방식의 p95를 비교한다.

<details><summary>힌트</summary>

`counts.index(min(counts))`는 가장 작은 값이 처음 나오는 번호다.

</details>"""),
    ("run", """def balance(arrivals, services, servers, choose):
    inside = [deque() for _ in range(servers)]
    free_at, lat = [0.0] * servers, []
    for i, (a, s) in enumerate(zip(arrivals, services)):
        for q in inside:
            while q and q[0] <= a:
                q.popleft()
        k = choose(i, [len(q) for q in inside])
        free_at[k] = max(a, free_at[k]) + s
        inside[k].append(free_at[k])
        lat.append(free_at[k] - a)
    return lat

def round_robin(i, counts):
    return i % len(counts)

def requests(seed, n, even):
    rng, t, arr, svc = random.Random(seed), 0.0, [], []
    for _ in range(n):
        t += exp_sample(rng, 2.4)          # 인스턴스 3대, 이용률 0.8
        arr.append(t)
        if even:
            svc.append(1.0)
        else:
            svc.append(exp_sample(rng, 2.0) if rng.random() < 0.9 else exp_sample(rng, 1 / 5.5))
    return arr, svc
print('balance 준비')"""),
    ("todo", """def least_connections(i, counts):
    return ...""", """def least_connections(i, counts):
    return counts.index(min(counts))"""),
    ("run", """assert least_connections(0, [2, 0, 1]) == 1 and least_connections(5, [1, 1, 1]) == 0
ratio = {}
for even in (False, True):
    arr, svc = requests(22, 10000, even)
    rr = percentile(balance(arr, svc, 3, round_robin), 95)
    lc = percentile(balance(arr, svc, 3, least_connections), 95)
    ratio[even] = rr / lc
    print("고름" if even else "섞임", round(rr, 2), round(lc, 2), round(ratio[even], 2))
assert ratio[False] > 1.5                  # 섞이면 최소 연결의 p95가 훨씬 짧다
assert 0.9 < ratio[True] < 1.1             # 고르면 차이가 거의 없다
print('통과')"""),
    ("sol", """서비스 시간이 섞이면 라운드 로빈의 p95가 최소 연결의 두 배를 넘는다. 모두 1로 고르면 두 방식의 p95가 거의 같고, 이 시드에서는 같은 값이 나온다. 이때는 연결 수를 세지 않아도 되는 라운드 로빈의 단순함이 이점이 된다. 본문 13-11절 과제의 맥락 칸에 이 비교를 적는다."""),
]
