CELLS = [
    ("md", """# 5장 실습 · 기억하는 회로

5장의 게이트 함수, `sr_latch`, `d_latch`, `DFlipFlop`을 준비 셀에서 다시 만든다. 빈칸 `...`을 채우고 바로 아래 점검 셀을 실행한다. Python 3.12 표준 라이브러리만 쓴다."""),
    ("run", """def NOT(a):
    return 1 - a


def AND(a, b):
    return a & b


def OR(a, b):
    return a | b


def NOR(a, b):
    return NOT(OR(a, b))


def sr_latch(s, r, q, qbar, order="q", rounds=10):
    for n in range(1, rounds + 1):
        old = (q, qbar)
        if order == "q":            # Q 게이트가 먼저 반응한다
            q = NOR(r, qbar)
            qbar = NOR(s, q)
        elif order == "qbar":       # Q̄ 게이트가 먼저 반응한다
            qbar = NOR(s, q)
            q = NOR(r, qbar)
        else:                       # 두 게이트가 정확히 동시에 반응한다
            q, qbar = NOR(r, qbar), NOR(s, q)
        if (q, qbar) == old:
            return q, qbar, n
    return q, qbar, None            # 안정되지 않았다


def d_latch(e, d, q, qbar):
    q, qbar, _ = sr_latch(AND(d, e), AND(NOT(d), e), q, qbar)
    return q, qbar


class DFlipFlop:
    def __init__(self):
        self.master = (0, 1)        # (Q, Q̄)
        self.slave = (0, 1)

    def tick(self, clk, d):
        self.master = d_latch(NOT(clk), d, *self.master)
        self.slave = d_latch(clk, self.master[0], *self.slave)
        return self.slave[0]


print('준비 완료:', [NOR(a, b) for a in (0, 1) for b in (0, 1)])"""),
    ("md", """## 1. SR 래치 한 걸음

게이트를 흉내 내지 않고 SR 래치의 규칙만으로 다음 Q를 돌려주는 `sr_step(s, r, q)`를 쓴다. S=1이면 1, R=1이면 0, 둘 다 0이면 q를 지킨다. S=R=1이면 `ValueError`를 낸다.

<details><summary>힌트</summary>

`if s and r: raise ValueError(...)`를 맨 앞에 둔다.

</details>"""),
    ("todo", """def sr_step(s, r, q):
    return ...""", """def sr_step(s, r, q):
    if s and r:
        raise ValueError("금지 입력 S=R=1")
    if s:
        return 1
    if r:
        return 0
    return q"""),
    ("run", """for q0 in (0, 1):
    for s, r in [(0, 0), (1, 0), (0, 1)]:
        assert sr_step(s, r, q0) == sr_latch(s, r, q0, NOT(q0))[0], (s, r, q0)
try:
    sr_step(1, 1, 0)
except ValueError:
    pass
else:
    raise AssertionError("S=R=1을 막지 않았다")
print('통과')"""),
    ("sol", """규칙 셋이 게이트 시뮬레이션(`sr_latch`)과 모든 경우에 같은지 점검 셀이 대조한다. S=R=1을 오류로 막는 것은 5-3절에서 본 대로 결과를 예측할 수 없기 때문이다."""),
    ("md", """## 2. 상승 에지와 D 플립플롭

`dff_trace(clk, d)`는 시각마다 D 플립플롭의 출력을 리스트로 돌려준다. 출력은 처음에 0이고, 시각 i가 상승 에지(clk[i-1]이 0, clk[i]가 1)이면 그 직전 시각의 D, 곧 d[i-1]로 바뀐다. 시각 0은 에지가 아니다.

<details><summary>힌트</summary>

`q`를 0으로 두고 `range(len(clk))`를 돈다. 에지인 시각에만 `q = d[i - 1]`.

</details>"""),
    ("todo", """def dff_trace(clk, d):
    return ...""", """def dff_trace(clk, d):
    q, out = 0, []
    for i in range(len(clk)):
        if i > 0 and clk[i - 1] == 0 and clk[i] == 1:
            q = d[i - 1]
        out.append(q)
    return out"""),
    ("run", """def gate_level(clk, d):
    ff = DFlipFlop()
    return [ff.tick(c, x) for c, x in zip(clk, d)]


clk = [0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1]
d = [1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0]
assert dff_trace(clk, d) == [0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0] == gate_level(clk, d)
clk2 = [0, 1, 0, 1, 1, 0, 1, 0]
d2 = [1, 0, 0, 1, 1, 1, 0, 1]
assert dff_trace(clk2, d2) == gate_level(clk2, d2)
print('통과')"""),
    ("sol", """규칙으로 쓴 `dff_trace`가 래치 두 개로 만든 `DFlipFlop`과 같은 결과를 낸다. 주인 래치가 클록 0 동안 D를 따라가다가 에지에서 닫히므로, 출력은 에지 직전의 D다. Nand to Tetris의 out(t) = in(t − 1)과 같은 약속이다."""),
    ("md", """## 3. 카운터의 우선순위

5-6절 카운터의 한 클록을 정수로 계산하는 `counter_step(v, reset=0, load=0, inp=0, inc=1, width=4)`를 쓴다. 우선순위는 reset, load, inc 순서이고, 넘치면 2의 width제곱으로 나눈 나머지를 남긴다. 셋 다 0이면 값을 지킨다.

<details><summary>힌트</summary>

`if reset: ... elif load: ... elif inc: ... else: ...`, 덧셈 뒤 `% (1 << width)`.

</details>"""),
    ("todo", """def counter_step(v, reset=0, load=0, inp=0, inc=1, width=4):
    return ...""", """def counter_step(v, reset=0, load=0, inp=0, inc=1, width=4):
    if reset:
        return 0
    if load:
        return inp % (1 << width)
    if inc:
        return (v + 1) % (1 << width)
    return v"""),
    ("run", """assert counter_step(15) == 0 and counter_step(3) == 4
assert counter_step(3, load=1, inp=9) == 9 and counter_step(3, reset=1, load=1, inp=9) == 0
assert counter_step(7, inc=0) == 7 and counter_step(255, width=8) == 0 and counter_step(200, width=8) == 201
v = 14
seq = []
for _ in range(4):
    v = counter_step(v)
    seq.append(v)
assert seq == [15, 0, 1, 2]
print('통과')"""),
    ("sol", """6장 CPU의 프로그램 카운터도 같은 모양이다. 분기는 load, 평소 실행은 inc이고, 전원을 켤 때 reset으로 0번지에서 시작한다."""),
    ("md", """## 4. 300원 자판기 상태 기계

100원짜리 동전만 받는 300원 음료 자판기를 만든다. 상태는 넣은 금액 0, 100, 200이다. 입력은 `"coin"`(100원 넣기)과 `"refund"`(반환)이다. 300원이 되면 출력 `"음료"`를 내고 0으로 돌아간다. 반환하면 넣은 돈을 `"100원 반환"`처럼 돌려주고 0으로 간다. 넣은 돈이 없으면 출력은 `None`이다. `VEND[(상태, 입력)] = (다음 상태, 출력)` 표 여섯 칸을 채운다.

<details><summary>힌트</summary>

상태 셋 × 입력 둘 = 여섯 칸이다. 200에서 coin이면 다음 상태는 0이다.

</details>"""),
    ("todo", """VEND = {...}""", """VEND = {(0, "coin"): (100, None), (100, "coin"): (200, None), (200, "coin"): (0, "음료"),
        (0, "refund"): (0, None), (100, "refund"): (0, "100원 반환"), (200, "refund"): (0, "200원 반환")}"""),
    ("run", """def run_vend(inputs, state=0):
    outs = []
    for x in inputs:
        state, out = VEND[(state, x)]
        if out:
            outs.append(out)
    return state, outs


assert len(VEND) == 6 and {s for s, _ in VEND} == {0, 100, 200}
assert run_vend(["coin"] * 3) == (0, ["음료"])
assert run_vend(["coin", "coin", "refund", "coin"]) == (100, ["200원 반환"])
assert run_vend(["refund", "coin"] + ["coin"] * 5) == (0, ["음료", "음료"])
print('통과')"""),
    ("sol", """상태마다 모든 입력의 다음 상태를 적어야 기계가 어떤 입력에도 멈추지 않는다. 마지막 점검은 coin 여섯 번에 음료 두 잔이 나오고 다시 0원이 되는지 본다. 상태는 셋이므로 2비트 레지스터로 담을 수 있다."""),
    ("md", """## 5. 상태를 비트로: 2비트 업다운 카운터

상태가 0~3이고, 입력 u가 1이면 1 늘고 0이면 1 주는(넘치면 돌아가는) 상태 기계를 회로로 만든다. 상태 비트 s1, s0과 입력 u로 다음 상태 비트 (n1, n0)을 돌려주는 `ud_next(s1, s0, u)`를 게이트 함수(`NOT`, `AND`, `OR`, `NOR`)와 `^`(XOR)만으로 쓴다.

<details><summary>힌트</summary>

n0은 늘 뒤집힌다. n1은 올릴 때 s0이 1이면, 내릴 때 s0이 0이면 뒤집힌다. 곧 n1 = s1 ^ NOT(s0 ^ u).

</details>"""),
    ("todo", """def ud_next(s1, s0, u):
    return ...""", """def ud_next(s1, s0, u):
    n0 = NOT(s0)
    n1 = s1 ^ NOT(s0 ^ u)
    return n1, n0"""),
    ("run", """for state in range(4):
    for u in (0, 1):
        s1, s0 = state >> 1, state & 1
        n1, n0 = ud_next(s1, s0, u)
        want = (state + 1) % 4 if u else (state - 1) % 4
        assert n1 * 2 + n0 == want, (state, u)
print('통과')"""),
    ("sol", """여덟 줄의 진리표를 모두 확인했다. 5-8절처럼 상태 기계는 상태 레지스터와 다음 상태를 계산하는 조합 회로로 나뉜다. 여기서 조합 회로가 바로 `ud_next`다."""),
    ("md", """## 정리

되먹임이 상태를 만들고, 클록 에지가 상태가 바뀌는 순간을 정한다. 레지스터와 카운터는 같은 클록을 받는 플립플롭 묶음이고, 상태 기계는 그 위에 다음 상태 규칙을 얹은 것이다. 6장에서는 이 부품으로 명령을 실행하는 CPU를 만든다."""),
]
