---
title: CPU 스케줄링
description: FCFS, SJF, STCF, 라운드 로빈, 우선순위 스케줄러를 시뮬레이터로 만들고, 같은 작업 묶음에서 반환 시간·대기 시간·응답 시간을 비교한다.
chapter: 12
order: 12
minutes:
  read: 50
  practice: 60
prerequisites: [9, 10]
objectives:
  - text: "반환 시간, 대기 시간, 응답 시간을 간트 차트에서 계산한다"
    check: quiz
  - text: "FCFS·SJF·STCF가 작업 순서를 정하는 규칙과 호위 효과를 설명한다"
    check: quiz
  - text: "라운드 로빈의 시간 할당량이 응답 시간과 반환 시간에 주는 영향을 설명한다"
    check: quiz
  - text: "우선순위 스케줄링을 힙으로 구현하고 기아와 그 대책을 설명한다"
    check: quiz
  - text: "실습 노트북 12를 끝낸다"
    check: notebook
---

마트 계산대에 줄이 하나 있다. 맨 앞 손님의 카트에는 물건이 100개, 그 뒤 두 손님은 10개씩이다. **세 손님이 줄에 선 때부터 계산을 마칠 때까지 평균 몇 분이 걸릴까? 순서를 바꾸면 평균이 줄어들까?** 물건 하나에 1분이라고 치고 답을 적어 보자. 운영체제도 매 순간 같은 질문에 답한다. [10장](/cs/ch10/)에서 준비 상태의 프로세스는 CPU 배정을 기다린다고 했다. [9장](/cs/ch09/)에서는 타이머 인터럽트가 실행 중인 프로세스에게서 CPU를 빼앗을 수 있다고 했다. 이 장에서는 준비된 작업 중 **누구를 먼저, 얼마나 오래** 실행할지 정하는 규칙을 다룬다. 같은 작업이라도 규칙에 따라 사용자가 느끼는 속도가 크게 달라진다. 규칙마다 작은 시뮬레이터를 만들어 같은 작업 묶음에 돌리고 지표로 비교한다. 우선순위 큐는 [dsa 11장](/dsa/ch11/)의 힙을 Python 표준 라이브러리 `heapq`로 쓴다. 읽기 50분, 실습 60분을 잡는다.

![같은 작업 넷(A 0초 도착 6초, B 1초 도착 3초, C 2초 도착 1초, D 3초 도착 4초)을 FCFS, SJF, STCF, 라운드 로빈(시간 할당량 2)으로 실행한 간트 차트 네 줄. 가로축은 0초에서 14초이고, 오른쪽에 평균 반환 시간과 평균 응답 시간이 적혀 있다](/figures/cs/ch12_gantt.svg)

**그림 설명.** 12-7절의 작업 묶음을 네 스케줄러로 실행한 간트 차트다. 가로축은 시간(초)이고 0초부터 14초까지다. 칸 하나가 1초이고, 칸의 글자는 그 1초 동안 CPU를 쓴 작업이다. FCFS는 A가 6초를 다 쓴 뒤 B, C, D 순서다. SJF는 6초에 C를 먼저 고른다. STCF는 남은 시간이 더 짧은 작업이 도착하면 실행 중인 작업을 멈추고 그 작업을 실행한다(1초에 A → B, 2초에 B → C). 라운드 로빈은 2초마다 다음 작업으로 넘어간다. 오른쪽 숫자는 평균 반환 시간과 평균 응답 시간(초)이다. 평균 반환 시간은 STCF가 6.25로 가장 짧고, 평균 응답 시간도 STCF가 0.50으로 가장 짧다. 라운드 로빈은 응답 시간 1.75로 FCFS의 4.75보다 짧지만 반환 시간 8.75는 네 방식 중 가장 길다.

## 12-1. 이 장의 목표

12-2절에서 지표와 간트 차트를 정한다. 12-3~6절에서 스케줄러를 하나씩 만들고, 12-7절에서 한 작업 묶음으로 비교한다. 시뮬레이터는 한 장 안에서 이어 쓰므로 절 순서대로 실행한다.

| 목표 | 완료 기준 |
|---|---|
| 반환 시간, 대기 시간, 응답 시간을 간트 차트에서 계산한다 | 간트 차트 한 줄을 보고 작업마다 세 값을 손으로 구한다 |
| FCFS·SJF·STCF가 작업 순서를 정하는 규칙과 호위 효과를 설명한다 | 100초·10초·10초 작업에서 FCFS 110초와 SJF 50초가 나오는 이유를 말한다 |
| 라운드 로빈의 시간 할당량이 응답 시간과 반환 시간에 주는 영향을 설명한다 | 시간 할당량을 바꾼 표를 읽고 장단점을 말한다 |
| 우선순위 스케줄링을 힙으로 구현하고 기아와 그 대책을 설명한다 | 낮은 우선순위 작업이 언제 끝나는지 예측한다 |
| 실습 노트북 12를 끝낸다 | 모든 점검 셀이 `통과`를 출력한다 |

## 12-2. 무엇을 잴까: 반환, 대기, 응답

준비된 것 중 무엇을 언제 실행할지 정하는 일을 **스케줄링**(scheduling)이라 하고, 그 일을 하는 운영체제의 부분을 **스케줄러**(scheduler)라고 한다. 이 장에서는 CPU에서 실행할 일 하나를 **작업**(job)이라고 부르고, 세 값으로 적는다. 이름, 준비 상태가 된 시각인 도착 시각, CPU를 써야 하는 총시간인 실행 시간이다. 입출력은 없다고 가정한다. 시간 단위는 초로 둔다.

스케줄러가 좋은지 재는 지표는 셋이다.

| 지표 | 정의 | 사용자가 느끼는 것 |
|---|---|---|
| **반환 시간**(turnaround time) | 끝난 시각 − 도착 시각 | 맡긴 일이 끝나기까지 걸린 시간 |
| **대기 시간**(waiting time) | 반환 시간 − 실행 시간 | 준비 상태로 줄 서 있던 시간의 합 |
| **응답 시간**(response time) | 처음 실행된 시각 − 도착 시각 | 키를 누르고 처음 반응이 오기까지의 시간 |

대기 시간은 [10장](/cs/ch10/)의 대기(blocked) 상태에 있던 시간이 아니라 준비 상태에서 CPU를 기다린 시간이다.

반환 시간과 응답 시간의 정의는 OSTEP 교재를 따랐다. 대기 시간은 반환 시간에서 실제로 CPU를 쓴 시간을 뺀 나머지다. 실행 기록은 `(이름, 시작, 끝)` 구간 목록으로 두고, 지표를 계산하는 함수를 먼저 만든다. 시간 칸마다 실행한 작업의 이름을 한 글자씩 늘어놓은 그림을 **간트 차트**(Gantt chart)라고 한다. `gantt`는 그것을 글자로 찍는다.

```python
def add(seg, name, start, end):
    if seg and seg[-1][0] == name and seg[-1][2] == start:
        seg[-1] = (name, seg[-1][1], end)
    else:
        seg.append((name, start, end))

def metrics(jobs, seg):
    table = {}
    for name, arrival, burst in jobs:
        mine = [s for s in seg if s[0] == name]
        first = min(s[1] for s in mine)
        done = max(s[2] for s in mine)
        table[name] = (done - arrival, done - arrival - burst, first - arrival)
    return table

def report(jobs, seg):
    table = metrics(jobs, seg)
    n = len(table)
    avg = [sum(v[i] for v in table.values()) / n for i in range(3)]
    return f"반환 {avg[0]:.2f} 대기 {avg[1]:.2f} 응답 {avg[2]:.2f}"

def gantt(seg):
    return "".join(name[0] * (end - start) for name, start, end in seg)

jobs = [("A", 0, 3), ("B", 1, 2)]
seg = [("A", 0, 1), ("B", 1, 3), ("A", 3, 5)]
print(gantt(seg))
print(metrics(jobs, seg))
print(report(jobs, seg))
```

A는 0초에 와서 3초가 필요하고, B는 1초에 와서 2초가 필요하다. 실행 기록에서 A는 1초 실행한 뒤 B에게 CPU를 넘기고 3초에 다시 실행해 5초에 끝난다. A의 세 값을 먼저 손으로 구해 보자.

```output
ABBAA
{'A': (5, 2, 0), 'B': (2, 0, 0)}
반환 3.50 대기 1.00 응답 0.00
```

A는 5초에 끝났으므로 반환 시간이 5−0=5초다. 실행 시간 3초를 빼면 대기 시간은 2초이고, 0초에 바로 실행됐으므로 응답 시간은 0초다. B는 도착한 1초에 바로 실행돼 3초에 끝났으므로 반환 2초, 대기 0초, 응답 0초다. 평균 반환 시간은 (5+2)/2=3.5초다.

::quiz{id="ch12-i01"}

## 12-3. FCFS: 먼저 온 작업부터

가장 단순한 규칙은 도착한 순서대로 끝까지 실행하는 것이다. 이것을 **FCFS**(first come, first served)라고 한다. 처음 질문의 계산대가 FCFS다. 도착 시각이 같으면 이름 순서로 줄을 세운다.

```python
def fcfs(jobs):
    t, seg = 0, []
    for name, arrival, burst in sorted(jobs, key=lambda j: (j[1], j[0])):
        t = max(t, arrival)
        add(seg, name, t, t + burst)
        t += burst
    return seg

W1 = [("A", 0, 100), ("B", 0, 10), ("C", 0, 10)]
s = fcfs(W1)
print(s)
print(report(W1, s))
```

```output
[('A', 0, 100), ('B', 100, 110), ('C', 110, 120)]
반환 110.00 대기 70.00 응답 70.00
```

A는 100초, B는 110초, C는 120초에 끝나므로 평균 반환 시간은 (100+110+120)/3=110초다. B와 C는 10초면 끝날 일인데 100초를 먼저 기다렸다. 짧은 작업들이 긴 작업 하나 뒤에 줄줄이 묶이는 이 현상을 **호위 효과**(convoy effect)라고 한다. FCFS는 구현이 쉽고 공평해 보이지만, 긴 작업이 앞에 서면 모두가 느려진다.

::quiz{id="ch12-i02"}

## 12-4. SJF와 STCF: 짧은 작업부터

호위 효과를 피하려면 짧은 작업을 먼저 실행하면 된다. 도착한 작업 중 실행 시간이 가장 짧은 것을 골라 끝까지 실행하는 규칙을 **SJF**(shortest job first)라고 한다. 한번 시작한 작업을 중간에 멈추지 않으므로 **비선점**(non-preemptive) 스케줄러다.

```python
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
    return seg

s = sjf(W1)
print(s)
print(report(W1, s))
```

```output
[('B', 0, 10), ('C', 10, 20), ('A', 20, 120)]
반환 50.00 대기 10.00 응답 10.00
```

같은 세 작업인데 평균 반환 시간이 110초에서 50초로 줄었다. B와 C가 각각 10초, 20초에 끝나고 A는 120초에 끝난다. A 혼자 20초를 더 기다리는 대신 B와 C가 100초씩 덜 기다렸다. 이제 B와 C가 A보다 10초 늦게 도착한다고 해 보자.

```python
W1b = [("A", 0, 100), ("B", 10, 10), ("C", 10, 10)]
print("SJF ", sjf(W1b), report(W1b, sjf(W1b)))
```

```output
SJF  [('A', 0, 100), ('B', 100, 110), ('C', 110, 120)] 반환 103.33 대기 63.33 응답 63.33
```

0초에는 A밖에 없으므로 SJF는 A를 시작한다. 비선점이라 10초에 짧은 작업이 와도 A를 멈추지 못한다. 호위 효과가 다시 생겼다. 짧은 작업이 오면 실행 중인 작업을 멈추고 남은 시간이 가장 짧은 작업으로 바꾸는 규칙이 **STCF**(shortest time-to-completion first)다. 실행 중인 작업에게서 CPU를 빼앗을 수 있으므로 [9장](/cs/ch09/)의 선점을 쓴다. 모형은 1초마다 남은 시간이 가장 짧은 작업을 다시 고른다.

```python
def stcf(jobs):
    remaining = {name: burst for name, _, burst in jobs}
    t, seg = 0, []
    while any(remaining.values()):
        ready = [(remaining[n], a, n) for n, a, _ in jobs if a <= t and remaining[n] > 0]
        if ready:
            _, _, n = min(ready)
            add(seg, n, t, t + 1)
            remaining[n] -= 1
        t += 1
    return seg

print("STCF", stcf(W1b), report(W1b, stcf(W1b)))
```

```output
STCF [('A', 0, 10), ('B', 10, 20), ('C', 20, 30), ('A', 30, 120)] 반환 50.00 대기 10.00 응답 3.33
```

10초에 A를 멈추고 B와 C를 먼저 끝냈다. 평균 반환 시간이 103.33초에서 50초로 돌아왔다. 이 숫자들은 OSTEP 교재의 같은 예와 같다.

문제는 SJF와 STCF가 작업의 실행 시간을 **미리 안다**고 가정한다는 점이다. OSTEP은 이 가정을 가장 비현실적인 가정으로 꼽는다. 실행 시간을 미리 알려면 스케줄러가 미래를 알아야 하기 때문이다. 그래도 두 규칙은 반환 시간을 가장 줄이는 방향이 "짧은 일 먼저"라는 것을 알려 주는 기준점이다.

::quiz{id="ch12-i03"}

::quiz{id="ch12-i04"}

## 12-5. 라운드 로빈: 돌아가며 조금씩

터미널에서 키를 눌렀는데 3초 뒤에 글자가 나온다면 반환 시간이 아무리 짧아도 쓸 수 없다. 대화형 프로그램에는 응답 시간이 중요하다. **라운드 로빈**(round robin)은 준비된 작업들을 줄에 세우고, 맨 앞 작업을 정해진 시간만큼만 실행한 뒤 줄 끝으로 보낸다. 이 정해진 시간을 **시간 할당량**(time slice)이라고 한다. OSTEP은 시간 할당량이 타이머 인터럽트 주기의 배수여야 한다고 적는다. 타이머 인터럽트가 와야 운영체제가 CPU를 되찾기 때문이다.

모형에는 규칙 하나를 정해 둔다. 할당량을 다 쓴 작업과 그사이에 도착한 작업이 있으면, **새로 도착한 작업을 먼저** 줄에 넣고 다 쓴 작업을 그 뒤에 넣는다.

```python
from collections import deque

def rr(jobs, q):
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
    return seg

W3 = [("A", 0, 5), ("B", 0, 5), ("C", 0, 5)]
print("SJF   ", gantt(sjf(W3)), report(W3, sjf(W3)))
print("RR q=1", gantt(rr(W3, 1)), report(W3, rr(W3, 1)))
```

실행 시간이 5초로 같은 세 작업이다. 라운드 로빈의 평균 응답 시간은 몇 초일까?

```output
SJF    AAAAABBBBBCCCCC 반환 10.00 대기 5.00 응답 5.00
RR q=1 ABCABCABCABCABC 반환 14.00 대기 9.00 응답 1.00
```

라운드 로빈에서 A, B, C는 0초, 1초, 2초에 처음 실행되므로 평균 응답 시간이 (0+1+2)/3=1초다. SJF는 (0+5+10)/3=5초다. 대신 반환 시간은 라운드 로빈이 14초로 SJF의 10초보다 길다. 세 작업이 모두 끝 무렵까지 조금씩 남아 있기 때문이다. OSTEP의 정리대로, 공평하게 돌아가는 규칙은 응답 시간을 얻고 반환 시간을 내주며, 짧은 일을 끝까지 먼저 하는 규칙은 반환 시간을 얻고 응답 시간을 내주기 쉽다.

시간 할당량은 얼마로 할까? 12-7절의 작업 묶음 `W`로 할당량을 바꿔 보자. 마지막 열의 "바뀜"은 실행 중인 작업이 다른 작업으로 바뀐 횟수다.

```python
W = [("A", 0, 6), ("B", 1, 3), ("C", 2, 1), ("D", 3, 4)]
for q in [1, 2, 3, 4, 6]:
    s = rr(W, q)
    print(f"q={q}", gantt(s), report(W, s), "바뀜", len(s) - 1)
```

```output
q=1 ABACBDABDADADA 반환 8.25 대기 4.75 응답 0.75 바뀜 13
q=2 AABBCAADDBAADD 반환 8.75 대기 5.25 응답 1.75 바뀜 7
q=3 AAABBBCDDDAAAD 반환 8.50 대기 5.00 응답 2.50 바뀜 5
q=4 AAAABBBCDDDDAA 반환 8.75 대기 5.25 응답 3.25 바뀜 4
q=6 AAAAAABBBCDDDD 반환 8.25 대기 4.75 응답 4.75 바뀜 3
```

할당량이 작을수록 응답 시간이 짧아지고 바뀜 횟수가 늘어난다. 할당량이 가장 긴 작업의 실행 시간(6초) 이상이면 아무도 중간에 멈추지 않으므로 FCFS와 같아진다. 이 모형은 작업을 바꾸는 데 시간이 들지 않는다고 가정했다. 실제로는 바꿀 때마다 [9장](/cs/ch09/)의 문맥 교환이 일어나 레지스터를 저장하고 되살리는 비용이 든다. OSTEP은 할당량 10ms에 바꾸는 비용이 1ms면 시간의 약 10%를 바꾸는 데 쓴다고 계산한다. 할당량을 100ms로 늘리면 1% 아래로 줄어든다. 그래서 할당량은 응답 시간과 바꾸는 비용 사이의 절충이다.

::quiz{id="ch12-i05"}

::quiz{id="ch12-i06"}

## 12-6. 우선순위 스케줄링과 기아

작업마다 중요도가 다를 때는 **우선순위**(priority)를 붙인다. 이 모형은 숫자가 작을수록 먼저 실행하고, 1초마다 가장 높은 우선순위의 작업을 다시 고른다. 매번 가장 작은 값을 꺼내야 하므로 [dsa 11장](/dsa/ch11/)의 최소 힙이 알맞다. Python `heapq` 문서는 `heap[0]`이 늘 가장 작은 항목이라고 적는다. 항목은 `(우선순위, 도착 시각, 이름)` 튜플로 넣는다. 우선순위가 같으면 튜플의 다음 값인 도착 시각이 순서를 정한다. `heapq` 문서는 우선순위가 같을 때 넣은 순서를 지키려고 둘째 값에 넣은 순번을 둔다. 같은 문서는 순번이 서로 다르므로 튜플 비교가 작업끼리 직접 비교하는 일이 없다고 적는다. 이 모형은 그 자리에 도착 시각을 두어 먼저 온 작업이 앞서게 했다. 도착 시각까지 같으면 셋째 값인 이름 문자열을 비교한다.

```python
import heapq

def priority(jobs, boost=None):
    remaining = {n: b for n, _, b, _ in jobs}
    arrivals = sorted(jobs, key=lambda j: (j[1], j[0]))
    heap, t, seg, i = [], 0, [], 0
    while i < len(arrivals) or heap:
        while i < len(arrivals) and arrivals[i][1] <= t:
            n, a, _, p = arrivals[i]
            heapq.heappush(heap, (p, a, n))
            i += 1
        if boost and t > 0 and t % boost == 0:
            heap = [(0, a, n) for _, a, n in heap]
            heapq.heapify(heap)
        if not heap:
            t = arrivals[i][1]
            continue
        p, a, n = heapq.heappop(heap)
        add(seg, n, t, t + 1)
        t += 1
        remaining[n] -= 1
        if remaining[n] > 0:
            heapq.heappush(heap, (p, a, n))
    return seg

JOBS = [("L", 0, 3, 5)] + [(f"H{k}", 2 * k, 2, 1) for k in range(6)]
print(JOBS[:3])
s = priority(JOBS)
print(gantt(s), [x for x in s if x[0] == "L"])
```

작업 L은 0초에 도착해 3초가 필요하고 우선순위는 5다. 우선순위 1인 작업 H0~H5가 2초마다 하나씩 와서 2초씩 실행한다. L은 언제 처음 실행될까?

```output
[('L', 0, 3, 5), ('H0', 0, 2, 1), ('H1', 2, 2, 1)]
HHHHHHHHHHHHLLL [('L', 12, 15)]
```

L은 0초에 왔는데 12초에야 처음 실행됐다. 높은 우선순위 작업이 끊이지 않는 동안 낮은 우선순위 작업은 한 번도 CPU를 받지 못했다. 이렇게 준비 상태인데도 계속 밀려 실행되지 못하는 것을 **기아**(starvation)라고 한다. 여기서는 H가 여섯 개로 끝나서 L이 12초에 실행됐지만, H가 계속 들어오면 L은 영원히 기다린다.

대책 하나는 일정 시간마다 기다리는 모든 작업의 우선순위를 맨 위로 올려 주는 것이다. OSTEP의 **다단계 피드백 큐**(multi-level feedback queue)는 "After some time period S, move all the jobs in the system to the topmost queue."라는 규칙으로 이 일을 한다. 이것을 **우선순위 올려 주기**(priority boost)라고 한다. 이 모형의 `boost=4`는 4초마다 줄에 있는 모든 작업의 우선순위를 0으로 바꾼다. OSTEP 규칙을 단순하게 줄인 것이다.

```python
s2 = priority(JOBS, boost=4)
print(gantt(s2), [x for x in s2 if x[0] == "L"])
```

```output
HHHHLLLHHHHHHHH [('L', 4, 7)]
```

4초에 L의 우선순위가 0이 되자 L이 도착 시각 순서로 맨 앞에 서서 4초부터 7초까지 실행됐다. 대신 그 사이 H 작업들이 3초 늦어졌다. 기아를 막으려면 높은 우선순위 작업의 몫을 조금 양보해야 한다.

::quiz{id="ch12-i07"}

::quiz{id="ch12-i08"}

## 12-7. 한 작업 묶음으로 비교하기

이제 12-5절의 `W`를 네 스케줄러로 실행해 한 표에 놓는다. 도입부의 간트 차트가 이 결과다.

```python
for name, f in [("FCFS", fcfs), ("SJF", sjf), ("STCF", stcf), ("RR q=2", lambda j: rr(j, 2))]:
    s = f(W)
    print(f"{name:<6}", gantt(s), report(W, s))
```

```output
FCFS   AAAAAABBBCDDDD 반환 8.25 대기 4.75 응답 4.75
SJF    AAAAAACBBBDDDD 반환 7.75 대기 4.25 응답 4.25
STCF   ABCBBDDDDAAAAA 반환 6.25 대기 2.75 응답 0.50
RR q=2 AABBCAADDBAADD 반환 8.75 대기 5.25 응답 1.75
```

| 스케줄러 | 고르는 기준 | 선점 | 평균 반환 | 평균 응답 | 미리 알아야 하는 것 |
|---|---|---|---:|---:|---|
| FCFS | 도착 순서 | 없다 | 8.25 | 4.75 | 없음 |
| SJF | 실행 시간이 짧은 것 | 없다 | 7.75 | 4.25 | 실행 시간 |
| STCF | 남은 시간이 짧은 것 | 있다 | 6.25 | 0.50 | 실행 시간 |
| 라운드 로빈(q=2) | 줄의 맨 앞, 2초씩 | 있다 | 8.75 | 1.75 | 없음 |

이 작업 묶음에서는 STCF가 두 지표 모두 가장 좋다. 하지만 STCF는 실행 시간을 미리 알아야 쓸 수 있다. 미리 아는 것 없이 쓸 수 있는 두 방식 중에서는 라운드 로빈의 응답 시간이 FCFS보다 3초 짧고, 반환 시간은 0.5초 길다. SJF는 6초에 C(1초)를 B(3초)보다 먼저 골랐다. 그래서 C의 반환 시간은 FCFS의 8초에서 5초로 줄었고, B는 8초에서 9초로 늘었다.

규칙은 이렇다. **반환 시간을 줄이려면 짧은 작업을 먼저, 응답 시간을 줄이려면 자주 돌아가며 실행한다.** 두 목표는 자주 부딪친다. 이 묶음에서 STCF가 둘 다 좋은 것은 짧은 B와 C가 늦게 도착해 도착하자마자 실행 중인 작업을 선점했기 때문이다. 12-6절에서 본 OSTEP의 다단계 피드백 큐는 실행 시간을 미리 모르는 채로 작업이 실행되는 모습을 지켜보고 그 행동에 따라 우선순위를 바꾼다. 이 장의 모형은 입출력이 없는 작업만 다뤘다. 입출력을 하는 작업은 [10장](/cs/ch10/)의 대기 상태로 가 있는 동안 CPU를 쓰지 않으므로 그사이 다른 작업을 실행할 수 있다.

::quiz{id="ch12-i09"}

## 12-8. 자주 나는 문제

| 증상 | 원인 | 해결 |
|---|---|---|
| 손으로 구한 반환 시간이 시뮬레이터와 다르다 | 끝난 시각에서 도착 시각을 빼지 않고 0에서부터 쟀다 | 반환 시간 = 끝난 시각 − 도착 시각 |
| 대기 시간이 음수가 나온다 | 반환 시간에서 실행 시간 대신 끝난 시각을 뺐다 | 대기 시간 = 반환 시간 − 실행 시간 |
| 라운드 로빈 간트 차트가 원고와 한 칸씩 다르다 | 할당량을 다 쓴 작업과 새로 도착한 작업 중 누구를 먼저 줄에 넣을지 다르게 정했다 | 이 장의 모형은 새로 도착한 작업을 먼저 넣는다. 규칙을 먼저 적고 계산한다 |
| `heapq`에서 `TypeError: '<' not supported` | 우선순위가 같은 항목끼리 비교할 수 없는 값(예: 사전)을 견줬다 | `(우선순위, 순번, 항목)`처럼 둘째 값으로 순서를 정한다 |
| 우선순위가 낮은 작업이 끝나지 않는다 | 기아다 | 우선순위 올려 주기처럼 기다린 작업을 올려 준다 |

## 12-9. 공식 문서와 참고 자료

- OSTEP, Scheduling: Introduction: <https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf>
- OSTEP, Scheduling: The Multi-Level Feedback Queue: <https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf>
- Python 3.12 문서, heapq: <https://docs.python.org/3.12/library/heapq.html>
- 실습 노트북: [문제](/notebooks/cs/문제/ch12_CPU_스케줄링.ipynb) · [해설](/notebooks/cs/해설/ch12_CPU_스케줄링.ipynb)
