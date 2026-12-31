CELLS = [
    ("md", """# 6장 실습 · 해시, HMAC, 암호화 후 MAC

6장에서 openssl과 Python으로 본 규칙을 함수로 만든다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 표준 라이브러리만 쓴다. Python 표준 라이브러리에는 AES가 없으므로, 스트림 암호는 원고 6-5절의 **학습용 모형**(SHA-256 키스트림)을 쓴다. 이 모형을 실제 서비스에 쓰지 않는다."""),
    ("run", """import hashlib, hmac, secrets

def keystream(key, nonce, n):
    out = b""
    counter = 0
    while len(out) < n:
        out += hashlib.sha256(key + nonce + counter.to_bytes(8, "big")).digest()
        counter += 1
    return out[:n]

def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

print("준비 완료")"""),
    ("md", """## 1. 다른 비트 세기

길이가 같은 두 바이트열에서 서로 다른 비트의 수를 돌려준다.

<details><summary>힌트</summary>

바이트마다 `x ^ y`를 구하고 `bin(...).count("1")`로 1의 개수를 센다.

</details>"""),
    ("todo", """def bit_diff(a, b):
    return ...""", """def bit_diff(a, b):
    return sum(bin(x ^ y).count("1") for x, y in zip(a, b))"""),
    ("run", """assert bit_diff(b"\\x00", b"\\xff") == 8
assert bit_diff(b"ab", b"ab") == 0
d1 = hashlib.sha256(b"attack at dawn\\n").digest()
d2 = hashlib.sha256(b"attack at dusk\\n").digest()
assert bit_diff(d1, d2) == 110
print("통과")"""),
    ("sol", """끝 단어 하나(세 글자)만 바뀌어도 SHA-256 다이제스트의 256비트 중 110비트가 달라진다(6-2절). 그래도 해시에는 비밀이 없어 공격자가 바꾼 메시지의 다이제스트를 새로 계산할 수 있다."""),
    ("md", """## 2. HMAC 태그 검증

`verify(key, msg, tag_hex)`는 키로 HMAC-SHA256을 다시 계산해 받은 16진수 태그와 비교한다. 비교는 `==`가 아니라 `hmac.compare_digest`로 한다. 대문자로 온 태그도 받아들이도록 소문자로 바꿔 비교한다.

<details><summary>힌트</summary>

`hmac.new(key, msg, "sha256").hexdigest()`는 소문자 16진수를 돌려준다. `tag_hex.lower()`와 비교한다.

</details>"""),
    ("todo", """def verify(key, msg, tag_hex):
    return ...""", """def verify(key, msg, tag_hex):
    expected = hmac.new(key, msg, "sha256").hexdigest()
    return hmac.compare_digest(expected, tag_hex.lower())"""),
    ("run", """OPENSSL_TAG = "4E5ED78A15CDC1BA6A9329712BDA6D65930C48406AEA4B962A3EAF561EC2F26D"
assert verify(b"lab-secret", b"to=bob amount=100\\n", OPENSSL_TAG) is True
assert verify(b"lab-secret", b"to=bob amount=900\\n", OPENSSL_TAG) is False
assert verify(b"other-key", b"to=bob amount=100\\n", OPENSSL_TAG) is False
print("통과")"""),
    ("sol", """6-3절에서 `openssl mac`으로 만든 태그를 Python으로 검증했다. 메시지나 키가 하나라도 다르면 태그가 맞지 않는다."""),
    ("md", """## 3. 패딩 뒤 길이

패딩을 켠 블록 암호(블록 16바이트)로 n바이트 평문을 암호화했을 때 암호문 길이를 돌려준다. 길이가 블록의 배수여도 블록 하나를 더 붙인다.

<details><summary>힌트</summary>

`(n // 16 + 1) * 16`이다.

</details>"""),
    ("todo", """def padded_len(n, block=16):
    return ...""", """def padded_len(n, block=16):
    return (n // block + 1) * block"""),
    ("run", """assert padded_len(32) == 48 and padded_len(31) == 32 and padded_len(0) == 16
assert padded_len(17) == 32
print("통과")"""),
    ("sol", """6-4절에서 32바이트 평문이 48바이트 암호문이 되었다. 마지막 블록이 늘 패딩을 담으므로 복호화하는 쪽이 패딩의 시작을 안다."""),
    ("md", """## 4. ECB의 흔적 찾기

암호문을 16바이트 블록으로 나눴을 때 **같은 블록이 두 번 이상 나온 종류의 수**를 돌려준다. 0보다 크면 ECB처럼 블록마다 따로 암호화했을 가능성이 크다.

<details><summary>힌트</summary>

`[c[i:i+16] for i in range(0, len(c), 16)]`로 나누고, 블록마다 개수를 센다.

</details>"""),
    ("todo", """def repeated_blocks(c):
    return ...""", """def repeated_blocks(c):
    blocks = [c[i:i + 16] for i in range(0, len(c), 16)]
    return sum(1 for b in set(blocks) if blocks.count(b) > 1)"""),
    ("run", """ecb = bytes.fromhex("ad94ff22793f53e7ea13e49c3cf70658" * 3)
cbc = bytes.fromhex("134deee4fb08e5e807b242cc549520fa" "f03c77c98ecc129b0cebed64adcb4c44" "6eefdecf0e2f73cff62d64556ef1a9c3")
assert repeated_blocks(ecb) == 1
assert repeated_blocks(cbc) == 0
assert repeated_blocks(b"A" * 16 + b"B" * 16 + b"A" * 16 + b"B" * 16) == 2
print("통과")"""),
    ("sol", """6-4절의 ECB 암호문은 같은 줄 셋이었고, CBC 암호문은 세 줄이 모두 달랐다. 암호를 풀지 않아도 "같은 평문 블록이 반복된다"는 정보가 ECB에서는 새어 나간다."""),
    ("md", """## 5. 키 없이 평문 바꾸기(학습용 모형)

암호문 `c`의 `pos`번 바이트를 바꿔, 복호화했을 때 그 자리 평문이 `old`(한 글자)에서 `new`(한 글자)가 되게 한 새 암호문을 돌려준다. 키스트림은 쓰지 않는다.

<details><summary>힌트</summary>

`bytearray(c)`로 바꾼 뒤 `t[pos] ^= ord(old) ^ ord(new)`.

</details>"""),
    ("todo", """def flip(c, pos, old, new):
    return ...""", """def flip(c, pos, old, new):
    t = bytearray(c)
    t[pos] ^= ord(old) ^ ord(new)
    return bytes(t)"""),
    ("run", """key, nonce = b"k" * 32, b"n" * 12
plain = b"to=bob amount=0000100"
c = xor(plain, keystream(key, nonce, len(plain)))
assert xor(flip(c, 14, "0", "9"), keystream(key, nonce, len(c))) == b"to=bob amount=9000100"
assert flip(c, 0, "t", "t") == c
print("통과")"""),
    ("sol", """XOR 기반 스트림 방식은 암호문 한 바이트와 평문 한 바이트가 1대1로 대응한다. 그래서 형식만 알면 키 없이도 그 자리 평문을 바꿀 수 있다(6-5절). 암호화는 무결성을 주지 않는다."""),
    ("md", """## 6. 암호화 후 MAC 열기

`seal`은 아래에 주어진다. `open_sealed`는 태그(`nonce + c`의 HMAC-SHA256)를 **먼저** `compare_digest`로 검사하고, 맞지 않으면 `None`, 맞으면 복호화한 평문을 돌려준다.

<details><summary>힌트</summary>

검사가 실패하면 `xor`를 부르기 전에 돌아간다. 키스트림 키는 `enc_key`, 태그 키는 `mac_key`다.

</details>"""),
    ("run", """def seal(enc_key, mac_key, nonce, plain):
    c = xor(plain, keystream(enc_key, nonce, len(plain)))
    return c, hmac.new(mac_key, nonce + c, "sha256").digest()
print("seal 준비")"""),
    ("todo", """def open_sealed(enc_key, mac_key, nonce, c, tag):
    return ...""", """def open_sealed(enc_key, mac_key, nonce, c, tag):
    if not hmac.compare_digest(hmac.new(mac_key, nonce + c, "sha256").digest(), tag):
        return None
    return xor(c, keystream(enc_key, nonce, len(c)))"""),
    ("run", """ek, mk, n = b"e" * 32, b"m" * 32, b"x" * 12
c, tag = seal(ek, mk, n, b"to=bob amount=0000100")
assert open_sealed(ek, mk, n, c, tag) == b"to=bob amount=0000100"
assert open_sealed(ek, mk, n, flip(c, 14, "0", "9"), tag) is None
assert open_sealed(ek, mk, b"y" * 12, c, tag) is None
print("통과")"""),
    ("sol", """태그를 먼저 검사하고 맞을 때만 복호화한다(6-6절). 태그에 논스까지 넣었기 때문에 논스를 바꿔치기해도 들킨다. 실제로는 이런 조립 대신 AES-GCM 같은 인증 암호를 라이브러리로 쓴다."""),
    ("md", """## 7. 키스트림을 두 번 쓰면

같은 키와 같은 논스로 만든 두 암호문 `c1`, `c2`와 공격자가 아는 평문 `p2`로 `p1`을 되찾아 돌려준다.

<details><summary>힌트</summary>

`xor(c1, c2)`는 `xor(p1, p2)`와 같다. 여기에 `p2`를 한 번 더 XOR한다.

</details>"""),
    ("todo", """def recover(c1, c2, p2):
    return ...""", """def recover(c1, c2, p2):
    return xor(xor(c1, c2), p2)"""),
    ("run", """ks = keystream(b"k" * 32, b"same-nonce!!", 15)
p1, p2 = b"pin=4821;to=bob", b"pin=0000;to=eve"
assert recover(xor(p1, ks), xor(p2, ks), p2) == p1
print("통과")"""),
    ("sol", """키를 몰라도 논스를 재사용하면 한쪽 평문으로 다른 쪽 평문이 나온다(6-7절). 논스와 IV는 암호화할 때마다 새로 정한다."""),
    ("md", """## 8. 키 만들기

`new_keys()`는 `secrets`로 암호화 키 32바이트, MAC 키 32바이트, IV 16바이트를 만들어 튜플로 돌려준다.

<details><summary>힌트</summary>

`secrets.token_bytes(32)`를 쓴다. `random`은 쓰지 않는다.

</details>"""),
    ("todo", """def new_keys():
    return ...""", """def new_keys():
    return secrets.token_bytes(32), secrets.token_bytes(32), secrets.token_bytes(16)"""),
    ("run", """k1 = new_keys()
k2 = new_keys()
assert [len(x) for x in k1] == [32, 32, 16]
assert k1[0] != k1[1] and k1 != k2
print("통과")"""),
    ("sol", """`random` 모듈은 시드가 같으면 같은 수열을 내므로 키에 쓰지 않는다. `secrets` 문서는 비밀에 이 모듈을 쓰라고 권한다(6-7절). 암호화 키와 MAC 키는 따로 만든다."""),
]
