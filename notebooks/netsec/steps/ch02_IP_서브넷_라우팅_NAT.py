CELLS = [
    ("md", """# 2장 실습 · 서브넷, 라우팅, NAT를 코드로

2장에서 실험망으로 본 규칙을 코드로 옮긴다. Docker 없이 Python 3.12 표준 라이브러리만 쓴다. 빈칸 `...`를 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체 실행한다."""),
    ("run", """import ipaddress

def ip(s):
    return int(ipaddress.ip_address(s))

def dotted(n):
    return str(ipaddress.ip_address(n))

print(ip("10.77.2.9"), dotted(172756233))"""),
    ("md", """## 1. 접두사 길이로 마스크 만들기

접두사 길이 0~32를 받아 32비트 마스크 정수를 돌려준다. 앞 `prefix`비트가 1이고 나머지가 0이다.

<details><summary>힌트</summary>

`0xFFFFFFFF << (32 - prefix)`는 32비트를 넘는 비트가 생기므로 `& 0xFFFFFFFF`로 자른다. prefix가 0이면 마스크도 0이다.

</details>"""),
    ("todo", """def mask(prefix):
    return ...""", """def mask(prefix):
    return (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF"""),
    ("run", """assert dotted(mask(28)) == "255.255.255.240" and dotted(mask(24)) == "255.255.255.0"
assert mask(0) == 0 and mask(32) == 0xFFFFFFFF
print("통과")"""),
    ("sol", """`<<`는 비트를 왼쪽으로 민다. Python 정수에는 크기 제한이 없어서 32비트 밖으로 밀린 비트가 사라지지 않으므로 직접 잘라 낸다."""),
    ("md", """## 2. 네트워크 주소, 브로드캐스트 주소, 호스트 수

`"10.77.2.9/28"` 같은 문자열을 받아 `(네트워크 주소, 브로드캐스트 주소, 호스트 수)`를 돌려준다. 주소는 점 표기 문자열이다. 호스트 수는 `ipaddress`의 `hosts()`와 같은 규칙을 따른다. 보통은 네트워크·브로드캐스트 주소를 빼지만, `/31`은 두 주소 모두, `/32`는 그 주소 하나를 호스트로 센다.

<details><summary>힌트</summary>

`addr, p = s.split("/")`로 나눈다. 네트워크 = 주소 AND 마스크, 브로드캐스트 = 네트워크 OR (마스크를 뒤집은 것 AND 0xFFFFFFFF).

</details>"""),
    ("todo", """def net_info(s):
    return ...""", """def net_info(s):
    addr, p = s.split("/")
    p = int(p)
    m = mask(p)
    network = ip(addr) & m
    broadcast = network | (~m & 0xFFFFFFFF)
    size = 2 ** (32 - p)
    hosts = size if p >= 31 else size - 2
    return dotted(network), dotted(broadcast), hosts"""),
    ("run", """assert net_info("10.77.2.9/28") == ("10.77.2.0", "10.77.2.15", 14)
assert net_info("192.168.5.77/27") == ("192.168.5.64", "192.168.5.95", 30)
assert net_info("10.0.0.1/31")[2] == 2 and net_info("10.0.0.1/32")[2] == 1
for s in ["172.16.1.10/24", "10.77.3.5/29", "10.1.2.3/31"]:
    n = ipaddress.ip_network(s, strict=False)
    assert net_info(s) == (str(n.network_address), str(n.broadcast_address), len(list(n.hosts())))
print("통과")"""),
    ("sol", """`/31`과 `/32`에서 두 주소를 빼면 0개나 음수가 되어 쓸 수 없다. `ipaddress`는 이 둘을 따로 다룬다. 마지막 점검은 직접 만든 함수를 표준 라이브러리와 대조한다."""),
    ("md", """## 3. 주소 묶음을 담는 가장 작은 서브넷

주소 문자열 목록을 받아, 모두를 담는 가장 긴 접두사의 망을 `"a.b.c.d/p"` 문자열로 돌려준다.

<details><summary>힌트</summary>

접두사 32부터 0까지 줄여 가며, 모든 주소의 네트워크 주소(주소 AND 마스크)가 같아지는 첫 접두사를 찾는다.

</details>"""),
    ("todo", """def smallest_subnet(addrs):
    return ...""", """def smallest_subnet(addrs):
    nums = [ip(a) for a in addrs]
    for p in range(32, -1, -1):
        nets = {n & mask(p) for n in nums}
        if len(nets) == 1:
            return f"{dotted(nets.pop())}/{p}\""""),
    ("run", """assert smallest_subnet(["10.77.2.2", "10.77.2.3"]) == "10.77.2.2/31"
assert smallest_subnet(["10.77.2.2", "10.77.2.14"]) == "10.77.2.0/28"
assert smallest_subnet(["172.16.1.10", "172.16.2.20"]) == "172.16.0.0/22"
assert smallest_subnet(["8.8.8.8"]) == "8.8.8.8/32"
print("통과")"""),
    ("sol", """2장의 두 서브넷 `172.16.1.0/24`와 `172.16.2.0/24`를 한 줄로 묶으려면 `/22`까지 넓혀야 한다. 172.16.0.0/22에는 두 서브넷 말고 `172.16.0.0/24`와 `172.16.3.0/24`도 들어간다."""),
    ("md", """## 4. 최장 접두사 일치

라우팅 표 `[(접두사 문자열, 다음 홉), ...]`와 목적지 문자열을 받아 다음 홉을 돌려준다. 맞는 줄이 없으면 `None`을 돌려준다(0장 실험망처럼 기본 경로가 없는 경우).

<details><summary>힌트</summary>

목적지 AND 마스크가 그 줄의 네트워크 주소와 같으면 맞는 줄이다. 맞는 줄 중 접두사가 가장 긴 것을 고른다.

</details>"""),
    ("todo", """def lpm(table, dst):
    return ...""", """def lpm(table, dst):
    best = None
    for prefix, hop in table:
        addr, p = prefix.split("/")
        p = int(p)
        if ip(dst) & mask(p) == ip(addr) & mask(p) and (best is None or p > best[0]):
            best = (p, hop)
    return best[1] if best else None"""),
    ("run", """T = [("0.0.0.0/0", "A"), ("10.0.0.0/8", "B"), ("10.77.0.0/16", "C"), ("10.77.3.0/24", "D")]
assert lpm(T, "10.77.3.4") == "D" and lpm(T, "10.77.9.9") == "C" and lpm(T, "10.1.1.1") == "B"
assert lpm(T, "8.8.8.8") == "A"
assert lpm([("10.77.0.0/28", "eth0")], "8.8.8.8") is None
print("통과")"""),
    ("sol", """표의 순서와 상관없이 가장 구체적인 줄이 이긴다. 기본 경로가 없으면 바깥 주소는 어느 줄에도 맞지 않는다. 0장의 `Network is unreachable`이 이 경우다."""),
    ("md", """## 5. 받은 TTL로 홉 수 짐작하기

받은 TTL과 처음 값 후보(작은 것부터 정렬된 튜플)를 받아 `(처음 값, 홉 수)`를 돌려준다. 받은 TTL 이상인 후보 중 가장 작은 것을 처음 값으로 본다. 2-6절에서 `h2`의 응답은 TTL 63으로 왔다.

<details><summary>힌트</summary>

`next(c for c in candidates if c >= ttl)`로 첫 후보를 찾는다. 홉 수는 처음 값에서 받은 값을 뺀 것이다.

</details>"""),
    ("todo", """def guess_hops(ttl, candidates=(64, 128, 255)):
    return ...""", """def guess_hops(ttl, candidates=(64, 128, 255)):
    start = next(c for c in candidates if c >= ttl)
    return start, start - ttl"""),
    ("run", """assert guess_hops(63) == (64, 1) and guess_hops(64) == (64, 0)
assert guess_hops(117) == (128, 11) and guess_hops(250) == (255, 5)
print("통과")"""),
    ("sol", """이 짐작은 처음 값 후보가 맞다는 가정 위에 선다. 홉이 60개를 넘어 128에서 출발한 패킷이 64 아래로 떨어지면 틀린 답을 낸다. 받은 TTL 하나로 상대에 대해 무엇을 짐작할 수 있는지 보여 주는 예다."""),
    ("md", """## 6. 마스커레이드 변환표

`Masq` 클래스를 완성한다. `out(pkt)`는 나가는 패킷 `(출발지, 목적지, 식별 번호)`의 출발지를 라우터 주소 `self.addr`로 바꾸고, 응답이 올 모양 `(목적지, self.addr, 식별 번호)`을 열쇠로 원래 출발지를 `self.table`에 적는다. `back(pkt)`는 들어온 응답 `(출발지, 목적지, 식별 번호)`를 표에서 찾아 목적지를 원래 주소로 바꾼 패킷을 돌려주고, 표에 없으면 그대로 돌려준다.

<details><summary>힌트</summary>

`out`: `src, dst, i = pkt` → 표에 `(dst, self.addr, i): src`를 넣고 `(self.addr, dst, i)`를 돌려준다.

</details>"""),
    ("todo", """class Masq:
    def __init__(self, addr):
        self.addr, self.table = addr, {}

    def out(self, pkt):
        return ...

    def back(self, pkt):
        return ...""", """class Masq:
    def __init__(self, addr):
        self.addr, self.table = addr, {}

    def out(self, pkt):
        src, dst, i = pkt
        self.table[(dst, self.addr, i)] = src
        return (self.addr, dst, i)

    def back(self, pkt):
        src, dst, i = pkt
        if pkt in self.table:
            return (src, self.table[pkt], i)
        return pkt"""),
    ("run", """m = Masq("172.16.2.1")
assert m.out(("172.16.1.10", "172.16.2.20", 9)) == ("172.16.2.1", "172.16.2.20", 9)
assert m.back(("172.16.2.20", "172.16.2.1", 9)) == ("172.16.2.20", "172.16.1.10", 9)
assert m.back(("172.16.2.20", "172.16.1.10", 10)) == ("172.16.2.20", "172.16.1.10", 10)
print("통과")"""),
    ("sol", """표의 열쇠는 2-8절 conntrack 줄의 뒤 두 칸, 곧 "응답이 와야 할 모양"이다. 마지막 점검처럼 표에 없는 패킷은 막지 않고 그대로 지나간다. 변환표는 막는 장치가 아니다."""),
]
