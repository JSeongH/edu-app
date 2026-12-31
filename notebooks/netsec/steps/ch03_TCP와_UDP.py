CELLS = [
    ("md", """# 3장 실습 · TCP 플래그, 순서 번호, 에코 서버

3장에서 캡처로 본 TCP의 규칙을 코드로 옮긴다. Docker 없이 Python 3.12 표준 라이브러리만 쓴다. 소켓은 `127.0.0.1`의 빈 포트(포트 0)에만 연다. 빈칸 `...`를 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체 실행한다."""),
    ("run", """import socket
import struct
import threading

# RFC 9293 헤더 그림의 제어 비트를 낮은 비트부터 적었다(3-9절)
NAMES = ["FIN", "SYN", "RST", "PSH", "ACK", "URG", "ECE", "CWR"]
print(len(NAMES), "개의 제어 비트")"""),
    ("md", """## 1. 플래그 바이트를 이름으로

플래그 바이트(0~255)를 받아 켜진 비트의 이름을 **낮은 비트부터** 담은 리스트를 돌려준다. 켜진 비트가 없으면 빈 리스트다.

<details><summary>힌트</summary>

`enumerate(NAMES)`로 비트 번호 `i`와 이름을 함께 돌고, `byte >> i & 1`이 1인 이름만 모은다.

</details>"""),
    ("todo", """def flag_names(byte):
    return ...""", """def flag_names(byte):
    return [name for i, name in enumerate(NAMES) if byte >> i & 1]"""),
    ("run", """assert flag_names(0x02) == ["SYN"] and flag_names(0x12) == ["SYN", "ACK"]
assert flag_names(0x19) == ["FIN", "PSH", "ACK"] and flag_names(0) == []
assert flag_names(0xFF) == NAMES
print("통과")"""),
    ("sol", """FIN이 0번 비트(값 1), SYN이 1번 비트(값 2)다. 3장 캡처의 `S.`가 `0x12`, `R.`가 `0x14`다."""),
    ("md", """## 2. 이름을 플래그 바이트로

이름 목록을 받아 플래그 바이트를 돌려준다. 같은 이름이 두 번 들어 있어도 그 비트는 한 번만 켠다. 없는 이름이 들어 있으면 `ValueError`가 나도 된다.

<details><summary>힌트</summary>

더하기 대신 비트 OR(`|`)로 모으면 같은 비트를 두 번 켜도 값이 변하지 않는다. 비트 번호는 `NAMES.index(name)`이다.

</details>"""),
    ("todo", """def flag_byte(names):
    return ...""", """def flag_byte(names):
    b = 0
    for name in names:
        b |= 1 << NAMES.index(name)
    return b"""),
    ("run", """assert flag_byte(["SYN", "ACK"]) == 0x12 and flag_byte(["RST", "ACK"]) == 0x14
assert flag_byte(["ACK", "ACK"]) == 0x10, "같은 이름은 한 번만 켠다"
assert flag_byte([]) == 0
for b in range(256):
    assert flag_byte(flag_names(b)) == b
print("통과")"""),
    ("sol", """`sum(1 << NAMES.index(n) for n in names)`도 이름이 겹치지 않으면 같은 값을 준다. 그러나 `["ACK", "ACK"]`는 16 + 16 = 32가 되어 URG 비트를 켠 것처럼 바뀐다. 마지막 점검은 1번 함수와 2번 함수가 서로 거꾸로인지 256개 바이트 모두에서 확인한다."""),
    ("md", """## 3. tcpdump 표기로

플래그 바이트를 tcpdump의 `Flags [...]` 안 글자로 바꾼다. 이 실습에서는 FIN, SYN, RST, PSH, ACK 다섯 비트만 다룬다. tcpdump 매뉴얼의 표기대로 FIN은 `F`, SYN은 `S`, RST는 `R`, PSH는 `P`, ACK는 `.`이다. 여러 개가 켜지면 `F`, `S`, `R`, `P`, `.`의 순서로 이어 붙인다(3장 캡처의 `S.`, `P.`, `F.`, `R.`이 이 순서다). 아무 비트도 없으면 매뉴얼대로 `none`을 돌려준다.

<details><summary>힌트</summary>

`[("FIN", "F"), ("SYN", "S"), ("RST", "R"), ("PSH", "P"), ("ACK", ".")]` 순서로 돌며, 켜진 이름의 글자만 이어 붙인다.

</details>"""),
    ("todo", """def tcpdump_flags(byte):
    return ...""", """def tcpdump_flags(byte):
    letters = [("FIN", "F"), ("SYN", "S"), ("RST", "R"), ("PSH", "P"), ("ACK", ".")]
    on = flag_names(byte)
    text = "".join(ch for name, ch in letters if name in on)
    return text or "none\""""),
    ("run", """seen = {0x02: "S", 0x12: "S.", 0x10: ".", 0x18: "P.", 0x11: "F.", 0x14: "R."}
for b, text in seen.items():
    assert tcpdump_flags(b) == text, (hex(b), tcpdump_flags(b))
assert tcpdump_flags(0) == "none"
print("통과")"""),
    ("sol", """ACK만 켜진 `0x10`이 `.` 한 글자다. 캡처에서 `Flags [.]`가 데이터 없는 확인 응답이다."""),
    ("md", """## 4. 다음 확인 응답 번호

받은 세그먼트의 순서 번호 `seq`, 데이터 길이 `length`, SYN·FIN이 켜졌는지를 받아, 받는 쪽이 돌려보낼 확인 응답 번호를 계산한다. 3-5절의 규칙대로 SYN과 FIN은 각각 번호 하나를 쓴다. 순서 번호는 32비트라 2³²에서 다시 0으로 돌아간다.

<details><summary>힌트</summary>

`seq + length + (1 if syn else 0) + (1 if fin else 0)`을 `2**32`로 나눈 나머지다.

</details>"""),
    ("todo", """def next_ack(seq, length, syn=False, fin=False):
    return ...""", """def next_ack(seq, length, syn=False, fin=False):
    return (seq + length + int(syn) + int(fin)) % 2**32"""),
    ("run", """isn = 2480710588                        # 3-4절 sample의 클라이언트 ISN
assert next_ack(isn, 0, syn=True) == isn + 1
assert next_ack(1, 6) == 7 and next_ack(7, 0, fin=True) == 8   # 상대 번호
assert next_ack(2**32 - 1, 0, syn=True) == 0, "32비트에서 돌아간다"
print("통과")"""),
    ("sol", """3장 캡처의 `ack 2480710589`, `ack 7`, `ack 8`이 차례로 첫째, 둘째, 셋째 점검이다. 넷째 점검처럼 ISN이 2³²에 가까우면 번호가 0으로 돌아간다."""),
    ("md", """## 5. TCP 헤더 꺼내기

TCP 헤더 바이트열에서 `(출발지 포트, 목적지 포트, 순서 번호, 확인 응답 번호, 헤더 길이(바이트), 플래그 이름 리스트)`를 꺼낸다. RFC 9293의 헤더는 포트 둘(각 16비트), 순서 번호와 확인 응답 번호(각 32비트) 뒤에 한 바이트가 온다. 그 바이트의 위쪽 4비트가 **데이터 오프셋**(Data Offset)으로, 헤더 길이를 32비트(4바이트) 단위로 센 값이다. 그다음 바이트(0부터 세면 13번째)가 플래그다. 모든 값은 네트워크 바이트 순서(빅 엔디언)다.

<details><summary>힌트</summary>

`struct.unpack("!HHIIBB", data[:14])`로 앞 14바이트를 한 번에 푼다. 데이터 오프셋은 `off >> 4`이고, 바이트로는 4를 곱한다.

</details>"""),
    ("todo", """def parse_tcp(data):
    return ...""", """def parse_tcp(data):
    sport, dport, seq, ack, off, fl = struct.unpack("!HHIIBB", data[:14])
    return sport, dport, seq, ack, (off >> 4) * 4, flag_names(fl)"""),
    ("run", """syn = struct.pack("!HHIIBBHHH", 40000, 9000, 2480710588, 0, 0xA0, 0x02, 64240, 0, 0) + bytes(20)
synack = struct.pack("!HHIIBBHHH", 9000, 40000, 2877598484, 2480710589, 0xA0, 0x12, 65160, 0, 0) + bytes(20)
plain = struct.pack("!HHIIBBHHH", 40000, 9000, 2480710595, 2877598485, 0x50, 0x11, 63, 0, 0)
assert parse_tcp(syn) == (40000, 9000, 2480710588, 0, 40, ["SYN"])
assert parse_tcp(synack) == (9000, 40000, 2877598484, 2480710589, 40, ["SYN", "ACK"])
assert parse_tcp(plain)[4] == 20 and parse_tcp(plain)[5] == ["FIN", "ACK"]
print("통과")"""),
    ("sol", """`0xA0`의 위쪽 4비트는 10이라 헤더가 40바이트다. 고정 헤더 20바이트에 3장 SYN에 붙어 있던 `mss`, `sackOK`, `TS`, `wscale` 같은 옵션 20바이트가 더해진 크기다. 옵션이 없는 `0x50`은 5 × 4 = 20바이트다. 4를 곱하지 않으면 10이나 5가 나온다."""),
    ("md", """## 6. 로컬 에코 서버

`echo_once(data)`를 완성한다. `127.0.0.1`의 포트 0으로 듣는 서버 소켓을 만들고, 다른 스레드에서 연결 하나를 받아 받은 바이트를 대문자로 바꿔 돌려준다. 클라이언트는 `data`를 보내고 답을 받는다. 함수는 `(서버 포트, 서버가 본 클라이언트 포트, 받은 답)`을 돌려준다. 끝나면 소켓을 모두 닫는다.

<details><summary>힌트</summary>

3-2절 코드와 같은 구조다. `srv.getsockname()[1]`이 서버 포트, `accept()`가 돌려준 `peer[1]`이 클라이언트 포트다. 스레드가 끝난 뒤(`join`) 값을 돌려준다.

</details>"""),
    ("todo", """def echo_once(data):
    return ...""", """def echo_once(data):
    srv = socket.create_server(("127.0.0.1", 0))
    port = srv.getsockname()[1]
    seen = {}

    def serve():
        conn, peer = srv.accept()
        with conn:
            conn.sendall(conn.recv(1024).upper())
        seen["peer"] = peer

    t = threading.Thread(target=serve)
    t.start()
    with socket.create_connection(("127.0.0.1", port), timeout=2) as c:
        c.sendall(data)
        reply = c.recv(1024)
    t.join()
    srv.close()
    return port, seen["peer"][1], reply"""),
    ("run", """port, client_port, reply = echo_once(b"hello")
assert reply == b"HELLO"
assert port != 0, "포트 0을 주면 운영체제가 실제 빈 포트를 고른다"
assert client_port != port, "클라이언트 쪽 포트는 운영체제가 따로 골랐다"
assert echo_once(b"tcp")[2] == b"TCP"
print("통과")"""),
    ("sol", """서버 소켓 하나가 듣고, `accept()`가 연결마다 새 소켓을 돌려준다. 두 번 부르면 서버 포트도 매번 새로 받으므로 다른 실습과 포트가 부딪히지 않는다. 연결 하나는 서버와 클라이언트의 주소·포트 네 값으로 정해진다(3-2절)."""),
]
