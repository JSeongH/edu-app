CELLS = [
    ("md", """# 18장 실습 · 튜링 기계, 대각선 논법, NP

튜링 기계 시뮬레이터와 기계 하나를 만들고, 대각선 논법을 작은 표로 확인한다. 이어서 부분합과 SAT의 검증과 탐색을 비교한다. 빈칸을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체를 다시 실행한다."""),
    ("run", """from itertools import combinations, product

BLANK = "_\""""),
    ("md", """## 1. 튜링 기계 시뮬레이터

`run_tm(tm, text, max_steps)`는 테이프에 text를 적고 머리를 0번 칸에 둔 채 시작한다. 멈춤 상태에 들어가면 `(멈춘 상태, 테이프 내용에서 양끝 빈칸을 뺀 문자열, 걸음 수)`를 돌려준다. max_steps 걸음 안에 멈추지 않으면 `None`이다. 전이는 `tm["delta"][(상태, 읽은 기호)] = (쓸 기호, "L" 또는 "R", 다음 상태)`다.

<details><summary>힌트</summary>

테이프는 `dict(enumerate(text))`로 두고, 없는 칸은 `tape.get(head, BLANK)`로 빈칸으로 읽는다. 결과 문자열은 `min(tape)`부터 `max(tape)`까지 이어 붙인 뒤 `strip(BLANK)`한다.

</details>"""),
    ("todo", """def run_tm(tm, text, max_steps=100_000):
    ...""", """def run_tm(tm, text, max_steps=100_000):
    tape = dict(enumerate(text))
    head, state, steps = 0, tm["start"], 0
    while state not in tm["halt"]:
        if steps == max_steps:
            return None
        write, move, state = tm["delta"][(state, tape.get(head, BLANK))]
        tape[head] = write
        head += 1 if move == "R" else -1
        steps += 1
    out = "".join(tape.get(i, BLANK) for i in range(min(tape), max(tape) + 1)).strip(BLANK)
    return state, out, steps"""),
    ("run", """INC = {"start": "right", "halt": {"done"},
       "delta": {("right", "0"): ("0", "R", "right"), ("right", "1"): ("1", "R", "right"),
                 ("right", BLANK): (BLANK, "L", "carry"), ("carry", "1"): ("0", "L", "carry"),
                 ("carry", "0"): ("1", "L", "done"), ("carry", BLANK): ("1", "L", "done")}}
LOOP = {"start": "s", "halt": {"h"}, "delta": {("s", BLANK): (BLANK, "R", "s")}}
assert run_tm(INC, "1011") == ("done", "1100", 8)
assert run_tm(INC, "111") == ("done", "1000", 8)
assert run_tm(LOOP, "", max_steps=50) is None
print('통과')"""),
    ("sol", """한 걸음은 "읽기 → 표 찾기 → 쓰기 → 머리 옮기기 → 상태 바꾸기"다. 멈추지 않는 기계를 끝없이 기다릴 수는 없으므로 걸음 한도를 두고, 넘으면 `None`으로 "모른다"를 표시한다. 이 한도가 판정기가 아니라는 점은 18-5절에서 봤다."""),
    ("md", """## 2. 튜링 기계 만들기: 1진법 덧셈

`11+111`처럼 1의 개수로 수를 쓰고 `+`로 이은 입력을 받아 `11111`을 남기고 멈추는 기계 `UNARY_ADD`를 만든다. 멈춤 상태 이름은 `"done"`이다. 방법 하나: `+`를 1로 바꾼 뒤 오른쪽 끝까지 가서, 마지막 1 하나를 빈칸으로 지운다.

<details><summary>힌트</summary>

상태 셋이면 된다. `+`를 찾으며 오른쪽으로 가는 상태, 끝을 찾아 오른쪽으로 가는 상태, 빈칸에서 한 칸 돌아와 1을 지우는 상태다.

</details>"""),
    ("todo", """UNARY_ADD = ...""", """UNARY_ADD = {
    "start": "find_plus", "halt": {"done"},
    "delta": {
        ("find_plus", "1"): ("1", "R", "find_plus"),
        ("find_plus", "+"): ("1", "R", "to_end"),
        ("to_end", "1"): ("1", "R", "to_end"),
        ("to_end", BLANK): (BLANK, "L", "erase"),
        ("erase", "1"): (BLANK, "L", "done"),
    },
}"""),
    ("run", """for a in range(0, 4):
    for b in range(0, 4):
        if a + b == 0:
            continue
        result = run_tm(UNARY_ADD, "1" * a + "+" + "1" * b)
        assert result is not None and result[0] == "done" and result[1] == "1" * (a + b), (a, b, result)
print('통과')"""),
    ("sol", """`+`를 1로 바꾸면 1이 a + b + 1개가 되므로 끝에서 하나를 지운다. 기계는 숫자를 "이해"하지 않고 기호를 옮겨 적을 뿐인데도 덧셈을 한다. a가 0이면 첫 칸이 바로 `+`라 곧장 두 번째 상태로 넘어간다."""),
    ("md", """## 3. 대각선 논법을 작은 표로

프로그램 k개와 입력 k개가 있다. `table[i][j]`는 프로그램 i가 입력 j에서 멈추면 `True`다. 대각선 칸 `table[i][i]`를 뒤집어 만든 행 `diagonal(table)`을 돌려준다. 이 행은 표의 어느 행과도 같지 않다.

<details><summary>힌트</summary>

`[not table[i][i] for i in range(len(table))]`.

</details>"""),
    ("todo", """def diagonal(table):
    ...""", """def diagonal(table):
    return [not table[i][i] for i in range(len(table))]"""),
    ("run", """tables = [
    [[True, False, True], [False, False, True], [True, True, True]],
    [[True] * 4 for _ in range(4)],
    [[False, True], [True, False]],
]
for t in tables:
    d = diagonal(t)
    assert len(d) == len(t) and all(d != row for row in t)
assert diagonal(tables[0]) == [False, True, False]
print('통과')"""),
    ("sol", """새 행은 i번째 칸에서 i번째 행과 다르게 만들었으므로 어느 행과도 같을 수 없다. 정지 문제의 증명에서 `paradox`가 이 뒤집힌 대각선 행이다. 모든 프로그램을 나열한 표에 `paradox`가 들어갈 자리가 없으므로, 그 표를 만들어 주는 `halts`가 있다는 가정이 틀렸다."""),
    ("md", """## 4. 부분합의 검증기

`verify(nums, target, picked)`는 위치 목록 picked가 겹치지 않고, 그 위치의 값을 더하면 target인지 확인한다. 위치가 범위 밖이면 `False`다.

<details><summary>힌트</summary>

`len(set(picked)) == len(picked)`로 겹침을, `0 <= i < len(nums)`로 범위를 본다.

</details>"""),
    ("todo", """def verify(nums, target, picked):
    ...""", """def verify(nums, target, picked):
    if len(set(picked)) != len(picked):
        return False
    if any(not 0 <= i < len(nums) for i in picked):
        return False
    return sum(nums[i] for i in picked) == target"""),
    ("run", """nums = [31, 7, 58, 12, 90, 4, 27, 66, 19, 45]
assert verify(nums, 100, (0, 7, 5)) is False
assert verify(nums, 101, (0, 7, 5)) is True
assert verify(nums, 62, (0, 0)) is False
assert verify(nums, 7, (1,)) and not verify(nums, 7, (10,))
assert verify(nums, 0, ())
print('통과')"""),
    ("sol", """검증은 picked 길이에 비례하는 시간이면 끝난다. 겹침을 막지 않으면 같은 수를 두 번 써서 거짓 증명서가 통과한다. 빈 증명서는 합이 0이므로 목표 0에서만 통과한다."""),
    ("md", """## 5. 부분합의 탐색

`search(nums, target)`는 크기 0부터 차례로 `combinations`로 위치 묶음을 만들어 `verify`로 확인한다. 처음 통과한 묶음과 그때까지 확인한 후보 수를, 없으면 `(None, 확인한 수)`를 돌려준다.

<details><summary>힌트</summary>

바깥 반복은 `for k in range(len(nums) + 1)`, 안쪽은 `for picked in combinations(range(len(nums)), k)`다.

</details>"""),
    ("todo", """def search(nums, target):
    ...""", """def search(nums, target):
    checked = 0
    for k in range(len(nums) + 1):
        for picked in combinations(range(len(nums)), k):
            checked += 1
            if verify(nums, target, picked):
                return picked, checked
    return None, checked"""),
    ("run", """assert search(nums, 7) == ((1,), 3)
assert search(nums, 101)[0] is not None and verify(nums, 101, search(nums, 101)[0])
assert search(nums, 1) == (None, 2 ** len(nums))
print('통과', search(nums, 1))"""),
    ("sol", """답이 없으면 2ⁿ개를 모두 확인한다. 숫자가 10개면 1024개지만 20개면 백만 개가 넘는다. 확인 한 번(4번)은 빠른데 찾기는 후보 수만큼 걸린다. 이 차이가 P와 NP를 가르는 질문의 모양이다."""),
    ("md", """## 6. SAT의 검증과 탐색

식은 절(clause)의 목록이고, 절은 `(변수 번호, 원하는 값)`의 목록이다. 절 안의 하나라도 맞으면 그 절은 참이고, 모든 절이 참이면 식이 참이다. `satisfies(assign, formula)`와, 식을 참으로 만드는 대입을 모두 찾는 `all_solutions(n, formula)`를 만든다. 대입은 `product([False, True], repeat=n)` 순서로 만든다.

<details><summary>힌트</summary>

`all(any(assign[v] == want for v, want in clause) for clause in formula)`.

</details>"""),
    ("todo", """def satisfies(assign, formula):
    ...

def all_solutions(n, formula):
    ...""", """def satisfies(assign, formula):
    return all(any(assign[v] == want for v, want in clause) for clause in formula)

def all_solutions(n, formula):
    return [a for a in product([False, True], repeat=n) if satisfies(a, formula)]"""),
    ("run", """f = [[(0, True), (1, False)], [(1, True), (2, True)], [(0, False), (2, False)]]
assert all_solutions(3, f) == [(False, False, True), (True, True, False)]
assert satisfies((True, True, False), f) and not satisfies((True, False, True), f)
assert all_solutions(2, [[(0, True)], [(0, False)]]) == []
assert len(all_solutions(4, [])) == 16
print('통과')"""),
    ("sol", """대입 하나를 확인하는 `satisfies`는 식의 길이에 비례한다. `all_solutions`는 2ⁿ개를 모두 확인한다. 절이 없는 식은 늘 참이라 대입 16개가 모두 답이고, x0과 (x0 아님)을 함께 요구하는 식은 답이 없다."""),
]
