---
title: "방화벽과 패킷 필터: nftables"
description: nftables의 표·체인·훅과 기본 정책으로 서버에 기본 거부 입력 필터를 넣고, 허용·거절·버림의 차이를 캡처와 카운터로 확인한 뒤, 규칙 순서, 마스커레이드 NAT, 게이트웨이의 forward 필터, Docker가 넣는 방화벽 규칙까지 실험망에서 본다.
chapter: 9
order: 9
minutes:
  read: 50
  practice: 50
prerequisites: [0, 1, 2, 3, 5]
objectives:
  - text: "nftables의 표, 체인, 훅, 우선순위, 기본 정책이 각각 무엇인지 말하고, 패킷이 어느 훅을 지나는지 고른다"
    check: quiz
  - text: "상태 기반 기본 거부 규칙을 넣고, accept·reject·drop이 클라이언트와 캡처에 어떻게 보이는지 구별한다"
    check: quiz
  - text: "첫 일치 규칙으로 규칙 순서가 결과를 바꾸는 경우를 찾는다"
    check: quiz
  - text: "게이트웨이에서 마스커레이드가 주소를 바꾸는 과정과 forward 체인이 지나가는 연결을 거르는 방법을 구별하고, Docker가 넣는 방화벽 규칙의 영향을 설명한다"
    check: quiz
  - text: "실습 노트북 09를 끝낸다"
    check: notebook
---

5장에서 서버의 공격 표면을 줄이는 방법을 표로 정리했다. 서비스를 끄는 것이 가장 확실하고, 그다음이 듣는 주소를 좁히는 것이었다. 그런데 서비스를 꺼서도, `127.0.0.1`로 묶어서도 안 되는 경우가 있다. 개발용 포트를 잠깐 열어 둬야 하거나, 남이 만든 프로그램이 `0.0.0.0`으로만 듣는 경우다. 이때 쓰는 것이 표의 셋째 줄, **들어오는 패킷을 앞에서 걸러 내는 것**이다. **서버가 8080번과 5432번을 듣고 있는데 방화벽이 80번만 허용하면, 클라이언트는 두 포트를 똑같이 "막혔다"고 볼까?** 이 장에서 규칙을 직접 넣고, 막는 방법에 따라 클라이언트와 캡처에 다른 흔적이 남는 것을 확인한다. [3장](/netsec/ch03/)의 SYN·RST 플래그, [2장](/netsec/ch02/)의 라우팅과 네트워크 네임스페이스, [5장](/netsec/ch05/)의 공격 표면과 능력(`NET_ADMIN`)을 쓴다. [Linux 7-6](/linux/ch07/)의 ufw를 써 봤다면 그 아래에서 무엇이 일어나는지 보는 장이다. 읽기 50분, 실습 50분을 잡는다.

![패킷이 nftables 훅을 지나는 경로. 들어온 패킷은 prerouting을 지나 경로 결정에서 이 컴퓨터로 가면 input, 다른 컴퓨터로 가면 forward로 간다. 이 컴퓨터의 프로세스가 보내는 패킷은 output을 지난다. 나가는 패킷은 모두 postrouting을 지난다](/figures/netsec/ch09_nft_hooks.svg)

**그림 설명.** 왼쪽에서 패킷이 들어와 오른쪽으로 나간다. 들어온 패킷은 모두 prerouting 훅을 지난 뒤 경로 결정(routing)을 만난다. 목적지가 이 컴퓨터이면 위쪽 input 훅을 지나 프로세스(nginx, sshd 등)에 닿고, 다른 컴퓨터이면 아래쪽 forward 훅을 지난다. 프로세스가 보내는 패킷은 output 훅을 지난다. 나가는 패킷은 모두 postrouting 훅을 지난다. 노란 상자 셋은 이 장의 규칙이 걸리는 곳이다. 서버의 입력 필터는 input(9-3~9-6절), 게이트웨이의 마스커레이드는 postrouting(9-7절), 게이트웨이의 forward 필터는 forward(9-8절)에 건다. 훅 이름과 설명은 nft(8) 매뉴얼의 표를 따랐다.

## 9-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 표, 체인, 훅, 정책 | 기본 체인 선언 한 줄을 읽고 종류, 훅, 우선순위, 정책을 말한다 |
| 상태 기반 기본 거부 | 80번만 허용한 뒤 80, 8080, 5432번의 결과가 성공, `Connection refused`, `timed out`으로 갈리는 이유를 말한다 |
| 규칙 순서 | 앞에 끼워 넣은 규칙 하나가 뒤의 허용 규칙을 무력화하는 것을 보이고 Python 모형으로 재현한다 |
| NAT, forward, Docker | 마스커레이드 전후로 서버가 본 출발지 주소를 비교하고, forward 필터가 바깥에서 먼저 여는 연결만 막는 것을 확인하고, `flush ruleset`이 Docker의 DNS를 깨는 것을 확인한다(호스트 iptables가 nf_tables 뒤판일 때) |
| 실습 노트북 09 | [문제 노트북](/notebooks/netsec/문제/ch09_방화벽과_패킷_필터_nftables.ipynb)의 점검 셀이 모두 통과한다. 막히면 [해설 노트북](/notebooks/netsec/해설/ch09_방화벽과_패킷_필터_nftables.ipynb)을 본다 |

## 9-2. 패킷 필터와 nftables의 구조

**방화벽**(firewall)은 정한 규칙에 따라 통신을 허용하거나 막는 장치나 프로그램이다. 이 장에서 다루는 것은 그중 패킷 헤더(주소, 포트, 프로토콜)와 연결 상태를 보고 판정하는 **패킷 필터**(packet filter)다. 이 장은 Linux 커널의 패킷 필터를 nftables로 설정하고, 명령은 `nft`다. 실험실 이미지의 nftables는 1.0.9다.

nftables 설정은 세 단계로 담긴다.

| 단위 | 하는 일 | 이 장의 예 |
|---|---|---|
| 표(table) | 체인을 담는 그릇. 주소 계열(family)을 정한다 | `table inet filter`(IPv4와 IPv6를 함께) |
| 체인(chain) | 규칙을 순서대로 담는다. 2장에서 본 체인이다 | `chain input` |
| 규칙(rule) | 조건과 판정 | `tcp dport 80 accept` |

nft(8) 매뉴얼에 따르면 체인은 두 가지다. **기본 체인**(base chain)은 네트워크 스택에서 패킷이 들어오는 입구이고, 일반 체인은 점프 대상으로 규칙을 정리하는 데 쓴다. 기본 체인에는 종류(type), **훅**(hook), 우선순위(priority)를 반드시 적는다. 훅은 그림의 다섯 지점(prerouting, input, forward, output, postrouting)이다. 같은 훅에 기본 체인이 여럿이면 우선순위 값이 작은 체인을 먼저 지난다. 종류는 대부분 `filter`를 쓰고, 주소를 바꾸는 체인은 `nat`을 쓴다.

기본 체인에는 **기본 정책**(policy)도 적는다. 매뉴얼은 정책을 체인 안의 규칙이 명시적으로 허용하거나 거부하지 않은 패킷을 어떻게 할지 정하는 값이라고 설명하고, `accept`(기본값)와 `drop` 두 가지가 있다고 적는다. 정책을 `drop`으로 두고 필요한 것만 허용하는 방식을 **기본 거부**(default deny)라고 한다. OWASP 개발자 가이드도 명시적으로 허용하지 않은 접근은 기본으로 거부하라고 권한다(5장의 최소 권한과 같은 생각이다).

판정은 셋을 주로 쓴다. 매뉴얼에 따르면 `accept`와 `drop`은 규칙 평가를 바로 끝내는 절대 판정이다. 다만 둘이 끝내는 범위는 다르다. 매뉴얼은 `accept`한 패킷도 다른 훅에서, 또는 같은 훅에서 뒤에 평가되는 다른 기본 체인(우선순위 값이 더 큰 체인)에서 버려질 수 있다고 적는다. `drop`은 그 자리에서 끝나고, 뒤의 체인이나 훅은 평가되지 않으므로 다시 받아들일 수 없다. 작성 환경에서 같은 input 훅에 우선순위 0인 체인(ICMP `accept`)과 우선순위 10인 체인(ICMP `drop`)을 따로 두자, 두 규칙의 카운터가 모두 1이 되고 ping은 실패했다. 뒤의 체인을 지우자 ping이 성공했다. `reject`는 맞은 패킷에 오류 패킷을 돌려보내는 점만 빼면 `drop`과 같다.

| 판정 | 패킷 | 보내는 쪽이 보는 것 |
|---|---|---|
| `accept` | 통과시킨다 | 정상 응답 |
| `drop` | 소리 없이 버린다 | 응답이 없어 기다리다 시간 초과 |
| `reject with tcp reset` | 버리고 TCP RST를 돌려준다 | 바로 `Connection refused` |

::quiz{id="ch09-i01"}

## 9-3. 실험망과 첫 규칙

서버에 서비스 셋(80, 8080, 5432번)을 띄우고 `NET_ADMIN` 능력을 준다. 5장에서 본 것처럼 Docker는 이 능력을 기본으로 주지 않으므로, 규칙을 넣으려면 이것만 더한다. `cap`은 서버의 네트워크 네임스페이스를 공유하는 캡처 관찰자, `gw`는 9-7절의 게이트웨이다. 작업 폴더 `~/netsec-lab/ch09`에 여섯 파일을 저장한다. 첫째는 compose.yaml이다.

```compose
services:
  server:
    image: netsec-lab:1
    hostname: server
    cap_add:
      - NET_ADMIN
    command: ["bash", "/lab/server.sh"]
    volumes:
      - ./server.sh:/lab/server.sh:ro
      - ./ruleset.nft:/lab/ruleset.nft:ro
    networks:
      lab:
        ipv4_address: 10.77.9.2
        mac_address: "02:00:0a:4d:09:02"
  cap:
    image: netsec-lab:1
    network_mode: "service:server"
  client:
    image: netsec-lab:1
    hostname: client
    networks:
      lab:
        ipv4_address: 10.77.9.3
        mac_address: "02:00:0a:4d:09:03"
  gw:
    image: netsec-lab:1
    hostname: gw
    cap_add:
      - NET_ADMIN
      - SYS_ADMIN
    security_opt:
      - apparmor=unconfined
    volumes:
      - ./gw.sh:/lab/gw.sh:ro
      - ./nat.nft:/lab/nat.nft:ro
      - ./forward.nft:/lab/forward.nft:ro
    networks:
      lab:
        ipv4_address: 10.77.9.4
        mac_address: "02:00:0a:4d:09:04"

networks:
  lab:
    internal: true
    ipam:
      config:
        - subnet: 10.77.9.0/28
          gateway: 10.77.9.1
```

둘째는 서버의 서비스를 띄우는 `server.sh`다.

```conf
#!/bin/bash
# 서버에 서비스 셋: 웹(80), 개발용 웹(8080), 데이터베이스 흉내(5432)
mkdir -p /srv/www && echo "web ok" > /srv/www/index.html
python3 -m http.server 80 --bind 0.0.0.0 --directory /srv/www >/dev/null 2>&1 &
python3 -m http.server 8080 --bind 0.0.0.0 --directory /srv/www >/dev/null 2>&1 &
python3 -m http.server 5432 --bind 0.0.0.0 --directory /srv/www >/dev/null 2>&1 &
exec sleep infinity
```

셋째는 서버의 규칙 파일 `ruleset.nft`다. 넷째부터 여섯째 파일(`gw.sh`, `nat.nft`, `forward.nft`)은 9-7·9-8절에서 본다.

```nft
# 서버의 입력 필터. 여러 번 불러도 같은 결과가 되도록 표를 지우고 다시 만든다.
table inet filter {}
delete table inet filter

table inet filter {
    chain input {
        type filter hook input priority filter; policy drop;
        ct state established,related accept
        ct state invalid drop
        iif "lo" accept
        ip protocol icmp accept
        tcp dport 80 accept
        tcp dport 8080 counter reject with tcp reset
    }
}
```

첫 두 줄은 표가 없으면 빈 표를 만들고 곧바로 지운다. 그래서 파일을 몇 번 불러도 같은 표 하나만 남는다. Ubuntu 보안 문서는 `nft -f`로 넘긴 파일의 작업이 모두 원자적으로 수행된다고 적는다. 표를 지우는 줄과 다시 만드는 줄이 한 번에 적용되므로 그 사이에 규칙이 빈 순간이 없다. 작성 환경에서 이 파일을 두 번 연달아 불러도 오류 없이 같은 결과가 나왔다. 일부러 틀린 줄(`tcp dport 99999`)을 넣은 파일은 오류만 내고 이미 있던 규칙을 하나도 바꾸지 않았다. 규칙을 넣기 전에 서버의 표와 클라이언트 쪽 접속 결과를 본다.

```bash
cd ~/netsec-lab/ch09
docker compose -p ns09 up -d
docker compose -p ns09 exec server nft list tables
docker compose -p ns09 exec client bash -c 'for p in 80 8080 5432; do nc -zv -w 2 10.77.9.2 $p 2>&1; done'
```

```lab
table ip nat
Connection to 10.77.9.2 80 port [tcp/http] succeeded!
Connection to 10.77.9.2 8080 port [tcp/http-alt] succeeded!
Connection to 10.77.9.2 5432 port [tcp/postgresql] succeeded!
```

아무 규칙도 넣지 않았는데 `table ip nat`이 이미 있다. Docker가 사용자 정의 네트워크에 붙은 컨테이너에 넣는 표로, 9-9절에서 다시 본다. 작성 환경에서 기본 `bridge` 망에 붙인 컨테이너에는 이 표가 없었다. 또 작성 환경 호스트의 iptables는 nf_tables 뒤판(`iptables --version`에 `(nf_tables)`)이다. 호스트가 legacy 뒤판이면 Docker의 규칙이 `nft`에 보이지 않을 수 있고, 이 장의 `table ip nat` 출력과 9-9절 `flush ruleset`의 결과도 다를 수 있다(미검증). 세 포트는 모두 열려 있다. 이제 규칙 파일을 불러온다.

```bash
docker compose -p ns09 exec server nft -f /lab/ruleset.nft
docker compose -p ns09 exec server nft list table inet filter
```

```lab
table inet filter {
	chain input {
		type filter hook input priority filter; policy drop;
		ct state established,related accept
		ct state invalid drop
		iif "lo" accept
		ip protocol icmp accept
		tcp dport 80 accept
		tcp dport 8080 counter packets 0 bytes 0 reject with tcp reset
	}
}
```

`counter`를 단 규칙에는 맞은 패킷 수와 바이트 수가 붙는다. 아직 0이다.

표의 계열을 `inet`으로 둔 데도 까닭이 있다. 2장에서 IPv4 규칙만 만들고 IPv6를 잊으면 IPv6로는 열려 있을 수 있다고 했다. nft(8) 매뉴얼은 inet 계열을 IPv4와 IPv6를 함께 다루는 표를 만드는 계열로 설명한다. 그러면 이 표의 규칙은 모두 두 판에 맞을까? `nft -c`는 규칙을 넣지 않고 검사만 하고, `--debug=netlink`를 붙이면 규칙이 커널에 넘어갈 때의 비교 단계가 함께 찍힌다. 규칙 두 개의 첫 두 단계만 본다.

```bash
docker compose -p ns09 exec server bash -c 'nft -c --debug=netlink add rule inet filter input ip protocol icmp accept | sed -n 2,3p'
docker compose -p ns09 exec server bash -c 'nft -c --debug=netlink add rule inet filter input tcp dport 80 accept | sed -n 2,3p'
```

```lab
  [ meta load nfproto => reg 1 ]
  [ cmp eq reg 1 0x00000002 ]
  [ meta load l4proto => reg 1 ]
  [ cmp eq reg 1 0x00000006 ]
```

`ip protocol icmp`는 먼저 패킷의 계열(`nfproto`)을 비교한다. 작성 환경에서 `meta nfproto ipv4`를 같은 방법으로 번역하면 같은 값 `0x00000002`가 나왔다. 곧 이 규칙은 IPv4 패킷에만 맞는다. `tcp dport 80`에는 계열 비교가 없고 4계층 프로토콜만 본다. 그래서 80번 허용은 두 판에 함께 걸리지만, ping 허용은 IPv4에만 걸린다. IPv6의 ICMPv6도 받으려면 `meta l4proto ipv6-icmp accept` 같은 규칙을 따로 둔다. 작성 환경의 컨테이너에는 IPv6가 없어 이 규칙은 `nft -c` 검사만 통과시켰고 IPv6 패킷으로는 확인하지 못했다(미검증).

::quiz{id="ch09-i02"}

## 9-4. 기본 거부와 상태 기반 필터

도입부의 질문을 시험한다. 80번은 허용, 8080번은 거절(`reject`), 5432번은 어느 규칙에도 맞지 않아 정책(`drop`)으로 간다.

```bash
docker compose -p ns09 exec client bash -c 'for p in 80 8080 5432; do nc -zv -w 2 10.77.9.2 $p 2>&1; done'
```

```lab
Connection to 10.77.9.2 80 port [tcp/http] succeeded!
nc: connect to 10.77.9.2 port 8080 (tcp) failed: Connection refused
nc: connect to 10.77.9.2 port 5432 (tcp) timed out: Operation now in progress
```

8080번은 곧바로 `Connection refused`가 났다. 5432번은 `-w 2`로 정한 2초를 기다린 뒤 `timed out`이 났다. 둘 다 막혔지만 클라이언트가 보는 모습이 다르다. 3장에서 본 것처럼 닫힌 포트에 접속하면 RST가 돌아와 `Connection refused`가 난다. `reject with tcp reset`은 그 모습을 흉내 내고, `drop`은 아무 답도 하지 않는다. 포트 스캔(→10장)에서 이 차이가 "닫힘"과 "필터됨"으로 갈린다.

첫 규칙 `ct state established,related accept`가 하는 일이 중요하다. nftables는 2장에서 본 커널의 연결 추적 표(conntrack)가 붙인 상태를 `ct state`로 본다. 매뉴얼의 표에는 new, established, related, invalid, untracked가 있다. 이렇게 연결 상태까지 보고 판정하는 필터를 **상태 기반 필터**(stateful filter)라고 한다. 80번에 대한 SYN은 new 상태로 들어와 `tcp dport 80 accept`에 맞고, 그 뒤의 패킷은 established라 첫 규칙에서 바로 통과한다. 이 규칙이 없으면 서버가 바깥으로 연결을 열었을 때 돌아오는 응답(출발지 포트가 80이 아닌 패킷)까지 정책에 걸려 버려진다.

규칙을 위에서부터 보고 처음 맞은 규칙의 판정을 따르는 모형으로 같은 결과를 낸다.

```python
RULES = [
    ("ct state established,related", lambda p: p["state"] in ("established", "related"), "accept"),
    ("ct state invalid", lambda p: p["state"] == "invalid", "drop"),
    ('iif "lo"', lambda p: p["iif"] == "lo", "accept"),
    ("ip protocol icmp", lambda p: p["proto"] == "icmp", "accept"),
    ("tcp dport 80", lambda p: p["proto"] == "tcp" and p.get("dport") == 80, "accept"),
    ("tcp dport 8080", lambda p: p["proto"] == "tcp" and p.get("dport") == 8080, "reject"),
]
POLICY = "drop"

def evaluate(rules, policy, pkt):
    for text, match, verdict in rules:
        if match(pkt):
            return verdict, text
    return policy, "policy"

packets = [
    {"state": "new", "iif": "eth0", "proto": "tcp", "dport": 80},
    {"state": "new", "iif": "eth0", "proto": "tcp", "dport": 8080},
    {"state": "new", "iif": "eth0", "proto": "tcp", "dport": 5432},
    {"state": "established", "iif": "eth0", "proto": "tcp", "dport": 5432},
    {"state": "new", "iif": "lo", "proto": "tcp", "dport": 5432},
]
for p in packets:
    print(p["state"], p["iif"], p.get("dport"), "→", *evaluate(RULES, POLICY, p))
```

```output
new eth0 80 → accept tcp dport 80
new eth0 8080 → reject tcp dport 8080
new eth0 5432 → drop policy
established eth0 5432 → accept ct state established,related
new lo 5432 → accept iif "lo"
```

넷째 줄을 보자. 목적지가 5432번이어도 이미 맺어진 연결의 패킷이면 통과한다. 다섯째 줄처럼 서버 자신이 `lo`로 5432번에 접속하는 것도 통과한다. 바깥에서 새로 들어오는 5432번 연결만 막는 것이다.

::quiz{id="ch09-i03"}

::quiz{id="ch09-i04"}

## 9-5. 막힌 연결을 캡처와 카운터로 보기

서버 쪽에서는 두 실패가 어떻게 보일까? `cap`에서 캡처하는 동안 클라이언트가 출발지 포트를 고정(`-p`)해 8080번과 5432번에 한 번씩 접속한다. 출발지 포트를 고정해야 출력이 매번 같다.

```bash
docker compose -p ns09 exec -d cap tcpdump -i eth0 -n -U -w /tmp/fw.pcap 'tcp port 8080 or tcp port 5432'
docker compose -p ns09 exec client bash -c 'nc -z -w 2 -p 40080 10.77.9.2 8080; nc -z -w 2 -p 40432 10.77.9.2 5432'
docker compose -p ns09 exec cap pkill -INT tcpdump
docker compose -p ns09 exec cap bash -c "tcpdump -r /tmp/fw.pcap -n -t 2>/dev/null | awk '{print \$2, \$3, \$4, \$5, \$6}'"
```

```lab
10.77.9.3.40080 > 10.77.9.2.8080: Flags [S],
10.77.9.2.8080 > 10.77.9.3.40080: Flags [R.],
10.77.9.3.40432 > 10.77.9.2.5432: Flags [S],
10.77.9.3.40432 > 10.77.9.2.5432: Flags [S],
```

`awk`로 순서 번호처럼 매번 바뀌는 칸을 잘라 냈다. 8080번에는 SYN 하나에 RST(`R.`) 하나가 돌아갔다. 5432번에는 SYN이 두 번 왔고 답은 없다. 클라이언트 커널이 답을 못 받자 약 1초 뒤 SYN을 다시 보낸 것이다(재전송). tcpdump는 패킷이 input 훅에 닿기 전에 장치에서 잡으므로, 버려진 패킷도 캡처에는 보인다. 거절 규칙의 카운터도 본다.

```bash
docker compose -p ns09 exec server nft list chain inet filter input | grep counter
```

```lab
		tcp dport 8080 counter packets 2 bytes 120 reject with tcp reset
```

9-4절과 이 절에서 8080번에 한 번씩, SYN 두 개가 이 규칙에 맞았다. `drop` 정책으로 버린 5432번 패킷은 카운터가 없어 세지 않았다. 버린 패킷도 세고 싶으면 마지막에 `counter drop` 규칙을 둔다. 로그와 탐지는 17장에서 다룬다.

::quiz{id="ch09-i05"}

## 9-6. 규칙 순서

nftables는 체인의 규칙을 위에서부터 평가하고, `accept`나 `drop` 같은 절대 판정이 나오면 그 체인의 평가를 거기서 끝낸다. 그러면 **80번을 막는 규칙을 맨 앞에 끼워 넣으면** 뒤에 있는 `tcp dport 80 accept`는 어떻게 될까? `nft insert`는 체인의 맨 앞에 규칙을 넣는다.

```bash
docker compose -p ns09 exec server nft insert rule inet filter input tcp dport 80 drop
docker compose -p ns09 exec server nft list chain inet filter input | sed -n 3,5p
docker compose -p ns09 exec client nc -zv -w 2 10.77.9.2 80
docker compose -p ns09 exec server nft -f /lab/ruleset.nft
docker compose -p ns09 exec client nc -zv -w 2 10.77.9.2 80
```

```lab
		type filter hook input priority filter; policy drop;
		tcp dport 80 drop
		ct state established,related accept
nc: connect to 10.77.9.2 port 80 (tcp) timed out: Operation now in progress
Connection to 10.77.9.2 80 port [tcp/http] succeeded!
```

끼워 넣은 `drop`이 먼저 맞아 80번이 막혔다. 규칙 파일을 다시 불러오자 원래대로 돌아왔다. 9-3절의 "지우고 다시 만드는" 첫 두 줄 덕분이다. 모형에서도 같은 일이 일어난다.

```python
blocked = [("tcp dport 80 (끼워 넣음)", lambda p: p["proto"] == "tcp" and p.get("dport") == 80, "drop")] + RULES
web = {"state": "new", "iif": "eth0", "proto": "tcp", "dport": 80}
print(evaluate(RULES, POLICY, web))
print(evaluate(blocked, POLICY, web))
print(evaluate(blocked, POLICY, dict(web, state="established")))
```

```output
('accept', 'tcp dport 80')
('drop', 'tcp dport 80 (끼워 넣음)')
('drop', 'tcp dport 80 (끼워 넣음)')
```

셋째 줄을 보자. 끼워 넣은 규칙이 연결 상태 규칙보다 앞에 있으므로, 이미 맺어진 80번 연결의 패킷까지 버린다. 규칙을 고칠 때는 **어디에 넣는지**가 내용만큼 중요하다. 그래서 운영하는 서버에서는 명령으로 하나씩 고치기보다 규칙 파일 전체를 고쳐 `nft -f`로 한 번에 불러오는 편이 순서를 한눈에 확인하기 쉽다.

::quiz{id="ch09-i06"}

## 9-7. NAT와 마스커레이드

2장의 사설 주소는 그대로는 바깥 망에 쓸 수 없었다. 사설망의 호스트가 바깥 서버와 통신하려면, 그 사이의 게이트웨이가 패킷의 출발지 주소를 자기 주소로 바꿔 줘야 한다. 이것이 출발지 NAT다. nft(8) 매뉴얼은 2장에서 본 마스커레이드를 언제나 나가는 인터페이스의 IP 주소로 바꾸는 출발지 NAT의 특별한 형태로 설명하고, postrouting에서만 의미가 있다고 적는다.

실험에서는 `gw` 컨테이너 안에 네트워크 네임스페이스 `inside`를 만들어 사설망 호스트(`192.168.50.2`)로 쓴다. 2장과 같은 veth 방법이다. 뒷부분이 만드는 `outside`는 9-8절에서 쓴다. `gw.sh`는 아래와 같다. 네임스페이스를 만들려면 `SYS_ADMIN`과 `apparmor=unconfined`가 필요해 compose.yaml에서 `gw`에만 주었다. 넓은 권한이므로 실험이 끝나면 9-10절처럼 바로 지운다.

```conf
#!/bin/bash
# 게이트웨이 컨테이너 안에 사설망 호스트(inside)와 다른 망의 호스트(outside)를 네트워크 네임스페이스로 만든다(2장과 같은 방법).
set -e
ip netns add inside
ip link add veth-gw type veth peer name veth-in
ip link set veth-in netns inside
ip addr add 192.168.50.1/24 dev veth-gw
ip link set veth-gw up
ip -n inside addr add 192.168.50.2/24 dev veth-in
ip -n inside link set veth-in up
ip -n inside link set lo up
ip -n inside route add default via 192.168.50.1
# 9-8절에서 쓰는 outside: 게이트웨이 너머 다른 망(172.16.9.0/24)의 호스트
ip netns add outside
ip link add veth-gw2 type veth peer name veth-out
ip link set veth-out netns outside
ip addr add 172.16.9.1/24 dev veth-gw2
ip link set veth-gw2 up
ip -n outside addr add 172.16.9.2/24 dev veth-out
ip -n outside link set veth-out up
ip -n outside link set lo up
ip -n outside route add default via 172.16.9.1
```

먼저 NAT 없이 `inside`에서 서버의 80번에 접속하고, 서버 쪽 캡처에서 SYN이 붙은 패킷만 본다.

```bash
docker compose -p ns09 exec gw bash /lab/gw.sh
docker compose -p ns09 exec gw sysctl net.ipv4.ip_forward
docker compose -p ns09 exec -d cap tcpdump -i eth0 -n -U -w /tmp/nat.pcap 'tcp port 80 and tcp[tcpflags] & tcp-syn != 0'
docker compose -p ns09 exec gw ip netns exec inside nc -zv -w 2 -p 40050 10.77.9.2 80
docker compose -p ns09 exec cap pkill -INT tcpdump
docker compose -p ns09 exec cap bash -c "tcpdump -r /tmp/nat.pcap -n -t 2>/dev/null | awk '{print \$2, \$3, \$4, \$5, \$6}' | sort -u"
```

```lab
net.ipv4.ip_forward = 1
nc: connect to 10.77.9.2 port 80 (tcp) timed out: Operation now in progress
```

`gw`의 포워딩은 켜져 있지만(2장) 접속은 시간 초과로 끝났고, 서버 쪽 캡처에는 한 줄도 없다. 출발지가 `192.168.50.2`인 패킷은 서버에 닿기 전에 버려졌다. 9-9절에서 이 패킷을 버린 규칙을 찾는다. 캡처에 `192.168.50.2.40050 > 10.77.9.2.80: Flags [S],` 한 줄이 보이는 컴퓨터도 있다. 접속은 똑같이 시간 초과로 끝나지만 막힌 곳이 다르다. 그 까닭도 9-9절에서 본다. 이제 `gw`에 마스커레이드 규칙을 넣는다. Docker가 만든 `ip nat` 표와 섞이지 않게 표 이름을 `lab_nat`으로 따로 둔다.

```nft
# 게이트웨이의 출발지 NAT. Docker가 만든 ip nat 표와 섞이지 않게 표 이름을 따로 둔다.
table ip lab_nat {}
delete table ip lab_nat

table ip lab_nat {
    chain postrouting {
        type nat hook postrouting priority srcnat; policy accept;
        oifname "eth0" ip saddr 192.168.50.0/24 masquerade
    }
}
```

```bash
docker compose -p ns09 exec gw nft -f /lab/nat.nft
docker compose -p ns09 exec gw nft list table ip lab_nat
docker compose -p ns09 exec -d cap tcpdump -i eth0 -n -U -w /tmp/nat2.pcap 'tcp port 80 and tcp[tcpflags] & tcp-syn != 0'
docker compose -p ns09 exec gw ip netns exec inside nc -zv -w 2 -p 40051 10.77.9.2 80
docker compose -p ns09 exec cap pkill -INT tcpdump
docker compose -p ns09 exec cap bash -c "tcpdump -r /tmp/nat2.pcap -n -t 2>/dev/null | awk '{print \$2, \$3, \$4, \$5, \$6}' | sort -u"
```

```lab
table ip lab_nat {
	chain postrouting {
		type nat hook postrouting priority srcnat; policy accept;
		oifname "eth0" ip saddr 192.168.50.0/24 masquerade
	}
}
Connection to 10.77.9.2 80 port [tcp/http] succeeded!
10.77.9.2.80 > 10.77.9.4.40051: Flags [S.],
10.77.9.4.40051 > 10.77.9.2.80: Flags [S],
```

이번에는 접속이 성공했다. 서버가 본 출발지는 `192.168.50.2`가 아니라 `gw`의 주소 `10.77.9.4`다. 서버는 사설망이 있다는 사실조차 모른 채 `gw`에게 답했고, `gw`가 그 답의 목적지를 다시 `192.168.50.2`로 바꿔 `inside`에 넘겼다. 출발지 포트 40051은 이 실험에서는 그대로 남았다. nft(8) 매뉴얼은 nat 종류의 체인에는 연결의 첫 패킷만 지나가고, 그 연결의 이후 패킷은 같은 방식으로 바뀐다고 적는다. 그 기록을 모형으로 옮기면 이렇다.

```python
GW = "10.77.9.4"
nat_table = {}

def outbound(src, sport, dst, dport):
    nat_table[(GW, sport, dst, dport)] = (src, sport)
    return GW, sport, dst, dport

def inbound(src, sport, dst, dport):
    orig = nat_table.get((dst, dport, src, sport))
    return None if orig is None else (src, sport, *orig)

print("나갈 때:", outbound("192.168.50.2", 40051, "10.77.9.2", 80))
print("답이 올 때:", inbound("10.77.9.2", 80, GW, 40051))
print("기록 없는 패킷:", inbound("10.77.9.2", 80, GW, 40999))
```

```output
나갈 때: ('10.77.9.4', 40051, '10.77.9.2', 80)
답이 올 때: ('10.77.9.2', 80, '192.168.50.2', 40051)
기록 없는 패킷: None
```

바깥에서 `gw`의 주소로 먼저 보낸 패킷에는 NAT 기록이 없다. 사설망 안의 누구에게 넘길지 정할 근거가 없는 것이다. 이 성질 때문에 NAT가 방화벽처럼 보이기도 한다. 그러나 2장에서 본 것처럼, 사설 주소로 가는 경로를 아는 호스트가 `192.168.50.2`로 직접 보내면 마스커레이드는 아무것도 막지 않는다. NAT는 주소를 바꾸는 장치일 뿐이다. 허용할 것을 정하는 일은 필터 규칙이 맡고, 지나가는 패킷의 필터는 다음 절에서 건다.

::quiz{id="ch09-i07"}

## 9-8. forward 체인: 지나가는 연결 거르기

2장에서는 마스커레이드를 켠 뒤에도 반대 방향의 ping이 그대로 닿았다. **`gw`에서 마스커레이드를 켠 지금, 바깥 호스트가 `inside`에 먼저 접속하면 어떻게 될까?** `gw.sh`의 뒷부분은 `gw` 너머 다른 망(`172.16.9.0/24`)의 호스트 `outside`(`172.16.9.2`)를 만들었다. `outside`의 기본 경로는 `gw`이므로 `192.168.50.2`로 가는 길을 안다. 여섯째 파일 `forward.nft`는 `gw`의 forward 훅에 거는 필터다.

```nft
# 게이트웨이의 forward 필터. 안쪽(veth-gw)에서 시작한 연결과 그 응답만 지나가게 한다.
table inet lab_fwd {}
delete table inet lab_fwd

table inet lab_fwd {
    chain forward {
        type filter hook forward priority filter; policy drop;
        ct state established,related accept
        ct state invalid drop
        iifname "veth-gw" accept
        counter drop
    }
}
```

`iifname "veth-gw" accept`는 안쪽 장치(`veth-gw`)로 들어온 패킷만 새로 지나가게 한다. 그 연결의 응답은 첫 규칙에서 established로 통과한다. 마지막 `counter drop`은 9-5절에서 말한 대로 정책까지 내려온 패킷을 세면서 버린다. `inside`에 8000번 서비스를 띄우고, 규칙을 넣기 전과 뒤에 `outside`에서 접속한다. 마지막으로 `inside`에서 서버로 여는 연결도 시험한다.

```bash
docker compose -p ns09 exec -d gw ip netns exec inside python3 -m http.server 8000 --bind 192.168.50.2
docker compose -p ns09 exec gw ip netns exec outside nc -zv -w 2 192.168.50.2 8000
docker compose -p ns09 exec gw nft -f /lab/forward.nft
docker compose -p ns09 exec gw ip netns exec outside nc -zv -w 2 192.168.50.2 8000
docker compose -p ns09 exec gw ip netns exec inside nc -zv -w 2 -p 40052 10.77.9.2 80
docker compose -p ns09 exec gw nft list chain inet lab_fwd forward | grep counter
```

```lab
Connection to 192.168.50.2 8000 port [tcp/*] succeeded!
nc: connect to 192.168.50.2 port 8000 (tcp) timed out: Operation now in progress
Connection to 10.77.9.2 80 port [tcp/http] succeeded!
		counter packets 2 bytes 120 drop
```

규칙을 넣기 전에는 마스커레이드가 켜져 있는데도 `outside`가 먼저 건 연결이 성공했다. 2장과 같은 결과다. forward 필터를 넣자 같은 접속이 시간 초과로 끝났고, 카운터에는 SYN 두 개(처음 보낸 것과 재전송)가 잡혔다. 그래도 `inside`에서 바깥으로 여는 연결은 성공한다. 9-4절의 모형에 이 체인을 넣어 세 패킷을 판정한다. `outside`의 패킷은 `gw`의 `veth-gw2`로 들어오고, 서버의 응답은 `eth0`으로 들어온다.

```python
FWD = [
    ("ct state established,related", lambda p: p["state"] in ("established", "related"), "accept"),
    ("ct state invalid", lambda p: p["state"] == "invalid", "drop"),
    ('iifname "veth-gw"', lambda p: p["iif"] == "veth-gw", "accept"),
    ("counter", lambda p: True, "drop"),
]
through = [
    {"state": "new", "iif": "veth-gw2", "proto": "tcp", "dport": 8000},
    {"state": "new", "iif": "veth-gw", "proto": "tcp", "dport": 80},
    {"state": "established", "iif": "eth0", "proto": "tcp", "dport": 40052},
]
for p in through:
    print(p["state"], p["iif"], "→", *evaluate(FWD, "drop", p))
```

```output
new veth-gw2 → drop counter
new veth-gw → accept iifname "veth-gw"
established eth0 → accept ct state established,related
```

이 규칙은 `gw` 자신에게 오는 패킷은 보지 않는다. 그런 패킷은 그림의 input 훅을 지나고, 다른 컴퓨터로 넘겨지는 패킷만 forward 훅을 지난다. 정리하면, 필터를 어느 훅에 거는지가 무엇을 거를지 정한다. 서버를 지키는 규칙은 input에, 두 망 사이를 지키는 규칙은 forward에 건다. 2장의 말대로 NAT를 켰다고 바깥에서 여는 연결이 막히지는 않으므로, 막을 것은 forward 규칙으로 막는다.

::quiz{id="ch09-i08"}

## 9-9. Docker와 방화벽

Docker 공식 문서는 Linux에서 Docker가 네트워크 격리, 포트 공개, 필터링을 위해 방화벽 규칙을 만들고, 사용자는 Docker가 만든 규칙을 고치지 말라고 적는다. 이 실험망에서 그 영향이 두 군데 보였다.

**첫째, 호스트의 규칙.** 9-7절에서 NAT 없이 보낸 패킷이 사라진 것은 호스트에 있는 Docker의 규칙 때문이었다. 작성 환경(Docker Engine 29.10.2, iptables 방식) 호스트에서 이 실험망에 대한 규칙을 찾으면 이렇게 나온다. 브리지 이름은 실행할 때마다 다르다.

```bash
sudo iptables-save | grep -E 'DOCKER-INTERNAL.*10\.77\.9\.'
```

```sample
-A DOCKER-INTERNAL ! -s 10.77.9.0/28 -o br-25560f706d08 -j DROP
-A DOCKER-INTERNAL ! -d 10.77.9.0/28 -i br-25560f706d08 -j DROP
```

internal 망의 브리지로 나가는 패킷 중 출발지가 실험망 서브넷이 아닌 것과, 브리지에서 들어오는 패킷 중 목적지가 실험망 서브넷이 아닌 것을 버린다. 0장에서 확인한 "internal 망은 바깥에 닿지 않는다"는 성질을 만드는 규칙이 이것이다. 출발지가 `192.168.50.2`인 패킷은 첫 규칙에 걸렸다. 작성 환경에서 `iptables -L DOCKER-INTERNAL -v -n -x`로 보니, NAT 없이 한 번 접속한 뒤 첫 규칙의 카운터가 0에서 2(SYN과 재전송)로 늘었다. 마스커레이드로 출발지를 `10.77.9.4`로 바꾸자 이 규칙에 걸리지 않고 통과했다. 이 명령은 Linux 호스트의 root 권한이 필요하며, Docker Desktop과 WSL에서 같은 결과가 나오는지는 확인하지 못했다(미검증).

이 규칙이 같은 브리지에 붙은 컨테이너 사이의 패킷까지 보려면 조건이 있다. 호스트의 커널 모듈 `br_netfilter`가 올라와 있고 `bridge-nf-call-iptables`가 1이어야 한다. 커널 문서는 이 값이 1이면 브리지를 지나는 IPv4 패킷을 iptables 체인에 넘긴다고 적는다. 호스트에서 값을 확인한다.

```bash
cat /proc/sys/net/bridge/bridge-nf-call-iptables
```

`1`이면 위의 설명대로 규칙에 걸린다. `0`이거나 파일이 없으면(모듈이 올라오지 않았다) 같은 브리지 안의 패킷은 이 규칙을 거치지 않는다. 그러면 9-7절의 SYN이 서버까지 닿아 캡처에 한 줄이 남는다. 그래도 접속은 되지 않는다. internal 망의 서버에는 `192.168.50.2`로 가는 경로가 없어 답을 보내지 못하기 때문이다. Ubuntu 24.04에서 Docker Engine 28.0.4와 29.10.2로 이 값을 바꿔 가며 9-7절을 다시 실행했더니, 두 버전 모두 1일 때만 캡처가 비었다.

Docker 문서는 iptables 방식에서 사용자 규칙을 `DOCKER-USER` 체인에 넣으라고 권한다. Docker 29.0.0부터는 nftables 방식도 쓸 수 있지만 실험 기능이고, 그 방식에는 `DOCKER-USER` 체인이 없어 별도의 표와 기본 체인을 만들어야 한다고 적는다. [Docker 5-2](/docker/ch05/)에서 본 것처럼 Docker로 공개한 포트는 ufw 규칙이 적용되기 전에 라우팅되어 ufw 설정이 무시된다. 9-2절에서 본 것처럼 `accept`는 그 기본 체인의 평가만 끝낸다. 그래서 호스트에 내 표를 따로 만들어 `accept`해도, 같은 훅에 있는 Docker의 체인이 그 패킷을 버릴 수 있다. Docker의 nftables 문서도 nftables의 `accept` 규칙은 최종 판정이 아니라서, 받아들인 패킷을 다른 기본 체인이 버릴 수 있다고 적는다. 호스트 방화벽으로 컨테이너를 지키려면 이런 구조를 먼저 알아야 한다.

**둘째, 컨테이너 안의 규칙.** 9-3절에서 아무것도 넣기 전에 본 `table ip nat`은 Docker가 컨테이너의 네임스페이스에 넣은 표다. 내장 DNS 서버(`127.0.0.11`)로 가는 질의를 실제 DNS 처리 포트로 돌려보내는 규칙이 들어 있다(작성 환경의 `nft list ruleset`에서 `ip daddr 127.0.0.11 … dport 53`을 바꾸는 규칙을 확인했다. 포트 번호는 컨테이너마다 달라 싣지 않았다). 흔히 쓰는 `flush ruleset`으로 "깨끗하게" 시작하면 이 표까지 지워진다. 아래 결과는 호스트 iptables가 nf_tables 뒤판인 작성 환경의 것이다(9-3절).

```bash
docker compose -p ns09 exec gw bash -c 'nft list tables; getent hosts server || echo "이름 풀이 실패"
nft flush ruleset; nft list tables; getent hosts server || echo "이름 풀이 실패"'
```

```lab
table ip nat
table ip lab_nat
table inet lab_fwd
10.77.9.2       server
이름 풀이 실패
```

`flush ruleset` 전에는 이름 `server`가 `10.77.9.2`로 풀렸고, 뒤에는 표가 하나도 없고 이름 풀이도 실패한다. 그래서 이 장의 규칙 파일은 `flush ruleset` 대신 자기 표만 지우고 다시 만든다. `gw`는 이 실험의 마지막이라 그대로 두고 정리한다.

::quiz{id="ch09-i09"}

## 9-10. 실험 정리

```bash
docker compose -p ns09 down -v
docker ps -a --filter name=ns09
docker network ls --filter name=ns09
```

컨테이너를 지우면 그 네트워크 네임스페이스와 그 안의 nftables 규칙, `inside`·`outside` 네임스페이스도 함께 사라진다. `gw`에 준 `SYS_ADMIN`처럼 넓은 권한은 이 실험에서만 쓴다.

::quiz{id="ch09-i10"}

## 9-11. 자주 나는 문제

| 증상(실제 문구) | 원인 | 해결 |
|---|---|---|
| `Error: Could not process rule: Operation not permitted` | 컨테이너에 `NET_ADMIN`이 없다(작성 환경에서 `client`에서 `nft add table inet t`를 실행하자 이 문구가 났다. `nft list tables`는 `Operation not permitted (you must be root)`를 냈다) | 규칙을 넣을 서비스에만 `cap_add: [NET_ADMIN]`을 준다 |
| `nft -f` 뒤 컨테이너 이름이 안 풀린다 | 규칙 파일에 `flush ruleset`이 있어 Docker의 `ip nat` 표가 지워졌다 | 자기 표만 지우고 다시 만든다(9-3절의 첫 두 줄). 이미 지웠으면 컨테이너를 다시 만든다 |
| 허용 규칙을 넣었는데 막힌다 | 그 앞의 규칙이 먼저 맞았다 | `nft list chain`으로 순서를 보고 규칙 파일에서 순서를 고친다 |
| 연결은 되는데 응답이 안 온다 | `ct state established,related accept`가 없어 돌아오는 패킷이 정책에 걸렸다 | 상태 규칙을 체인 맨 앞에 둔다 |
| NAT 없이 사설 주소로 보낸 접속이 시간 초과 | 출발지가 실험망 서브넷이 아니라 Docker의 internal 규칙에 버려졌다 | 게이트웨이에 마스커레이드를 넣는다(9-7절) |
| 게이트웨이의 input에 규칙을 넣었는데 지나가는 연결이 안 막힌다 | 지나가는 패킷은 input이 아니라 forward 훅을 지난다 | forward 체인에 규칙을 건다(9-8절) |

## 9-12. 공식 문서와 참고 자료

- nft(8), Ubuntu 24.04 매뉴얼(nftables 1.0.9): <https://manpages.ubuntu.com/manpages/noble/man8/nft.8.html>
- Ubuntu Security Docs, nftables(`nft -f`의 원자적 적용): <https://documentation.ubuntu.com/security/security-features/network/firewall/nftables/>
- Linux 커널 문서, IP Sysctl(`bridge-nf-call-iptables`): <https://docs.kernel.org/networking/ip-sysctl.html>
- Docker Docs, Packet filtering and firewalls: <https://docs.docker.com/engine/network/packet-filtering-firewalls/>
- Docker Docs, Docker with iptables: <https://docs.docker.com/engine/network/firewall-iptables/>
- Docker Docs, Docker with nftables: <https://docs.docker.com/engine/network/firewall-nftables/>
- OWASP Developer Guide, Principles of security: <https://devguide.owasp.org/en/02-foundations/03-security-principles/>
- capabilities(7), Ubuntu 24.04 매뉴얼(CAP_NET_ADMIN): <https://manpages.ubuntu.com/manpages/noble/man7/capabilities.7.html>
