CELLS = [
    ("md", """# 11장 실습 · 끼어들기를 모두 나열해 결과 집합 구하기

11-4·5절의 결정적 시뮬레이터를 직접 만든다. 실제 스레드는 쓰지 않으므로 결과가 늘 같다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 순서 문자열의 글자는 `"A"`나 `"B"`이고, 각 글자는 그 스레드의 다음 단계 하나를 실행한다는 뜻이다."""),
    ("run", """from math import comb

INC = ["load", "add", "store"]
print("준비 완료")"""),
    ("md", """## 1. 순서는 몇 가지인가

A가 `m`단계, B가 `n`단계일 때 가능한 끼어들기 수를 돌려준다. 각 스레드 안의 단계 순서는 바뀌지 않는다.

<details><summary>힌트</summary>

전체 `m + n`자리 중 A가 차지할 `m`자리를 고른다. `math.comb`를 쓴다.

</details>"""),
    ("todo", """def n_orders(m, n):
    ...""", """def n_orders(m, n):
    return comb(m + n, m)"""),
    ("run", """assert n_orders(3, 3) == 20
assert n_orders(6, 6) == 924
assert n_orders(3, 0) == 1
print("통과")"""),
    ("sol", """A의 자리가 정해지면 나머지는 B가 순서대로 채우므로 순서 하나가 정해진다."""),
    ("md", """## 2. 순서를 모두 만들기

`schedules(m, n)`은 A가 `m`개, B가 `n`개인 순서 문자열을 모두 사전 순으로 담은 리스트를 돌려준다.

<details><summary>힌트</summary>

재귀로 만든다. 첫 글자가 A인 경우와 B인 경우로 나누고, 남은 개수로 다시 부른다. 둘 다 0이면 `[""]`이다. A를 먼저 붙이면 사전 순이 된다.

</details>"""),
    ("todo", """def schedules(m, n):
    ...""", """def schedules(m, n):
    if m == 0 and n == 0:
        return [""]
    out = []
    if m > 0:
        out += ["A" + s for s in schedules(m - 1, n)]
    if n > 0:
        out += ["B" + s for s in schedules(m, n - 1)]
    return out"""),
    ("run", """s = schedules(3, 3)
assert len(s) == 20 and s[:4] == ["AAABBB", "AABABB", "AABBAB", "AABBBA"] and s[-1] == "BBBAAA"
assert schedules(1, 1) == ["AB", "BA"]
assert all(x.count("A") == 2 and x.count("B") == 3 for x in schedules(2, 3))
print("통과")"""),
    ("sol", """개수는 1번의 `n_orders`와 같다. 사전 순으로 만들어 두면 원고의 순서 목록과 바로 비교할 수 있다."""),
    ("md", """## 3. 순서 하나 실행하기

`run(schedule, programs)`는 counter를 0에서 시작해 순서대로 단계를 실행하고 마지막 counter를 돌려준다. `programs`는 `{"A": [...], "B": [...]}`이고 단계는 `"load"`(counter를 자기 레지스터로), `"add"`(자기 레지스터에 1), `"store"`(자기 레지스터를 counter로)다. 레지스터는 스레드마다 따로다.

<details><summary>힌트</summary>

`pc`와 `reg`를 스레드 이름을 키로 하는 사전으로 둔다. 단계를 실행한 뒤 그 스레드의 `pc`를 1 올린다.

</details>"""),
    ("todo", """def run(schedule, programs):
    ...""", """def run(schedule, programs):
    memory = 0
    pc = {w: 0 for w in programs}
    reg = {w: 0 for w in programs}
    for w in schedule:
        op = programs[w][pc[w]]
        if op == "load":
            reg[w] = memory
        elif op == "add":
            reg[w] += 1
        elif op == "store":
            memory = reg[w]
        pc[w] += 1
    return memory"""),
    ("run", """P = {"A": INC, "B": INC}
assert run("AAABBB", P) == 2 and run("BBBAAA", P) == 2
assert run("ABAABB", P) == 1 and run("AABBBA", P) == 1
print("통과")"""),
    ("sol", """`ABAABB`에서 B는 A가 저장하기 전의 0을 읽는다. 그래서 B의 저장이 A의 갱신을 덮는다."""),
    ("md", """## 4. 결과 집합

`outcomes(programs)`는 가능한 모든 순서를 실행해 나올 수 있는 counter 값의 집합을 돌려준다.

<details><summary>힌트</summary>

`schedules(len(programs["A"]), len(programs["B"]))`의 모든 순서를 `run`에 넣는다.

</details>"""),
    ("todo", """def outcomes(programs):
    ...""", """def outcomes(programs):
    m, n = len(programs["A"]), len(programs["B"])
    return {run(s, programs) for s in schedules(m, n)}"""),
    ("run", """assert outcomes({"A": INC, "B": INC}) == {1, 2}
assert outcomes({"A": INC * 2, "B": INC * 2}) == {2, 3, 4}
assert outcomes({"A": INC, "B": []}) == {1}
print("통과")"""),
    ("sol", """증가를 두 번씩 하면 정답 4뿐 아니라 2와 3도 나온다. 몇 번 실행해 4가 나왔다고 코드가 맞다는 증거가 되지 않는다."""),
    ("md", """## 5. 락을 넣은 실행

`run_locked(schedule, programs)`는 3번의 `run`에 `"acquire"`와 `"release"`를 더한다. 다른 스레드가 락을 쥔 동안 `"acquire"`를 실행하라는 순서는 일어날 수 없으므로 `None`을 돌려준다. `outcomes_locked(programs)`는 `None`을 뺀 결과 집합이다.

<details><summary>힌트</summary>

락을 쥔 스레드 이름을 `owner`에 둔다. 비어 있으면 `None`이다. `acquire`에서 `owner`가 이미 있으면 바로 `None`을 돌려준다.

</details>"""),
    ("todo", """def run_locked(schedule, programs):
    ...

def outcomes_locked(programs):
    ...""", """def run_locked(schedule, programs):
    memory, owner = 0, None
    pc = {w: 0 for w in programs}
    reg = {w: 0 for w in programs}
    for w in schedule:
        op = programs[w][pc[w]]
        if op == "acquire":
            if owner is not None:
                return None
            owner = w
        elif op == "release":
            owner = None
        elif op == "load":
            reg[w] = memory
        elif op == "add":
            reg[w] += 1
        elif op == "store":
            memory = reg[w]
        pc[w] += 1
    return memory

def outcomes_locked(programs):
    m, n = len(programs["A"]), len(programs["B"])
    return {r for s in schedules(m, n) if (r := run_locked(s, programs)) is not None}"""),
    ("run", """L = ["acquire"] + INC + ["release"]
assert run_locked("AAAAABBBBB", {"A": L, "B": L}) == 2
assert run_locked("ABAAAABBBB", {"A": L, "B": L}) is None
assert outcomes_locked({"A": ["work"] + L, "B": ["work"] + L}) == {2}
assert outcomes_locked({"A": L, "B": INC}) == {1, 2}
print("통과")"""),
    ("sol", """두 스레드가 모두 락을 쓰면 결과는 2 하나뿐이다. B가 락을 쓰지 않으면 다시 1이 나온다. 락은 모두가 지킬 때만 원자성을 준다."""),
    ("md", """## 6. 사고가 나는 순서 찾기

`find(programs, target)`은 `schedules`가 만드는 사전 순으로 순서를 훑어, 3번의 `run` 결과가 `target`인 첫 순서를 돌려준다. 없으면 `None`이다.

<details><summary>힌트</summary>

`for` 문으로 훑다가 찾으면 바로 `return`한다. 끝까지 없으면 `None`을 돌려준다.

</details>"""),
    ("todo", """def find(programs, target):
    ...""", """def find(programs, target):
    m, n = len(programs["A"]), len(programs["B"])
    for s in schedules(m, n):
        if run(s, programs) == target:
            return s
    return None"""),
    ("run", """P = {"A": INC, "B": INC}
assert find(P, 1) == "AABABB"
assert find(P, 2) == "AAABBB"
assert find(P, 3) is None
assert find({"A": INC * 2, "B": INC * 2}, 2) is not None
print("통과")"""),
    ("sol", """사전 순 첫 사고 순서는 `AABABB`다. A가 더한 뒤 저장하기 전에 B가 읽는다. 이런 순서를 찾아 두면 실제 스레드 코드의 어느 줄 사이가 위험한지 바로 짚을 수 있다."""),
]
