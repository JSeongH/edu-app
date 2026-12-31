CELLS = [
    ("md", """# 17장 실습 · 오토마타와 문법

DFA와 NFA 시뮬레이터, 부분집합 구성, 정규 표현식 대조, 괄호 짝 판정을 차례로 만든다. 무한 언어는 짧은 문자열을 모두 만들어 대조한다. 빈칸을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체를 다시 실행한다."""),
    ("run", """import re
from itertools import product

def strings(sigma, max_len):
    for n in range(max_len + 1):
        for t in product(sigma, repeat=n):
            yield "".join(t)

def eps_closure(nfa, states):
    stack, seen = list(states), set(states)
    while stack:
        q = stack.pop()
        for r in nfa["delta"].get((q, ""), set()):
            if r not in seen:
                seen.add(r)
                stack.append(r)
    return frozenset(seen)

MOD3 = {"start": 0, "accept": {0},
        "delta": {(r, b): (2 * r + int(b)) % 3 for r in range(3) for b in "01"}}"""),
    ("md", """## 1. DFA 실행

`dfa_accepts(dfa, w)`는 시작 상태에서 w를 한 기호씩 읽어 상태를 옮기고, 끝난 상태가 수락 상태 집합에 있으면 `True`를 돌려준다. DFA는 `{"start": …, "accept": {…}, "delta": {(상태, 기호): 다음 상태}}` 꼴이다.

<details><summary>힌트</summary>

`q = dfa["start"]`로 시작해 `q = dfa["delta"][(q, ch)]`를 되풀이한다.

</details>"""),
    ("todo", """def dfa_accepts(dfa, w):
    ...""", """def dfa_accepts(dfa, w):
    q = dfa["start"]
    for ch in w:
        q = dfa["delta"][(q, ch)]
    return q in dfa["accept"]"""),
    ("run", """assert dfa_accepts(MOD3, "110") and not dfa_accepts(MOD3, "111") and dfa_accepts(MOD3, "")
assert all(dfa_accepts(MOD3, w) == (int(w or "0", 2) % 3 == 0) for w in strings("01", 10))
print('통과')"""),
    ("sol", """DFA는 한 기호를 읽을 때마다 다음 상태가 하나로 정해지므로 변수 하나로 따라가면 된다. 입력이 끝났을 때의 상태만 본다."""),
    ("md", """## 2. DFA 설계: ab가 들어 있는 문자열

알파벳 {a, b}에서 부분 문자열 `ab`가 한 번이라도 들어 있는 문자열을 수락하는 DFA `CONTAINS_AB`를 만든다. 상태는 세 개면 된다: 아직 아무것도 못 찾음(0), 방금 a를 읽음(1), 이미 ab를 찾음(2). 모든 (상태, 기호) 쌍에 전이를 적는다.

<details><summary>힌트</summary>

상태 1에서 a를 또 읽으면 여전히 "방금 a를 읽음"이다. 상태 2는 무엇을 읽어도 2에 머문다.

</details>"""),
    ("todo", """CONTAINS_AB = ...""", """CONTAINS_AB = {
    "start": 0,
    "accept": {2},
    "delta": {(0, "a"): 1, (0, "b"): 0,
              (1, "a"): 1, (1, "b"): 2,
              (2, "a"): 2, (2, "b"): 2},
}"""),
    ("run", """assert len(CONTAINS_AB["delta"]) == 6
assert all(dfa_accepts(CONTAINS_AB, w) == ("ab" in w) for w in strings("ab", 9))
print('통과')"""),
    ("sol", """상태는 "앞으로 판정에 필요한 만큼의 과거"를 기억한다. ab를 찾기 전에는 마지막 글자가 a였는지만 알면 되고, 한 번 찾으면 그 뒤는 볼 필요가 없다. b 다음의 a는 새 시작이므로 상태 0에서 b를 읽으면 0에 머문다."""),
    ("md", """## 3. NFA 실행

`nfa_accepts(nfa, w)`를 상태 집합으로 만든다. 시작 상태의 ε-폐포에서 출발해, 한 기호마다 갈 수 있는 상태를 모두 모은 뒤 다시 ε-폐포를 구한다. 위의 `eps_closure`를 쓴다. NFA의 `delta`는 `(상태, 기호)`에서 상태 **집합**으로 가고, 빠진 칸은 빈 집합이다.

<details><summary>힌트</summary>

`nfa["delta"].get((q, ch), set())`으로 빠진 칸을 빈 집합으로 다룬다.

</details>"""),
    ("todo", """def nfa_accepts(nfa, w):
    ...""", """def nfa_accepts(nfa, w):
    cur = eps_closure(nfa, {nfa["start"]})
    for ch in w:
        nxt = set()
        for q in cur:
            nxt |= nfa["delta"].get((q, ch), set())
        cur = eps_closure(nfa, nxt)
    return bool(cur & nfa["accept"])"""),
    ("run", """NFA3 = {"start": "a", "accept": {"d"},
        "delta": {("a", "0"): {"a"}, ("a", "1"): {"a", "b"},
                  ("b", "0"): {"c"}, ("b", "1"): {"c"},
                  ("c", "0"): {"d"}, ("c", "1"): {"d"}}}
AB = {"start": "p", "accept": {"q"},
      "delta": {("p", "a"): {"p"}, ("p", ""): {"q"}, ("q", "b"): {"q"}}}
assert all(nfa_accepts(NFA3, w) == (len(w) >= 3 and w[-3] == "1") for w in strings("01", 9))
assert nfa_accepts(AB, "") and nfa_accepts(AB, "aab") and not nfa_accepts(AB, "ba")
print('통과')"""),
    ("sol", """되돌아가며 길을 하나씩 시험하는 대신, 지금 있을 수 있는 상태를 모두 집합으로 들고 다닌다. 시작할 때도 ε-폐포를 구해야 AB가 빈 문자열을 수락한다."""),
    ("md", """## 4. 부분집합 구성

`to_dfa(nfa, sigma)`는 NFA를 같은 언어의 DFA로 바꿔 1번의 DFA 형식으로 돌려준다. 상태는 `frozenset`으로 둔다. 도달할 수 있는 상태 집합만 만든다.

<details><summary>힌트</summary>

시작 상태 집합을 할 일 목록에 넣고, 꺼낼 때마다 기호별 다음 집합을 구한다. 처음 보는 집합이면 할 일 목록에 넣는다. 수락 상태는 NFA 수락 상태를 하나라도 품은 집합이다.

</details>"""),
    ("todo", """def to_dfa(nfa, sigma):
    ...""", """def to_dfa(nfa, sigma):
    start = eps_closure(nfa, {nfa["start"]})
    delta, todo, seen = {}, [start], {start}
    while todo:
        S = todo.pop()
        for ch in sigma:
            nxt = set()
            for q in S:
                nxt |= nfa["delta"].get((q, ch), set())
            T = eps_closure(nfa, nxt)
            delta[(S, ch)] = T
            if T not in seen:
                seen.add(T)
                todo.append(T)
    return {"start": start, "accept": {S for S in seen if S & nfa["accept"]}, "delta": delta}"""),
    ("run", """D3 = to_dfa(NFA3, "01")
assert len({S for S, _ in D3["delta"]}) == 8
assert all(dfa_accepts(D3, w) == nfa_accepts(NFA3, w) for w in strings("01", 9))
DAB = to_dfa(AB, "ab")
assert all(dfa_accepts(DAB, w) == nfa_accepts(AB, w) for w in strings("ab", 7))
print('통과')"""),
    ("sol", """DFA 상태 하나는 "NFA가 지금 있을 수 있는 상태들의 집합"이다. AB를 바꾸면 b 뒤에 a가 와서 갈 곳이 없는 경우가 빈 집합 상태가 되는데, 이 빈 집합도 DFA의 상태(되돌아올 수 없는 거부 상태)로 남는다."""),
    ("md", """## 5. 정규 표현식 쓰기

1이 짝수 개인 문자열(알파벳 {0, 1}, 빈 문자열 포함)에 `re.fullmatch`로 맞는 패턴 `EVEN_ONES`를 쓴다. 연결, `|`, `*`, 괄호만 쓴다(문자 집합 `[01]`은 써도 된다).

<details><summary>힌트</summary>

0은 아무 데나 몇 개든 올 수 있다. 1은 두 개씩 짝지어 나온다.

</details>"""),
    ("todo", """EVEN_ONES = ...""", """EVEN_ONES = r"0*(10*10*)*\""""),
    ("run", """assert isinstance(EVEN_ONES, str) and "\\\\" not in EVEN_ONES
assert all(bool(re.fullmatch(EVEN_ONES, w)) == (w.count("1") % 2 == 0) for w in strings("01", 10))
print('통과')"""),
    ("sol", """`0*`로 앞의 0을 받고, `(10*10*)*`로 1 두 개와 그 뒤의 0들을 한 덩어리씩 되풀이한다. `0*(1|0)*`처럼 쓰면 모든 문자열에 맞아 버린다. 짧은 문자열을 모두 대조하면 이런 실수가 바로 드러난다."""),
    ("md", """## 6. 괄호 짝: 문법과 판정기

아래 셀은 문법 `S → ( S ) S | ε`로 길이 n 이하의 문자열을 모두 만든다. 깊이를 정수 하나로 세는 `balanced(w)`를 만들고, 문법이 만든 집합과 같은지 확인한다."""),
    ("run", """def generate(max_len):
    rules = [["(", "S", ")", "S"], []]
    out, todo, seen = set(), [("S",)], {("S",)}
    while todo:
        form = todo.pop()
        if "S" not in form:
            out.add("".join(form))
            continue
        i = form.index("S")
        for rhs in rules:
            nxt = form[:i] + tuple(rhs) + form[i + 1:]
            if sum(c != "S" for c in nxt) <= max_len and nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return out

print(len(generate(10)), "개")"""),
    ("md", """<details><summary>힌트</summary>

`(`에서 1을 더하고 `)`에서 1을 뺀다. 도중에 음수가 되면 바로 거짓이고, 끝에서 0이어야 참이다.

</details>"""),
    ("todo", """def balanced(w):
    ...""", """def balanced(w):
    depth = 0
    for ch in w:
        depth += 1 if ch == "(" else -1
        if depth < 0:
            return False
    return depth == 0"""),
    ("run", """assert balanced("") and balanced("(()())") and not balanced("())(()") and not balanced("(((")
assert {w for w in strings("()", 10) if balanced(w)} == generate(10)
print('통과')"""),
    ("sol", """문법은 괄호 짝 문자열을 만들고, `balanced`는 판정한다. 길이 10 이하에서 둘의 집합이 같다. `balanced`의 깊이 변수에는 상한이 없다. 상태가 유한한 DFA로는 이 판정을 할 수 없다는 것이 17-7절의 결론이다."""),
]
