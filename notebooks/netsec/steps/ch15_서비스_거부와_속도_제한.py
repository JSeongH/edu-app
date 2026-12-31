CELLS = [
    ("md", """# 15장 실습 · 서비스 거부와 속도 제한

15장 실험망에서 본 숫자를 함수로 계산하고, 토큰 버킷 속도 제한기를 만든다. 실험망이나 Docker는 쓰지 않는다. 표준 라이브러리만 쓰고 네트워크에 접속하지 않는다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 처음부터 모두 실행한다."""),
    ("run", """from math import isclose

SS_SAMPLE = '''Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
0      0         10.77.15.2:8080   10.77.15.4:40000
0      0         10.77.15.2:8080   10.77.15.4:40001
0      0         10.77.15.2:8080   10.77.15.9:51000
0      0         10.77.15.2:8080   10.77.15.4:40002
'''
print('준비 완료')"""),
    ("md", """## 1. SYN 20개의 행방

RST를 막은 공격자가 SYN `sent`개를 보냈다. 서버의 반열린 연결 대기열은 `room`개까지 담는다(15-4절의 커널에서는 9). 대기열에 남은 수와 버린 수를 튜플 `(남음, 버림)`으로 반환한다.

<details><summary>힌트</summary>

남은 수는 보낸 수와 대기열 크기 가운데 작은 쪽이다. 두 수의 합은 보낸 수다.

</details>"""),
    ("todo", """def syn_fate(sent, room):
    return ...""", """def syn_fate(sent, room):
    kept = min(sent, room)
    return kept, sent - kept"""),
    ("run", """assert syn_fate(20, 9) == (9, 11)
assert syn_fate(5, 9) == (5, 0)
assert syn_fate(30, 9) == (9, 21)
print('통과')"""),
    ("sol", """대기열에 남는 수는 `min(sent, room)`이고 나머지는 모두 버려진다. 15-4절의 실험에서 9 + 11 = 20이었다."""),
    ("md", """## 2. 출발지별 반열린 연결 세기

`ss -tan state syn-recv`의 출력 문자열을 받아, 출발지 IP마다 반열린 연결 수를 세어 사전으로 반환한다. 첫 줄은 열 제목이다. 각 줄의 네 번째 칸이 `IP:포트` 모양의 출발지다.

<details><summary>힌트</summary>

`text.splitlines()[1:]`로 제목을 건너뛰고, `line.split()[3].rsplit(':', 1)[0]`으로 IP만 꺼낸다. 빈 줄은 건너뛴다.

</details>"""),
    ("todo", """def count_peers(text):
    counts = {}
    ...
    return counts""", """def count_peers(text):
    counts = {}
    for line in text.splitlines()[1:]:
        if not line.strip():
            continue
        ip = line.split()[3].rsplit(':', 1)[0]
        counts[ip] = counts.get(ip, 0) + 1
    return counts"""),
    ("run", """assert count_peers(SS_SAMPLE) == {'10.77.15.4': 3, '10.77.15.9': 1}
assert count_peers('Recv-Q Send-Q Local Address:Port Peer Address:PortProcess\\n') == {}
print('통과')"""),
    ("sol", """제목 줄을 세면 `Peer` 같은 가짜 출발지가 생긴다. 포트를 떼려면 마지막 콜론에서 한 번만 나눈다(`rsplit(':', 1)`)."""),
    ("md", """## 3. 범람 경보 규칙

반열린 연결 수 `now`가 평소 값 `baseline`의 `factor`배를 넘고, 동시에 `minimum`개 이상일 때만 경보(True)를 낸다. 평소 값이 0인 서버에서 연결 하나만 생겨도 경보가 울리지 않게 `minimum`을 둔다.

<details><summary>힌트</summary>

두 조건을 `and`로 잇는다. "넘고"는 `>`, "이상"은 `>=`다.

</details>"""),
    ("todo", """def flood_alert(now, baseline, factor=10, minimum=5):
    return ...""", """def flood_alert(now, baseline, factor=10, minimum=5):
    return now > baseline * factor and now >= minimum"""),
    ("run", """assert flood_alert(9, 0) is True
assert flood_alert(1, 0) is False
assert flood_alert(30, 3) is False
assert flood_alert(31, 3) is True
assert flood_alert(5, 0) is True and flood_alert(4, 0) is False
print('통과')"""),
    ("sol", """평소 값과 비교하지 않으면 바쁜 서버는 늘 경보가 울리고, 한가한 서버는 공격을 놓친다. 오탐과 미탐의 균형은 17장에서 다시 다룬다."""),
    ("md", """## 4. 연결 수 제한 흉내 내기

`ct count over limit`처럼, 출발지 IP 목록 `opens`가 차례로 새 연결을 연다(닫지 않는다). 각 시도의 결과를 True(성공)·False(거절) 목록으로 반환한다. 그 주소의 맺어진 연결이 이미 `limit`개면 새 연결은 거절된다.

<details><summary>힌트</summary>

주소마다 성공한 연결 수를 사전에 센다. 거절된 시도는 세지 않는다.

</details>"""),
    ("todo", """def connlimit(opens, limit):
    open_count = {}
    result = []
    ...
    return result""", """def connlimit(opens, limit):
    open_count = {}
    result = []
    for ip in opens:
        n = open_count.get(ip, 0)
        if n >= limit:
            result.append(False)
        else:
            open_count[ip] = n + 1
            result.append(True)
    return result"""),
    ("run", """assert connlimit(['a'] * 5, 3) == [True, True, True, False, False]
assert connlimit(['a', 'b', 'a', 'b', 'a', 'a'], 2) == [True, True, True, True, False, False]
assert connlimit([], 3) == []
print('통과')"""),
    ("sol", """`over 3`은 새 연결까지 세어 3을 넘을 때 거절하므로, 이미 3개가 열려 있으면 네 번째가 거절된다. 15-7절의 실험 결과(3개 성공, 2개 거절)와 같다."""),
    ("md", """## 5. 토큰 버킷

15-8절의 토큰 버킷을 직접 만든다. `allow(now)`는 지난 호출 뒤 흐른 시간만큼 토큰을 채우되 `capacity`를 넘기지 않고, 토큰이 1개 이상이면 하나를 쓰고 True를 반환한다.

<details><summary>힌트</summary>

`min(self.capacity, self.tokens + (now - self.last) * self.rate)`로 채운 뒤 `self.last = now`로 시각을 기록한다.

</details>"""),
    ("todo", """class TokenBucket:
    def __init__(self, rate, capacity):
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last = 0.0

    def allow(self, now):
        ...""", """class TokenBucket:
    def __init__(self, rate, capacity):
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last = 0.0

    def allow(self, now):
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False"""),
    ("run", """b = TokenBucket(rate=1, capacity=4)
got = [b.allow(t) for t in [0, 0.1, 0.2, 0.3, 0.4, 0.5, 1.5, 1.6]]
assert got == [True, True, True, True, False, False, True, False], got
b = TokenBucket(rate=1/60, capacity=4)
assert sum(b.allow(i * 0.2) for i in range(20)) == 4
b = TokenBucket(rate=1, capacity=2)
assert sum(b.allow(t) for t in [0, 0, 0, 100, 100, 100]) == 4
print('통과')"""),
    ("sol", """둘째 점검은 15-7절의 `limit rate 1/minute burst 4 packets`과 ping 20개(0.2초 간격)를 모형으로 계산한 것이다. 실험과 같이 4개가 통과한다. 셋째 점검은 오래 쉬어도 통 크기 2를 넘게 쌓이지 않는다는 뜻이다."""),
    ("md", """## 6. 주소별 속도 제한기

실제 서비스는 출발지마다 버킷을 하나씩 둔다. `PerKeyLimiter.allow(key, now)`는 처음 보는 `key`에 새 `TokenBucket(rate, capacity)`를 만들어 두고, 그 버킷의 `allow(now)`를 반환한다. 처음 만든 버킷의 `last`는 그 key를 처음 본 시각으로 둔다.

<details><summary>힌트</summary>

`self.buckets` 사전에 key가 없으면 버킷을 만들고 `bucket.last = now`로 맞춘다.

</details>"""),
    ("todo", """class PerKeyLimiter:
    def __init__(self, rate, capacity):
        self.rate = rate
        self.capacity = capacity
        self.buckets = {}

    def allow(self, key, now):
        ...""", """class PerKeyLimiter:
    def __init__(self, rate, capacity):
        self.rate = rate
        self.capacity = capacity
        self.buckets = {}

    def allow(self, key, now):
        if key not in self.buckets:
            bucket = TokenBucket(self.rate, self.capacity)
            bucket.last = now
            self.buckets[key] = bucket
        return self.buckets[key].allow(now)"""),
    ("run", """lim = PerKeyLimiter(rate=1, capacity=2)
events = [('10.0.0.1', 0), ('10.0.0.1', 0), ('10.0.0.1', 0), ('10.0.0.2', 0), ('10.0.0.2', 0), ('10.0.0.1', 1)]
got = [lim.allow(k, t) for k, t in events]
assert got == [True, True, False, True, True, True], got
assert sorted(lim.buckets) == ['10.0.0.1', '10.0.0.2']
late = PerKeyLimiter(rate=1, capacity=2)
assert [late.allow('x', 50) for _ in range(3)] == [True, True, False]
print('통과')"""),
    ("sol", """버킷을 주소마다 두면 한 주소가 몫을 다 써도 다른 주소는 영향을 받지 않는다. 다만 15-7절처럼 NAT 뒤의 여러 사람은 한 버킷을 함께 쓰므로 정상 사용자가 막힐 수 있다."""),
]
