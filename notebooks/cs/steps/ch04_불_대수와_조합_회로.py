CELLS = [
    ("md", """# 4장 실습 · 게이트로 회로 조립하기

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 비트는 정수 0과 1이다. 회로 함수 안에서는 `+`, `-`, `*` 같은 산술 연산을 쓰지 말고 아래 게이트 함수만 조립한다(점검 셀은 산술로 답을 확인한다)."""),
    ("run", """from itertools import product

def NOT(a): return 1 - a
def AND(a, b): return a & b
def OR(a, b): return a | b
def XOR(a, b): return a ^ b
def NOR(a, b): return NOT(OR(a, b))
print('준비 완료')"""),
    ("md", """## 1. 진리표 만들기

입력이 n개인 함수 f의 출력을 `product((0, 1), repeat=n)` 순서대로 모은 리스트를 돌려준다. 예: AND는 `[0, 0, 0, 1]`.

<details><summary>힌트</summary>

`f(*xs)`로 튜플을 인자로 풀어 넘긴다.

</details>"""),
    ("todo", """def truth_table(f, n):
    return ...""", """def truth_table(f, n):
    return [f(*xs) for xs in product((0, 1), repeat=n)]"""),
    ("run", """assert truth_table(AND, 2) == [0, 0, 0, 1] and truth_table(XOR, 2) == [0, 1, 1, 0]
assert truth_table(NOT, 1) == [1, 0] and len(truth_table(lambda a, b, c: a, 3)) == 8
print('통과')"""),
    ("sol", """진리표의 행 순서는 `product`가 정한다. 오른쪽 입력이 가장 자주 바뀐다."""),
    ("md", """## 2. 같은 식인가, 반례는 무엇인가

두 함수 f, g(입력 n개)의 출력이 다른 입력 튜플을 모두 리스트로 돌려준다. 빈 리스트면 두 식은 같다.

<details><summary>힌트</summary>

모든 입력 조합을 돌며 `f(*xs) != g(*xs)`인 것만 모은다.

</details>"""),
    ("todo", """def counterexamples(f, g, n):
    return ...""", """def counterexamples(f, g, n):
    return [xs for xs in product((0, 1), repeat=n) if f(*xs) != g(*xs)]"""),
    ("run", """assert counterexamples(lambda a, b: NOT(AND(a, b)), lambda a, b: OR(NOT(a), NOT(b)), 2) == []
assert counterexamples(lambda a, b: NOT(AND(a, b)), lambda a, b: AND(NOT(a), NOT(b)), 2) == [(0, 1), (1, 0)]
assert counterexamples(lambda a, b, c: OR(a, AND(b, c)), lambda a, b, c: AND(OR(a, b), OR(a, c)), 3) == []
print('통과')"""),
    ("sol", """변수가 n개면 조합은 2의 n제곱개뿐이라 모두 대입해 보면 확실히 판정할 수 있다. 반례 목록은 식의 어디가 틀렸는지 알려 준다."""),
    ("md", """## 3. NOR만으로

`NOR`만 써서 `r_not`, `r_and`, `r_or`를 만든다. `NOT`, `AND`, `OR`, `XOR`는 쓰지 않는다.

<details><summary>힌트</summary>

NOR(a, a)는 ¬a다. 드모르간 법칙에 따라 a·b = ¬(¬a + ¬b)이고, a+b = ¬(¬(a+b))다.

</details>"""),
    ("todo", """def r_not(a):
    return ...

def r_and(a, b):
    return ...

def r_or(a, b):
    return ...""", """def r_not(a):
    return NOR(a, a)

def r_and(a, b):
    return NOR(r_not(a), r_not(b))

def r_or(a, b):
    return r_not(NOR(a, b))"""),
    ("run", """assert truth_table(r_not, 1) == [1, 0]
assert truth_table(r_and, 2) == [0, 0, 0, 1] and truth_table(r_or, 2) == [0, 1, 1, 1]
print('통과')"""),
    ("sol", """NAND와 짝을 이루는 구성이다. NAND에서는 OR에 드모르간을 썼고, NOR에서는 AND에 드모르간을 쓴다. 그래서 NOR도 범용 게이트다."""),
    ("md", """## 4. 전가산기

반가산기 `half_adder(a, b)`는 `(합, 자리올림)`을 돌려준다. 이것을 두 번 써서 `full_adder(a, b, cin)`이 `(합, 자리올림)`을 돌려주게 만든다.

<details><summary>힌트</summary>

a와 b를 먼저 더하고, 그 합에 cin을 더한다. 두 자리올림 중 하나라도 1이면 위 자리로 1이 올라간다.

</details>"""),
    ("todo", """def half_adder(a, b):
    return XOR(a, b), AND(a, b)

def full_adder(a, b, cin):
    return ...""", """def half_adder(a, b):
    return XOR(a, b), AND(a, b)

def full_adder(a, b, cin):
    s1, c1 = half_adder(a, b)
    s, c2 = half_adder(s1, cin)
    return s, OR(c1, c2)"""),
    ("run", """for a, b, c in product((0, 1), repeat=3):
    s, cout = full_adder(a, b, c)
    assert a + b + c == 2 * cout + s
print('통과')"""),
    ("sol", """두 반가산기의 자리올림이 동시에 1이 될 수는 없다. 첫 반가산기의 자리올림이 1이면 합 s1이 0이라 둘째 반가산기의 자리올림이 0이기 때문이다. 그래서 OR로 묶어도 된다."""),
    ("md", """## 5. n비트 덧셈·뺄셈 회로

비트 리스트(최하위 비트가 0번) `a_bits`, `b_bits`와 `sub`(0이면 덧셈, 1이면 뺄셈)를 받아 `(결과 비트 리스트, 마지막 자리올림, 오버플로)`를 돌려준다. 오버플로는 맨 위 칸에 들어간 자리올림과 나온 자리올림의 XOR다. 비트 수는 2 이상이다.

<details><summary>힌트</summary>

b의 각 비트를 `XOR(b, sub)`로 바꾸고, 첫 자리올림을 `sub`로 시작한다. 맨 위 칸에 들어가기 직전의 자리올림을 따로 저장해 둔다.

</details>"""),
    ("todo", """def add_sub(a_bits, b_bits, sub):
    return ...""", """def add_sub(a_bits, b_bits, sub):
    out, c, c_into_top = [], sub, sub
    for i, (a, b) in enumerate(zip(a_bits, b_bits)):
        if i == len(a_bits) - 1:
            c_into_top = c
        s, c = full_adder(a, XOR(b, sub), c)
        out.append(s)
    return out, c, XOR(c_into_top, c)"""),
    ("run", """def bits(n, w): return [(n >> i) & 1 for i in range(w)]
def value(bs): return sum(b << i for i, b in enumerate(bs))
def signed(u, w): return u - (1 << w) if u >> (w - 1) else u
for w in (4, 6):
    for x in range(1 << w):
        for y in range(1 << w):
            for sub in (0, 1):
                r, cout, v = add_sub(bits(x, w), bits(y, w), sub)
                exact = signed(x, w) - signed(y, w) if sub else signed(x, w) + signed(y, w)
                assert value(r) == ((x - y) if sub else (x + y)) % (1 << w)
                assert v == int(not -(1 << (w - 1)) <= exact < (1 << (w - 1)))
print('통과')"""),
    ("sol", """덧셈과 뺄셈이 같은 가산기를 쓰고, 다른 것은 XOR와 첫 자리올림뿐이다. 오버플로 판정도 2의 보수 해석의 범위와 모든 입력에서 같다."""),
    ("md", """## 6. 선택 비트 k개짜리 멀티플렉서

선택 비트 리스트 `sel`(높은 자리부터, 길이 k ≥ 1)과 데이터 리스트 `data`(길이 2의 k제곱)를 받아, `sel`을 2진수로 읽은 번호의 데이터를 돌려준다. 입력 둘짜리 멀티플렉서 `mux2`만 조립해 만든다. 리스트 인덱스로 직접 꺼내지 않는다.

<details><summary>힌트</summary>

맨 앞 선택 비트로 데이터의 앞 절반과 뒤 절반 중 하나를 고른다. 각 절반은 나머지 선택 비트로 같은 일을 되풀이(재귀)해 고른다.

</details>"""),
    ("todo", """def mux2(s, a, b):
    return OR(AND(NOT(s), a), AND(s, b))

def mux(sel, data):
    return ...""", """def mux2(s, a, b):
    return OR(AND(NOT(s), a), AND(s, b))

def mux(sel, data):
    if len(sel) == 1:
        return mux2(sel[0], data[0], data[1])
    half = len(data) // 2
    return mux2(sel[0], mux(sel[1:], data[:half]), mux(sel[1:], data[half:]))"""),
    ("run", """for k in (1, 2, 3):
    for code in range(1 << k):
        data = [(code >> (i % 3)) & 1 for i in range(1 << k)]
        for n, sel in enumerate(product((0, 1), repeat=k)):
            assert mux(list(sel), data) == data[n]
assert truth_table(lambda a, b: mux([a, b], [0, 1, 1, 0]), 2) == [0, 1, 1, 0]
print('통과')"""),
    ("sol", """멀티플렉서는 입력 둘짜리 부품을 층으로 쌓아 만든다. 데이터 칸에 진리표 출력을 넣으면 그 함수가 되므로, 멀티플렉서 하나로 어떤 불 함수든 만들 수 있다."""),
]
