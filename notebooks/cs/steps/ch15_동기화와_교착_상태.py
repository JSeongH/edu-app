CELLS = [
    ("md", """# 15장 실습 · 동기화와 교착 상태

세마포어 모형, 조건 변수 버퍼, 락 순서, 은행원 알고리즘, 대기 그래프를 차례로 만든다. 빈칸을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체를 다시 실행한다. 외부 자료와 네트워크는 쓰지 않는다."""),
    ("run", """import threading
from collections import deque"""),
    ("md", """## 1. 세마포어 모형

15-2절의 모형을 직접 만든다. `acquire(who)`는 카운터가 0보다 크면 1 줄이고 `"들어감"`을, 아니면 대기열에 넣고 `"대기"`를 돌려준다. `release()`는 대기열이 있으면 맨 앞 스레드 이름을, 없으면 카운터를 1 늘리고 `None`을 돌려준다.

<details><summary>힌트</summary>

대기열이 있으면 카운터를 건드리지 않고 맨 앞 스레드에게 바로 넘긴다.

</details>"""),
    ("todo", """class SemaphoreModel:
    def __init__(self, count):
        self.count = count
        self.waiting = deque()

    def acquire(self, who):
        ...

    def release(self):
        ...""", """class SemaphoreModel:
    def __init__(self, count):
        self.count = count
        self.waiting = deque()

    def acquire(self, who):
        if self.count > 0:
            self.count -= 1
            return "들어감"
        self.waiting.append(who)
        return "대기"

    def release(self):
        if self.waiting:
            return self.waiting.popleft()
        self.count += 1
        return None"""),
    ("run", """s = SemaphoreModel(2)
assert [s.acquire(x) for x in "ABCD"] == ["들어감", "들어감", "대기", "대기"]
assert s.count == 0 and list(s.waiting) == ["C", "D"]
assert s.release() == "C" and s.count == 0
assert s.release() == "D" and s.release() is None and s.count == 1
print('통과')"""),
    ("sol", """대기열이 비어 있을 때만 카운터를 늘린다. 기다리는 스레드가 있으면 그 스레드가 자원을 바로 받으므로 카운터는 0 그대로다. 그래서 "들어간 스레드 수 + 카운터"가 처음 값으로 유지된다."""),
    ("md", """## 2. 조건 변수로 유계 버퍼

`put`과 `get`을 `threading.Condition`으로 채운다. 버퍼가 가득 차면 `put`이, 비면 `get`이 기다린다. 깨어나면 조건을 `while`로 다시 검사한다.

<details><summary>힌트</summary>

`with self.cv:` 안에서 `while 조건: self.cv.wait()`를 쓰고, 상태를 바꾼 뒤 `notify_all()`을 부른다.

</details>"""),
    ("todo", """class BoundedBuffer:
    def __init__(self, capacity):
        self.items = deque()
        self.capacity = capacity
        self.cv = threading.Condition()

    def put(self, x):
        ...

    def get(self):
        ...""", """class BoundedBuffer:
    def __init__(self, capacity):
        self.items = deque()
        self.capacity = capacity
        self.cv = threading.Condition()

    def put(self, x):
        with self.cv:
            while len(self.items) == self.capacity:
                self.cv.wait()
            self.items.append(x)
            self.cv.notify_all()

    def get(self):
        with self.cv:
            while not self.items:
                self.cv.wait()
            x = self.items.popleft()
            self.cv.notify_all()
            return x"""),
    ("run", """buf = BoundedBuffer(2)
got = []
producers = [threading.Thread(target=lambda k=k: [buf.put(k * 100 + i) for i in range(30)], daemon=True) for k in range(2)]
consumers = [threading.Thread(target=lambda: got.extend(buf.get() for _ in range(30)), daemon=True) for _ in range(2)]
for t in producers + consumers:
    t.start()
for t in producers + consumers:
    t.join(timeout=5)
assert not any(t.is_alive() for t in producers + consumers), "5초 안에 끝나지 않았다"
assert sorted(got) == sorted([k * 100 + i for k in range(2) for i in range(30)])
assert len(buf.items) == 0
print('통과')"""),
    ("sol", """생산자 둘과 소비자 둘이 한 조건 변수를 나눠 쓴다. 깨어난 스레드는 자기 조건이 아직 참인지 `while`로 다시 보고, 아니면 다시 기다린다. 넣은 60개가 빠짐없이 한 번씩 꺼내졌는지는 정렬한 목록을 비교해 확인한다. 꺼낸 순서는 실행마다 다를 수 있으므로 순서는 비교하지 않는다."""),
    ("md", """## 3. 락 순서 고정하기

아래 셀은 15-4절의 시뮬레이터다. 세 스레드가 (A, B), (B, C), (C, A) 쌍을 쓴다. `program(first, second)`처럼 반대 순서가 섞이면 교착에 빠지는 순서가 생긴다. 두 락을 언제나 이름 순서(작은 것 먼저)로 잡는 `ordered_program`을 만든다."""),
    ("run", """def program(first, second):
    return [("acquire", first), ("acquire", second), ("release", second), ("release", first)]

def runnable(progs, pcs, held):
    ready = []
    for t, prog in progs.items():
        if pcs[t] == len(prog):
            continue
        op, lock = prog[pcs[t]]
        if op == "release" or held.get(lock) is None:
            ready.append(t)
    return ready

def step(progs, pcs, held, t):
    op, lock = progs[t][pcs[t]]
    held[lock] = t if op == "acquire" else None
    pcs[t] += 1

def explore(progs, pcs=None, held=None):
    pcs = pcs or {t: 0 for t in progs}
    held = held or {}
    ready = runnable(progs, pcs, held)
    if not ready:
        done = all(pcs[t] == len(progs[t]) for t in progs)
        return (1, 0) if done else (0, 1)
    finished = stuck = 0
    for t in ready:
        p2, h2 = dict(pcs), dict(held)
        step(progs, p2, h2, t)
        f, s = explore(progs, p2, h2)
        finished, stuck = finished + f, stuck + s
    return finished, stuck

pairs = {"T1": ("A", "B"), "T2": ("B", "C"), "T3": ("C", "A")}
print("반대 순서 섞임:", explore({t: program(*p) for t, p in pairs.items()}))"""),
    ("md", """<details><summary>힌트</summary>

`sorted`로 두 락 이름을 정렬한 뒤 `program`에 넘긴다.

</details>"""),
    ("todo", """def ordered_program(first, second):
    ...""", """def ordered_program(first, second):
    a, b = sorted([first, second])
    return program(a, b)"""),
    ("run", """assert ordered_program("C", "A") == program("A", "C")
finished, stuck = explore({t: ordered_program(*p) for t, p in pairs.items()})
assert stuck == 0 and finished > 0
print('통과', (finished, stuck))"""),
    ("sol", """T3은 (C, A) 대신 (A, C) 순서로 잡는다. 그러면 세 스레드 모두 이름이 작은 락부터 잡으므로 T1 → T2 → T3 → T1로 이어지는 기다림의 고리가 생길 수 없다. 순환 대기가 깨져 교착에 빠지는 순서가 0개가 된다."""),
    ("md", """## 4. 은행원의 안전 판정

자원 종류가 여럿인 `is_safe(available, maximum, allocation)`를 만든다. 안전하면 끝내는 순서(번호 목록)를, 아니면 `None`을 돌려준다. 매번 번호가 작은 스레드부터 찾는다.

<details><summary>힌트</summary>

need = max − allocation. need ≤ work인 스레드를 찾으면 그 allocation을 work에 더하고 처음부터 다시 찾는다.

</details>"""),
    ("todo", """def is_safe(available, maximum, allocation):
    ...""", """def is_safe(available, maximum, allocation):
    n = len(maximum)
    need = [[m - a for m, a in zip(maximum[i], allocation[i])] for i in range(n)]
    work, done, order = list(available), [False] * n, []
    while len(order) < n:
        for i in range(n):
            if not done[i] and all(x <= w for x, w in zip(need[i], work)):
                work = [w + a for w, a in zip(work, allocation[i])]
                done[i] = True
                order.append(i)
                break
        else:
            return None
    return order"""),
    ("run", """M = [[3, 2], [3, 2], [2, 2], [4, 3]]
A = [[1, 0], [2, 1], [1, 1], [0, 1]]
assert is_safe([2, 1], M, A) == [1, 0, 2, 3]
assert is_safe([1, 0], M, [[2, 1], [2, 1], [1, 1], [0, 1]]) is None
assert is_safe([0], [[2], [1]], [[1], [1]]) == [1, 0]
print('통과')"""),
    ("sol", """need가 work 이하인 스레드는 최대 요구량까지 받아 끝낸 뒤 가진 것을 모두 돌려준다고 본다. 그래서 work에는 그 스레드의 allocation을 더한다. 한 바퀴를 다 돌아도 고를 스레드가 없으면 그 상태에서 빠져나갈 순서가 없다."""),
    ("md", """## 5. 요청을 들어줄까

`request(i, req, available, maximum, allocation)`는 `"거절"`(최대 요구량 초과), `"대기"`(지금 모자라거나 주면 안전하지 않음), `"허락"` 중 하나를 돌려준다. 인자로 받은 목록은 바꾸지 않는다.

<details><summary>힌트</summary>

준 것처럼 가정한 새 available과 allocation을 복사해 만들고 `is_safe`에 넘긴다.

</details>"""),
    ("todo", """def request(i, req, available, maximum, allocation):
    ...""", """def request(i, req, available, maximum, allocation):
    need = [m - a for m, a in zip(maximum[i], allocation[i])]
    if any(r > n for r, n in zip(req, need)):
        return "거절"
    if any(r > a for r, a in zip(req, available)):
        return "대기"
    avail2 = [a - r for a, r in zip(available, req)]
    alloc2 = [row[:] for row in allocation]
    alloc2[i] = [a + r for a, r in zip(alloc2[i], req)]
    if is_safe(avail2, maximum, alloc2) is None:
        return "대기"
    return "허락"
"""),
    ("run", """avail = [2, 1]
assert request(3, [1, 0], avail, M, A) == "허락"
assert request(0, [1, 1], avail, M, A) == "대기"
assert request(1, [2, 0], avail, M, A) == "거절"
assert request(2, [0, 1], [0, 0], M, A) == "대기"
assert avail == [2, 1] and A[0] == [1, 0]
print('통과')"""),
    ("sol", """요청은 세 단계로 본다. 최대 요구량을 넘으면 약속 위반이라 거절한다. 남은 자원이 모자라면 기다린다. 줄 수 있어도 준 뒤의 상태가 안전하지 않으면 역시 기다린다. 원래 목록을 바꾸지 않도록 복사본으로 판정한다."""),
    ("md", """## 6. 대기 그래프에서 사이클 찾기

`waits_for`는 스레드 → 기다리는 상대(없으면 `None`)인 사전이다. 사이클이 있으면 `["T1", "T2", "T1"]`처럼 처음 스레드를 끝에 한 번 더 붙인 목록을, 없으면 `None`을 돌려준다. 사이클이 여럿이면 어느 것을 돌려줘도 된다.

<details><summary>힌트</summary>

한 스레드에서 나가는 화살표는 하나뿐이다. 지금 따라가는 경로에 이미 있는 스레드를 다시 만나면 사이클이다.

</details>"""),
    ("todo", """def find_cycle(waits_for):
    ...""", """def find_cycle(waits_for):
    finished = set()
    for start in waits_for:
        path, t = [], start
        while t is not None and t not in finished and t not in path:
            path.append(t)
            t = waits_for.get(t)
        if t is not None and t in path:
            return path[path.index(t):] + [t]
        finished.update(path)
    return None"""),
    ("run", """def same_cycle(c, members):
    return c is not None and c[0] == c[-1] and sorted(c[:-1]) == sorted(members)

assert same_cycle(find_cycle({"T1": "T2", "T2": "T3", "T3": "T1", "T4": "T1"}), ["T1", "T2", "T3"])
assert same_cycle(find_cycle({"T4": "T1", "T1": "T2", "T2": "T1"}), ["T1", "T2"])
assert find_cycle({"T1": "T2", "T2": None, "T3": "T1"}) is None
assert find_cycle({"T1": None}) is None
print('통과')"""),
    ("sol", """나가는 화살표가 하나뿐이므로 경로를 그대로 따라가면 된다. 이미 끝까지 확인한 스레드에 닿으면 그 뒤에는 사이클이 없다고 알고 멈춘다. 지금 경로 안의 스레드를 다시 만나면 그 지점부터가 사이클이다. T4처럼 사이클로 들어가는 꼬리는 결과에서 뺀다."""),
]
