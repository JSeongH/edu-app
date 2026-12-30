CELLS = [
    ("md", """# 3장 실습 · UTF-8과 바이트 순서

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 인코더와 디코더는 `str.encode`, `bytes.decode`를 쓰지 않고 직접 만든다. 점검 셀은 Python의 결과와 비교한다."""),
    ("run", """import unicodedata
SAMPLES = ["A", "é", "한", "€", "😀", "\\u07ff", "\\u0800", "\\U00010000", "\\U0010ffff"]
print('준비 완료')"""),
    ("md", """## 1. 대소문자 바꾸기

영문자 한 글자는 대소문자를 바꾸고, 영문자가 아닌 글자는 그대로 돌려준다. 영문자는 `"A"`~`"Z"`, `"a"`~`"z"`뿐이다.

<details><summary>힌트</summary>

영문자면 `chr(ord(ch) ^ 0x20)`이다. 영문자인지는 두 범위로 확인한다.

</details>"""),
    ("todo", """def swap_case(ch):
    return ...""", """def swap_case(ch):
    if "A" <= ch <= "Z" or "a" <= ch <= "z":
        return chr(ord(ch) ^ 0x20)
    return ch"""),
    ("run", """assert "".join(swap_case(c) for c in "Hello, World 7!") == "hELLO, wORLD 7!"
assert swap_case("한") == "한" and swap_case("@") == "@" and swap_case("[") == "["
print('통과')"""),
    ("sol", """대문자와 소문자는 5번 비트(0x20) 하나만 다르다. `@`(64)와 `[`(91)처럼 대문자 범위 바로 옆의 기호도 XOR하면 다른 글자가 되므로 범위 검사가 필요하다."""),
    ("md", """## 2. UTF-8 바이트 수

코드 포인트 `cp`(0 ~ 0x10FFFF)를 UTF-8로 적을 때 필요한 바이트 수를 돌려준다.

<details><summary>힌트</summary>

경계는 0x80, 0x800, 0x10000이다.

</details>"""),
    ("todo", """def utf8_len(cp):
    return ...""", """def utf8_len(cp):
    if cp < 0x80:
        return 1
    if cp < 0x800:
        return 2
    if cp < 0x10000:
        return 3
    return 4"""),
    ("run", """assert [utf8_len(ord(c)) for c in SAMPLES] == [len(c.encode("utf-8")) for c in SAMPLES]
assert utf8_len(0x7F) == 1 and utf8_len(0x7FF) == 2 and utf8_len(0xFFFF) == 3
print('통과')"""),
    ("sol", """1, 2, 3, 4바이트 틀은 각각 7, 11, 16, 21비트를 싣는다. 그래서 경계가 2의 7제곱, 2의 11제곱, 2의 16제곱이다."""),
    ("md", """## 3. UTF-8 인코더

코드 포인트 하나를 UTF-8 `bytes`로 바꾼다. 앞에서 만든 `utf8_len`을 써도 된다. 대리 범위(U+D800~U+DFFF)는 입력으로 오지 않는다고 가정한다.

<details><summary>힌트</summary>

n바이트라면 첫 바이트의 틀은 1이 n개 붙은 꼴(`0b11100000` 등)이고, 뒤 바이트는 `0b10000000 | (6비트)`다. 아래 6비트부터 떼어 내면 쉽다.

</details>"""),
    ("todo", """def utf8_encode(cp):
    return ...""", """def utf8_encode(cp):
    n = utf8_len(cp)
    if n == 1:
        return bytes([cp])
    tail = []
    for _ in range(n - 1):
        tail.append(0x80 | (cp & 0x3F))
        cp >>= 6
    lead = (0xFF << (8 - n)) & 0xFF | cp
    return bytes([lead] + tail[::-1])"""),
    ("run", """for c in SAMPLES:
    assert utf8_encode(ord(c)) == c.encode("utf-8"), c
assert all(utf8_encode(cp) == chr(cp).encode("utf-8") for cp in range(0, 0x30000, 97) if not 0xD800 <= cp <= 0xDFFF)
print('통과')"""),
    ("sol", """뒤 바이트는 아래 6비트부터 떼어 만들고 마지막에 순서를 뒤집는다. 남은 위쪽 비트가 첫 바이트의 x 자리에 들어간다. `(0xFF << (8 - n)) & 0xFF`는 앞쪽 1이 n개인 틀이다."""),
    ("md", """## 4. 바이트 제한에 맞춰 자르기

문자열 `s`를 UTF-8로 적었을 때 `limit`바이트를 넘지 않는 가장 긴 앞부분을 돌려준다. 글자 중간에서 자르면 안 된다.

<details><summary>힌트</summary>

글자마다 `utf8_len(ord(ch))`를 더해 가다가 제한을 넘기 직전에 멈춘다.

</details>"""),
    ("todo", """def cut_bytes(s, limit):
    return ...""", """def cut_bytes(s, limit):
    used = 0
    for i, ch in enumerate(s):
        used += utf8_len(ord(ch))
        if used > limit:
            return s[:i]
    return s"""),
    ("run", """assert cut_bytes("한글abc", 6) == "한글" and cut_bytes("한글abc", 5) == "한"
assert cut_bytes("한글abc", 100) == "한글abc" and cut_bytes("😀a", 3) == ""
for k in range(12):
    t = cut_bytes("A한é😀b", k)
    assert len(t.encode("utf-8")) <= k and "A한é😀b".startswith(t)
print('통과')"""),
    ("sol", """바이트 단위로 자르면(`s.encode()[:limit]`) 마지막 글자의 바이트가 잘려 디코딩할 수 없게 될 수 있다. 글자 단위로 길이를 더하며 멈추면 늘 올바른 문자열이 남는다."""),
    ("md", """## 5. 바이트 순서 바꾸기

`width`바이트 부호 없는 정수 `n`의 바이트 순서를 뒤집은 값을 돌려준다. 예: `swap_order(0x12345678, 4)`는 `0x78563412`. `to_bytes`와 `from_bytes`를 써도 된다.

<details><summary>힌트</summary>

빅 엔디언으로 적은 바이트를 리틀 엔디언으로 읽으면 된다.

</details>"""),
    ("todo", """def swap_order(n, width):
    return ...""", """def swap_order(n, width):
    return int.from_bytes(n.to_bytes(width, "big"), "little")"""),
    ("run", """assert swap_order(0x12345678, 4) == 0x78563412 and swap_order(0x0102, 2) == 0x0201
assert swap_order(0xAB, 1) == 0xAB and swap_order(swap_order(123456789, 8), 8) == 123456789
print('통과')"""),
    ("sol", """같은 바이트를 반대 순서로 읽는 것이 곧 순서를 뒤집는 것이다. 두 번 뒤집으면 원래 값으로 돌아온다."""),
    ("md", """## 6. 엄격한 UTF-8 디코더

`bytes`를 받아 문자열을 돌려준다. 아래 경우에는 `ValueError`를 낸다.

- 글자를 시작할 수 없는 바이트로 시작한다(10으로 시작하는 바이트, 또는 C0, C1, F5~FF)
- 바이트열이 글자 중간에서 끝난다
- 이어지는 바이트가 10으로 시작하지 않는다
- 길게 적었다(그 코드 포인트에 필요한 바이트 수보다 길다)
- 결과가 U+D800~U+DFFF이거나 U+10FFFF보다 크다

<details><summary>힌트</summary>

코드 포인트를 다 모은 뒤 `utf8_len(cp) != n`이면 길게 적은 것이다.

</details>"""),
    ("todo", """def utf8_decode(data):
    return ...""", """def utf8_decode(data):
    out, i = [], 0
    while i < len(data):
        b = data[i]
        if b < 0x80:
            n, cp = 1, b
        elif b >> 5 == 0b110:
            n, cp = 2, b & 0x1F
        elif b >> 4 == 0b1110:
            n, cp = 3, b & 0x0F
        elif b >> 3 == 0b11110:
            n, cp = 4, b & 0x07
        else:
            raise ValueError(f"시작할 수 없는 바이트 {b:#04x}")
        if i + n > len(data):
            raise ValueError("글자 중간에서 끝났다")
        for c in data[i + 1:i + n]:
            if c >> 6 != 0b10:
                raise ValueError(f"이어지는 바이트가 아니다 {c:#04x}")
            cp = (cp << 6) | (c & 0x3F)
        if utf8_len(cp) != n or 0xD800 <= cp <= 0xDFFF or cp > 0x10FFFF:
            raise ValueError(f"허용되지 않는 코드 포인트 또는 긴 표기 U+{cp:04X}")
        out.append(chr(cp))
        i += n
    return "".join(out)"""),
    ("run", """good = "A한é€😀\\u07ff\\u0800\\U0010ffff".encode("utf-8")
assert utf8_decode(good) == good.decode("utf-8") and utf8_decode(b"") == ""
for bad in (b"\\x80abc", b"\\xed\\x95", b"\\xc0\\x80", b"\\xe0\\x80\\x80", b"\\xed\\xa0\\x80", b"\\xf4\\x90\\x80\\x80", b"\\xff", b"\\xe2\\x28\\xa1"):
    try:
        utf8_decode(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"{bad!r}를 거부하지 않았다")
print('통과')"""),
    ("sol", """C0, C1로 시작하는 2바이트는 모두 1바이트로 적을 값이라 긴 표기 검사에 걸린다. F5 이상으로 시작하는 4바이트는 0x10FFFF보다 큰 값이 되어 범위 검사에 걸린다. 그래서 따로 처리하지 않아도 RFC 3629의 금지 바이트가 모두 거부된다."""),
]
