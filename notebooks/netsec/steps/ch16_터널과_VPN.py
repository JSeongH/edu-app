CELLS = [
    ("md", """# 16장 실습 · 터널과 VPN

16장에서 본 터널의 헤더 크기, 안쪽 MTU, 캡처 읽기, 분할 터널 경로를 계산한다. 실험망, Docker, 네트워크 접속은 쓰지 않는다. 표준 라이브러리만 쓴다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 처음부터 모두 실행한다."""),
    ("run", """import ipaddress

# 터널마다 바깥에 덧붙는 헤더(바이트). 16-3절의 표와 같다.
TUNNEL_HEADERS = {
    "vxlan": [20, 8, 8, 14],       # 바깥 IPv4, UDP, VXLAN, 안쪽 이더넷
    "wireguard": [20, 8, 16, 16],  # 바깥 IPv4, UDP, 전송 메시지 헤더, 인증 태그
}

CAPTURE = '''IP 10.77.16.3.4789 > 10.77.16.2.4789: VXLAN, flags [I] (0x08), vni 42
ARP, Request who-has 192.168.42.1 tell 192.168.42.2, length 28
IP 10.77.16.2.4789 > 10.77.16.3.4789: VXLAN, flags [I] (0x08), vni 42
ARP, Reply 192.168.42.1 is-at 02:00:00:00:42:01, length 28
IP 10.77.16.3.4789 > 10.77.16.2.4789: VXLAN, flags [I] (0x08), vni 42
IP 192.168.42.2.5000 > 192.168.42.1.6000: UDP, length 16'''
print('준비 완료')"""),
    ("md", """## 1. 안쪽 MTU

링크 MTU `link_mtu`인 회선 위에 터널 `name`을 만들 때 안쪽 MTU를 반환한다. 헤더 크기는 `TUNNEL_HEADERS[name]`에 있다.

<details><summary>힌트</summary>

헤더 목록을 모두 더해 링크 MTU에서 뺀다.

</details>"""),
    ("todo", """def inner_mtu(link_mtu, name):
    return ...""", """def inner_mtu(link_mtu, name):
    return link_mtu - sum(TUNNEL_HEADERS[name])"""),
    ("run", """assert inner_mtu(1500, 'vxlan') == 1450
assert inner_mtu(1500, 'wireguard') == 1440
assert inner_mtu(1400, 'vxlan') == 1350
print('통과')"""),
    ("sol", """VXLAN은 50바이트, WireGuard(바깥 IPv4)는 60바이트를 덧붙인다. 16-3절에서 커널이 정한 `vx0`의 MTU 1450과 같다."""),
    ("md", """## 2. 터널 안의 터널

WireGuard 터널 안에서 다시 VXLAN을 쓰는 것처럼 터널을 겹칠 수 있다. `names`는 바깥에서 안쪽 순서의 터널 이름 목록이다. 가장 안쪽에서 쓸 수 있는 MTU를 반환한다.

<details><summary>힌트</summary>

1번 함수를 차례로 적용해 바깥 터널의 안쪽 MTU를 다음 터널의 링크 MTU로 쓴다.

</details>"""),
    ("todo", """def stacked_mtu(link_mtu, names):
    ...""", """def stacked_mtu(link_mtu, names):
    mtu = link_mtu
    for name in names:
        mtu = inner_mtu(mtu, name)
    return mtu"""),
    ("run", """assert stacked_mtu(1500, ['wireguard', 'vxlan']) == 1390
assert stacked_mtu(1500, ['vxlan']) == 1450
assert stacked_mtu(1500, []) == 1500
print('통과')"""),
    ("sol", """겹친 수만큼 바깥 헤더를 뺀다. 1500 - 60 - 50 = 1390이다. 터널을 겹칠수록 안쪽 MTU가 줄어 큰 패킷이 조각나기 쉽다."""),
    ("md", """## 3. DF가 켜진 ping이 통과할까

`ping -M do -s size`는 ICMP 데이터 `size`바이트에 ICMP 헤더 8바이트와 IP 헤더 20바이트를 더한 패킷을 조각내지 않고 보낸다. 장치 MTU가 `mtu`일 때 보낼 수 있으면 True를 반환한다.

<details><summary>힌트</summary>

전체 크기가 MTU 이하인지 본다.

</details>"""),
    ("todo", """def df_ping_fits(size, mtu):
    return ...""", """def df_ping_fits(size, mtu):
    return size + 8 + 20 <= mtu"""),
    ("run", """assert df_ping_fits(1422, 1450) is True
assert df_ping_fits(1423, 1450) is False
assert df_ping_fits(1472, 1500) is True and df_ping_fits(1473, 1500) is False
print('통과')"""),
    ("sol", """16-3절의 실험에서 1422는 1 received, 1423은 `message too long, mtu=1450`이었다. 경계에서 같으면 통과한다."""),
    ("md", """## 4. VXLAN 캡처 읽기

tcpdump는 VXLAN 패킷 하나를 두 줄로 찍었다. `CAPTURE` 문자열을 (바깥 줄, 안쪽 줄) 짝의 목록으로 바꾸는 함수를 만든다. `VXLAN`이 든 줄이 바깥 줄이고 바로 다음 줄이 안쪽 줄이다.

<details><summary>힌트</summary>

`lines = text.splitlines()`로 나눈 뒤 `VXLAN`이 든 줄의 번호 i에서 `(lines[i], lines[i + 1])`을 만든다.

</details>"""),
    ("todo", """def pair_vxlan(text):
    ...""", """def pair_vxlan(text):
    lines = text.splitlines()
    return [(lines[i], lines[i + 1]) for i, line in enumerate(lines) if 'VXLAN' in line]"""),
    ("run", """pairs = pair_vxlan(CAPTURE)
assert len(pairs) == 3
assert pairs[0][1].startswith('ARP, Request')
assert pairs[2][1] == 'IP 192.168.42.2.5000 > 192.168.42.1.6000: UDP, length 16'
assert all('4789' in outer for outer, inner in pairs)
print('통과')"""),
    ("sol", """세 패킷 모두 바깥은 실험망 주소 사이의 UDP 4789번이고, 안쪽은 ARP 두 개와 UDP 한 개다. 안쪽 줄이 그대로 읽힌다는 것이 곧 터널이 내용을 감추지 않는다는 뜻이다."""),
    ("md", """## 5. 이 목적지는 터널로 가나

WireGuard 상대의 `AllowedIPs` 문자열 목록 `allowed`(예: `['10.20.0.0/16']`)가 주어진다. 목적지 `dst`가 그중 하나에 들면 True를 반환한다.

<details><summary>힌트</summary>

`ipaddress.ip_address(dst) in ipaddress.ip_network(n)`을 목록의 모든 n에 대해 본다.

</details>"""),
    ("todo", """def via_tunnel(dst, allowed):
    return ...""", """def via_tunnel(dst, allowed):
    addr = ipaddress.ip_address(dst)
    return any(addr in ipaddress.ip_network(n) for n in allowed)"""),
    ("run", """assert via_tunnel('10.20.3.4', ['10.20.0.0/16']) is True
assert via_tunnel('10.21.0.1', ['10.20.0.0/16']) is False
assert via_tunnel('203.0.113.10', ['0.0.0.0/0']) is True
assert via_tunnel('192.168.1.5', ['10.20.0.0/16', '192.168.0.0/16']) is True
print('통과')"""),
    ("sol", """`0.0.0.0/0`은 모든 IPv4 주소를 담으므로 전체 터널링이 된다. 사무실 망만 적으면 분할 터널링이다."""),
    ("md", """## 6. 최장 접두사 일치로 나갈 장치 고르기

경로 표 `table`은 (네트워크 문자열, 장치) 목록이다. 목적지 `dst`가 드는 경로 가운데 접두사가 가장 긴 경로의 장치를 반환한다. 맞는 경로가 하나도 없으면 `None`을 반환한다.

<details><summary>힌트</summary>

맞는 경로만 골라 `prefixlen`이 가장 큰 것을 찾는다. 빈 목록에 `max`를 쓰면 오류가 나므로 먼저 확인한다.

</details>"""),
    ("todo", """def pick_device(dst, table):
    ...""", """def pick_device(dst, table):
    addr = ipaddress.ip_address(dst)
    hits = [(ipaddress.ip_network(n), dev) for n, dev in table if addr in ipaddress.ip_network(n)]
    if not hits:
        return None
    return max(hits, key=lambda h: h[0].prefixlen)[1]"""),
    ("run", """split = [('0.0.0.0/0', 'eth0'), ('10.20.0.0/16', 'wg0')]
full = [('0.0.0.0/0', 'wg0'), ('198.51.100.7/32', 'eth0')]
assert pick_device('10.20.3.4', split) == 'wg0'
assert pick_device('10.21.0.1', split) == 'eth0'
assert pick_device('203.0.113.10', full) == 'wg0'
assert pick_device('198.51.100.7', full) == 'eth0'
assert pick_device('10.0.0.1', [('192.168.0.0/16', 'eth1')]) is None
print('통과')"""),
    ("sol", """16-7절의 표와 같은 결과다. 전체 터널에서 VPN 서버 주소만 `/32`로 `eth0`에 남긴 것은 바깥 패킷이 다시 터널로 들어가지 않게 하려는 것이다."""),
]
