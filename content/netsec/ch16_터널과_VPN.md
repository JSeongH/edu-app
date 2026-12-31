---
title: 터널과 VPN
description: VXLAN 터널을 직접 만들어 패킷이 패킷에 실리는 모습을 캡처하고, 터널이 곧 암호화는 아니라는 점, SSH 포트 전달의 보안 성질과 막는 법, IPsec·WireGuard와 분할 터널링을 정리한다.
chapter: 16
order: 16
minutes:
  read: 45
  practice: 45
prerequisites: [0, 1, 2, 3, 6, 8, 9, 11]
objectives:
  - text: "터널이 안쪽 패킷을 바깥 헤더로 감싸는 구조를 캡처에서 읽고, 터널만으로는 내용이 보호되지 않음을 설명한다"
    check: quiz
  - text: "터널이 덧붙이는 바이트로 안쪽 MTU를 계산하고, MTU를 넘는 패킷이 어떻게 되는지 예측한다"
    check: quiz
  - text: "SSH 로컬 포트 전달로 막힌 서비스에 닿고, 선 위와 터널 끝에서 보이는 것의 차이와 sshd에서 전달을 막는 방법을 설명한다"
    check: quiz
  - text: "IPsec과 WireGuard의 차이, 분할 터널링과 전체 터널링의 경로 차이를 설명한다"
    check: quiz
  - text: "실습 노트북 16을 끝낸다"
    check: notebook
---

회사 내부 보고서 서버는 `127.0.0.1`에서만 듣는다. 바깥에서는 접속할 수 없다. 그런데 SSH로 로그인할 수 있는 직원은 명령 한 줄로 자기 노트북에서 그 보고서를 연다. **방화벽을 건드리지 않았는데 어떻게 닿았을까? 그 사이의 선 위에서는 보고서 내용이 보일까?** 이 장은 터널을 직접 만들어 캡처로 답한다. [1장](/netsec/ch01/)의 캡슐화와 MTU, [2장](/netsec/ch02/)의 최장 접두사 일치, [8장](/netsec/ch08/)에서 본 "암호화하면 선 위에서 내용이 안 보인다"를 터널에 적용한다. SSH 서버 설정은 [11장](/netsec/ch11/)에서 강화한 것을 전제로 하고, 포트 전달 명령 자체는 [터미널과 Git 13장](/terminal-git/ch13/)에서 이미 썼다. 읽기 45분, 실습 45분을 잡는다.

![터널 안팎의 패킷 그림. 위쪽 VXLAN 터널에서는 바깥 IP·UDP·VXLAN 헤더 뒤에 안쪽 패킷이 그대로 실려 캡처에 password=hunter2가 보인다. 아래쪽 SSH 포트 전달에서는 선 위의 22번 연결에 내용이 보이지 않고, 서버 안의 lo에서만 보고서가 평문으로 보인다](/figures/netsec/ch16_tunnel_layers.svg)

**그림 설명.** 위 줄은 16-2절의 VXLAN 터널이다. 바깥 IPv4 헤더(20바이트), UDP 헤더(8바이트, 목적지 4789번), VXLAN 헤더(8바이트) 뒤에 안쪽 이더넷 프레임(헤더 14바이트)이 실린다. 바깥 헤더 셋과 안쪽 이더넷 헤더를 모두 더하면 50바이트이고, 그래서 안쪽 MTU가 1450이 된다(16-3절). 안쪽 UDP의 내용 `password=hunter2`는 캡처에서 그대로 읽힌다. 아래 줄은 16-4절의 SSH 로컬 포트 전달이다. 클라이언트의 9000번으로 들어간 요청이 22번 SSH 연결 안에서 암호화되어 서버까지 가고, 서버 안에서 `127.0.0.1:8080`으로 다시 평문이 된다. `eth0` 캡처에는 보고서 글자가 0번, `lo` 캡처에는 1번 보인다.

## 16-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 터널의 구조 | VXLAN 캡처의 두 줄짜리 출력에서 바깥 패킷과 안쪽 패킷을 가려낸다 |
| 오버헤드와 MTU | VXLAN 50바이트, WireGuard 60바이트로 안쪽 MTU를 계산한다 |
| SSH 포트 전달 | `eth0`에서 0번, `lo`에서 1번 보인 이유를 말하고 `AllowTcpForwarding no`의 효과를 예측한다 |
| VPN과 분할 터널링 | 목적지 주소마다 터널로 가는지 판정한다 |
| 실습 노트북 | 오버헤드 계산과 경로 판정 문제를 모두 통과한다 |

## 16-2. 터널의 원리: 패킷을 패킷에 싣기

1장의 캡슐화에서는 위 계층의 데이터에 아래 계층의 헤더가 하나씩 붙었다. **터널링**(tunneling)은 이미 완성된 패킷(또는 프레임)을 통째로 다른 패킷의 데이터 칸에 싣는 것이다. 실린 쪽을 안쪽 패킷, 싣는 쪽을 바깥 패킷이라고 부른다. 바깥 패킷은 보통의 경로로 터널 반대쪽 끝까지 가고, 끝에서 바깥 헤더를 벗기면 안쪽 패킷이 나온다. 중간의 라우터와 스위치는 바깥 헤더만 본다.

실험에는 **VXLAN**(Virtual eXtensible Local Area Network)을 쓴다. RFC 7348에 따르면 VXLAN은 이더넷 프레임을 UDP에 싣고, 8바이트 VXLAN 헤더에 24비트 망 번호(VNI)를 담으며, UDP 목적지 포트로 4789를 쓴다. Docker 문서도 여러 호스트를 잇는 overlay 네트워크의 기본 포트를 UDP 4789번으로 적고, 그 암호화 옵션이 VXLAN 수준에서 IPsec을 켠다고 설명한다. 이 장에서는 VXLAN 장치를 직접 만든다. 이 환경에서는 WireGuard 장치를 만들 수 없었지만 VXLAN 장치는 만들 수 있었다.

작업 폴더 `~/netsec-lab/ch16`에 `compose.yaml`을 만든다. `server`는 SSH 서버와 `127.0.0.1:8080`에서만 듣는 웹 서버를 함께 띄운다. `capture`는 `server`의 네트워크 네임스페이스를 함께 쓰는 관찰자다(0장).

```compose
name: ns16
services:
  server:
    image: netsec-lab:1
    cap_add: [NET_ADMIN]
    volumes:
      - ./www:/srv/www:ro
    command:
      - sh
      - -c
      - |
        useradd -m -s /bin/bash lab
        mkdir -p /run/sshd && ssh-keygen -A >/dev/null
        python3 -m http.server 8080 --bind 127.0.0.1 -d /srv/www 2>/dev/null &
        exec /usr/sbin/sshd -D -e
    networks:
      lab:
        ipv4_address: 10.77.16.2
        mac_address: "02:42:0a:4d:10:02"
  capture:
    image: netsec-lab:1
    network_mode: "service:server"
    cap_add: [NET_ADMIN, NET_RAW]
  client:
    image: netsec-lab:1
    cap_add: [NET_ADMIN]
    networks:
      lab:
        ipv4_address: 10.77.16.3
        mac_address: "02:42:0a:4d:10:03"
networks:
  lab:
    internal: true
    ipam:
      config:
        - subnet: 10.77.16.0/28
          gateway: 10.77.16.1
```

`www/index.html`에는 `REPORT-Q4 internal only` 한 줄을 넣는다. 캡처에서 찾기 쉽게 영문으로 쓴다. 실험망을 띄우고, 두 컨테이너에 VXLAN 장치 `vx0`을 만든다. 터널 안쪽 주소는 `192.168.42.0/24`다. `2>/dev/null`은 Ubuntu판 `ip`가 VXLAN 장치를 만들 때마다 찍는 안내 한 줄(`info: Using default fan map value (33)`)을 숨긴다. 안쪽 UDP 하나를 보내는 `send_udp.py`도 클라이언트에 넣는다.

```bash
cd ~/netsec-lab/ch16
mkdir -p www && echo "REPORT-Q4 internal only" > www/index.html
docker compose -p ns16 up -d
docker compose -p ns16 exec server sh -c 'ip link add vx0 address 02:00:00:00:42:01 type vxlan id 42 remote 10.77.16.3 dstport 4789 srcport 4789 4790 dev eth0 2>/dev/null && ip addr add 192.168.42.1/24 dev vx0 && ip link set vx0 up'
docker compose -p ns16 exec client sh -c 'ip link add vx0 address 02:00:00:00:42:02 type vxlan id 42 remote 10.77.16.2 dstport 4789 srcport 4789 4790 dev eth0 2>/dev/null && ip addr add 192.168.42.2/24 dev vx0 && ip link set vx0 up'
docker compose -p ns16 cp send_udp.py client:/root/send_udp.py
```

```python norun
# 터널 안쪽 주소 192.168.42.2:5000에서 192.168.42.1:6000으로 UDP 한 개를 보낸다.
import socket

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("192.168.42.2", 5000))
s.sendto(b"password=hunter2", ("192.168.42.1", 6000))
print("UDP 1개 보냄")
```

`srcport 4789 4790`은 바깥 UDP의 출발지 포트를 4789 하나로 고정한다. RFC 7348은 이 포트를 안쪽 패킷의 필드로 계산한 해시로 정하라고 권하는데, 그러면 실행마다 출력이 달라지므로 실험에서만 고정했다.

**예측해 보자.** 서버의 `eth0`에서 캡처하면 무엇이 보일까? 안쪽 주소 `192.168.42.x`가 보일까?

캡처 조건의 `udp[28:2] != 0x86dd`는 안쪽 프레임이 IPv6인 패킷을 뺀다. UDP 헤더 8바이트, VXLAN 헤더 8바이트, 안쪽 이더넷의 두 MAC 주소 12바이트를 지난 28바이트 자리에 안쪽 프레임의 종류가 있고, IPv6의 값이 `0x86dd`다. 컨테이너에서 IPv6가 켜져 있으면 `vx0`이 생기자마자 IPv6가 이웃을 찾는 패킷을 보낸다. 이 조건이 없으면 `-c 3`이 그 패킷들로 먼저 찰 수 있다.

```bash
docker compose -p ns16 exec -d capture tcpdump -n -i eth0 -c 3 -w /tmp/vx.pcap 'udp port 4789 and udp[28:2] != 0x86dd'
docker compose -p ns16 exec client python3 /root/send_udp.py
docker compose -p ns16 exec capture sh -c 'tcpdump -n -t -r /tmp/vx.pcap 2>/dev/null'
```

```lab
UDP 1개 보냄
IP 10.77.16.3.4789 > 10.77.16.2.4789: VXLAN, flags [I] (0x08), vni 42
ARP, Request who-has 192.168.42.1 tell 192.168.42.2, length 28
IP 10.77.16.2.4789 > 10.77.16.3.4789: VXLAN, flags [I] (0x08), vni 42
ARP, Reply 192.168.42.1 is-at 02:00:00:00:42:01, length 28
IP 10.77.16.3.4789 > 10.77.16.2.4789: VXLAN, flags [I] (0x08), vni 42
IP 192.168.42.2.5000 > 192.168.42.1.6000: UDP, length 16
```

tcpdump는 패킷 하나를 두 줄로 찍었다. 윗줄은 바깥 패킷으로, 실험망 주소 사이의 UDP 4789번이다. 아랫줄은 그 안에 실린 안쪽 내용이다. 처음 두 패킷은 터널 안의 ARP 요청과 응답이다(1장). 안쪽에서 보면 `vx0` 두 개가 같은 스위치에 붙은 것과 같아서, ARP 브로드캐스트도 터널을 지난다. 세 번째 패킷이 `send_udp.py`의 UDP다. 그러면 내용은 보일까?

```bash
docker compose -p ns16 exec capture sh -c 'tcpdump -n -A -r /tmp/vx.pcap 2>/dev/null | grep -c hunter2'
```

```lab
1
```

보인다. VXLAN은 패킷을 다른 곳으로 옮길 뿐 내용을 감추지 않는다. RFC 7348도 이런 공격을 막는 장치를 따로 넣지 않았고, 터널로 흐르는 트래픽은 IPsec 같은 기존 보안 장치로 보호할 수 있다고 적는다. **터널과 암호화는 별개다.** 내용을 지키려면 터널 안의 프로토콜(8장의 TLS)이나 터널 자체(16-6절의 IPsec, WireGuard)가 암호화해야 한다.

::quiz{id="ch16-i01"}

::quiz{id="ch16-i02"}

## 16-3. 터널이 덧붙이는 바이트와 MTU

바깥 헤더가 붙는 만큼 안쪽 패킷이 쓸 수 있는 크기는 줄어든다. 실험망의 링크 MTU는 1500이다. **예측해 보자.** `vx0`의 MTU는 얼마일까? 그 크기를 1바이트 넘는 패킷은 어떻게 될까?

```bash
docker compose -p ns16 exec client sh -c 'ip link show vx0 | grep -o "mtu [0-9]*"'
docker compose -p ns16 exec client sh -c 'ping -c 1 -W 1 -M do -s 1422 192.168.42.1 | grep -o "[0-9]* received"'
docker compose -p ns16 exec client sh -c 'ping -c 1 -W 1 -M do -s 1423 192.168.42.1 2>&1 | grep "local error"'
```

```lab
mtu 1450
1 received
ping: local error: message too long, mtu=1450
```

`dev eth0`으로 아래 장치를 알려 주었기 때문에 커널이 `vx0`의 MTU를 1450으로 정했다. `ping -s`는 ICMP 데이터 크기다. ICMP 헤더 8바이트와 IP 헤더 20바이트를 더하면 1422는 정확히 1450바이트, 1423은 1451바이트다. `-M do`는 조각내지 말라는 표시(DF)를 켠다. 그래서 1451바이트 패킷은 보내기도 전에 "메시지가 너무 길다"로 실패했다. 덧붙는 바이트는 터널마다 다르다. WireGuard 프로토콜 문서는 전송 메시지 헤더가 16바이트이고, 암호화하면 인증 태그 16바이트가 붙는다고 적는다.

```python
IPV4, UDP = 20, 8
overhead = {
    "VXLAN": IPV4 + UDP + 8 + 14,       # VXLAN 헤더 8, 안쪽 이더넷 헤더 14
    "WireGuard": IPV4 + UDP + 16 + 16,  # 전송 메시지 헤더 16, 인증 태그 16
}
link_mtu = 1500
for name, extra in overhead.items():
    print(f"{name}: 덧붙는 바이트 {extra}, 안쪽 MTU {link_mtu - extra}")
inner = 1500
print("안쪽 MTU를 줄이지 않으면 바깥 패킷:", inner + overhead["VXLAN"], "바이트")
```

```output
VXLAN: 덧붙는 바이트 50, 안쪽 MTU 1450
WireGuard: 덧붙는 바이트 60, 안쪽 MTU 1440
안쪽 MTU를 줄이지 않으면 바깥 패킷: 1550 바이트
```

VXLAN의 계산값 1450은 커널이 정한 값과 같다. WireGuard 값은 바깥이 IPv4일 때의 계산이다. 같은 문서에 따르면 안쪽 패킷은 암호화 전에 16바이트 배수가 되도록 0으로 채워지므로, 실제 크기는 0~15바이트 더 늘 수 있다. 이 환경에서는 WireGuard 장치를 만들 수 없어 실제 MTU는 확인하지 못했다(미검증). 안쪽 MTU를 줄이지 않으면 1500바이트 안쪽 패킷이 1550바이트 바깥 패킷이 되어 링크 MTU를 넘는다. 바깥 패킷이 조각나거나, DF가 켜져 있으면 버려진다. 작은 패킷은 통하는데 큰 파일 전송만 멈추는 증상은 대개 이 문제다.

::quiz{id="ch16-i03"}

## 16-4. SSH 로컬 포트 전달: 암호화된 통로

SSH는 로그인뿐 아니라 TCP 연결을 SSH 연결 안으로 옮겨 주는 기능이 있다. **로컬 포트 전달**(local port forwarding)은 클라이언트의 한 포트로 들어온 연결을 SSH 연결로 보내, 서버 쪽에서 본 주소로 다시 연결해 주는 기능이다. OpenSSH의 `ssh(1)` 문서는 `-L`이 로컬 포트로 들어온 연결을 보안 채널로 전달하고, 원격 컴퓨터에서 대상 주소로 연결한다고 설명한다. VXLAN이 이더넷 프레임을 통째로 싣는 것과 달리, 포트 전달은 TCP 연결 하나의 바이트 흐름만 옮긴다.

먼저 클라이언트에서 서버의 8080번에 바로 접속해 본다. 서버의 웹 서버는 `127.0.0.1`에서만 듣는다.

```bash
docker compose -p ns16 exec client curl -sS -m 3 http://10.77.16.2:8080/
```

접속은 실패한다(아래 lab 블록의 첫 줄). 이제 클라이언트에 키를 만들고, 공개 키를 서버의 `lab` 사용자에게 넣는다. 11장에서 본 대로 `~/.ssh`는 700, `authorized_keys`는 600이어야 한다.

```bash
docker compose -p ns16 exec client ssh-keygen -t ed25519 -N '' -q -f /root/.ssh/id_ed25519
docker compose -p ns16 exec -T client cat /root/.ssh/id_ed25519.pub | docker compose -p ns16 exec -T server sh -c 'install -d -m 700 -o lab -g lab /home/lab/.ssh && cat > /home/lab/.ssh/authorized_keys && chown lab:lab /home/lab/.ssh/authorized_keys && chmod 600 /home/lab/.ssh/authorized_keys'
```

서버의 `eth0`과 `lo`를 따로 캡처해 두고 터널을 연다. `-f`는 명령을 실행하기 직전에 백그라운드로 가고, `-N`은 원격 명령 없이 전달만 한다. `ExitOnForwardFailure=yes`는 전달을 열지 못하면 바로 끝내게 한다. `StrictHostKeyChecking=accept-new`는 처음 보는 서버 키를 묻지 않고 저장한다. 실험망에서 시간을 줄이려는 설정이고, 실제 서버에서는 터미널과 Git 13-1절처럼 지문을 확인한다.

```bash
docker compose -p ns16 exec -d capture tcpdump -n -i eth0 -w /tmp/eth0.pcap tcp
docker compose -p ns16 exec -d capture tcpdump -n -i lo -w /tmp/lo.pcap tcp
docker compose -p ns16 exec client ssh -f -N -o StrictHostKeyChecking=accept-new -o ExitOnForwardFailure=yes -L 9000:127.0.0.1:8080 lab@10.77.16.2
docker compose -p ns16 exec client curl -sS http://127.0.0.1:9000/
```

```lab
curl: (7) Failed to connect to 10.77.16.2 port 8080 after 0 ms: Couldn't connect to server
Warning: Permanently added '10.77.16.2' (ED25519) to the list of known hosts.
REPORT-Q4 internal only
```

바로 접속하면 실패하던 서버가 터널로는 보고서를 돌려준다. 클라이언트의 `127.0.0.1:9000`이 SSH 연결을 지나, 서버 안에서 `127.0.0.1:8080`으로 이어졌다. 서버 입장에서 이 연결은 자기 자신(`127.0.0.1`)에서 온 것이다. **예측해 보자.** 두 캡처에서 보고서 글자는 각각 몇 번 보일까?

```bash
docker compose -p ns16 exec capture pkill tcpdump
docker compose -p ns16 exec capture sh -c 'for f in eth0 lo; do printf "%s: " "$f"; tcpdump -n -A -r /tmp/$f.pcap 2>/dev/null | grep -c "REPORT-Q4"; done'
```

```lab
eth0: 0
lo: 1
```

선 위(`eth0`)에는 22번 포트의 암호화된 SSH 패킷만 있어 보고서가 한 번도 보이지 않는다. 서버 안의 `lo`에는 sshd가 웹 서버에 다시 연결한 평문 HTTP가 있어 한 번 보인다. 암호화는 터널의 두 끝 사이에서만 유지된다. 터널 끝을 지난 구간은 다시 평문이다. 터널 끝의 컴퓨터를 믿을 수 없다면 그 안쪽 구간도 TLS로 지켜야 한다.

::quiz{id="ch16-i04"}

::quiz{id="ch16-i05"}

## 16-5. 터널이 정책을 우회할 때: 탐지와 방어

16-4절의 터널은 편리하지만 같은 이유로 위험하다. 서버의 관리자는 보고서를 `127.0.0.1`에만 열어 바깥에서 못 보게 정했다. 그런데 SSH 계정이 있는 사람은 터널로 그 정책을 넘었다. 9장의 방화벽도 22번을 허용했다면 이 흐름을 막지 못한다. 방화벽에는 22번 연결 하나만 보이기 때문이다. 공격자가 계정 하나를 빼앗으면 같은 방법으로 내부 서비스에 닿는다.

방어는 서버의 SSH 설정에서 한다. `sshd_config(5)` 문서에 따르면 `AllowTcpForwarding`의 기본값은 `yes`이고, `no`는 모든 TCP 전달을 막는다. `PermitOpen`은 전달할 수 있는 목적지를 제한하고, `DisableForwarding`은 X11, 에이전트, TCP, 유닉스 소켓(StreamLocal) 전달을 모두 끈다. **예측해 보자.** 전달을 끈 뒤 같은 명령으로 터널을 열면 어디서 실패할까?

```bash
docker compose -p ns16 exec client pkill -f "ssh -f"
echo "AllowTcpForwarding no" | docker compose -p ns16 exec -T server sh -c 'cat > /etc/ssh/sshd_config.d/10-lab.conf && sshd -t && kill -HUP 1'
docker compose -p ns16 exec client ssh -f -N -o ExitOnForwardFailure=yes -L 9000:127.0.0.1:8080 lab@10.77.16.2
docker compose -p ns16 exec client curl -sS -m 3 http://127.0.0.1:9000/
docker compose -p ns16 logs --no-log-prefix server | grep "refused local port forward" | sed -E 's/originator 127\.0\.0\.1 port [0-9]+/originator 127.0.0.1 port N/'
```

```lab
curl: (56) Recv failure: Connection reset by peer
refused local port forward: originator 127.0.0.1 port N, target 127.0.0.1 port 8080
```

`sshd -t`는 설정 파일의 문법을 검사하고, `kill -HUP 1`은 sshd(이 컨테이너의 1번 프로세스)에게 설정을 다시 읽게 한다. 로그인과 9000번 듣기는 성공했다. 실패는 연결이 실제로 전달될 때 일어난다. 클라이언트의 `curl`은 연결이 끊기고, 서버 로그에는 거절한 목적지가 남는다. 출발 포트는 실행마다 달라 `sed`로 N으로 바꿨다. 이 로그 한 줄이 탐지의 재료다. 17장에서 이런 로그를 모아 규칙을 만든다(→17장).

같은 문서는 사용자에게 셸까지 막지 않으면 전달을 꺼도 보안이 나아지지 않는다고 적는다. 셸이 있으면 사용자가 자기 전달 프로그램을 설치할 수 있기 때문이다. 그래서 전달 금지는 셸을 주지 않는 계정(파일 전송 전용, 점프 서버(jump host) 전용)에서 의미가 크다. 셸을 주는 계정은 내부 서비스도 따로 인증하게 만드는 편이 낫다. 이 생각은 제로 트러스트(→18장)로 이어진다.

::quiz{id="ch16-i06"}

## 16-6. VPN: IPsec과 WireGuard

**가상 사설망**(virtual private network, VPN)은 공용 망 위에 암호화된 터널을 만들어, 떨어진 컴퓨터나 망을 같은 사설망에 있는 것처럼 잇는다. 16-2절의 터널에 16-4절의 암호화를 합친 모양이다. 다만 이더넷 프레임을 싣는 VXLAN과 달리, 아래 표의 VPN은 IP 계층에서 동작한다. 터널 모드는 IP 패킷 전체를 싣고, IPsec의 전송 모드는 IP 패킷의 위 계층 데이터만 보호한다. 어느 쪽이든 IP 트래픽을 다루므로 SSH 포트 전달처럼 프로그램마다 포트를 따로 전달하지 않아도 된다. 널리 쓰는 둘을 비교한다.

| 항목 | IPsec | WireGuard |
|---|---|---|
| 정의한 곳 | IETF 표준(구조는 RFC 4301) | WireGuard 프로젝트의 프로토콜 문서 |
| 보호 방식 | 인증 헤더(Authentication Header, AH)는 무결성과 출처 인증, 캡슐화 보안 페이로드(Encapsulating Security Payload, ESP)는 여기에 기밀성까지 | 모든 패킷을 UDP로 보내고, ChaCha20과 Poly1305로 인증 암호화 |
| 모드 | 전송 모드(위 계층 데이터 보호), 터널 모드(IP 패킷 전체 보호) | 터널 하나(IP 패킷 전체) |
| 키 교환 | 별도 장치. RFC 4301은 자동 키 관리에 인터넷 키 교환(Internet Key Exchange, IKE)의 2판인 IKEv2를 지정하고, 다른 방식도 허용한다 | Noise 핸드셰이크(Noise_IK), Curve25519 |
| 설정의 중심 | 보안 정책(어떤 트래픽을 어떻게 보호하나)과 보안 연관(security association, SA) | 상대마다 공개 키와 `AllowedIPs` |

RFC 4301에 따르면 IPsec이 주는 기능은 접근 제어, 비연결 무결성, 출처 인증, 재전송 탐지, 암호화를 통한 기밀성이다. WireGuard 프로토콜 문서는 대칭 암호에 ChaCha20과 Poly1305를, 키 교환에 Curve25519를, 해시에 BLAKE2s를 쓴다고 적는다. 6장에서 본 "암호화와 무결성 검사를 함께 하는 인증 암호"가 두 쪽 모두의 중심이다.

WireGuard의 설정 파일은 INI 꼴이다. `wg(8)` 문서에 따르면 `[Interface]` 절은 하나, `[Peer]` 절은 여러 개 둘 수 있다. `AllowedIPs`는 그 상대에게서 받아들일 출발지 주소이자, 그 상대에게 보낼 목적지 주소의 목록이다. 아래는 사무실 망 `10.20.0.0/16`에만 터널을 쓰는 클라이언트 설정이다. `Address`는 `wg-quick(8)`이 읽는 항목이다. 키는 `wg genkey`, `wg pubkey`로 만든 값을 넣는 자리다.

```conf
[Interface]
PrivateKey = (wg genkey로 만든 이 컴퓨터의 개인 키)
Address = 10.20.255.2/32

[Peer]
PublicKey = (사무실 VPN 서버의 공개 키)
Endpoint = 198.51.100.7:51820
AllowedIPs = 10.20.0.0/16
```

이 환경에서는 `ip link add wg0 type wireguard`가 "Unknown device type"으로 실패해 이 설정을 실제로 올려 보지 못했다(미검증). `198.51.100.7`은 문서용 예시 주소다. 개인 키는 이 컴퓨터를 떠나면 안 되고, 상대에게는 공개 키만 건넨다. 7장의 공개 키 암호와 같은 원칙이다.

::quiz{id="ch16-i07"}

## 16-7. 분할 터널링과 전체 터널링

`AllowedIPs`를 어떻게 적느냐에 따라 어떤 트래픽이 터널로 가는지가 정해진다. `wg-quick(8)` 문서에 따르면 이 도구는 상대들의 `AllowedIPs`로 경로를 만들어 시스템 경로 표에 넣는다. 사무실 망만 터널로 보내고 나머지는 평소처럼 내보내는 방식을 **분할 터널링**(split tunneling)이라고 한다. `AllowedIPs = 0.0.0.0/0`으로 모든 IPv4 트래픽을 터널로 보내는 방식은 **전체 터널링**(full tunneling)이다. 같은 문서는 기본 경로(`0.0.0.0/0`)가 들어오면 기존 기본 게이트웨이를 덮어쓰는 문제를 `ip-rule(8)`로 처리한다고 적는다. VPN 서버 자체로 가는 바깥 패킷까지 터널로 들어가면 안 되기 때문이다.

경로 선택은 2장의 최장 접두사 일치다. 두 경로 표로 목적지마다 나가는 장치를 판정해 본다. **예측해 보자.** 사무실 망이 아닌 `10.21.0.1`은 분할 터널에서 어디로 나갈까?

```python
import ipaddress


def route(dst, table):
    """table: (목적지 네트워크, 나갈 장치) 목록. 가장 긴 접두사가 이긴다(2장)."""
    addr = ipaddress.ip_address(dst)
    hits = [(net, dev) for net, dev in table if addr in net]
    net, dev = max(hits, key=lambda h: h[0].prefixlen)
    return dev


def table(*rows):
    return [(ipaddress.ip_network(net), dev) for net, dev in rows]


split = table(("0.0.0.0/0", "eth0"), ("10.20.0.0/16", "wg0"))
full = table(("0.0.0.0/0", "wg0"), ("198.51.100.7/32", "eth0"))
for dst in ["10.20.3.4", "10.21.0.1", "203.0.113.10", "198.51.100.7"]:
    print(f"{dst:>13}  분할 터널: {route(dst, split):4}  전체 터널: {route(dst, full)}")
```

```output
    10.20.3.4  분할 터널: wg0   전체 터널: wg0
    10.21.0.1  분할 터널: eth0  전체 터널: wg0
 203.0.113.10  분할 터널: eth0  전체 터널: wg0
 198.51.100.7  분할 터널: eth0  전체 터널: eth0
```

`10.21.0.1`은 `10.20.0.0/16`에 들지 않으므로 분할 터널에서는 `eth0`으로 나간다. 전체 터널에서는 VPN 서버 주소 `198.51.100.7`만 `/32` 경로로 `eth0`에 남기고 나머지는 모두 `wg0`으로 간다. 이 표의 `/32` 경로는 원리를 보이려고 넣은 것이고, `wg-quick`이 실제로 쓰는 `ip-rule` 방식과는 다르다.

보안 관점에서 두 방식은 서로 다른 것을 지킨다.

| 방식 | 장점 | 위험 |
|---|---|---|
| 분할 터널링 | 업무와 상관없는 트래픽이 회사 회선을 쓰지 않는다 | 카페 와이파이로 나가는 다른 트래픽은 VPN의 보호를 받지 않아 각 앱의 TLS에만 기대고(평문 프로토콜이면 내용이 보인다), 노트북이 두 망에 동시에 걸쳐 있다 |
| 전체 터널링 | 모든 트래픽이 회사의 방화벽과 기록을 지난다 | 회사 회선과 VPN 서버에 부하가 몰린다 |

어느 쪽이든 VPN에 붙은 컴퓨터를 사무실 망 안의 컴퓨터처럼 무조건 믿으면 16-5절과 같은 문제가 생긴다. 접속한 위치보다 누가 무엇에 접근하는지를 따지는 설계는 18장에서 다룬다.

::quiz{id="ch16-i08"}

## 16-8. 실습과 뒷정리

[문제 노트북](/notebooks/netsec/문제/ch16_터널과_VPN.ipynb)에서 터널 오버헤드, 안쪽 MTU, 캡처 읽기, 경로 판정을 직접 계산한다. 막히면 [해설 노트북](/notebooks/netsec/해설/ch16_터널과_VPN.ipynb)과 비교한다. 노트북은 표준 라이브러리만 쓴다.

| 번호 | 과제 | 확인할 점 |
|---|---|---|
| 1 | 터널별 안쪽 MTU | 안쪽 이더넷 헤더를 빠뜨리지 않았는가 |
| 2 | 터널을 겹칠 때의 MTU | 바깥 헤더를 겹친 수만큼 뺐는가 |
| 3 | DF가 켜진 ping의 통과 여부 | 같으면 통과, 넘으면 실패 |
| 4 | VXLAN 캡처의 두 줄 짝짓기 | 바깥 줄과 안쪽 줄을 구별했는가 |
| 5~6 | `AllowedIPs`와 최장 접두사 일치로 터널 판정 | 겹치는 경로에서 긴 접두사를 골랐는가 |

실험망과 컨테이너를 지운다. VXLAN 장치, 키, 캡처 파일은 모두 컨테이너 안에만 있어 함께 사라진다. `www` 폴더는 내 PC에 남으므로 필요 없으면 지운다.

```bash
docker compose -p ns16 down -v
docker ps -a --filter name=ns16
```

::quiz{id="ch16-i09"}

## 16-9. 자주 나는 문제

| 증상 | 원인 | 해결 |
|---|---|---|
| `Error: Unknown device type.` (WireGuard) | 커널에 WireGuard 장치가 없다. 이 원고의 작성 환경이 그렇다 | 개념과 설정 파일까지만 본다. 자기 Linux에서는 배포판 문서대로 설치한다(미검증) |
| `ping: local error: message too long, mtu=1450` | DF가 켜진 패킷이 터널의 안쪽 MTU보다 크다 | 보내는 크기를 줄이거나 안쪽 MTU를 맞춘다 |
| `cannot listen to port: 9000`, `Could not request local forwarding.` | 앞에서 연 `ssh -f`가 아직 9000번을 쓰고 있다 | `pkill -f "ssh -f"`로 끄고 다시 연다 |
| `curl: (56) Recv failure: Connection reset by peer`(터널 사용 중) | 서버가 TCP 전달을 거절했다(`AllowTcpForwarding no`) | 서버 로그의 `refused local port forward`를 확인한다 |
| `Permission denied (publickey,password).` | `authorized_keys`나 `~/.ssh`의 소유자·권한이 틀렸다 | 11장대로 700과 600, 소유자 `lab`을 확인한다 |

## 16-10. 공식 문서와 참고 자료

- RFC 7348, Virtual eXtensible Local Area Network (VXLAN): <https://datatracker.ietf.org/doc/html/rfc7348>
- RFC 4301, Security Architecture for the Internet Protocol: <https://datatracker.ietf.org/doc/html/rfc4301>
- WireGuard, Protocol & Cryptography: <https://www.wireguard.com/protocol/>
- WireGuard, Quick Start: <https://www.wireguard.com/quickstart/>
- Ubuntu Manpage, wg(8)(설정 파일 형식): <https://manpages.ubuntu.com/manpages/noble/man8/wg.8.html>
- wg-quick(8): <https://man7.org/linux/man-pages/man8/wg-quick.8.html>
- OpenBSD manual, ssh(1)(`-L`, `-N`, `-f`, `-D`): <https://man.openbsd.org/ssh>
- OpenBSD manual, sshd_config(5)(`AllowTcpForwarding`, `PermitOpen`, `DisableForwarding`): <https://man.openbsd.org/sshd_config>
