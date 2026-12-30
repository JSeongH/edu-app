CELLS = [
    ("md", """# 1장 실습 · 진법 변환과 비트 마스크

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 변환 함수는 `int`, `bin`, `hex`, `format`을 쓰지 않고 직접 만든다. 점검 셀은 내장 함수의 결과와 비교한다."""),
    ("run", """DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"
print('준비 완료')"""),
    ("md", """## 1. 필요한 비트 수

k가지 상태(k ≥ 1)를 서로 다른 비트 조합으로 구분하는 데 필요한 가장 적은 비트 수를 돌려준다. 한 가지뿐이면 0비트로 충분하다.

<details><summary>힌트</summary>

`2 ** n`이 k 이상이 될 때까지 n을 1씩 늘린다.

</details>"""),
    ("todo", """def bits_needed(k):
    return ...""", """def bits_needed(k):
    n = 0
    while 2 ** n < k:
        n += 1
    return n"""),
    ("run", """assert [bits_needed(k) for k in (1, 2, 7, 8, 9, 256, 1000)] == [0, 1, 3, 3, 4, 8, 10]
assert all(bits_needed(k) == (k - 1).bit_length() for k in range(1, 2000))
print('통과')"""),
    ("sol", """n비트는 `2 ** n`가지를 담으므로 k 이상이 되는 가장 작은 n을 찾는다. `(k - 1).bit_length()`와 결과가 같다."""),
    ("md", """## 2. 자리 숫자에서 값으로

자리 숫자 리스트(큰 자리부터)와 기수를 받아 값을 돌려준다. 거듭제곱을 쓰지 말고, 지금까지의 값에 기수를 곱하고 새 숫자를 더하는 방법으로 만든다.

<details><summary>힌트</summary>

`value = value * base + d`를 반복한다.

</details>"""),
    ("todo", """def from_digits(digits, base):
    return ...""", """def from_digits(digits, base):
    value = 0
    for d in digits:
        value = value * base + d
    return value"""),
    ("run", """assert from_digits([1, 0, 1, 1, 0, 1, 1, 0], 2) == 182
assert from_digits([2, 1], 3) == 7 and from_digits([11, 6], 16) == 182
assert from_digits([0], 7) == 0 and from_digits([], 10) == 0
print('통과')"""),
    ("sol", """앞에 있는 숫자일수록 기수를 더 많이 곱하게 되어 자릿값이 저절로 붙는다."""),
    ("md", """## 3. 값에서 진법 문자열로

0 이상의 정수 n과 기수 base(2~36)를 받아 그 진법의 문자열을 돌려준다. 10 이상의 숫자는 `DIGITS`의 소문자를 쓴다. 0은 `"0"`이다.

<details><summary>힌트</summary>

`divmod(n, base)`로 나머지를 모으고, 마지막에 뒤집어 `DIGITS`로 글자를 고른다.

</details>"""),
    ("todo", """def to_str(n, base):
    return ...""", """def to_str(n, base):
    if n == 0:
        return "0"
    out = []
    while n > 0:
        n, r = divmod(n, base)
        out.append(DIGITS[r])
    return "".join(reversed(out))"""),
    ("run", """assert to_str(182, 2) == "10110110" and to_str(182, 16) == "b6" and to_str(0, 5) == "0"
assert all(int(to_str(n, b), b) == n for n in range(0, 3000, 7) for b in (2, 3, 8, 16, 36))
assert to_str(255, 16) == format(255, "x")
print('통과')"""),
    ("sol", """나머지는 낮은 자리부터 나오므로 뒤집는다. 바꾼 문자열을 `int(s, b)`로 되돌려 원래 수가 나오는지 확인하는 것이 좋은 점검이다."""),
    ("md", """## 4. 16진수를 4비트씩 펼치기

16진 문자열(소문자, 앞머리 없음)을 받아 자리마다 4비트로 펼친 2진 문자열을 돌려준다. 묶음 사이는 밑줄 `_`로 잇는다. 예: `"2f7"` → `"0010_1111_0111"`.

<details><summary>힌트</summary>

한 자리의 값은 `DIGITS.index(c)`다. 그 값을 4자리 2진수로 만들 때 앞의 0을 빠뜨리지 않는다.

</details>"""),
    ("todo", """def hex_to_bin(h):
    return ...""", """def hex_to_bin(h):
    groups = []
    for c in h:
        v = DIGITS.index(c)
        groups.append("".join(str((v >> k) & 1) for k in (3, 2, 1, 0)))
    return "_".join(groups)"""),
    ("run", """assert hex_to_bin("2f7") == "0010_1111_0111"
assert hex_to_bin("b6") == "1011_0110" and hex_to_bin("0") == "0000"
assert all(int(hex_to_bin(format(n, "x")).replace("_", ""), 2) == n for n in range(4096))
print('통과')"""),
    ("sol", """16 = 2의 4제곱이라 16진수 한 자리는 비트 네 개와 정확히 짝이 된다. 각 자리를 4비트로 채워 써야 묶음 경계가 밀리지 않는다."""),
    ("md", """## 5. 비트 하나 다루기

`op`가 `"test"`이면 k번 비트(0 또는 1)를, `"set"`이면 k번을 켠 값을, `"clear"`이면 끈 값을, `"toggle"`이면 뒤집은 값을 돌려준다. x는 0 이상이다.

<details><summary>힌트</summary>

마스크는 `1 << k`다. 켜기는 OR, 끄기는 뒤집은 마스크와 AND, 뒤집기는 XOR다.

</details>"""),
    ("todo", """def bit_op(x, k, op):
    return ...""", """def bit_op(x, k, op):
    m = 1 << k
    if op == "test":
        return (x >> k) & 1
    if op == "set":
        return x | m
    if op == "clear":
        return x & ~m
    if op == "toggle":
        return x ^ m
    raise ValueError(op)"""),
    ("run", """x = 0b0101
assert [bit_op(x, k, "test") for k in range(4)] == [1, 0, 1, 0]
assert bit_op(x, 1, "set") == 0b0111 and bit_op(x, 2, "clear") == 0b0001 and bit_op(x, 0, "toggle") == 0b0100
assert bit_op(x, 1, "clear") == x and bit_op(x, 2, "set") == x
print('통과')"""),
    ("sol", """이미 켜진 비트를 켜거나 꺼진 비트를 꺼도 값이 바뀌지 않는다. 뒤집기만 상태에 따라 결과가 갈린다."""),
    ("md", """## 6. 비트 필드 꺼내기와 넣기

`get_field(x, shift, width)`는 shift번 비트부터 width개를 꺼낸 값을, `put_field(x, shift, width, v)`는 그 자리를 v로 바꾼 값을 돌려준다. v는 width비트에 들어간다고 가정한다.

<details><summary>힌트</summary>

폭 마스크는 `(1 << width) - 1`이다. 넣을 때는 그 자리를 먼저 0으로 지우고 `v << shift`를 OR한다.

</details>"""),
    ("todo", """def get_field(x, shift, width):
    return ...

def put_field(x, shift, width, v):
    return ...""", """def get_field(x, shift, width):
    return (x >> shift) & ((1 << width) - 1)

def put_field(x, shift, width, v):
    m = ((1 << width) - 1) << shift
    return (x & ~m) | (v << shift)"""),
    ("run", """color = 0b11111_101010_00011
assert (get_field(color, 11, 5), get_field(color, 5, 6), get_field(color, 0, 5)) == (31, 42, 3)
assert put_field(color, 5, 6, 0) == 0b11111_000000_00011
assert put_field(0, 11, 5, 31) | put_field(0, 5, 6, 42) | 3 == color
assert get_field(put_field(color, 0, 5, 17), 0, 5) == 17
print('통과')"""),
    ("sol", """꺼낼 때는 밀고 마스크하고, 넣을 때는 지우고 밀어 넣는다. 지우지 않고 OR만 하면 원래 있던 1 비트가 남는다."""),
]
