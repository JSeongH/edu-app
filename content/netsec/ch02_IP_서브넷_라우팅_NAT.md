---
title: IP, 서브넷, 라우팅, NAT
description: IPv4 헤더와 CIDR 서브넷을 계산하고, 컨테이너 하나 안에 라우터와 두 서브넷을 만들어 라우팅 표, 최장 접두사 일치, TTL, 포워딩, NAT를 직접 확인한다. IPv6 주소의 모양과 차이도 본다.
chapter: 2
order: 2
minutes:
  read: 45
  practice: 45
prerequisites: [0, 1]
objectives:
  - text: "IPv4 헤더의 주요 칸(TTL, 프로토콜, 주소)을 읽고, CIDR 표기로 네트워크 주소·브로드캐스트 주소·호스트 수를 계산한다"
    check: quiz
  - text: "라우팅 표에서 최장 접두사 일치로 다음 홉을 고르고, 포워딩이 꺼진 라우터에서 무슨 일이 생기는지 설명한다"
    check: quiz
  - text: "TTL이 홉마다 줄어드는 것과 traceroute의 원리를 설명한다"
    check: quiz
  - text: "사설 주소와 NAT(마스커레이드)가 패킷의 출발지 주소를 어떻게 바꾸는지 캡처로 확인하고, NAT가 방화벽이 아닌 이유를 댄다"
    check: quiz
  - text: "IPv6 주소의 표기와 IPv4와의 차이를 설명한다"
    check: quiz
  - text: "실습 노트북 02를 끝낸다"
    check: notebook
---

1장에서는 같은 망 안의 두 컨테이너가 MAC 주소로 프레임을 주고받았다. 그런데 집의 노트북은 MAC 주소도 모르는 저 멀리 서버에 패킷을 보낸다. **서로 다른 망에 있는 두 호스트 사이로 패킷은 어떻게 건너가고, 그 사이에 패킷의 무엇이 바뀔까?** 답을 먼저 적어 보자. 이 장은 컨테이너 하나 안에 라우터와 서로 다른 서브넷의 호스트 둘을 만들어, 패킷이 망을 건너는 규칙을 직접 본다. [0장](/netsec/ch00/)의 실험실 이미지와 [1장](/netsec/ch01/)의 캡슐화·MTU를 그대로 쓴다. [Linux 7장](/linux/ch07/)에서 본 `ip route`의 `default via` 줄이 무엇을 뜻하는지도 여기서 정리된다. 읽기 45분, 실습 45분을 잡는다.

![왼쪽 서브넷 172.16.1.0/24의 h1(172.16.1.10)과 오른쪽 서브넷 172.16.2.0/24의 h2(172.16.2.20) 사이에 라우터가 있다. h1의 라우팅 표는 기본 경로가 라우터 172.16.1.1을 가리키고, 라우터는 두 서브넷에 직접 붙어 있다. h1이 보낸 TTL 64 패킷은 라우터를 지나며 TTL 63이 된다](/figures/netsec/ch02_routing.svg)

**그림 설명.** 2장 실험 구성이다. 라우터 컨테이너의 기본 네트워크 네임스페이스가 라우터이고, 그 안에 만든 네임스페이스 `h1`과 `h2`가 서로 다른 서브넷의 호스트다(2-4절). 아래쪽 표 두 개는 `h1`과 라우터의 라우팅 표로, 2-4절의 `ip route` 출력과 같다. `h1`에서 `h2`로 가는 패킷은 `h1`의 기본 경로를 따라 라우터(`172.16.1.1`)로 가고, 라우터는 직접 붙은 `172.16.2.0/24`로 내보낸다(2-5절). 라우터를 한 번 지날 때 TTL이 64에서 63으로 줄어든다(2-6절). 맨 아래 주석은 라우터가 마스커레이드를 켜면 `h2`가 보는 출발지가 `172.16.2.1`로 바뀐다는 것을 보여 준다(2-8절).

## 2-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| IPv4 헤더와 CIDR | 20바이트 헤더에서 TTL·프로토콜·주소를 꺼내고, `/28` 망의 네트워크·브로드캐스트 주소와 호스트 수를 계산한다 |
| 라우팅과 포워딩 | 목적지를 최장 접두사 일치로 라우팅 표에 맞추고, 포워딩을 끈 라우터에서 ping이 실패하는 이유를 댄다 |
| TTL과 traceroute | `ping -t 1`의 `Time to live exceeded`가 누가 보낸 것인지 말한다 |
| 사설 주소와 NAT | 마스커레이드 전후의 캡처에서 출발지 주소를 비교하고, NAT를 켜도 반대 방향 연결이 막히지 않는 것을 확인한다 |
| IPv6 | 압축 표기를 펼치고, IPv6 헤더가 IPv4와 다른 점 세 가지를 든다 |
| 실습 노트북 02 | `ipaddress`로 서브넷을 계산하고 최장 접두사 일치를 직접 구현한다 |

## 2-2. IPv4 헤더

1장의 ping에서 이더넷 타입 `0x0800` 뒤에 IPv4 헤더 20바이트가 있었다. **IP**(Internet Protocol)는 인터넷 계층의 프로토콜로, 출발 호스트에서 목적 호스트까지 패킷을 나른다. RFC 791이 정한 IPv4 헤더의 칸은 다음과 같다.

| 칸 | 비트 | 뜻 |
|---|---|---|
| 버전(Version) | 4 | IPv4는 4 |
| 헤더 길이(IHL) | 4 | 32비트 단위. 옵션이 없으면 5, 곧 20바이트 |
| 서비스 종류(지금은 DS 필드와 ECN) | 8 | 처리 우선순위(DSCP 6비트)와 혼잡 표시(ECN 2비트) |
| 전체 길이(Total Length) | 16 | 헤더와 데이터를 합친 바이트 수. 최대 65,535 |
| 식별·플래그·조각 위치 | 16·3·13 | 패킷을 조각낼 때 쓴다. 플래그의 DF는 "쪼개지 말라" |
| TTL(Time to Live) | 8 | 지날 때마다 줄어드는 수명. 0이 되면 버린다(2-6절) |
| 프로토콜(Protocol) | 8 | 데이터 칸에 든 다음 층. ICMP 1, TCP 6, UDP 17 |
| 헤더 체크섬 | 16 | 헤더만 검사하는 값 |
| 출발지 주소, 목적지 주소 | 32·32 | IPv4 주소 |

IPv4 주소는 32비트, 곧 4바이트다. 사람이 읽을 때는 바이트 하나를 10진수로 쓰고 점으로 잇는다(`172.16.1.10`). 프로토콜 번호는 IANA의 Protocol Numbers 목록에서 정한다. 1장에서 이더넷 타입이 다음 헤더의 종류를 알려 줬듯, IP 헤더의 프로토콜 칸이 다음 헤더를 알려 준다. 헤더 하나를 만들고 다시 읽어 보자.

```python
import struct

FMT = "!BBHHHBBH4s4s"          # 버전·IHL, 서비스, 전체 길이, 식별, 플래그·조각, TTL, 프로토콜, 체크섬, 주소 둘
header = struct.pack(FMT, (4 << 4) | 5, 0, 84, 0x1C46, 0x4000, 64, 1, 0,
                     bytes([172, 16, 1, 10]), bytes([172, 16, 2, 20]))

v_ihl, tos, total, ident, flags_frag, ttl, proto, csum, src, dst = struct.unpack(FMT, header)
print(len(header), "바이트 헤더, 버전", v_ihl >> 4, "헤더 길이", (v_ihl & 0x0F) * 4)
print("전체 길이", total, "TTL", ttl, "프로토콜", proto)
print("DF" if flags_frag & 0x4000 else "조각 가능", ".".join(map(str, src)), "->", ".".join(map(str, dst)))
```

```output
20 바이트 헤더, 버전 4 헤더 길이 20
전체 길이 84 TTL 64 프로토콜 1
DF 172.16.1.10 -> 172.16.2.20
```

첫 바이트 하나에 버전(위 4비트)과 IHL(아래 4비트)이 같이 들어 있다. `>> 4`로 위 4비트를, `& 0x0F`로 아래 4비트를 꺼낸다. 전체 길이 84는 1장의 ping 패킷 크기와 같다. 플래그 3비트 중 가운데 DF는 16비트 칸 `flags_frag`의 `0x4000` 자리다. 1장의 `ping -M do`가 켠 것이 이 비트다. 체크섬 칸은 계산하지 않고 0으로 두었다. 실제로는 보내는 쪽 커널이 채운다.

::quiz{id="ch02-i01"}

## 2-3. CIDR와 서브넷 계산

0장부터 `10.77.0.0/28` 같은 표기를 썼다. 슬래시 뒤의 수는 주소 32비트 중 앞에서부터 몇 비트가 "망을 가리키는 부분"인지를 뜻한다. 이 앞부분을 **접두사**(prefix)라 하고, 이 표기법을 **CIDR**(Classless Inter-Domain Routing) 표기라 한다. RFC 4632는 접두사 길이를 0부터 32까지의 10진수로 적는다고 정한다.

`/28`이면 앞 28비트가 망, 뒤 4비트가 그 망 안의 호스트 번호다. 뒤 4비트로 만들 수 있는 주소는 2⁴ = 16개다. 그중 호스트 칸이 모두 0인 첫 주소는 망 자체를 가리키는 **네트워크 주소**(network address)이고, 모두 1인 마지막 주소는 망 안의 모두에게 보내는 **브로드캐스트 주소**(broadcast address)다. 둘을 빼면 호스트에 줄 수 있는 주소는 14개다. 0장의 실험망은 그중 `.1`을 게이트웨이, `.2`부터 컨테이너에 줬다.

비트 연산으로 직접 계산하고, 표준 라이브러리 `ipaddress`와 맞춰 본다.

```python
import ipaddress

ip = int(ipaddress.ip_address("10.77.2.9"))
prefix = 28
mask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
network = ip & mask
broadcast = network | (~mask & 0xFFFFFFFF)
print(ipaddress.ip_address(mask), ipaddress.ip_address(network), ipaddress.ip_address(broadcast))

net = ipaddress.ip_network("10.77.2.0/28")
hosts = list(net.hosts())
print(net.netmask, net.network_address, net.broadcast_address, net.num_addresses, len(hosts))
print(hosts[0], hosts[-1], ipaddress.ip_address("10.77.2.16") in net)
for sub in ipaddress.ip_network("172.16.0.0/22").subnets(new_prefix=24):
    print(sub, end=" ")
print()
```

```output
255.255.255.240 10.77.2.0 10.77.2.15
255.255.255.240 10.77.2.0 10.77.2.15 16 14
10.77.2.1 10.77.2.14 False
172.16.0.0/24 172.16.1.0/24 172.16.2.0/24 172.16.3.0/24
```

`/28`의 마스크는 앞 28비트가 1인 `255.255.255.240`이다. 주소와 마스크를 AND하면 네트워크 주소가, 호스트 칸을 모두 1로 채우면 브로드캐스트 주소가 나온다. `hosts()`는 네트워크 주소와 브로드캐스트 주소를 뺀 14개를 준다. `10.77.2.16`은 다음 `/28` 블록의 첫 주소라 이 망 밖이다. `/22` 하나는 `/24` 넷으로 나눌 수 있다. 접두사가 2비트 길어지면 블록이 2² = 4개로 나뉜다. 이렇게 큰 망을 작은 망으로 나눈 것이 서브넷이다. 이 장의 실험은 `172.16.1.0/24`와 `172.16.2.0/24` 두 서브넷을 쓴다.

::quiz{id="ch02-i02"}

::quiz{id="ch02-i03"}

## 2-4. 실험 구성: 컨테이너 하나 안의 라우터

서로 다른 서브넷 두 개와 그 사이의 라우터가 필요하다. **라우터**(router)는 한 망에서 받은 패킷을 다른 망으로 넘겨 주는 장치다. 이 장은 이 구성을 컨테이너 하나 안에 만든다. **네트워크 네임스페이스**(network namespace)는 리눅스 커널이 네트워크 장치, 주소, 경로 표를 따로 한 벌 더 만든 것이다. ip-netns 매뉴얼은 이것을 "logically another copy of the network stack"이라 적는다. 컨테이너의 원래 네임스페이스를 라우터로 쓰고, 그 안에 새 네임스페이스 `h1`과 `h2`를 만들어 호스트로 쓴다. 둘은 **veth**(virtual Ethernet) 쌍으로 라우터와 잇는다. veth는 늘 쌍으로 만들어지고, 한쪽에 보낸 패킷이 다른 쪽으로 바로 나온다.

`~/netsec-lab/ch02/compose.yaml`은 라우터 컨테이너 둘을 띄운다. `router-nofwd`는 2-7절에서 포워딩을 끈 라우터로 쓴다.

```compose
services:
  router:
    image: netsec-lab:1
    hostname: router
    cap_add: [NET_ADMIN, SYS_ADMIN]
    security_opt: ["apparmor=unconfined"]
    networks:
      lab:
        ipv4_address: 10.77.2.2
        mac_address: "02:00:0a:4d:02:02"
  router-nofwd:
    image: netsec-lab:1
    hostname: router-nofwd
    cap_add: [NET_ADMIN, SYS_ADMIN]
    security_opt: ["apparmor=unconfined"]
    sysctls:
      net.ipv4.ip_forward: "0"
    networks:
      lab:
        ipv4_address: 10.77.2.3
        mac_address: "02:00:0a:4d:02:03"
networks:
  lab:
    internal: true
    ipam:
      config:
        - subnet: 10.77.2.0/28
          gateway: 10.77.2.1
```

**이 권한은 넓다.** `NET_ADMIN`은 컨테이너 안의 네트워크 설정을 바꾸는 권한이고, `SYS_ADMIN`은 파일 시스템 마운트를 포함한 아주 넓은 관리 권한이다. 작성 환경에서 `SYS_ADMIN`을 빼자 `ip netns add`가 `mount --make-shared /run/netns failed: Operation not permitted`로 실패했다. `NET_ADMIN`을 빼자 veth 쌍을 만들 때 `RTNETLINK answers: Operation not permitted`가 났다. `apparmor=unconfined`는 AppArmor의 기본 보호 규칙을 끈다. 작성 환경에는 AppArmor가 켜져 있지 않아 이 줄 없이도 동작했다. AppArmor를 쓰는 호스트에서 이 줄이 꼭 필요한지는 확인하지 못했다(미검증). 이런 권한은 실험망 안의 실험용 컨테이너에만 주고, 실험이 끝나면 바로 지운다(2-10절).

호스트 둘을 만드는 스크립트 `~/netsec-lab/ch02/topo.sh`다.

```bash
#!/bin/bash
# 라우터 컨테이너 안에 호스트 두 개(h1, h2)를 네트워크 네임스페이스로 만들고 veth로 잇는다.
set -e
ip netns add h1
ip netns add h2
ip link add r-h1 type veth peer name eth0 netns h1
ip link add r-h2 type veth peer name eth0 netns h2
ip addr add 172.16.1.1/24 dev r-h1
ip addr add 172.16.2.1/24 dev r-h2
ip link set r-h1 up
ip link set r-h2 up
ip -n h1 addr add 172.16.1.10/24 dev eth0
ip -n h2 addr add 172.16.2.20/24 dev eth0
ip -n h1 link set eth0 up
ip -n h2 link set eth0 up
ip -n h1 link set lo up
ip -n h2 link set lo up
ip -n h1 route add default via 172.16.1.1
ip -n h2 route add default via 172.16.2.1
```

`ip link add r-h1 type veth peer name eth0 netns h1`은 veth 쌍을 만들고, 한쪽 `r-h1`은 라우터에 두고 다른 쪽은 `h1` 안에서 `eth0`이라는 이름으로 둔다. `ip -n h1 …`은 `h1` 네임스페이스 안에서 `ip` 명령을 실행한다. 마지막 두 줄이 각 호스트의 기본 경로를 라우터 쪽 주소로 정한다. 띄우고 스크립트를 두 라우터에서 실행한 뒤 경로 표를 본다.

```bash
cd ~/netsec-lab/ch02
docker compose -p ns02 up -d
docker compose -p ns02 exec -T router bash < topo.sh
docker compose -p ns02 exec -T router-nofwd bash < topo.sh
docker compose -p ns02 exec router ip route
docker compose -p ns02 exec router ip netns exec h1 ip route
```

```lab
10.77.2.0/28 dev eth0 proto kernel scope link src 10.77.2.2
172.16.1.0/24 dev r-h1 proto kernel scope link src 172.16.1.1
172.16.2.0/24 dev r-h2 proto kernel scope link src 172.16.2.1
default via 172.16.1.1 dev eth0
172.16.1.0/24 dev eth0 proto kernel scope link src 172.16.1.10
```

`exec -T`는 터미널을 붙이지 않아 `< topo.sh`로 파일 내용을 명령의 입력으로 넘길 수 있게 한다. 앞 세 줄이 라우터의 표다. 라우터는 실험망(`10.77.2.0/28`)과 두 서브넷에 모두 직접 붙어 있다. 뒤 두 줄이 `h1`의 표다. 자기 서브넷은 직접 보내고, 그 밖은 모두 `default via 172.16.1.1`, 곧 라우터에게 넘긴다. `ip netns exec h1 명령`은 그 명령을 `h1` 안에서 실행한다.

::quiz{id="ch02-i04"}

## 2-5. 라우팅 표와 최장 접두사 일치

라우팅 표의 각 줄은 "이 접두사에 드는 목적지는 이쪽으로 보낸다"는 규칙이다. **다음 홉**(next hop)은 패킷을 다음에 넘겨줄 장치다. `default`는 `0.0.0.0/0`, 곧 모든 주소에 맞는 접두사 길이 0의 줄이다. 목적지가 여러 줄에 동시에 맞으면 어느 줄을 고를까? RFC 4632는 "Forwarding in the Internet is done on a longest-match basis."라고 정한다. **최장 접두사 일치**(longest prefix match)는 맞는 줄 중 접두사가 가장 긴, 곧 가장 구체적인 줄을 고르는 규칙이다.

`h1`의 표에 줄 하나를 더 넣어 확인한다. `172.16.2.128/25`(`172.16.2.128`~`172.16.2.255`)로 가는 패킷은 "갈 길 없음"으로 거절하게 하는 `unreachable` 경로다.

```bash
docker compose -p ns02 exec router ip -n h1 route add unreachable 172.16.2.128/25
docker compose -p ns02 exec router ip netns exec h1 ip route get 172.16.2.100 | head -1
docker compose -p ns02 exec router ip netns exec h1 ping -c 1 -W 1 172.16.2.200
```

```lab
172.16.2.100 via 172.16.1.1 dev eth0 src 172.16.1.10 uid 0
ping: connect: No route to host
```

`ip route get`은 그 목적지에 실제로 쓸 경로를 알려 준다. 이 명령이 찍는 둘째 줄(`cache`)은 `head -1`로 뺐다. `172.16.2.100`은 `/25` 범위 밖이라 `default`(`/0`) 한 줄에만 맞아 라우터로 간다. `172.16.2.200`은 `default`와 `172.16.2.128/25` 둘 다에 맞는다. 접두사가 긴 `/25`가 이겨 `No route to host`로 거절됐다. 같은 규칙을 Python으로 쓰면 다음과 같다.

```python
import ipaddress

TABLE = [
    ("0.0.0.0/0", "via 172.16.1.1"),
    ("172.16.1.0/24", "eth0 직접"),
    ("172.16.2.128/25", "unreachable"),
]


def lookup(dst):
    d = ipaddress.ip_address(dst)
    matches = [(ipaddress.ip_network(p), hop) for p, hop in TABLE if d in ipaddress.ip_network(p)]
    net, hop = max(matches, key=lambda m: m[0].prefixlen)
    return f"{dst:<13} {str(net):<16} {hop}"


for dst in ["172.16.1.99", "172.16.2.100", "172.16.2.200", "8.8.8.8"]:
    print(lookup(dst))
```

```output
172.16.1.99   172.16.1.0/24    eth0 직접
172.16.2.100  0.0.0.0/0        via 172.16.1.1
172.16.2.200  172.16.2.128/25  unreachable
8.8.8.8       0.0.0.0/0        via 172.16.1.1
```

`default` 줄은 모든 목적지에 맞으므로 `matches`는 비지 않는다. 0장의 실험망 컨테이너에는 이 `default` 줄이 없었다. 그래서 `8.8.8.8`이 어느 줄에도 맞지 않아 `Network is unreachable`이 났다.

::quiz{id="ch02-i05"}

## 2-6. TTL: 홉마다 줄어드는 수명

라우터는 패킷을 넘길 때마다 IP 헤더의 TTL을 줄인다. RFC 791은 TTL이 0이면 그 패킷을 버려야 한다고 정한다. 경로가 꼬여 패킷이 끝없이 돌지 않게 하는 장치다. 같은 서브넷의 라우터 주소와 건너편 `h2`에 ping을 보내, 응답의 TTL을 비교한다.

```bash
docker compose -p ns02 exec router ip netns exec h1 ping -c 1 -W 1 -e 7 172.16.1.1 | grep -o 'ttl=[0-9]*'
docker compose -p ns02 exec router ip netns exec h1 ping -c 1 -W 1 -e 7 172.16.2.20 | grep -o 'ttl=[0-9]*'
```

```lab
ttl=64
ttl=63
```

ping 출력의 `ttl=`은 받은 응답 패킷의 TTL이다. 라우터 자신이 보낸 응답은 64로 왔다. `h2`가 보낸 응답은 라우터를 한 번 지나 63이 됐다. 그렇다면 처음부터 TTL을 1로 보내면 어떻게 될까?

```bash
docker compose -p ns02 exec router ip netns exec h1 ping -c 1 -W 1 -e 7 -t 1 172.16.2.20 | grep From
docker compose -p ns02 exec router ip netns exec h1 traceroute -n -q 1 -w 1 172.16.2.20 | tail -n +2 | awk '{print $1, $2}'
```

```lab
From 172.16.1.1 icmp_seq=1 Time to live exceeded
1 172.16.1.1
2 172.16.2.20
```

TTL 1인 패킷은 라우터에서 0이 되어 버려졌다. 라우터는 버리면서 출발지에게 ICMP "Time to live exceeded"를 돌려보냈다. 그래서 `From 172.16.1.1`, 곧 라우터의 주소가 찍혔다. **traceroute**는 이 성질을 이용한다. TTL 1, 2, 3 … 으로 하나씩 늘려 보내면서, 각 라우터가 돌려보내는 Time exceeded의 출발지 주소를 모아 경로를 그린다. 매뉴얼은 기본으로 UDP 패킷을 잘 쓰이지 않는 포트(33434번부터)로 보낸다고 적는다. 끝 호스트는 그 포트가 닫혀 있다는 응답(→3장)을 돌려보내므로 끝에 닿은 것을 안다. 위 출력의 줄 번호가 홉 수이고 둘째 칸이 그 홉의 주소다. 왕복 시간 칸은 실행마다 달라 `awk`로 뺐다.

::quiz{id="ch02-i06"}

## 2-7. 포워딩을 끄면 라우터가 아니다

`router-nofwd`는 Compose의 `sysctls:`로 커널 값 `net.ipv4.ip_forward`를 0으로 정하고 띄웠다. 커널 문서는 이 값을 "Forward Packets between interfaces"라고 설명한다. 컨테이너 안의 `/proc/sys`는 읽기 전용이라 실행 중에 `sysctl -w`로 바꿀 수 없다. 그래서 시작할 때 정한다. 두 라우터의 값과, 포워딩을 끈 쪽의 ping 결과를 본다.

```bash
docker compose -p ns02 exec router sysctl net.ipv4.ip_forward
docker compose -p ns02 exec router-nofwd sysctl net.ipv4.ip_forward
docker compose -p ns02 exec router-nofwd ip netns exec h1 ping -c 1 -W 1 -e 7 172.16.2.20 | grep -o '[0-9]* received'
```

```lab
net.ipv4.ip_forward = 1
net.ipv4.ip_forward = 0
0 received
```

`sysctls:`를 정하지 않은 `router`는 작성 환경에서 1이었다. `router-nofwd`는 두 서브넷에 모두 직접 붙어 있고 경로 표도 같다. 그래도 `h1`의 패킷을 `h2` 쪽으로 넘기지 않아 응답이 0개다. 주소를 여러 개 가진 컴퓨터라고 다 라우터는 아니다. 받은 패킷을 다른 장치로 넘기는 포워딩이 켜져 있어야 라우터다. 보안으로 보면, 망 두 개에 붙은 서버가 뜻하지 않게 포워딩을 켜 두면 두 망 사이의 다리가 된다. 9장의 방화벽은 이 넘기는 길(forward)에 규칙을 건다(→9장).

::quiz{id="ch02-i07"}

## 2-8. 사설 주소와 NAT

RFC 1918은 인터넷에서 쓰지 않고 조직 안에서만 쓰는 **사설 주소**(private address) 세 블록을 정한다.

| 블록 | 접두사 |
|---|---|
| `10.0.0.0`~`10.255.255.255` | `10/8` |
| `172.16.0.0`~`172.31.255.255` | `172.16/12` |
| `192.168.0.0`~`192.168.255.255` | `192.168/16` |

이 과목의 실험망 `10.77.NN.0/28`과 이 장의 `172.16.1.0/24`, `172.16.2.0/24`는 모두 사설 주소다. RFC 1918은 사설 주소를 출발지나 목적지로 가진 패킷을 조직 사이의 링크로 넘기지 말아야 한다고 적는다. 그래서 집 공유기 안의 `192.168.0.x` 노트북은 그 주소 그대로는 인터넷의 서버와 대화할 수 없다. 공유기가 나가는 패킷의 출발지 주소를 자기 공인 주소로 바꿔 준다. 이처럼 지나가는 패킷의 주소를 바꾸는 것을 **NAT**(network address translation)라 하고, 나가는 쪽 장치의 주소로 출발지를 바꾸는 방식을 **마스커레이드**(masquerade)라 한다.

먼저 NAT 없이 `h2`가 보는 패킷을 캡처한다.

```bash
docker compose -p ns02 exec -d router sh -c 'ip netns exec h2 tcpdump -n -t -l -i eth0 -c 2 icmp > /tmp/before.txt 2>/dev/null'
sleep 2
docker compose -p ns02 exec router ip netns exec h1 ping -c 1 -W 1 -e 8 172.16.2.20 > /dev/null
docker compose -p ns02 exec router cat /tmp/before.txt
```

```lab
IP 172.16.1.10 > 172.16.2.20: ICMP echo request, id 8, seq 1, length 64
IP 172.16.2.20 > 172.16.1.10: ICMP echo reply, id 8, seq 1, length 64
```

`h2`는 출발지 `172.16.1.10`을 그대로 본다. 이제 라우터에서 `r-h2`로 나가는 패킷에 마스커레이드를 건다. nftables 문법은 9장에서 배우므로 지금은 세 줄의 뜻만 본다(→9장). 첫 줄은 규칙을 담을 표 `lab`을, 둘째 줄은 패킷이 나가기 직전(postrouting)에 주소를 바꾸는 체인(→9장)을, 셋째 줄은 "`r-h2`로 나가면 마스커레이드"를 만든다.

```bash
docker compose -p ns02 exec router nft add table ip lab
docker compose -p ns02 exec router nft add chain ip lab post '{ type nat hook postrouting priority srcnat; }'
docker compose -p ns02 exec router nft add rule ip lab post oifname "r-h2" masquerade
docker compose -p ns02 exec router nft list table ip lab
docker compose -p ns02 exec -d router sh -c 'ip netns exec h2 tcpdump -n -t -l -i eth0 -c 2 icmp > /tmp/after.txt 2>/dev/null'
sleep 2
docker compose -p ns02 exec router ip netns exec h1 ping -c 1 -W 1 -e 9 172.16.2.20 > /dev/null
docker compose -p ns02 exec router cat /tmp/after.txt
```

```lab
table ip lab {
	chain post {
		type nat hook postrouting priority srcnat; policy accept;
		oifname "r-h2" masquerade
	}
}
IP 172.16.2.1 > 172.16.2.20: ICMP echo request, id 9, seq 1, length 64
IP 172.16.2.20 > 172.16.2.1: ICMP echo reply, id 9, seq 1, length 64
```

같은 ping인데 `h2`가 보는 출발지가 라우터의 `r-h2` 주소 `172.16.2.1`로 바뀌었다. `h2`는 `h1`이 있는 줄도 모르고 라우터에게 답한다. 그런데 `h1`은 응답을 받았다. 라우터가 바꾼 내역을 기억해 두었다가 응답의 목적지를 다시 `172.16.1.10`으로 돌려놓기 때문이다. 이 기억이 연결 추적(conntrack) 표다.

```bash
docker compose -p ns02 exec router grep 'id=9 ' /proc/net/nf_conntrack | awk '{print $6, $7, $11, $12}'
docker compose -p ns02 exec router ip netns exec h2 ping -c 1 -W 1 -e 10 172.16.1.10 | grep -o 'ttl=[0-9]*'
```

```lab
src=172.16.1.10 dst=172.16.2.20 src=172.16.2.20 dst=172.16.2.1
ttl=63
```

앞 두 칸은 원래 방향(`h1`→`h2`), 뒤 두 칸은 응답이 와야 할 모양(`h2`→`172.16.2.1`)이다. 응답이 뒤 두 칸 모양으로 오면 라우터는 이 기록을 찾아 목적지를 `172.16.1.10`으로 바꾼다. 남은 시간 같은 칸은 실행마다 달라 `awk`로 뺐다. ping마다 `-e`로 식별 번호를 다르게 준 이유도 이 표에 있다. nftables 매뉴얼은 nat 체인에는 연결의 첫 패킷만 지나간다고 적는다. 이 라우터 컨테이너에는 Docker가 내장 DNS 서버용 nat 규칙을 미리 넣어 두어, 우리가 규칙을 넣기 전부터 연결 추적이 동작한다(→9장). 그래서 마스커레이드를 걸기 전에 `id 8`로 보낸 ping의 기록은 "바꾸지 않음"으로 이미 정해졌다. 같은 번호를 다시 쓰면 그 기록이 남아 있는 동안 주소가 바뀌지 않는다.

첫 명령에서 `/proc/net/nf_conntrack: No such file or directory`가 나오는 컴퓨터도 있다. 연결 추적이 꺼진 것이 아니라 커널이 이 파일을 만들지 않는 것이다(커널 설정 `CONFIG_NF_CONNTRACK_PROCFS`). 그때는 호스트에 `conntrack` 도구를 설치하고, 라우터 컨테이너의 네트워크 네임스페이스에서 표를 읽는다. ping을 보낸 지 30초쯤 지나면 기록이 지워지므로, 결과가 비어 있으면 `id 9` ping을 다시 보내고 바로 읽는다.

```bash
sudo apt install -y conntrack
sudo nsenter -t "$(docker inspect -f '{{.State.Pid}}' "$(docker compose -p ns02 ps -q router)")" -n conntrack -L -p icmp
```

이 파일이 없는 Ubuntu 24.04(커널 7.0, Docker Engine)에서 이 명령으로 같은 네 칸을 확인했다. Docker Desktop에서는 확인하지 못했다(미검증).

마지막 줄이 중요하다. 마스커레이드를 켠 뒤에도 **반대 방향, 곧 `h2`가 먼저 `h1`에 보낸 ping은 그대로 닿았다.** 이 규칙은 `r-h2`로 나가는 패킷의 출발지만 바꿀 뿐, 들어오는 연결을 막지 않는다. 집 공유기 뒤의 노트북에 인터넷에서 먼저 접속하기 어려운 데는 이유가 둘 있다. 인터넷에는 사설 주소로 가는 경로가 없어서, 바깥의 상대는 공유기의 공인 주소로만 패킷을 보낼 수 있다. 그리고 공유기에 그 패킷에 맞는 변환 기록이 없으면 패킷은 안쪽의 어느 호스트로도 넘겨지지 않는다. RFC 4864는 NAT가 주는 것처럼 보이는 보안이 미리 만들어진 변환 기록이 없다는 데서 온다고 적는다. 같은 수준의 보호는 기본 방화벽으로도 얻는다고 덧붙인다. 집 공유기가 들어오는 연결을 막는 규칙을 따로 두는지는 제품마다 다르다(미검증). 이 효과는 NAT의 부수 효과일 뿐이다. 이 실험의 `h2`처럼 사설 주소로 가는 경로를 가진 쪽에서는 그대로 닿는다. **NAT는 방화벽이 아니다.** 막고 싶은 연결은 방화벽 규칙으로 막는다(→9장).

::quiz{id="ch02-i08"}

::quiz{id="ch02-i09"}

## 2-9. IPv6 주소의 모양과 차이

IPv4 주소는 32비트라 약 43억 개뿐이다. **IPv6**는 주소를 128비트로 늘린 IP의 새 판이다. RFC 4291은 IPv6 주소를 16비트씩 여덟 조각의 16진수로 쓰고 콜론으로 잇는다고 정한다. 각 조각 앞의 0은 생략할 수 있고, 0으로만 된 조각이 이어진 곳은 `::`로 한 번만 줄일 수 있다. 예시에는 문서용으로 따로 떼어 둔 `2001:db8::/32`(RFC 3849) 범위를 쓴다.

```python
import ipaddress

a = ipaddress.ip_address("2001:0db8:0000:0000:0000:0000:0000:0001")
print(a.compressed)
print(a.exploded)
print(ipaddress.ip_network("2001:db8::/64").num_addresses == 2 ** 64)
print(ipaddress.ip_address("::1").is_loopback, ipaddress.ip_address("fe80::1").is_link_local)
print(ipaddress.ip_address("10.77.2.2").version, a.version)
```

```output
2001:db8::1
2001:0db8:0000:0000:0000:0000:0000:0001
True
True True
4 6
```

`compressed`는 줄인 표기, `exploded`는 펼친 표기다. 흔히 쓰는 `/64` 서브넷 하나에 2⁶⁴개의 주소가 든다. `::1`은 IPv4의 `127.0.0.1`에 해당하는 루프백 주소다. `fe80::/10` 범위는 한 링크 안에서만 쓰는 링크 로컬 주소이고, RFC 4291은 라우터가 이 주소를 가진 패킷을 넘기지 말아야 한다고 정한다.

헤더도 달라졌다. RFC 8200의 IPv6 헤더는 옵션 칸 없이 고정된 칸 여덟 개(합쳐 40바이트)다.

| 비교 | IPv4(RFC 791) | IPv6(RFC 8200) |
|---|---|---|
| 주소 | 32비트 | 128비트 |
| 헤더 | 20바이트 이상(옵션에 따라 늘어난다) | 40바이트 고정. 추가 정보는 확장 헤더로 따로 붙인다 |
| 수명 칸 | TTL | Hop Limit(하는 일은 같다. 홉마다 1씩 줄고 0이면 버린다) |
| 헤더 체크섬 | 있다 | 없다 |
| 조각내기 | 라우터도 할 수 있다 | 출발지 호스트만 한다 |
| 다음 헤더 | 프로토콜 칸 | Next Header 칸 |

이 과목의 실험망은 IPv4만 쓴다. 다만 실제 망에서는 IPv4 방화벽 규칙만 만들고 IPv6를 잊어, IPv6로는 그대로 열려 있는 일이 생길 수 있다. 9장에서 규칙을 만들 때 두 판을 함께 본다(→9장).

::quiz{id="ch02-i10"}

## 2-10. 보안으로 다시 보기와 정리

| 관찰 | 보안으로 보면 |
|---|---|
| 응답의 TTL이 64에서 홉 수만큼 줄었다 | 받은 TTL만 보고도 상대가 몇 홉 떨어졌는지, 처음 값이 얼마였는지 짐작할 수 있다. 패킷 하나가 보낸 쪽에 대한 정보를 흘린다 |
| traceroute로 중간 라우터 주소가 드러났다 | 라우터가 돌려보내는 Time exceeded만으로 망 안의 구조가 드러난다 |
| 포워딩을 켠 컴퓨터는 두 망을 잇는다 | 뜻하지 않은 포워딩은 분리해 둔 망 사이의 다리가 된다(→18장) |
| NAT는 출발지만 바꾸고 들어오는 연결을 막지 않았다 | NAT를 방화벽으로 여기지 않는다. 막을 것은 규칙으로 막는다(→9장) |

실험이 끝나면 네임스페이스를 지우고 프로젝트를 내린다. 네임스페이스를 지우면 그 안의 veth 끝도 사라지고, 짝인 라우터 쪽 `r-h1`, `r-h2`도 함께 없어진다.

```bash
docker compose -p ns02 exec router ip netns delete h1
docker compose -p ns02 exec router ip netns delete h2
docker compose -p ns02 exec router ip netns list
docker compose -p ns02 exec router ip -br link | awk '{print $1}' | cut -d@ -f1
```

```lab
lo
eth0
```

`ip netns list`는 아무것도 찍지 않았다. 라우터에는 `lo`와 `eth0`만 남았다. `router-nofwd`의 네임스페이스는 컨테이너를 지울 때 함께 없어진다. 넓은 권한을 준 컨테이너가 남지 않게 바로 내린다.

```bash
docker compose -p ns02 down -v
```

## 2-11. 실습과 문제

[문제 노트북](/notebooks/netsec/문제/ch02_IP_서브넷_라우팅_NAT.ipynb)에서 서브넷을 계산하고 최장 접두사 일치와 NAT 변환표를 직접 만든다. 막히면 [해설 노트북](/notebooks/netsec/해설/ch02_IP_서브넷_라우팅_NAT.ipynb)과 비교한다.

| 번호 | 과제 | 확인할 점 |
|---|---|---|
| 1 | 접두사 길이로 마스크 만들기 | 32비트 밖으로 넘친 비트를 잘랐는가 |
| 2 | 네트워크·브로드캐스트 주소와 호스트 수 | `/31`, `/32`를 따로 다뤘는가 |
| 3 | 주소 묶음을 가장 작은 서브넷으로 | 모든 주소가 들어가는가 |
| 4 | 최장 접두사 일치 | 맞는 줄이 여럿일 때 가장 긴 것을 골랐는가 |
| 5 | TTL로 홉 수 짐작 | 받은 값 이상인 처음 값 후보 중 가장 작은 것을 골랐는가 |
| 6 | 마스커레이드 변환표 | 응답의 목적지를 원래 주소로 되돌렸는가 |

## 2-12. 자주 나는 문제

| 증상(실제 문구) | 원인 | 해결 |
|---|---|---|
| `mount --make-shared /run/netns failed: Operation not permitted` | 컨테이너에 `SYS_ADMIN`이 없다 | Compose 파일의 `cap_add`를 확인한다 |
| `RTNETLINK answers: Operation not permitted` | 컨테이너에 `NET_ADMIN`이 없다 | Compose 파일의 `cap_add`를 확인한다 |
| `Cannot create namespace file "/run/netns/h1": File exists` | `topo.sh`를 두 번 실행했다 | `ip netns delete h1`, `ip netns delete h2` 후 다시 실행하거나 프로젝트를 내렸다가 다시 띄운다 |
| `sysctl: setting key "net.ipv4.ip_forward", ignoring: Read-only file system` | 실행 중인 컨테이너에서 커널 값을 바꾸려 했다. `NET_ADMIN`이 있어도 마찬가지다 | Compose의 `sysctls:`로 시작할 때 정한다 |
| 마스커레이드를 걸었는데 출발지가 그대로다 | 같은 ICMP 식별 번호의 연결 기록이 이미 있다 | `-e`로 다른 번호를 주거나 30초쯤 기다린다 |

첫째부터 넷째 줄의 문구는 작성 환경에서 재현했다. 넷째 줄의 명령은 오류를 내고도 바꾸려던 값을 먼저 한 줄 찍으므로, 값이 바뀐 것으로 착각하지 않게 `sysctl net.ipv4.ip_forward`로 다시 읽어 본다.

## 2-13. 공식 문서와 참고 자료

- RFC 791, Internet Protocol(헤더, TTL, 플래그): <https://www.rfc-editor.org/rfc/rfc791.html>
- IANA, Protocol Numbers(ICMP 1, TCP 6, UDP 17): <https://www.iana.org/assignments/protocol-numbers/protocol-numbers.xhtml>
- RFC 4632, Classless Inter-domain Routing(접두사 표기, 최장 일치): <https://www.rfc-editor.org/rfc/rfc4632.html>
- RFC 1918, Address Allocation for Private Internets: <https://www.rfc-editor.org/rfc/rfc1918.html>
- RFC 4864, Local Network Protection for IPv6(2.2절 NAT의 보안 효과와 기본 방화벽): <https://www.rfc-editor.org/rfc/rfc4864.html>
- RFC 2474, Definition of the Differentiated Services Field(DS 필드, DSCP): <https://www.rfc-editor.org/rfc/rfc2474>
- RFC 3168, The Addition of Explicit Congestion Notification(ECN) to IP(5절 ECN 필드): <https://www.rfc-editor.org/rfc/rfc3168>
- RFC 8200, IPv6 Specification: <https://www.rfc-editor.org/rfc/rfc8200.html>
- RFC 4291, IPv6 Addressing Architecture: <https://www.rfc-editor.org/rfc/rfc4291.html>
- RFC 3849, IPv6 Address Prefix Reserved for Documentation: <https://www.rfc-editor.org/rfc/rfc3849.html>
- ip-netns(8) 매뉴얼: <https://man7.org/linux/man-pages/man8/ip-netns.8.html>
- veth(4) 매뉴얼: <https://man7.org/linux/man-pages/man4/veth.4.html>
- traceroute(8) 매뉴얼: <https://man7.org/linux/man-pages/man8/traceroute.8.html>
- Linux 커널 문서, IP Sysctl(`ip_forward`): <https://docs.kernel.org/networking/ip-sysctl.html>
- nftables 매뉴얼(nat 체인, `srcnat` 우선순위): <https://www.netfilter.org/projects/nftables/manpage.html>
- Python 3.12, ipaddress: <https://docs.python.org/3.12/library/ipaddress.html>
