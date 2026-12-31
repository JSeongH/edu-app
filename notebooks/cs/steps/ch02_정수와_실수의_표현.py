CELLS = [
    ("md", """# 2장 실습 · 정해진 비트 수 안의 정수와 실수

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. Python 정수는 넘치지 않으므로, 정해진 비트 수의 칸은 마스크와 나머지로 흉내 낸다."""),
    ("run", """import struct
INT_MIN, INT_MAX = -2 ** 31, 2 ** 31 - 1
print('준비 완료')"""),
    ("md", """## 1. n비트 부호 없는 덧셈

0 이상 `2 ** n` 미만의 a, b를 n비트 칸에서 더한 `(결과, 자리올림)`을 돌려준다. 자리올림은 결과가 칸을 넘쳤으면 `True`다.

<details><summary>힌트</summary>

결과는 `(a + b) % (2 ** n)` 또는 `(a + b) & ((1 << n) - 1)`이다.

</details>"""),
    ("todo", """def add_unsigned(a, b, n):
    return ...""", """def add_unsigned(a, b, n):
    total = a + b
    return total & ((1 << n) - 1), total >= (1 << n)"""),
    ("run", """assert add_unsigned(200, 100, 8) == (44, True)
assert add_unsigned(255, 1, 8) == (0, True) and add_unsigned(100, 27, 8) == (127, False)
assert add_unsigned(15, 1, 4) == (0, True) and add_unsigned(65535, 0, 16) == (65535, False)
print('통과')"""),
    ("sol", """칸을 넘친 맨 위 1은 버려지고, 그 1이 있었는지가 자리올림이다."""),
    ("md", """## 2. 2의 보수 읽기와 쓰기

`to_signed(u, n)`은 n비트 패턴 u(0 이상)를 2의 보수로 읽은 값을, `to_unsigned(x, n)`은 정수 x(범위 안)를 n비트 패턴으로 바꾼 값을 돌려준다.

<details><summary>힌트</summary>

맨 위 비트가 1이면 `2 ** n`을 뺀다. 거꾸로는 마스크하면 된다.

</details>"""),
    ("todo", """def to_signed(u, n):
    return ...

def to_unsigned(x, n):
    return ...""", """def to_signed(u, n):
    return u - (1 << n) if u >> (n - 1) else u

def to_unsigned(x, n):
    return x & ((1 << n) - 1)"""),
    ("run", """assert [to_signed(u, 4) for u in (0b0000, 0b0111, 0b1000, 0b1111)] == [0, 7, -8, -1]
assert to_signed(0xFB, 8) == -5 and to_signed(0xFF, 16) == 255
assert all(to_signed(to_unsigned(x, 8), 8) == x for x in range(-128, 128))
assert to_unsigned(-1, 8) == 255 and to_unsigned(-128, 8) == 128
assert all(to_unsigned(x, 8) == int.from_bytes(x.to_bytes(1, "big", signed=True), "big") for x in range(-128, 128))
print('통과')"""),
    ("sol", """같은 패턴을 부호 없이 읽은 값에서 맨 위 비트의 자릿값 2의 n−1제곱을 두 번 빼면, 그 자리를 음수 자릿값으로 읽은 것과 같다. 그래서 2의 n제곱을 한 번 뺀다."""),
    ("md", """## 3. 자리올림과 오버플로

8비트 패턴 a, b의 덧셈 `(결과 패턴, 자리올림, 오버플로)`를 돌려준다. 오버플로는 2의 보수로 해석했을 때 넘쳤는지다.

<details><summary>힌트</summary>

오버플로는 a와 b의 부호 비트가 같은데 결과의 부호 비트가 다를 때다.

</details>"""),
    ("todo", """def add8(a, b):
    return ...""", """def add8(a, b):
    total = a + b
    r = total & 0xFF
    overflow = (a >> 7) == (b >> 7) and (r >> 7) != (a >> 7)
    return r, total > 0xFF, overflow"""),
    ("run", """assert add8(100, 27) == (127, False, False)
assert add8(100, 28) == (128, False, True)
assert add8(0xFB, 0x07) == (2, True, False)
assert add8(0x80, 0xFF) == (127, True, True)
for a in range(256):
    for b in range(0, 256, 5):
        r, c, v = add8(a, b)
        s = to_signed(a, 8) + to_signed(b, 8)
        assert v == (not -128 <= s <= 127) and c == (a + b > 255)
print('통과')"""),
    ("sol", """부호 없는 해석의 넘침은 자리올림이, 2의 보수 해석의 넘침은 오버플로가 알려 준다. 두 표시는 같은 덧셈에서 함께 나온다."""),
    ("md", """## 4. 더하기 전에 검사하기

32비트 `int`를 흉내 낸다. a, b가 `INT_MIN` 이상 `INT_MAX` 이하일 때, `a + b`가 범위 안이면 그 값을, 넘치면 `None`을 돌려준다. 단, C처럼 **더한 결과를 비교하지 말고** `INT_MAX - b`나 `INT_MIN - b`와 비교한다.

<details><summary>힌트</summary>

b가 양수면 `a > INT_MAX - b`, 음수면 `a < INT_MIN - b`일 때 넘친다.

</details>"""),
    ("todo", """def add_checked(a, b):
    return ...""", """def add_checked(a, b):
    if (b > 0 and a > INT_MAX - b) or (b < 0 and a < INT_MIN - b):
        return None
    return a + b"""),
    ("run", """assert add_checked(INT_MAX, 1) is None and add_checked(INT_MIN, -1) is None
assert add_checked(INT_MAX - 1, 1) == INT_MAX and add_checked(INT_MIN + 1, -1) == INT_MIN
assert add_checked(INT_MAX, INT_MIN) == -1 and add_checked(0, 0) == 0
print('통과')"""),
    ("sol", """`INT_MAX - b`는 b가 양수일 때 넘치지 않고, `INT_MIN - b`는 b가 음수일 때 넘치지 않는다. 그래서 C에서도 이 비교는 안전하다."""),
    ("md", """## 5. 배정밀도의 세 칸

실수 x를 binary64로 바꿔 `(부호, 지수 칸, 가수 칸)`을 정수로 돌려준다. `struct.pack(">d", x)`와 `struct.unpack(">Q", …)`를 쓴다.

<details><summary>힌트</summary>

부호는 63번 비트, 지수 칸은 62~52번 11비트, 가수 칸은 51~0번 52비트다.

</details>"""),
    ("todo", """def f64_fields(x):
    return ...""", """def f64_fields(x):
    (u,) = struct.unpack(">Q", struct.pack(">d", x))
    return u >> 63, (u >> 52) & 0x7FF, u & ((1 << 52) - 1)"""),
    ("run", """assert f64_fields(1.0) == (0, 1023, 0) and f64_fields(-6.5) == (1, 1025, 2814749767106560)
assert f64_fields(0.1)[1] == 1019 and f64_fields(-0.0) == (1, 0, 0)
for x in (3.0, 0.1, -123.456, 1e-300):
    s, e, f = f64_fields(x)
    assert (-1) ** s * (1 + f / 2 ** 52) * 2.0 ** (e - 1023) == x
print('통과')"""),
    ("sol", """지수 칸에서 바이어스 1023을 빼면 실제 지수가 된다. 가수에는 저장하지 않은 맨 앞 1을 붙여 읽는다."""),
    ("md", """## 6. 금액은 정수로

`"12.30"`처럼 소수 둘째 자리까지 적힌 가격 문자열 목록을 받아 합계를 센트 단위 정수로 돌려준다. `float`를 쓰지 않는다. 모든 문자열은 `정수부.두자리` 꼴이다.

<details><summary>힌트</summary>

`split(".")`으로 나눈 뒤 `정수부 * 100 + 소수부`를 더한다.

</details>"""),
    ("todo", """def total_cents(prices):
    return ...""", """def total_cents(prices):
    total = 0
    for p in prices:
        whole, frac = p.split(".")
        total += int(whole) * 100 + int(frac)
    return total"""),
    ("run", """assert total_cents(["0.10", "0.20"]) == 30
assert total_cents(["0.10"] * 10) == 100 and total_cents([]) == 0
assert total_cents(["12.30", "0.07", "100.00"]) == 11237
print('통과')"""),
    ("sol", """정수 덧셈에는 반올림 오차가 없다. 사람에게 보여 줄 때만 `f"{c // 100}.{c % 100:02d}"`처럼 바꾼다."""),
]
