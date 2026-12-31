CELLS = [
    ("md", """# 7장 실습 · 키 교환, 서명, 인증서 판정 규칙

7장의 계산과 openssl verify의 판정을 작은 함수로 만든다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 표준 라이브러리만 쓴다. 키 교환과 RSA는 원리를 보려는 **작은 수 모형**이라 실제로는 안전하지 않다."""),
    ("run", """import hashlib
DAY = 86400
print("준비 완료")"""),
    ("md", """## 1. 디피-헬만 공통 비밀

`shared(p, g, mine, theirs_public)`는 내 비밀 수 `mine`과 상대가 보낸 공개 값으로 공통 비밀을 계산한다. 공개 값은 `pow(g, x, p)`로 만든다.

<details><summary>힌트</summary>

공통 비밀은 `theirs_public ** mine mod p`다. `pow(theirs_public, mine, p)`를 쓴다.

</details>"""),
    ("todo", """def shared(p, g, mine, theirs_public):
    return ...""", """def shared(p, g, mine, theirs_public):
    return pow(theirs_public, mine, p)"""),
    ("run", """p, g = 23, 5
A, B = pow(g, 6, p), pow(g, 15, p)
assert (A, B) == (8, 19)
assert shared(p, g, 6, B) == shared(p, g, 15, A) == 2
assert shared(p, g, 4, pow(g, 3, p)) == shared(p, g, 3, pow(g, 4, p)) == 18
print("통과")"""),
    ("sol", """앨리스는 `B^a mod p`, 밥은 `A^b mod p`를 계산하고 둘 다 `g^(ab) mod p`가 된다(7-3절). 선 위로는 A와 B만 간다."""),
    ("md", """## 2. 작은 수는 뚫린다

도청자가 본 `p, g, A`로 `pow(g, x, p) == A`가 되는 가장 작은 양의 정수 x를 찾아 돌려준다. 없으면 None.

<details><summary>힌트</summary>

`range(1, p)`를 차례로 넣어 본다.

</details>"""),
    ("todo", """def find_secret(p, g, A):
    return ...""", """def find_secret(p, g, A):
    for x in range(1, p):
        if pow(g, x, p) == A:
            return x
    return None"""),
    ("run", """assert find_secret(23, 5, 8) == 6
assert find_secret(23, 5, 1) == 22
assert find_secret(7, 2, 3) is None
print("통과")"""),
    ("sol", """p가 23이면 22번만 시도하면 된다. 키 교환의 안전성은 이런 시도가 사실상 불가능할 만큼 수가 큰 데서 나온다(7-3절). 마지막 점검처럼 g가 모든 값을 만들지 못하는 경우도 있어서, 실제 표준은 p와 g를 신중하게 고른다."""),
    ("md", """## 3. 학습용 RSA 서명과 검증

`sign(n, d, msg)`는 `h = SHA-256(msg)를 정수로 바꿔 n으로 나눈 나머지`에 `pow(h, d, n)`을 돌려준다. `verify(n, e, msg, s)`는 `pow(s, e, n)`이 같은 h인지 돌려준다.

<details><summary>힌트</summary>

`int.from_bytes(hashlib.sha256(msg).digest(), "big") % n`이 h다.

</details>"""),
    ("todo", """def h(n, msg):
    return int.from_bytes(hashlib.sha256(msg).digest(), "big") % n

def sign(n, d, msg):
    return ...

def verify(n, e, msg, s):
    return ...""", """def h(n, msg):
    return int.from_bytes(hashlib.sha256(msg).digest(), "big") % n

def sign(n, d, msg):
    return pow(h(n, msg), d, n)

def verify(n, e, msg, s):
    return pow(s, e, n) == h(n, msg)"""),
    ("run", """n, e, d = 3233, 17, 2753
s = sign(n, d, b"to=bob amount=100\\n")
assert s == 449
assert verify(n, e, b"to=bob amount=100\\n", s) is True
assert verify(n, e, b"to=eve amount=900\\n", s) is False
print("통과")"""),
    ("sol", """서명에는 개인 키 d가, 검증에는 공개 키 (n, e)만 필요하다(7-4절). 실제 RSA 서명은 RFC 8017의 인코딩을 거치고 n이 훨씬 크다."""),
    ("md", """## 4. 와일드카드 이름 규칙

`name_ok(pattern, host)`는 RFC 9525의 규칙으로 판정한다. 대소문자는 무시한다. 와일드카드 `*`는 가장 왼쪽 이름표 **전체**일 때만 쓰고, 이름표 하나에만 맞는다. 그 밖의 위치에 `*`가 있으면 False.

<details><summary>힌트</summary>

`.`로 나눠 이름표 수를 비교한다. 첫 이름표가 정확히 `"*"`이면 나머지 이름표만 같으면 된다. 나머지 이름표에 `*`가 섞이면 False다.

</details>"""),
    ("todo", """def name_ok(pattern, host):
    return ...""", """def name_ok(pattern, host):
    p, hh = pattern.lower().split("."), host.lower().split(".")
    if len(p) != len(hh) or any("*" in label for label in p[1:]):
        return False
    return (p[0] == "*" or p[0] == hh[0]) and p[1:] == hh[1:]"""),
    ("run", """assert name_ok("*.lab.test", "www.lab.test") and name_ok("WWW.lab.test", "www.LAB.test")
assert not name_ok("*.lab.test", "a.www.lab.test")
assert not name_ok("*.lab.test", "lab.test")
assert not name_ok("www.*.test", "www.lab.test")
assert not name_ok("w*.lab.test", "www.lab.test")
print("통과")"""),
    ("sol", """`w*.lab.test`처럼 이름표 일부만 와일드카드인 경우도 이 규칙에서는 맞지 않는다. RFC 9525는 와일드카드가 가장 왼쪽 이름표의 전체 내용일 때만 허용한다(7-7절)."""),
    ("md", """## 5. 유효 기간

`in_period(cert, now)`는 `cert["nb"] <= now <= cert["na"]`이면 True다. RFC 5280은 유효 기간을 notBefore부터 notAfter까지, 두 시각을 포함해 정의한다.

<details><summary>힌트</summary>

경계 시각도 유효하다. `<`가 아니라 `<=`를 쓴다.

</details>"""),
    ("todo", """def in_period(cert, now):
    return ...""", """def in_period(cert, now):
    return cert["nb"] <= now <= cert["na"]"""),
    ("run", """c = {"nb": 10 * DAY, "na": 40 * DAY}
assert in_period(c, 10 * DAY) and in_period(c, 40 * DAY) and in_period(c, 20 * DAY)
assert not in_period(c, 40 * DAY + 1) and not in_period(c, 9 * DAY)
print("통과")"""),
    ("sol", """`-attime`으로 40일 뒤 시각을 주자 30일짜리 서버 인증서가 `error 10`(만료)으로 실패했다. 아직 notBefore 전인 인증서도 유효하지 않다."""),
    ("md", """## 6. openssl처럼 오류 번호로 판정하기

`verify_code(chain, trusted, host, now)`는 7-7절의 순서로 검사해 openssl 오류 번호를 돌려준다.

1. 이웃한 두 인증서마다 `cert["issuer"] == issuer["subject"]`이고 `issuer["ca"]`가 참이어야 한다. 아니면 20.
2. 체인 마지막 인증서의 `subject`가 `trusted`에 없으면 20.
3. 체인의 모든 인증서가 기간 안이어야 한다. 아니면 10.
4. 첫 인증서의 `san` 중 하나가 `name_ok`로 host에 맞아야 한다. 아니면 62.
5. 모두 통과하면 0.

<details><summary>힌트</summary>

`zip(chain, chain[1:])`로 이웃한 짝을 만든다. 4번과 5번 문제의 함수를 그대로 쓴다.

</details>"""),
    ("todo", """def verify_code(chain, trusted, host, now):
    return ...""", """def verify_code(chain, trusted, host, now):
    for cert, issuer in zip(chain, chain[1:]):
        if cert["issuer"] != issuer["subject"] or not issuer["ca"]:
            return 20
    if chain[-1]["subject"] not in trusted:
        return 20
    if not all(in_period(c, now) for c in chain):
        return 10
    if not any(name_ok(n, host) for n in chain[0]["san"]):
        return 62
    return 0"""),
    ("run", """root = {"subject": "Root", "issuer": "Root", "ca": True, "nb": 0, "na": 3650 * DAY}
inter = {"subject": "Inter", "issuer": "Root", "ca": True, "nb": 0, "na": 1825 * DAY}
server = {"subject": "www.lab.test", "issuer": "Inter", "ca": False, "nb": 0, "na": 30 * DAY, "san": ["www.lab.test", "lab.test"]}
full = [server, inter, root]
assert verify_code(full, {"Root"}, "www.lab.test", DAY) == 0
assert verify_code([server, root], {"Root"}, "www.lab.test", DAY) == 20
assert verify_code(full, set(), "www.lab.test", DAY) == 20
assert verify_code(full, {"Root"}, "evil.lab.test", DAY) == 62
assert verify_code(full, {"Root"}, "www.lab.test", 40 * DAY) == 10
fake_inter = dict(inter, ca=False)
assert verify_code([server, fake_inter, root], {"Root"}, "www.lab.test", DAY) == 20
print("통과")"""),
    ("sol", """openssl verify의 오류 20(발급자 없음), 10(만료), 62(이름 불일치)를 같은 순서로 재현했다. 발급자가 CA가 아니면 실제 openssl은 다른 번호를 낼 수 있지만, 이 모형은 "체인이 이어지지 않는다"로 묶어 20으로 둔다. 실제 검증기는 서명 값, 키 용도, 경로 길이 제한 등도 본다."""),
]
