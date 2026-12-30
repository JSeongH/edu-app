CELLS = [
    ("md", """# 4장 실습 · DNS 메시지와 HTTP 요청을 바이트로 읽기

4장에서 `dig`, tcpdump, `curl -v`로 본 메시지를 코드로 직접 만들고 나눈다. Docker 없이 Python 3.12 표준 라이브러리만 쓰고, 네트워크에는 접속하지 않는다. 빈칸 `...`를 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체 실행한다."""),
    ("run", """import re
import struct
from http.cookies import SimpleCookie

# 4-2절에서 만든 www.lab.test의 A 질의(질의 ID 0x1234, RD만 켬)
WWW_QUERY = bytes.fromhex("1234 0100 0001 0000 0000 0000"
                          "03 777777 03 6c6162 04 74657374 00 0001 0001")
print(len(WWW_QUERY), "바이트")"""),
    ("md", """## 1. 이름을 라벨 바이트로

도메인 이름을 질문 칸의 이름 바이트로 바꾼다. 점으로 나눈 라벨마다 **길이 한 바이트와 그 글자들**을 적고, 끝에 길이 0인 바이트를 붙인다(4-2절). RFC 1035 2.3.4절은 라벨을 63바이트 이하로 제한한다. 라벨이 63바이트를 넘거나 비어 있으면(`a..b`처럼) `ValueError`를 낸다. 이름은 ASCII 글자만 들어온다고 본다.

<details><summary>힌트</summary>

`name.split(".")`로 라벨을 나누고, 라벨마다 `bytes([len(raw)]) + raw`를 이어 붙인다. 마지막에 `b"\\x00"`을 더한다.

</details>"""),
    ("todo", """def encode_name(name):
    return ...""", """def encode_name(name):
    out = b""
    for label in name.split("."):
        raw = label.encode("ascii")
        if not 1 <= len(raw) <= 63:
            raise ValueError(f"라벨 길이 {len(raw)}: 1~63바이트여야 한다")
        out += bytes([len(raw)]) + raw
    return out + b"\\x00\""""),
    ("run", """assert encode_name("www.lab.test") == bytes.fromhex("03777777036c61620474657374 00".replace(" ", ""))
assert len(encode_name("www.lab.test")) == 14, "끝의 길이 0 바이트를 빠뜨리지 않는다"
assert encode_name("a" * 63 + ".test")[0] == 63
for bad in ["a" * 64 + ".test", "a..b"]:
    try:
        encode_name(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"{bad[:10]}…: ValueError가 나야 한다")
print("통과")"""),
    ("sol", """길이 바이트 하나는 0~255를 담을 수 있지만, RFC 1035는 라벨을 63바이트 이하로 정했다. 같은 RFC 4.1.4절은 라벨의 길이 바이트가 0 비트 두 개로 시작해야 하고, 첫 두 비트가 `11`인 2바이트 값은 이름 압축 포인터라고 적는다. 남은 6비트로 적을 수 있는 가장 큰 수가 63이다. 빈 라벨을 막지 않으면 이름 중간에 길이 0 바이트가 들어가 이름이 거기서 끝난 것으로 읽힌다."""),
    ("md", """## 2. A 질의 만들기

`build_query(name, qid, qtype=1)`은 12바이트 헤더와 질문 칸을 이어 붙인 질의 메시지를 돌려준다. 헤더는 질의 ID, 플래그 `0x0100`(RD만 켬), 질문 1개, 나머지 개수 0을 차례로 16비트 빅 엔디언으로 적는다. 질문 칸은 1번의 이름 뒤에 종류(QTYPE)와 클래스(IN = 1)를 2바이트씩 붙인다.

<details><summary>힌트</summary>

`struct.pack("!HHHHHH", qid, 0x0100, 1, 0, 0, 0)`이 헤더다. 질문 칸 끝은 `struct.pack("!HH", qtype, 1)`이다.

</details>"""),
    ("todo", """def build_query(name, qid, qtype=1):
    return ...""", """def build_query(name, qid, qtype=1):
    header = struct.pack("!HHHHHH", qid, 0x0100, 1, 0, 0, 0)
    return header + encode_name(name) + struct.pack("!HH", qtype, 1)"""),
    ("run", """assert build_query("www.lab.test", 0x1234) == WWW_QUERY
assert len(build_query("shop.lab.test", 1)) == 31
assert build_query("www.lab.test", 0xA30D, qtype=28)[:2] == b"\\xa3\\x0d", "질의 ID는 빅 엔디언"
assert build_query("www.lab.test", 1, qtype=28)[-4:] == b"\\x00\\x1c\\x00\\x01", "AAAA는 28"
print("통과")"""),
    ("sol", """4-2절과 같은 30바이트가 나온다. tcpdump의 질의 줄 끝 `(30)`이 IP·UDP 헤더를 뺀 이 길이다. 질의 ID를 `"<HHHHHH"`(리틀 엔디언)로 묶으면 `34 12`가 되어 받는 쪽은 다른 ID로 읽는다."""),
    ("md", """## 3. 플래그 풀기

헤더의 둘째 16비트 값(플래그)을 받아 `(켜진 플래그 이름 목록, 응답 코드 이름)`을 돌려준다. RFC 1035 4.1.1절의 그림에서 이 16비트는 가장 높은 비트부터 QR(1비트), Opcode(4비트), AA, TC, RD, RA(각 1비트), Z(3비트), RCODE(4비트) 순서다. 그래서 각 비트의 값은 아래 표와 같다.

| 이름 | QR | AA | TC | RD | RA |
|---|---|---|---|---|---|
| 값 | `0x8000` | `0x0400` | `0x0200` | `0x0100` | `0x0080` |

이름은 `dig`처럼 소문자로, 위 표의 순서(`qr aa tc rd ra`)로 담는다. RCODE는 맨 아래 4비트이고, 이름은 아래 `RCODES`에서 찾는다. `RCODES`에 없는 값이면 `"RCODE7"`처럼 `RCODE`에 숫자를 붙인다.

<details><summary>힌트</summary>

`[name for name, bit in BITS if flags & bit]`로 이름을 모은다. RCODE는 `flags & 0x000F`다.

</details>"""),
    ("run", """BITS = [("qr", 0x8000), ("aa", 0x0400), ("tc", 0x0200), ("rd", 0x0100), ("ra", 0x0080)]
RCODES = {0: "NOERROR", 1: "FORMERR", 2: "SERVFAIL", 3: "NXDOMAIN", 4: "NOTIMP", 5: "REFUSED"}"""),
    ("todo", """def decode_flags(flags):
    return ...""", """def decode_flags(flags):
    names = [name for name, bit in BITS if flags & bit]
    code = flags & 0x000F
    return names, RCODES.get(code, f"RCODE{code}")"""),
    ("run", """assert decode_flags(0x0100) == (["rd"], "NOERROR"), "4-2절의 질의"
assert decode_flags(0x8580) == (["qr", "aa", "rd", "ra"], "NOERROR"), "www.lab.test 응답"
assert decode_flags(0x8183) == (["qr", "rd", "ra"], "NXDOMAIN"), "nope.lab.test 응답"
assert decode_flags(0x8185)[1] == "REFUSED"
assert decode_flags(0x8007) == (["qr"], "RCODE7")
print("통과")"""),
    ("sol", """`0x8580`은 2진수 `1000 0101 1000 0000`이라 QR, AA, RD, RA가 켜져 있고 RCODE는 0이다. 4-3절 `dig`의 `flags: qr aa rd ra`, `status: NOERROR`와 같다. 없는 이름의 응답은 AA가 꺼지고 RCODE가 3이었다."""),
    ("md", """## 4. 질문 칸 읽기

메시지 `msg`와 질문 칸이 시작하는 위치 `offset`을 받아 `(이름, 종류, 클래스, 다음 칸의 위치)`를 돌려준다. 이름은 점으로 이은 문자열이다(끝 점은 붙이지 않는다). 길이 바이트를 읽고 그만큼 글자를 읽기를 길이 0 바이트가 나올 때까지 되풀이한 뒤, 종류와 클래스 2바이트씩을 읽는다. 이 실습의 메시지에는 압축 포인터가 없다고 본다.

<details><summary>힌트</summary>

`n = msg[offset]`가 길이다. `msg[offset + 1:offset + 1 + n]`이 라벨이고, `offset += 1 + n`으로 넘어간다. 끝나면 `struct.unpack("!HH", msg[offset:offset + 4])`.

</details>"""),
    ("todo", """def read_question(msg, offset):
    return ...""", """def read_question(msg, offset):
    labels = []
    while msg[offset] != 0:
        n = msg[offset]
        labels.append(msg[offset + 1:offset + 1 + n].decode("ascii"))
        offset += 1 + n
    offset += 1
    qtype, qclass = struct.unpack("!HH", msg[offset:offset + 4])
    return ".".join(labels), qtype, qclass, offset + 4"""),
    ("run", """assert read_question(WWW_QUERY, 12) == ("www.lab.test", 1, 1, 30)
q = build_query("shop.lab.test", 7, qtype=28)
assert read_question(q, 12) == ("shop.lab.test", 28, 1, len(q))
two = WWW_QUERY + encode_name("lab.test") + struct.pack("!HH", 5, 1)
name, qtype, qclass, nxt = read_question(two, 12)
assert nxt == 30 and read_question(two, nxt)[:3] == ("lab.test", 5, 1), "다음 칸의 위치에서 이어 읽는다"
print("통과")"""),
    ("sol", """다음 칸의 위치를 돌려주면 질문 뒤의 답 칸을 같은 방식으로 이어 읽을 수 있다. 실제 응답의 답 칸 이름은 대개 질문의 이름을 가리키는 2바이트 압축 포인터(첫 두 비트가 `11`)라서, 응답 전체를 읽으려면 포인터를 따라가는 처리가 더 필요하다(RFC 1035 4.1.4절)."""),
    ("md", """## 5. HTTP 요청 나누기

HTTP/1.1 요청 바이트를 받아 `(메서드, 대상, 버전, 머리 사전, 본문)`을 돌려준다. 첫 `\\r\\n\\r\\n`에서 머리와 나머지를 가르고, 첫 줄을 공백으로 나눠 요청 줄을 읽는다. 머리 줄은 `이름: 값`이다. 머리 이름은 대소문자를 가리지 않으므로 사전의 열쇠는 **소문자**로 바꿔 둔다. 본문은 `content-length` 값만큼만 읽는다. 그 머리가 없으면 본문은 `b""`다. 뒤에 바이트가 더 있어도 그것은 다음 요청이므로 본문에 넣지 않는다.

<details><summary>힌트</summary>

`head, rest = raw.split(b"\\r\\n\\r\\n", 1)` 뒤 `rest[:int(fields.get("content-length", 0))]`.

</details>"""),
    ("todo", """def parse_request(raw):
    return ...""", """def parse_request(raw):
    head, rest = raw.split(b"\\r\\n\\r\\n", 1)
    lines = head.decode("ascii").split("\\r\\n")
    method, target, version = lines[0].split(" ")
    fields = {}
    for line in lines[1:]:
        name, value = line.split(":", 1)
        fields[name.strip().lower()] = value.strip()
    body = rest[:int(fields.get("content-length", 0))]
    return method, target, version, fields, body"""),
    ("run", """login = (b"POST /login HTTP/1.1\\r\\nHost: www.lab.test\\r\\nContent-Length: 25\\r\\n"
         b"Content-Type: application/x-www-form-urlencoded\\r\\n\\r\\nuser=kim&password=hunter2")
m, t, v, f, body = parse_request(login)
assert (m, t, v) == ("POST", "/login", "HTTP/1.1")
assert f["host"] == "www.lab.test" and f["content-type"].startswith("application/")
assert body == b"user=kim&password=hunter2"
get = b"GET /memo HTTP/1.1\\r\\nhost: www.lab.test\\r\\nCookie: sid=ab12\\r\\n\\r\\n"
assert parse_request(get)[3] == {"host": "www.lab.test", "cookie": "sid=ab12"}
assert parse_request(get)[4] == b"", "Content-Length가 없으면 본문은 비어 있다"
two = login + b"GET /memo HTTP/1.1\\r\\nHost: www.lab.test\\r\\n\\r\\n"
assert parse_request(two)[4] == b"user=kim&password=hunter2", "다음 요청은 본문이 아니다"
print("통과")"""),
    ("sol", """한 TCP 연결로 요청이 여러 개 이어 올 수 있으므로, 본문의 끝은 `Content-Length`로 안다(이 노트북은 `Transfer-Encoding`을 다루지 않는다). 빈 줄 뒤를 모두 본문으로 읽으면 마지막 점검처럼 다음 요청까지 본문에 섞인다. 머리 이름을 소문자로 맞춘 것은 `curl`이 `Host`, 다른 프로그램이 `host`로 보내도 같은 머리로 읽기 위해서다."""),
    ("md", """## 6. 쿠키 머리 읽기

`Cookie` 머리의 값(예: `theme=dark; sid=ab12`)을 받아 `{이름: 값}` 사전을 돌려준다. 쌍은 `; `로 나뉘고, 각 쌍은 **첫** `=`에서 이름과 값으로 나뉜다. 값에 `=`가 들어 있을 수 있다. 빈 문자열이면 빈 사전이다. 결과는 `SimpleCookie`로 읽은 값과 같아야 한다.

<details><summary>힌트</summary>

`for pair in header.split("; ")` 안에서 `name, value = pair.split("=", 1)`.

</details>"""),
    ("todo", """def parse_cookie(header):
    return ...""", """def parse_cookie(header):
    jar = {}
    if not header:
        return jar
    for pair in header.split("; "):
        name, value = pair.split("=", 1)
        jar[name] = value
    return jar"""),
    ("run", """def by_simplecookie(header):
    return {name: morsel.value for name, morsel in SimpleCookie(header).items()}

cases = ["sid=ab12", "theme=dark; sid=ab12", "sid=a78df7848f457c903c2d8f5b09a8ef75; lang=ko", "tok=YWJj=="]
for header in cases:
    assert parse_cookie(header) == by_simplecookie(header), header
assert parse_cookie("tok=YWJj==")["tok"] == "YWJj==", "첫 = 에서만 나눈다"
assert parse_cookie("") == {}
print("통과")"""),
    ("sol", """`pair.split("=")`처럼 모든 `=`에서 나누면 Base64 값 `YWJj==`가 잘린다. 서버는 이렇게 읽은 `sid` 값 하나로 사용자를 정한다(4-6절). 실제 서버에서는 따옴표로 감싼 값 같은 경우까지 다루는 `SimpleCookie`를 쓰는 편이 안전하다."""),
    ("md", """## 7. 평문 캡처에서 비밀 찾기

`tcpdump -A`가 찍은 글자를 받아 `(비밀번호 목록, 세션 ID 목록)`을 돌려준다. 비밀번호는 `password=` 뒤의 영문 소문자와 숫자이고, 세션 ID는 `sid=` 뒤의 16진수 글자다. 두 목록 모두 처음 나온 순서대로 담고, 같은 값은 한 번만 담는다. 아래 `CAPTURE`는 4-7절의 대화를 흉내 내 만든 글이다(실제 캡처 파일이 아니다). 패킷 머리 자리의 글자가 섞여 있다.

<details><summary>힌트</summary>

`re.findall(r"password=([a-z0-9]+)", text)`로 모은 뒤 `list(dict.fromkeys(...))`로 순서를 지키며 겹침을 없앤다.

</details>"""),
    ("run", """CAPTURE = \"\"\"IP 10.77.4.4.41000 > 10.77.4.3.80: Flags [P.]: POST /login HTTP/1.1
E....@.@.M..
POST /login HTTP/1.1
Host: www.lab.test
Content-Length: 25

user=kim&password=hunter2
IP 10.77.4.3.80 > 10.77.4.4.41000: Flags [P.]: HTTP/1.1 200 OK
Set-Cookie: sid=0f3a9c1d2b4e5f60718293a4b5c6d7e8; Path=/
IP 10.77.4.4.41002 > 10.77.4.3.80: Flags [P.]: GET /memo HTTP/1.1
Cookie: sid=0f3a9c1d2b4e5f60718293a4b5c6d7e8
\"\"\""""),
    ("todo", """def find_secrets(text):
    return ...""", """def find_secrets(text):
    passwords = list(dict.fromkeys(re.findall(r"password=([a-z0-9]+)", text)))
    sids = list(dict.fromkeys(re.findall(r"sid=([0-9a-f]+)", text)))
    return passwords, sids"""),
    ("run", """pw, sids = find_secrets(CAPTURE)
assert pw == ["hunter2"]
assert sids == ["0f3a9c1d2b4e5f60718293a4b5c6d7e8"], "Set-Cookie와 Cookie의 같은 값은 한 번만"
assert find_secrets("sid=aa password=x1 sid=bb sid=aa") == (["x1"], ["aa", "bb"])
assert find_secrets("GET / HTTP/1.1") == ([], [])
print("통과")"""),
    ("sol", """4-7절의 `sort -u | wc -l`이 1이었던 것처럼, 서버가 준 `Set-Cookie`와 클라이언트가 돌려보낸 `Cookie`에는 같은 세션 ID가 실린다. 평문이면 이렇게 짧은 정규식 두 개로 비밀번호와 살아 있는 세션 ID를 모두 얻는다. TLS로 감싸면(→8장) 같은 자리의 관찰자에게는 암호문만 보여 이 함수가 아무것도 찾지 못한다."""),
]
