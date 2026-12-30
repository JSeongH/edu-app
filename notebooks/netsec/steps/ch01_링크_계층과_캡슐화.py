CELLS = [
    ("md", """# 1장 실습 · 프레임을 바이트로 읽기

1장 실험망에서 캡처한 프레임을 바이트열로 받아 이더넷·ARP 헤더를 꺼낸다. Docker 없이 Python 3.12 표준 라이브러리만 쓴다. 빈칸 `...`를 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체 실행한다."""),
    ("run", """import struct

# 1-6절에서 캡처한 ARP 요청과 응답(tcpdump -xx로 찍은 16진수)
REQUEST = bytes.fromhex("ffffffffffff02000a4d010308060001080006040001"
                        "02000a4d01030a4d0103000000000000" "0a4d0102")
REPLY = bytes.fromhex("02000a4d010302000a4d010208060001080006040002"
                      "02000a4d01020a4d010202000a4d0103" "0a4d0103")
print(len(REQUEST), len(REPLY))"""),
    ("md", """## 1. MAC 주소를 문자열로

6바이트를 `02:00:0a:4d:01:03`처럼 16진수 두 자리씩 콜론으로 이어 돌려준다. 한 자리 수(예: 2)도 `02`처럼 두 자리로 쓴다.

<details><summary>힌트</summary>

`f"{x:02x}"`는 정수 x를 두 자리 소문자 16진수로 쓴다. `":".join(...)`으로 잇는다.

</details>"""),
    ("todo", """def mac(b):
    return ...""", """def mac(b):
    return ":".join(f"{x:02x}" for x in b)"""),
    ("run", """assert mac(bytes([2, 0, 10, 77, 1, 3])) == "02:00:0a:4d:01:03"
assert mac(b"\\xff" * 6) == "ff:ff:ff:ff:ff:ff"
print("통과")"""),
    ("sol", """`02x`의 0은 빈자리를 0으로 채우라는 뜻이다. 이것이 없으면 `2:0:a:4d:1:3`처럼 자릿수가 들쑥날쑥해진다."""),
    ("md", """## 2. 이더넷 헤더 꺼내기

프레임 앞 14바이트에서 `(목적지 MAC 문자열, 출발지 MAC 문자열, 이더넷 타입 정수)`를 돌려준다. 이더넷 타입은 네트워크 바이트 순서(`!`)의 2바이트(`H`)다.

<details><summary>힌트</summary>

`struct.unpack("!6s6sH", frame[:14])`는 6바이트, 6바이트, 2바이트 정수 셋을 돌려준다.

</details>"""),
    ("todo", """def ethernet(frame):
    return ...""", """def ethernet(frame):
    dst, src, etype = struct.unpack("!6s6sH", frame[:14])
    return mac(dst), mac(src), etype"""),
    ("run", """assert ethernet(REQUEST) == ("ff:ff:ff:ff:ff:ff", "02:00:0a:4d:01:03", 0x0806)
assert ethernet(REPLY) == ("02:00:0a:4d:01:03", "02:00:0a:4d:01:02", 0x0806)
print("통과")"""),
    ("sol", """`!` 없이 `6s6sH`로 읽으면 이 컴퓨터의 바이트 순서(대개 작은 자리 먼저)로 읽어 `0x0806`이 `0x0608`이 된다. 네트워크 헤더는 항상 `!`로 읽는다."""),
    ("md", """## 3. ARP 메시지 꺼내기

프레임의 14번째 바이트부터 28바이트가 ARP 메시지다. `{"op": "request" 또는 "reply", "sender_ip": 문자열, "target_ip": 문자열, "sender_mac": 문자열}` 사전을 돌려준다. 연산 1은 요청, 2는 응답이다.

<details><summary>힌트</summary>

형식 `"!HHBBH6s4s6s4s"`로 아홉 칸을 읽는다. IP 4바이트는 `".".join(str(x) for x in b)`로 문자열이 된다.

</details>"""),
    ("todo", """def arp(frame):
    return ...""", """def arp(frame):
    hrd, pro, hln, pln, op, sha, spa, tha, tpa = struct.unpack("!HHBBH6s4s6s4s", frame[14:42])
    ip = lambda b: ".".join(str(x) for x in b)
    return {"op": {1: "request", 2: "reply"}[op], "sender_ip": ip(spa),
            "target_ip": ip(tpa), "sender_mac": mac(sha)}"""),
    ("run", """assert arp(REQUEST) == {"op": "request", "sender_ip": "10.77.1.3", "target_ip": "10.77.1.2", "sender_mac": "02:00:0a:4d:01:03"}
assert arp(REPLY)["op"] == "reply" and arp(REPLY)["sender_mac"] == "02:00:0a:4d:01:02"
print("통과")"""),
    ("sol", """응답에서는 보낸 쪽이 server(`10.77.1.2`)이고 대상이 client다. RFC 826대로 요청의 보낸 쪽과 대상 칸을 바꿔 채운 모양이다."""),
    ("md", """## 4. 캡슐화 크기 계산

ping 데이터 크기를 받아 `(ICMP 메시지, IP 패킷, 이더넷 프레임)` 크기 튜플을 돌려준다. ICMP 헤더 8, IP 헤더 20, 이더넷 헤더 14바이트다.

<details><summary>힌트</summary>

아래층으로 갈수록 그 층의 헤더를 한 번씩 더한다.

</details>"""),
    ("todo", """def sizes(data):
    return ...""", """def sizes(data):
    icmp = 8 + data
    ip = 20 + icmp
    return icmp, ip, 14 + ip"""),
    ("run", """assert sizes(56) == (64, 84, 98)
assert sizes(0) == (8, 28, 42)
print("통과")"""),
    ("sol", """데이터 0바이트여도 헤더만으로 42바이트 프레임이 된다. ARP 프레임과 같은 크기인 것은 우연이다(ARP는 이더넷 14 + ARP 28)."""),
    ("md", """## 5. 브리지 전달 모형

`(출발지, 목적지)` MAC 쌍의 목록을 차례로 처리해, 프레임마다 나가는 포트 이름의 정렬된 리스트를 모아 돌려준다. `ports`는 MAC → 포트 이름 사전이다. 출발지를 먼저 배우고, 목적지를 알면 그 포트로만, 모르면(브로드캐스트 포함) 들어온 포트를 뺀 모든 포트로 보낸다.

<details><summary>힌트</summary>

전달 표 `fdb`는 빈 사전에서 시작한다. 브로드캐스트 주소는 출발지로 쓰이지 않으므로 표에 들어갈 일이 없다.

</details>"""),
    ("todo", """def forward(frames, ports):
    return ...""", """def forward(frames, ports):
    fdb, out = {}, []
    for src, dst in frames:
        fdb[src] = ports[src]
        if dst in fdb:
            out.append([fdb[dst]])
        else:
            out.append(sorted(p for m, p in ports.items() if m != src))
    return out"""),
    ("run", """P = {"a": "pa", "b": "pb", "c": "pc"}
assert forward([("a", "ff"), ("b", "a"), ("a", "b")], P) == [["pb", "pc"], ["pa"], ["pb"]]
assert forward([("a", "b")], P) == [["pb", "pc"]]
print("통과")"""),
    ("sol", """두 번째 점검은 목적지 b를 아직 배우지 않은 경우다. 유니캐스트라도 모르는 목적지는 넘치게 보내므로, 이때는 c도 프레임을 받는다."""),
    ("md", """## 6. MTU 안의 최대 데이터

MTU를 받아 `ping -M do -s N`이 통과하는 가장 큰 N을 돌려준다(IP 옵션 없음).

<details><summary>힌트</summary>

MTU는 IP 패킷의 최대 크기다. 이더넷 헤더는 빼지 않는다.

</details>"""),
    ("todo", """def max_ping(mtu):
    return ...""", """def max_ping(mtu):
    return mtu - 20 - 8"""),
    ("run", """assert max_ping(1500) == 1472
assert max_ping(1420) == 1392
print("통과")"""),
    ("sol", """1500에서 IP 헤더 20과 ICMP 헤더 8을 빼면 1472다. 16장에서 터널이 MTU를 줄이면 이 값도 함께 줄어든다."""),
]
