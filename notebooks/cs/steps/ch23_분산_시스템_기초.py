CELLS = [
    ("md", """# 23장 실습 · 메시지, 시계, 복제, 다수결

실제 네트워크 없이 Python 모형으로 분산 시스템의 기본 성질을 확인한다. 난수에는 시드를 준다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다."""),
    ("run", """import heapq
from itertools import combinations
from random import Random
print(Random(23).randint(1, 10))"""),
    ("md", """## 1. 멱등 서버

`OrderServer.handle(req_id, item)`은 처음 보는 요청 번호면 주문 목록 `orders`에 `item`을 붙이고 `"주문 {번호}"` 문자열을 답으로 저장해 돌려준다(번호는 1부터). 이미 처리한 요청 번호면 아무것도 붙이지 않고 저장해 둔 답을 돌려준다.

<details><summary>힌트</summary>

요청 번호 → 답 딕셔너리를 둔다.

</details>"""),
    ("todo", """class OrderServer:
    def __init__(self):
        self.orders, self.answers = [], {}

    def handle(self, req_id, item):
        ...""", """class OrderServer:
    def __init__(self):
        self.orders, self.answers = [], {}

    def handle(self, req_id, item):
        if req_id not in self.answers:
            self.orders.append(item)
            self.answers[req_id] = f"주문 {len(self.orders)}"
        return self.answers[req_id]"""),
    ("run", """s = OrderServer()
assert s.handle("r1", "책") == "주문 1"
assert s.handle("r1", "책") == "주문 1"
assert s.handle("r2", "펜") == "주문 2" and s.orders == ["책", "펜"]
print('통과')"""),
    ("sol", """답장이 사라져 클라이언트가 같은 번호로 다시 보내도 주문은 하나만 생긴다. 여러 번 실행해도 한 번 실행한 것과 결과가 같다."""),
    ("md", """## 2. 지연 시뮬레이터

`simulate(sends, seed)`는 `(보낸 시각, 보낸 쪽, 받는 쪽, 내용)` 목록을 받아, 메시지마다 `rng.randint(1, 10)`으로 지연을 정하고(목록 순서대로 하나씩 뽑는다) 도착 시각 순으로 `(도착 시각, 내용)` 목록을 돌려준다. 도착 시각이 같으면 먼저 보낸(목록에서 앞선) 메시지가 먼저다.

<details><summary>힌트</summary>

`heapq`에 `(도착 시각, 목록 번호, 내용)`을 넣고 차례로 꺼낸다.

</details>"""),
    ("todo", """def simulate(sends, seed):
    ...""", """def simulate(sends, seed):
    rng = Random(seed)
    queue = []
    for seq, (t, src, dst, text) in enumerate(sends):
        heapq.heappush(queue, (t + rng.randint(1, 10), seq, text))
    return [(arrive, text) for arrive, seq, text in (heapq.heappop(queue) for _ in range(len(queue)))]"""),
    ("run", """sends = [(0, "A", "C", "a-1"), (1, "A", "C", "a-2"), (2, "B", "C", "b-1"), (3, "A", "C", "a-3")]
assert simulate(sends, 1) == [(3, 'a-1'), (4, 'b-1'), (8, 'a-3'), (11, 'a-2')]
assert simulate(sends, 3) == [(4, 'a-1'), (6, 'a-3'), (11, 'a-2'), (11, 'b-1')]
print('통과')"""),
    ("sol", """시드가 같으면 지연도 같아서 결과가 매번 같다. 시드 1에서는 a-3이 a-2보다 먼저 도착해 보낸 순서가 뒤바뀌었다."""),
    ("md", """## 3. 램포트 시계

`lamport(program)`은 프로세스 이름 → 사건 목록 딕셔너리를 받아 사건 이름 → 시계 값 딕셔너리를 돌려준다. 사건은 `(이름, "local")`, `(이름, "send", 메시지, 받는 쪽)`, `(이름, "recv", 메시지)`다. 받기는 그 메시지를 보낸 사건을 처리한 뒤에만 처리할 수 있다. 받을 때 시계는 `max(지금, 붙은 값) + 1`이다.

<details><summary>힌트</summary>

프로세스마다 다음에 처리할 위치를 두고, 아무도 진행하지 못할 때까지 프로세스를 돌며 처리할 수 있는 사건을 처리한다.

</details>"""),
    ("todo", """def lamport(program):
    ...""", """def lamport(program):
    clock = {p: 0 for p in program}
    pos = {p: 0 for p in program}
    stamp, sent = {}, {}
    progress = True
    while progress:
        progress = False
        for p in sorted(program):
            while pos[p] < len(program[p]):
                name, kind, *rest = program[p][pos[p]]
                if kind == "recv":
                    if rest[0] not in sent:
                        break
                    clock[p] = max(clock[p], sent[rest[0]]) + 1
                else:
                    clock[p] += 1
                    if kind == "send":
                        sent[rest[0]] = clock[p]
                stamp[name] = clock[p]
                pos[p] += 1
                progress = True
    return stamp"""),
    ("run", """PROGRAM = {
    "A": [("a1", "local"), ("a2", "send", "m1", "B"), ("a3", "local"), ("a4", "recv", "m3")],
    "B": [("b1", "recv", "m1"), ("b2", "send", "m2", "C")],
    "C": [("c1", "local"), ("c2", "local"), ("c3", "local"), ("c4", "local"),
          ("c5", "recv", "m2"), ("c6", "send", "m3", "A")],
}
st = lamport(PROGRAM)
assert [st[e] for e in ("a1", "a2", "a3", "a4", "b1", "b2", "c4", "c5", "c6")] == [1, 2, 3, 7, 3, 4, 4, 5, 6]
assert lamport({"P": [("p1", "recv", "x")], "Q": [("q1", "send", "x", "P")]}) == {"q1": 1, "p1": 2}
print('통과')"""),
    ("sol", """두 번째 점검처럼 받기가 목록의 앞에 있어도, 보내기를 먼저 처리한 뒤에 받는다. 그래서 받기의 값은 늘 보내기보다 크다."""),
    ("md", """## 4. 동시적 사건 찾기

`concurrent_pairs(program, stamp)`는 서로 선행 관계가 없는(어느 쪽에서도 다른 쪽으로 길이 없는) 사건 쌍 가운데 시계 값이 같은 쌍을 `(작은 이름, 큰 이름)`으로 정렬해 돌려준다. 아래의 `reach`는 사건에서 갈 수 있는 사건 집합을 준다.

<details><summary>힌트</summary>

이름 쌍을 `combinations(sorted(stamp), 2)`로 만들고, 서로 갈 수 없고 값이 같은 쌍만 남긴다.

</details>"""),
    ("run", """def reach_table(program):
    edges, send_of = {}, {}
    for evs in program.values():
        for i, (name, kind, *rest) in enumerate(evs):
            edges.setdefault(name, set())
            if i + 1 < len(evs):
                edges[name].add(evs[i + 1][0])
            if kind == "send":
                send_of[rest[0]] = name
    for evs in program.values():
        for name, kind, *rest in evs:
            if kind == "recv":
                edges[send_of[rest[0]]].add(name)
    def reach(x):
        seen, stack = set(), [x]
        while stack:
            for y in edges[stack.pop()]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        return seen
    return {x: reach(x) for x in edges}"""),
    ("todo", """def concurrent_pairs(program, stamp):
    ...""", """def concurrent_pairs(program, stamp):
    hb = reach_table(program)
    return [(x, y) for x, y in combinations(sorted(stamp), 2)
            if y not in hb[x] and x not in hb[y] and stamp[x] == stamp[y]]"""),
    ("run", """assert concurrent_pairs(PROGRAM, st) == [('a1', 'c1'), ('a2', 'c2'), ('a3', 'b1'), ('a3', 'c3'), ('b1', 'c3'), ('b2', 'c4')]
print('통과')"""),
    ("sol", """값이 같은 두 사건은 반드시 동시적이다. a → b이면 값이 커지기 때문이다. 하지만 값이 다른 동시적 사건(a3과 c4)도 있으므로 값만으로 모든 동시적 쌍을 찾을 수는 없다."""),
    ("md", """## 5. 다수결 읽기

복제본 목록 `replicas`의 원소는 `(버전, 값)`이다. `quorum_read(replicas, ids)`는 번호 목록 `ids`의 복제본만 읽어 버전이 가장 큰 값을 돌려준다. `safe(n, r, w)`는 크기 r인 모든 읽기 집합과 크기 w인 모든 쓰기 집합이 겹치면 `True`다.

<details><summary>힌트</summary>

튜플은 첫 원소부터 비교하므로 `max`가 버전이 큰 쪽을 고른다.

</details>"""),
    ("todo", """def quorum_read(replicas, ids):
    ...

def safe(n, r, w):
    ...""", """def quorum_read(replicas, ids):
    return max(replicas[i] for i in ids)[1]

def safe(n, r, w):
    nodes = range(n)
    return all(set(a) & set(b) for a in combinations(nodes, r) for b in combinations(nodes, w))"""),
    ("run", """reps = [(2, "new"), (2, "new"), (1, "old")]
assert quorum_read(reps, [2]) == "old" and quorum_read(reps, [1, 2]) == "new"
assert [safe(3, r, 2) for r in (1, 2, 3)] == [False, True, True]
assert all(safe(5, r, w) == (r + w > 5) for r in range(1, 6) for w in range(1, 6))
print('통과')"""),
    ("sol", """모든 조합을 확인한 결과가 R + W > N과 칸마다 같다. 읽기와 쓰기의 크기 합이 전체보다 크면 반드시 겹친다."""),
    ("md", """## 6. 견디는 고장 수

`tolerated(n)`은 서버 n대가 과반수 동의로 결정할 때 몇 대의 고장까지 견디는지 돌려준다.

<details><summary>힌트</summary>

과반수는 `n // 2 + 1`이다.

</details>"""),
    ("todo", """def tolerated(n):
    ...""", """def tolerated(n):
    return n - (n // 2 + 1)"""),
    ("run", """assert [tolerated(n) for n in (1, 2, 3, 4, 5, 6, 7)] == [0, 0, 1, 1, 2, 2, 3]
print('통과')"""),
    ("sol", """짝수 대로 늘려도 견디는 수가 늘지 않는다. 4대와 3대, 6대와 5대가 같다."""),
    ("md", """## 7. 분할 중의 쓰기

`partition_write(policy, groups, n)`은 분할된 무리 목록 `groups`(집합의 목록)에 대해, 무리마다 쓰기를 받으면 `"성공"`, 거부하면 `"거부"`를 차례로 담은 목록을 돌려준다. `policy`가 `"다수결"`이면 과반수보다 작은 무리는 거부하고, `"어디서나"`면 모두 받는다.

<details><summary>힌트</summary>

무리 크기가 `n // 2 + 1` 이상이면 과반수다.

</details>"""),
    ("todo", """def partition_write(policy, groups, n):
    ...""", """def partition_write(policy, groups, n):
    return ["성공" if policy == "어디서나" or len(g) >= n // 2 + 1 else "거부" for g in groups]"""),
    ("run", """assert partition_write("다수결", [{0, 1}, {2}], 3) == ["성공", "거부"]
assert partition_write("다수결", [{0, 1}, {2, 3}], 4) == ["거부", "거부"]
assert partition_write("어디서나", [{0}, {1}, {2}], 3) == ["성공", "성공", "성공"]
print('통과')"""),
    ("sol", """서버 4대가 2대씩 나뉘면 다수결 정책에서는 어느 쪽도 쓰지 못한다. 일관성을 지키는 대신 가용성을 잃는다. 홀수 대로 꾸리면 분할 뒤에도 한쪽은 과반수를 가질 수 있다."""),
]
