CELLS = [
    ("md", """# 12장 실습 · 스케줄러와 지표

12장의 스케줄러를 직접 만든다. 작업은 `(이름, 도착 시각, 실행 시간)` 튜플이고, 실행 기록은 `(이름, 시작, 끝)` 구간 목록이다. 시간 단위는 초다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 동점이면 도착 시각, 그다음 이름 순서로 정한다."""),
    ("run", """from collections import deque
import heapq

def add(seg, name, start, end):
    if seg and seg[-1][0] == name and seg[-1][2] == start:
        seg[-1] = (name, seg[-1][1], end)
    else:
        seg.append((name, start, end))

def gantt(seg):
    return "".join(name[0] * (end - start) for name, start, end in seg)

W = [("A", 0, 6), ("B", 1, 3), ("C", 2, 1), ("D", 3, 4)]
W1 = [("A", 0, 100), ("B", 0, 10), ("C", 0, 10)]
print("준비 완료")"""),
    ("md", """## 1. 작업 하나의 지표

`one(arrival, burst, first, done)`은 `(반환 시간, 대기 시간, 응답 시간)`을 돌려준다. `first`는 처음 실행된 시각, `done`은 끝난 시각이다.

<details><summary>힌트</summary>

반환 = 끝 − 도착, 대기 = 반환 − 실행 시간, 응답 = 처음 실행 − 도착.

</details>"""),
    ("todo", """def one(arrival, burst, first, done):
    ...""", """def one(arrival, burst, first, done):
    turnaround = done - arrival
    return turnaround, turnaround - burst, first - arrival"""),
    ("run", """assert one(0, 3, 0, 5) == (5, 2, 0)
assert one(1, 2, 1, 3) == (2, 0, 0)
assert one(2, 3, 5, 8) == (6, 3, 3)
print("통과")"""),
    ("sol", """세 지표는 모두 도착 시각을 기준으로 잰다. 0초부터 재면 늦게 온 작업이 억울하게 손해를 본다."""),
    ("md", """## 2. 평균 지표

`averages(jobs, seg)`는 작업마다 1번의 `one`을 구해 `(평균 반환, 평균 대기, 평균 응답)`을 돌려준다. 작업 하나가 구간 여러 개로 나뉠 수 있다.

<details><summary>힌트</summary>

그 작업의 구간 중 가장 이른 시작이 `first`, 가장 늦은 끝이 `done`이다.

</details>"""),
    ("todo", """def averages(jobs, seg):
    ...""", """def averages(jobs, seg):
    rows = []
    for name, arrival, burst in jobs:
        mine = [s for s in seg if s[0] == name]
        rows.append(one(arrival, burst, min(s[1] for s in mine), max(s[2] for s in mine)))
    return tuple(sum(r[i] for r in rows) / len(rows) for i in range(3))"""),
    ("run", """jobs = [("A", 0, 3), ("B", 1, 2)]
assert averages(jobs, [("A", 0, 1), ("B", 1, 3), ("A", 3, 5)]) == (3.5, 1.0, 0.0)
assert averages(W1, [("A", 0, 100), ("B", 100, 110), ("C", 110, 120)]) == (110.0, 70.0, 70.0)
print("통과")"""),
    ("sol", """100초 작업이 앞에 서면 평균 반환 시간이 110초가 된다. 호위 효과다."""),
    ("md", """## 3. FCFS와 SJF

`fcfs(jobs)`는 도착 순서대로, `sjf(jobs)`는 지금 도착한 작업 중 실행 시간이 가장 짧은 것부터 끝까지 실행한 구간 목록을 돌려준다. 준비된 작업이 없으면 다음 도착 시각으로 건너뛴다.

<details><summary>힌트</summary>

`sorted(jobs, key=lambda j: (j[1], j[0]))`로 도착 순서를 만든다. SJF는 `min(ready, key=lambda j: (j[2], j[1], j[0]))`로 고른다.

</details>"""),
    ("todo", """def fcfs(jobs):
    ...

def sjf(jobs):
    ...""", """def fcfs(jobs):
    t, seg = 0, []
    for name, arrival, burst in sorted(jobs, key=lambda j: (j[1], j[0])):
        t = max(t, arrival)
        add(seg, name, t, t + burst)
        t += burst
    return seg

def sjf(jobs):
    left = sorted(jobs, key=lambda j: (j[1], j[0]))
    t, seg = 0, []
    while left:
        ready = [j for j in left if j[1] <= t]
        if not ready:
            t = left[0][1]
            continue
        j = min(ready, key=lambda j: (j[2], j[1], j[0]))
        add(seg, j[0], t, t + j[2])
        t += j[2]
        left.remove(j)
    return seg"""),
    ("run", """assert gantt(fcfs(W)) == "AAAAAABBBCDDDD"
assert gantt(sjf(W)) == "AAAAAACBBBDDDD"
assert averages(W1, sjf(W1))[0] == 50
assert fcfs([("A", 5, 2)]) == [("A", 5, 7)]
print("통과")"""),
    ("sol", """SJF는 6초에 준비된 B, C, D 중 가장 짧은 C를 고른다. 비선점이므로 0초에 시작한 A는 끝까지 실행된다."""),
    ("md", """## 4. 라운드 로빈

`rr(jobs, q)`는 시간 할당량 `q`의 라운드 로빈 구간 목록을 돌려준다. 할당량을 다 쓴 작업과 그사이에 도착한 작업이 있으면 새로 도착한 작업을 먼저 줄에 넣는다.

<details><summary>힌트</summary>

`deque`를 줄로 쓴다. 한 번 실행할 때마다 `min(q, 남은 시간)`만큼 실행하고, 그 뒤 도착한 작업을 먼저 넣은 다음 남은 시간이 있으면 자기를 줄 끝에 넣는다.

</details>"""),
    ("todo", """def rr(jobs, q):
    ...""", """def rr(jobs, q):
    order = sorted(jobs, key=lambda j: (j[1], j[0]))
    remaining = {name: burst for name, _, burst in jobs}
    queue, t, seg, i = deque(), 0, [], 0
    while i < len(order) or queue:
        while i < len(order) and order[i][1] <= t:
            queue.append(order[i][0])
            i += 1
        if not queue:
            t = order[i][1]
            continue
        n = queue.popleft()
        run = min(q, remaining[n])
        add(seg, n, t, t + run)
        t += run
        remaining[n] -= run
        while i < len(order) and order[i][1] <= t:
            queue.append(order[i][0])
            i += 1
        if remaining[n] > 0:
            queue.append(n)
    return seg"""),
    ("run", """assert gantt(rr(W, 2)) == "AABBCAADDBAADD"
assert gantt(rr(W, 1)) == "ABACBDABDADADA"
assert gantt(rr(W, 6)) == gantt(fcfs(W))
W3 = [("A", 0, 5), ("B", 0, 5), ("C", 0, 5)]
assert averages(W3, rr(W3, 1)) == (14.0, 9.0, 1.0)
print("통과")"""),
    ("sol", """할당량이 가장 긴 실행 시간 이상이면 FCFS와 같다. 할당량을 줄이면 응답 시간은 짧아지지만 바뀌는 횟수가 늘어난다."""),
    ("md", """## 5. 우선순위 순서(힙)

`priority_order(jobs)`는 작업 `(이름, 도착, 실행 시간, 우선순위)`를 **비선점** 우선순위로 실행했을 때 끝나는 순서대로 이름 리스트를 돌려준다. 숫자가 작을수록 먼저이고, 같으면 도착 시각, 그다음 이름 순서다. `heapq`를 쓴다.

<details><summary>힌트</summary>

시각 `t`까지 도착한 작업을 `(우선순위, 도착, 이름, 실행 시간)`으로 힙에 넣고, 하나를 꺼내 끝까지 실행한다. 힙이 비었으면 다음 도착 시각으로 건너뛴다.

</details>"""),
    ("todo", """def priority_order(jobs):
    ...""", """def priority_order(jobs):
    arrivals = sorted(jobs, key=lambda j: (j[1], j[0]))
    heap, t, i, done = [], 0, 0, []
    while i < len(arrivals) or heap:
        while i < len(arrivals) and arrivals[i][1] <= t:
            n, a, b, p = arrivals[i]
            heapq.heappush(heap, (p, a, n, b))
            i += 1
        if not heap:
            t = arrivals[i][1]
            continue
        p, a, n, b = heapq.heappop(heap)
        t += b
        done.append(n)
    return done"""),
    ("run", """J = [("X", 0, 4, 3), ("Y", 1, 2, 1), ("Z", 2, 1, 1), ("V", 3, 1, 2)]
assert priority_order(J) == ["X", "Y", "Z", "V"]
assert priority_order([("P", 0, 1, 5), ("Q", 0, 1, 1)]) == ["Q", "P"]
assert priority_order([("P", 0, 1, 1), ("Q", 5, 1, 0)]) == ["P", "Q"]
print("통과")"""),
    ("sol", """X는 0초에 혼자 있어 먼저 시작하고, 비선점이라 끝까지 간다. 4초에 Y, Z(우선순위 1)와 V(2)가 기다린다. Y와 Z는 우선순위가 같으므로 먼저 도착한 Y가 앞선다."""),
    ("md", """## 6. 어느 방식이 나은가

`best(jobs, policies, index)`는 `{이름: 스케줄러 함수}` 사전 `policies`의 각 함수로 `jobs`를 실행하고, `averages`의 `index`번째 값(0 반환, 2 응답)이 가장 작은 방식의 이름을 돌려준다. 같으면 사전에 먼저 나온 이름이다.

<details><summary>힌트</summary>

`min(policies, key=...)`는 같은 값이면 먼저 나온 키를 돌려준다.

</details>"""),
    ("todo", """def best(jobs, policies, index):
    ...""", """def best(jobs, policies, index):
    return min(policies, key=lambda name: averages(jobs, policies[name](jobs))[index])"""),
    ("run", """P = {"FCFS": fcfs, "SJF": sjf, "RR q=2": lambda j: rr(j, 2)}
assert best(W, P, 0) == "SJF"
assert best(W, P, 2) == "RR q=2"
assert best(W1, P, 0) == "SJF"
print("통과")"""),
    ("sol", """미리 아는 것이 필요한 SJF는 반환 시간에서, 라운드 로빈은 응답 시간에서 앞선다. 어느 지표를 고르느냐에 따라 답이 달라진다."""),
]
