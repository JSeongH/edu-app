---
title: DNS와 HTTP, 쿠키와 세션, 평문의 문제
description: 실험망에 DNS 서버와 로그인 서버를 띄워 이름 풀이의 질의와 응답, HTTP/1.1 메시지, 쿠키와 세션 로그인을 바이트와 캡처로 보고, 평문 통신에서 경로 위 관찰자가 보는 것과 옆 컨테이너가 못 보는 것을 확인한다.
chapter: 4
order: 4
minutes:
  read: 50
  practice: 45
prerequisites: [0, 1, 2, 3]
objectives:
  - text: "DNS 질의와 응답 메시지를 바이트와 캡처로 읽고, A·CNAME 기록과 NOERROR·NXDOMAIN·REFUSED 응답을 구별한다"
    check: quiz
  - text: "HTTP/1.1 요청과 응답을 시작 줄, 머리, 빈 줄, 본문으로 나누어 읽는다"
    check: quiz
  - text: "쿠키와 세션으로 로그인 상태가 이어지는 과정을 설명하고, 세션 ID가 짐작할 수 없어야 하는 까닭을 말한다"
    check: quiz
  - text: "평문 통신에서 경로 위 관찰자가 보는 것과 같은 브리지의 옆 컨테이너가 못 보는 까닭을 캡처로 설명하고, 막는 방법을 고른다"
    check: quiz
  - text: "실습 노트북 04를 끝낸다"
    check: notebook
---

브라우저 주소창에 `www.lab.test`를 치고 로그인 버튼을 누른다. 그 사이에 선 위로는 무엇이 오갈까? 먼저 이름을 주소로 바꾸는 질문이 나가고, 그다음 비밀번호를 실은 요청이 나간다. **같은 망의 누군가가 캡처를 켜 두었다면 이 중 무엇을 읽을 수 있을까? 그리고 같은 스위치에 꽂힌 옆 컴퓨터라면?** 답을 먼저 적어 보자. 이 장은 실험망에 DNS 서버와 작은 로그인 서버를 띄우고, 그 대화를 서버 쪽과 옆 컨테이너에서 각각 캡처한다. [3장](/netsec/ch03/)의 UDP와 TCP 위에 실리는 응용 계층의 두 프로토콜을 연다. [1장](/netsec/ch01/)의 브리지 MAC 학습으로 옆 컨테이너가 못 보는 까닭을 설명한다. `dig`와 `curl -v`의 사용법은 [Linux 7장](/linux/ch07/)에서 배운 것을 그대로 쓴다. 읽기 50분, 실습 45분을 잡는다.

![위쪽에 client, dns, web 컨테이너가 나란히 있고 아래의 실험망 브리지에 붙어 있다. client가 dns에 이름을 묻고 답을 받는 파란 화살표 두 개, client가 web에 평문으로 로그인하는 빨간 화살표가 있다. web 안의 cap은 비밀번호를 1회 보았고, 브리지 아래의 neighbor는 0회 보았다](/figures/netsec/ch04_dns_http_capture.svg)

**그림 설명.** 4장 실험망 `10.77.4.0/28`의 구성과 이 장의 흐름이다. 파란 화살표 1과 2는 `client`(`10.77.4.4`)가 `dns`(`10.77.4.2`)에 `www.lab.test`의 주소를 묻고 `10.77.4.3`이라는 답을 받는 UDP 53번 대화다(4-3·4-4절). `client`의 이름 서버는 Docker 내장 DNS `127.0.0.11`이지만, 질의는 `client`의 주소에서 `dns`로 나간다. 빨간 화살표 3은 `client`가 `web`(`10.77.4.3`)에 평문 HTTP로 로그인하고 쿠키로 메모를 읽는 TCP 80번 연결이다(4-5~4-7절). `web` 안의 노란 상자 `cap`은 `web`의 네트워크를 함께 쓰는 캡처 컨테이너다. 그 캡처에는 비밀번호 `hunter2`가 1회 보였다. 같은 브리지에 붙은 `neighbor`(`10.77.4.5`)의 캡처에는 0회였다(4-8절).

## 4-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| DNS 메시지 | `www.lab.test`의 A 질의 30바이트를 직접 만들고, 캡처의 `(30)`과 맞춰 본다. `NXDOMAIN`과 `REFUSED`가 왜 나왔는지 말한다 |
| HTTP/1.1 메시지 | `curl -v`의 `>` 줄과 `<` 줄에서 요청 줄, 상태 줄, 머리, 빈 줄을 찾고, `Content-Length`로 본문 길이를 맞춘다 |
| 쿠키와 세션 | `Set-Cookie`로 받은 세션 ID를 다음 요청의 `Cookie`로 돌려보내는 흐름을 그리고, 복사한 쿠키로도 로그인 상태가 되는 까닭을 댄다 |
| 평문의 문제 | 서버 쪽 캡처에서 비밀번호와 쿠키를 찾고, 옆 컨테이너에서는 0회인 까닭을 1장 브리지 규칙으로 설명한다. 막는 방법 셋을 든다 |
| 실습 노트북 04 | DNS 메시지를 바이트로 만들고 해석하며, HTTP 요청을 나눈다 |

## 4-2. DNS: 이름을 주소로 바꾸는 질문

3장까지 패킷은 모두 IP 주소로 상대를 가리켰다. 사람은 주소 대신 `www.lab.test` 같은 **도메인 이름**(domain name)을 쓴다. 이름을 주소로 바꿔 주는 체계가 **DNS**(Domain Name System)다. RFC 1035는 DNS 메시지의 모양을 정하고, 이름 서버에 UDP 53번과 TCP 53번으로 접속할 수 있다고 적는다. 보통의 질의에는 UDP를 권한다. 3-8절에서 본 대로 질문 하나와 답 하나로 끝나는 대화이기 때문이다. 이 장의 실험도 UDP를 쓴다.

DNS 서버가 가진 정보 한 줄을 **기록**(resource record)이라 한다. 기록마다 종류(TYPE)가 있다. RFC 1035는 A(값 1, 호스트 주소), NS(2, 이름 서버), CNAME(5, 별명의 정식 이름), MX(15, 메일 교환), TXT(16, 문자열)를 정한다. IPv6 주소를 담는 AAAA는 RFC 3596이 값 28로 더했다.

**질의**(query) 메시지는 12바이트 헤더와 질문 칸으로 이루어진다. 헤더의 첫 16비트는 질의 ID다. RFC 1035는 이 값을 질의를 만든 프로그램이 정하고 응답에 그대로 복사해, 질의와 응답을 짝짓는 데 쓴다고 적는다. 그다음 16비트가 플래그, 그 뒤 네 칸이 질문·답·권한·추가 기록의 개수다. 질문 칸의 이름은 점을 빼고 **라벨마다 길이 한 바이트와 그 글자들**을 차례로 적고, 길이 0인 바이트로 끝낸다. 그 뒤에 종류와 클래스(IN은 1)가 2바이트씩 온다. `www.lab.test`의 A 질의는 몇 바이트일까? 예측한 뒤 직접 만든다.

```python
import struct


def dns_query(name, qid=0x1234, qtype=1):
    header = struct.pack("!HHHHHH", qid, 0x0100, 1, 0, 0, 0)     # RD만 켬, 질문 1개
    qname = b"".join(bytes([len(label)]) + label.encode("ascii") for label in name.split("."))
    return header + qname + b"\x00" + struct.pack("!HH", qtype, 1)   # 끝 0, QTYPE, QCLASS=IN


q = dns_query("www.lab.test")
print(len(q), "바이트")
print("헤더 ", q[:12].hex(" "))
print("질문 ", q[12:].hex(" "))
```

```output
30 바이트
헤더  12 34 01 00 00 01 00 00 00 00 00 00
질문  03 77 77 77 03 6c 61 62 04 74 65 73 74 00 00 01 00 01
```

헤더 12바이트, 이름 14바이트(`03 www 03 lab 04 test 00`), 종류와 클래스 4바이트로 모두 30바이트다. 플래그 `0x0100`은 RD(recursion desired) 비트 하나만 켠 값이다. RFC 1035는 RD를 "이 질의를 끝까지 대신 풀어 달라"는 요청으로 정하고, 응답에 그대로 복사한다고 적는다. `!`는 3장에서처럼 네트워크 바이트 순서, 곧 빅 엔디언(big-endian)으로 묶으라는 뜻이다. 이 바이트들 어디에도 암호화는 없다. 이름이 글자 그대로 들어 있다.

::quiz{id="ch04-i01"}

## 4-3. 실험망과 DNS 서버

4장 실험망은 `ns04`, `10.77.4.0/28`이다. `dns`는 dnsmasq로 실험망 안의 이름만 답한다. `web`은 로그인 서버, `client`는 사용자, `neighbor`는 같은 망에 붙어 있기만 한 옆 컨테이너다. `cap`은 `web`의 네트워크를 함께 쓰는 캡처 컨테이너다(1장과 같은 구성). `~/netsec-lab/ch04/compose.yaml`을 만든다.

```compose
services:
  dns:
    image: netsec-lab:1
    hostname: dns
    command: ["dnsmasq", "--keep-in-foreground", "--conf-file=/lab/dnsmasq.conf"]
    volumes:
      - ./dnsmasq.conf:/lab/dnsmasq.conf:ro
    networks:
      lab:
        ipv4_address: 10.77.4.2
        mac_address: "02:00:0a:4d:04:02"
  web:
    image: netsec-lab:1
    hostname: web
    command: ["python3", "-u", "/lab/web.py"]
    volumes:
      - ./web.py:/lab/web.py:ro
    networks:
      lab:
        ipv4_address: 10.77.4.3
        mac_address: "02:00:0a:4d:04:03"
  client:
    image: netsec-lab:1
    hostname: client
    dns: [10.77.4.2]
    networks:
      lab:
        ipv4_address: 10.77.4.4
        mac_address: "02:00:0a:4d:04:04"
  neighbor:
    image: netsec-lab:1
    hostname: neighbor
    networks:
      lab:
        ipv4_address: 10.77.4.5
        mac_address: "02:00:0a:4d:04:05"
  cap:
    image: netsec-lab:1
    network_mode: "service:web"
networks:
  lab:
    internal: true
    ipam:
      config:
        - subnet: 10.77.4.0/28
          gateway: 10.77.4.1
```

같은 폴더에 `dnsmasq.conf`를 만든다.

```conf
# 실험망 전용 DNS 서버(netsec 4장). 바깥 DNS에 묻지 않고 아래 기록만 답한다.
no-resolv
no-hosts
listen-address=10.77.4.2
local=/lab.test/
host-record=www.lab.test,10.77.4.3
cname=shop.lab.test,www.lab.test
log-queries
log-facility=-
```

dnsmasq 매뉴얼에 따르면 `no-resolv`는 `/etc/resolv.conf`를 읽지 않아 위쪽 서버를 두지 않게 하고, `no-hosts`는 `/etc/hosts`를 읽지 않게 한다. `local=/lab.test/`는 이 이름 아래를 바깥에 묻지 않고 스스로 답하게 한다. `host-record`는 A 기록을, `cname`은 "`shop.lab.test`는 사실 `www.lab.test`"라는 CNAME 기록을 만든다. `log-queries`는 받은 질의를 기록하고, `log-facility=-`는 그 기록을 표준 오류로 내보내 `docker compose logs`로 보이게 한다. 셋째 파일 `web.py`는 로그인 서버다. 4-6절에 실은 내용을 지금 같은 폴더에 저장해 둔다. 설명은 4-6절에서 한다.

띄우고 `client`에서 `dns`에 직접 묻는다. `dig @서버`는 `/etc/resolv.conf` 대신 그 서버에 묻는다([Linux 7-3](/linux/ch07/)).

```bash
cd ~/netsec-lab/ch04
docker compose -p ns04 up -d
docker compose -p ns04 exec client dig @10.77.4.2 www.lab.test +noall +answer
docker compose -p ns04 exec client dig @10.77.4.2 shop.lab.test +noall +answer
```

```lab
www.lab.test.		0	IN	A	10.77.4.3
shop.lab.test.		0	IN	CNAME	www.lab.test.
www.lab.test.		0	IN	A	10.77.4.3
```

`+noall +answer`는 답 칸만 보인다. 한 줄은 이름, TTL, 클래스, 종류, 값이다. 이 TTL은 2장 IP 헤더의 TTL과 이름만 같고, 이 답을 몇 초 동안 기억해 둬도 되는지를 뜻한다. dnsmasq 매뉴얼은 설정 파일로 만든 답의 TTL을 기본으로 0으로 두어 기억하지 말라고 알린다고 적는다. `shop.lab.test`를 물으면 CNAME 한 줄과 그 정식 이름의 A 한 줄이 함께 왔다.

이제 없는 이름과 바깥 이름을 묻는다. 응답 상태와 플래그만 골라 본다.

```bash
docker compose -p ns04 exec client sh -c 'dig @10.77.4.2 www.lab.test | grep -o -E "status: [A-Z]+|flags: [a-z ]+"
dig @10.77.4.2 nope.lab.test | grep -o -E "status: [A-Z]+|flags: [a-z ]+"
dig @10.77.4.2 example.com | grep -o "status: [A-Z]*"'
```

```lab
status: NOERROR
flags: qr aa rd ra
status: NXDOMAIN
flags: qr rd ra
status: REFUSED
```

`status`는 응답 헤더의 응답 코드(RCODE)다. RFC 1035는 0을 오류 없음, 3을 이름 오류(그런 이름이 없다)로 정하고, `dig`는 이것을 `NOERROR`, `NXDOMAIN`으로 적는다. 플래그 `qr`은 응답이라는 표시, `rd`는 질의에서 복사된 RD, `ra`는 서버가 대신 풀어 줄 수 있다는 표시다. `aa`는 답한 서버가 그 이름의 권한 서버라는 표시로, 직접 가진 기록으로 답한 `www.lab.test`에만 붙었다. `example.com`은 `REFUSED`, 곧 답을 거절했다. 왜 그런지 dnsmasq의 기록을 본다.

```bash
docker compose -p ns04 logs dns --no-log-prefix | grep -E "upstream|query|config"
```

```lab
dnsmasq[1]: warning: no upstream servers configured
dnsmasq[1]: query[A] www.lab.test from 10.77.4.4
dnsmasq[1]: config www.lab.test is 10.77.4.3
dnsmasq[1]: query[A] shop.lab.test from 10.77.4.4
dnsmasq[1]: config shop.lab.test is <CNAME>
dnsmasq[1]: config www.lab.test is 10.77.4.3
dnsmasq[1]: query[A] www.lab.test from 10.77.4.4
dnsmasq[1]: config www.lab.test is 10.77.4.3
dnsmasq[1]: query[A] nope.lab.test from 10.77.4.4
dnsmasq[1]: config nope.lab.test is NXDOMAIN
dnsmasq[1]: query[A] example.com from 10.77.4.4
dnsmasq[1]: config error is REFUSED (EDE: not ready)
```

첫 줄이 까닭이다. `no-resolv`로 위쪽 서버를 두지 않았으므로, 실험망 바깥 이름은 물어볼 곳이 없어 거절했다. 실험망이 바깥에 닿지 않는다는 0장의 규칙이 DNS에서도 지켜진다. 이어지는 줄은 이 장에서 보낸 질의 다섯 개다. **DNS 서버의 기록에는 누가(`from 10.77.4.4`) 어떤 이름을 물었는지가 그대로 남는다.**

::quiz{id="ch04-i02"}

::quiz{id="ch04-i03"}

## 4-4. 선 위에서 본 DNS

이번에는 `dns` 쪽에서 캡처하며 한 번 더 묻는다. tcpdump를 `dns` 컨테이너 안에서 바로 띄운다. 서버의 네트워크 안에서 캡처하므로 `cap`과 같은 자리다. `dig`의 `-b 10.77.4.4#40053`은 출발지 포트를 40053으로 고정한다. `+noedns`와 `+noadflag`는 `dig`가 기본으로 덧붙이는 EDNS 정보와 AD 비트를 빼, 4-2절에서 만든 질의와 같은 모양으로 보내게 한다(dig 매뉴얼).

```bash
docker compose -p ns04 exec -d dns sh -c 'tcpdump -n -t -i eth0 -U -c 2 -w /tmp/dns.pcap udp port 53 2>/dev/null'
sleep 2
docker compose -p ns04 exec client dig @10.77.4.2 -b 10.77.4.4#40053 +noedns +noadflag +short www.lab.test
docker compose -p ns04 exec dns sh -c 'tcpdump -n -t -r /tmp/dns.pcap 2>/dev/null'
```

```sample
10.77.4.3
IP 10.77.4.4.40053 > 10.77.4.2.53: 41741+ A? www.lab.test. (30)
IP 10.77.4.2.53 > 10.77.4.4.40053: 41741* 1/0/0 A 10.77.4.3 (46)
```

첫 줄은 `+short`가 찍은 답이다. tcpdump 매뉴얼에 따르면 질의 줄의 `41741`은 질의 ID, `+`는 RD가 켜졌다는 표시, 끝의 `(30)`은 IP·UDP 헤더를 뺀 길이다. 4-2절에서 만든 30바이트와 같다. 응답 줄은 같은 ID로 시작하고, `*`는 권한 있는 답(AA), `1/0/0`은 답·권한·추가 기록의 개수다. 질의 ID는 `dig`가 매번 새로 골라 실행마다 달라서 이 출력은 `sample`이다. ID 칸(다섯째 칸)만 빼면 매번 같다.

```bash
docker compose -p ns04 exec dns sh -c 'tcpdump -n -t -r /tmp/dns.pcap 2>/dev/null' | cut -d' ' -f1-4,6-
```

```lab
IP 10.77.4.4.40053 > 10.77.4.2.53: A? www.lab.test. (30)
IP 10.77.4.2.53 > 10.77.4.4.40053: 1/0/0 A 10.77.4.3 (46)
```

선 위의 관찰자는 이 두 줄로 "`10.77.4.4`가 `www.lab.test`를 물었고 답은 `10.77.4.3`"임을 안다. 질문과 답이 모두 **평문**(plaintext), 곧 암호화하지 않은 데이터이기 때문이다. 4-2절의 바이트에 이름이 글자 그대로 있던 것과 같다. 그러면 받는 쪽은 무엇으로 진짜 응답을 가릴까? RFC 5452는 주소와 포트, 질의 ID, 질문이 모두 질의와 맞는 응답만 받아들이라고 정한다. 그리고 출발지 포트와 질의 ID를 짐작할 수 없게 고르라고 요구한다. 경로 밖의 공격자가 이 값을 맞혀 가짜 응답을 먼저 보내면 엉뚱한 주소를 믿게 만들 수 있기 때문이다. 이 공격이 DNS 위장(→14장)이다. 3-5절에서 TCP의 시작 번호를 짐작할 수 없게 만든 것과 같은 생각이다. 위 실험은 출력을 고정하려고 출발지 포트를 일부러 40053으로 정했다. 실제 리졸버는 그렇게 하지 않는다.

평소 이름 풀이도 같은 길을 간다. `client`의 `/etc/resolv.conf`에는 Docker 내장 DNS 서버 `127.0.0.11`이 적혀 있다([Docker 5-4](/docker/ch05/)). Docker 문서는 내장 DNS가 바깥 이름의 질의를 호스트에 설정된 DNS 서버로 넘기고, `--dns`로 그 서버를 바꿀 수 있다고 적는다. compose의 `dns: [10.77.4.2]`가 그 서버를 `dns`로 바꿨다. 작성 환경의 `/etc/resolv.conf`에는 `ExtServers: [10.77.4.2]`라는 주석이 함께 적혀 있었다. 작성 환경(Docker Engine 29.10.2)에서는 internal 망에서도 이 전달이 동작했고, dnsmasq 기록에는 질의가 `client`의 주소 `10.77.4.4`에서 온 것으로 찍혔다. 다른 Docker 버전에서 같은지는 확인하지 못했다(미검증).

```bash
docker compose -p ns04 exec client grep nameserver /etc/resolv.conf
docker compose -p ns04 exec client getent hosts www.lab.test
```

```sample
nameserver 127.0.0.11
10.77.4.3       www.lab.test
```

::quiz{id="ch04-i04"}

## 4-5. HTTP/1.1 메시지

이름을 풀었으니 웹 서버에 요청을 보낸다. **HTTP**(Hypertext Transfer Protocol)는 요청 하나에 응답 하나를 주고받는 응용 계층 프로토콜이고, 3장의 TCP 연결 위에서 글자로 오간다. RFC 9112는 HTTP/1.1 메시지의 모양을 `HTTP-message = start-line CRLF *( field-line CRLF ) CRLF [ message-body ]`로 정한다.

첫 줄(start-line), 머리 줄 여러 개, **빈 줄 하나**, 그리고 있을 수도 없을 수도 있는 본문이다. 줄은 모두 CRLF(`\r\n`)로 끝난다. 요청의 첫 줄은 **요청 줄**(request line)로 `메서드 대상 버전`이고, 응답의 첫 줄은 **상태 줄**(status line)로 `버전 상태코드 이유문구`다. 요청 줄과 상태 줄 다음의 `이름: 값` 줄 하나하나를 **머리**(header field)라 한다. 이더넷·IP·TCP·UDP·DNS의 헤더는 정해진 자리에 놓인 바이트 칸이다. HTTP의 머리는 이름과 값을 글자로 적은 한 줄이라, 이 과목은 둘을 다른 이름으로 부른다. 빈 줄 뒤가 **본문**(message body)이고, 본문 길이는 보통 `Content-Length` 머리의 10진수 값이 정한다. RFC 9112 6.3절은 다른 경우도 정한다. 예를 들어 `Transfer-Encoding` 머리가 있으면 그것이 `Content-Length`보다 우선한다. RFC 9112는 HTTP/1.1 요청에 `Host` 머리를 반드시 보내라고 정한다.

로그인 요청 하나를 바이트 그대로 적고 규칙대로 나눠 본다. 본문 `user=kim&password=hunter2`는 몇 바이트일까?

```python
from urllib.parse import parse_qs

raw = (b"POST /login HTTP/1.1\r\n"
       b"Host: www.lab.test\r\n"
       b"Content-Length: 25\r\n"
       b"Content-Type: application/x-www-form-urlencoded\r\n"
       b"\r\n"
       b"user=kim&password=hunter2")

head, body = raw.split(b"\r\n\r\n", 1)          # 빈 줄이 머리와 본문을 가른다
lines = head.decode("ascii").split("\r\n")
method, target, version = lines[0].split(" ")    # 요청 줄
fields = dict(line.split(": ", 1) for line in lines[1:])
print(method, target, version)
print(fields)
print("본문 길이", len(body), "Content-Length", fields["Content-Length"])
print(parse_qs(body.decode("ascii")))
```

```output
POST /login HTTP/1.1
{'Host': 'www.lab.test', 'Content-Length': '25', 'Content-Type': 'application/x-www-form-urlencoded'}
본문 길이 25 Content-Length 25
{'user': ['kim'], 'password': ['hunter2']}
```

`\r\n\r\n`, 곧 CRLF 바로 뒤의 빈 줄이 머리와 본문의 경계다. 본문은 `application/x-www-form-urlencoded` 형식이다. curl 매뉴얼은 `-d`가 이 형식으로 POST를 보낸다고 적는다. `parse_qs`는 이 형식을 이름과 값 목록의 사전으로 푼다. 이 형식은 글자를 옮겨 적는 규칙일 뿐 숨기는 장치가 아니다. 비밀번호가 본문에 그대로 있다.

이제 실험망의 로그인 서버에 실제로 요청한다. 로그인하지 않은 채 메모를 달라고 한다. `curl -v`의 `>` 줄은 보낸 요청, `<` 줄은 받은 응답이다([Linux 7-5](/linux/ch07/)). `Date` 줄은 시각이라 매번 달라 뺐다.

```bash
docker compose -p ns04 exec client sh -c 'curl -sS -v http://www.lab.test/memo 2>&1 | grep -E "^[<>]" | grep -v "^< Date"'
```

```lab
> GET /memo HTTP/1.1
> Host: www.lab.test
> User-Agent: curl/8.5.0
> Accept: */*
>
< HTTP/1.1 401 Unauthorized
< Server: BaseHTTP/0.6 Python/3.12.3
< Content-Type: text/plain; charset=utf-8
< Content-Length: 23
<
```

요청 줄 `GET /memo HTTP/1.1`, 머리 셋, 빈 줄(`>`만 있는 줄)이 요청이다. GET은 본문이 없다. 응답은 상태 줄 `HTTP/1.1 401 Unauthorized`, 머리 넷(위 출력에서는 `Date`를 빼서 셋), 빈 줄, 그리고 본문 23바이트다. 본문 `먼저 로그인한다`와 줄바꿈은 UTF-8로 한글 일곱 자 21바이트, 공백 1바이트, 줄바꿈 1바이트라 23바이트다. `Server` 머리는 서버 프로그램과 Python 판을 알려 준다. 공격자에게는 공격 표면(→5장)을 알려 주는 단서다.

MDN은 401을 요청에 올바른 인증 정보가 없어 실패했다는 뜻으로 설명하고, 원래 `WWW-Authenticate` 머리와 함께 보내는 코드라고 적는다. 이 실험 서버는 짧게 쓰려고 그 머리를 생략했다.

::quiz{id="ch04-i05"}

::quiz{id="ch04-i06"}

## 4-6. 쿠키와 세션 로그인

HTTP는 요청마다 따로 처리된다. 서버가 방금 로그인한 사용자를 다음 요청에서 알아보려면 무언가를 함께 보내 받아야 한다. RFC 6265는 **쿠키**(cookie)가 `Set-Cookie`와 `Cookie` 머리로 이 일을 하며, 대체로 상태가 없는 HTTP 위에서 서버가 상태 있는 세션을 이어 가게 한다고 적는다. 흐름은 이렇다.

1. 로그인에 성공하면 서버가 짐작할 수 없는 값, 곧 **세션 ID**(session ID)를 만들어 "이 값은 kim"이라고 서버 쪽 표에 적는다. 이 로그인 상태가 **세션**(session)이다.
2. 응답의 `Set-Cookie: sid=…` 머리로 그 값을 클라이언트에 준다.
3. 클라이언트는 다음 요청마다 `Cookie: sid=…` 머리로 값을 돌려보낸다.
4. 서버는 표에서 그 값을 찾아 누구의 요청인지 정한다.

실험 서버 `web.py`가 이 네 단계를 한다. Python 표준 라이브러리의 `http.server`로 만든 실험용 서버다. Python 문서는 이 모듈을 운영 환경에 권하지 않는다고 적는다. 실험망 밖에서 띄우지 않는다.

```python norun
"""실험망 전용 로그인 서버(netsec 4장). 평문 HTTP로 세션 쿠키 로그인을 흉내 낸다.

실험망 밖에서 띄우지 않는다. 비밀번호를 코드에 적은 것은 실험용이라서다.
"""
import secrets
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

USERS = {"kim": "hunter2"}
SESSIONS = {}  # 세션 ID -> 사용자 이름


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def send_text(self, code, text, headers=()):
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def session(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        sid = cookie["sid"].value if "sid" in cookie else ""
        return sid, SESSIONS.get(sid)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        if self.path == "/login":
            user = form.get("user", [""])[0]
            password = form.get("password", [""])[0]
            if USERS.get(user) != password:
                return self.send_text(401, "로그인 실패\n")
            sid = secrets.token_hex(16)
            SESSIONS[sid] = user
            return self.send_text(200, "로그인 성공\n", [("Set-Cookie", f"sid={sid}; Path=/")])
        if self.path == "/logout":
            sid, _ = self.session()
            SESSIONS.pop(sid, None)
            return self.send_text(200, "로그아웃\n")
        self.send_text(404, "없는 주소\n")

    def do_GET(self):
        if self.path != "/memo":
            return self.send_text(404, "없는 주소\n")
        _, user = self.session()
        if user is None:
            return self.send_text(401, "먼저 로그인한다\n")
        self.send_text(200, f"{user}의 비밀 메모: 내일 9시 회의\n")


HTTPServer(("0.0.0.0", 80), Handler).serve_forever()
```

`protocol_version = "HTTP/1.1"`이 응답의 버전을 정한다. Python 문서는 기본값이 `HTTP/1.0`이고, `HTTP/1.1`로 두면 모든 응답에 정확한 `Content-Length`를 넣어야 한다고 적는다. `send_text`가 그 일을 한다. `secrets.token_hex(16)`은 무작위 16바이트를 16진수 32자리로 만든다. `SESSIONS`가 1단계의 서버 쪽 표다. 4-3절에서 이 파일을 `~/netsec-lab/ch04/web.py`로 저장해 두었어야 `web`이 뜬다.

`client`에서 로그인하고 메모를 읽는다. curl 매뉴얼에 따르면 `-c 파일`은 받은 쿠키를 그 파일에 쓰고, `-b 파일`은 저장한 쿠키를 읽어 보낸다. 브라우저가 쿠키를 저장했다가 알아서 보내는 일을 curl에서는 이 두 옵션으로 한다.

```bash
docker compose -p ns04 exec client sh -c 'curl -sS -c /tmp/jar -d "user=kim&password=hunter2" http://www.lab.test/login
curl -sS http://www.lab.test/memo
curl -sS -b /tmp/jar http://www.lab.test/memo'
```

```lab
로그인 성공
먼저 로그인한다
kim의 비밀 메모: 내일 9시 회의
```

쿠키 없이 보낸 둘째 요청은 거절되고, 쿠키를 붙인 셋째 요청은 kim의 메모를 받았다. 셋째 요청에 실제로 실린 머리와 저장된 쿠키를 본다.

```bash
docker compose -p ns04 exec client sh -c 'curl -sS -v -b /tmp/jar http://www.lab.test/memo 2>&1 | grep -i cookie; tail -1 /tmp/jar'
```

```sample
> Cookie: sid=a78df7848f457c903c2d8f5b09a8ef75
www.lab.test	FALSE	/	FALSE	0	sid	a78df7848f457c903c2d8f5b09a8ef75
```

세션 ID는 로그인할 때마다 새로 만들어지므로 `sample`이다. 쿠키 파일의 `0`은 만료 시각이 없다는 뜻이다. RFC 6265는 `Expires`나 `Max-Age`가 없는 쿠키를 클라이언트(브라우저나 curl)가 정한 세션이 끝날 때 지우는 쿠키로 정한다. 이 세션은 클라이언트가 정하는 기간이라 서버 쪽 로그인 세션과는 다른 뜻이다. 서버 쪽 규칙을 작은 모형으로 따라가 본다. 복사한 쿠키를 보내면 서버는 누구라고 판단할까?

```python
import secrets
from http.cookies import SimpleCookie

SESSIONS = {}


def login(user):
    sid = secrets.token_hex(16)                  # 16바이트 = 16진수 32자리
    SESSIONS[sid] = user
    return f"sid={sid}; Path=/"                  # Set-Cookie 값


def whoami(cookie_header):
    cookie = SimpleCookie(cookie_header)
    return SESSIONS.get(cookie["sid"].value) if "sid" in cookie else None


set_cookie = login("kim")
sid = set_cookie.split(";")[0]                   # 브라우저가 돌려보낼 부분
print("세션 ID 길이:", len(sid) - len("sid="))
print("kim의 요청:", whoami(sid))
print("같은 쿠키를 복사한 남의 요청:", whoami(sid))
print("쿠키 없는 요청:", whoami(""))
print("짐작한 쿠키:", whoami("sid=" + "0" * 32))
```

```output
세션 ID 길이: 32
kim의 요청: kim
같은 쿠키를 복사한 남의 요청: kim
쿠키 없는 요청: None
짐작한 쿠키: None
```

**서버는 쿠키 값만 보고 사용자를 정한다.** 그 값을 누가 보냈는지는 모른다. 그래서 세션 ID는 로그인하는 동안 비밀번호와 같은 무게를 갖는다. 둘째 결론은 마지막 줄이다. 값을 짐작할 수 없으니 아무 값이나 넣어서는 남의 세션을 얻지 못한다. 세션 ID를 `0001`, `0002`처럼 차례로 나눠 준다면 다음 사용자의 값을 그대로 맞힐 수 있다. Python 문서는 `secrets`를 보안 토큰처럼 비밀이 필요한 값에 쓰고, 모의 실험용인 `random`은 쓰지 말라고 적는다.

::quiz{id="ch04-i07"}

::quiz{id="ch04-i08"}

## 4-7. 평문의 문제: 서버 쪽 캡처

`cap`에서 80번을 캡처하는 동안 `client`가 다시 로그인하고 메모를 읽는다. 동시에 `neighbor`에서도 10초 동안 캡처한다. `neighbor`의 결과는 4-8절에서 본다. `-A`는 패킷 내용을 글자로 찍는다(tcpdump 매뉴얼).

```bash
docker compose -p ns04 exec -d cap tcpdump -n -i eth0 -U -w /tmp/web.pcap tcp port 80
docker compose -p ns04 exec -d neighbor sh -c 'timeout 10 tcpdump -n -l -A -i eth0 > /tmp/n.txt 2>/dev/null'
sleep 2
docker compose -p ns04 exec client sh -c 'curl -sS -c /tmp/jar2 -d "user=kim&password=hunter2" http://www.lab.test/login
curl -sS -b /tmp/jar2 http://www.lab.test/memo'
docker compose -p ns04 exec cap pkill -INT tcpdump
```

```lab
로그인 성공
kim의 비밀 메모: 내일 9시 회의
```

캡처 파일에서 비밀번호와 쿠키 머리를 찾는다. `grep -a`는 글자가 아닌 바이트가 섞여도 글자로 읽게 하고, `-o`는 맞은 부분만 찍는다.

```bash
docker compose -p ns04 exec cap sh -c 'tcpdump -n -A -r /tmp/web.pcap 2>/dev/null | grep -a -o -E "password=[a-z0-9]+|Set-Cookie: sid=|^Cookie: sid="'
docker compose -p ns04 exec cap sh -c 'tcpdump -n -A -r /tmp/web.pcap 2>/dev/null | grep -a -o "sid=[0-9a-f]*" | sort -u | wc -l'
```

```lab
password=hunter2
Set-Cookie: sid=
Cookie: sid=
1
```

비밀번호가 글자 그대로 보였다. 서버가 준 `Set-Cookie`와 클라이언트가 돌려보낸 `Cookie`도 보였다. 둘째 명령은 캡처에 나온 `sid=` 값의 종류를 센다. 1이므로 두 머리에 같은 세션 ID가 실렸다. 경로 위의 관찰자는 비밀번호와 지금 살아 있는 세션 ID를 함께 얻었다.

쿠키를 얻은 관찰자는 무엇을 할 수 있을까? 4-6절의 모형대로라면 그 값만 보내면 kim이 된다. 실험망 안에서 `neighbor`가 캡처의 세션 ID로 메모를 요청해 확인한다. `$( )` 안에서는 3장에서처럼 `exec -T`로 터미널을 붙이지 않는다. `neighbor`는 `dns`를 이름 서버로 두지 않았으므로 주소로 접속한다.

```bash
SID=$(docker compose -p ns04 exec -T cap sh -c 'tcpdump -n -A -r /tmp/web.pcap 2>/dev/null | grep -a -o -m1 "sid=[0-9a-f]*"')
docker compose -p ns04 exec neighbor curl -sS -b "$SID" http://10.77.4.3/memo
```

```lab
kim의 비밀 메모: 내일 9시 회의
```

`-b`에 `=`가 든 글자를 주면 curl은 파일 이름이 아니라 쿠키 값으로 보낸다(curl 매뉴얼). 비밀번호를 몰라도 kim의 메모를 읽었다. 이렇게 남의 세션 ID로 그 사람 행세를 하는 공격을 세션 탈취(→13장)라 한다. RFC 6265의 보안 고려 사항도 TLS 같은 안전한 통로가 없으면 `Cookie`와 `Set-Cookie` 머리의 정보가 평문으로 오간다고 경고한다.

::quiz{id="ch04-i09"}

## 4-8. 같은 브리지의 옆 컨테이너는 못 본다

같은 시간에 `neighbor`도 캡처를 켜 두었다. `neighbor`는 `client`, `web`과 같은 브리지에 붙어 있다. 비밀번호를 몇 번 보았을까? 예측한 뒤, 10초가 지나 `neighbor`의 캡처가 끝나면 두 캡처를 비교한다.

```bash
docker compose -p ns04 exec cap sh -c 'tcpdump -n -A -r /tmp/web.pcap 2>/dev/null | grep -a -c hunter2'
docker compose -p ns04 exec neighbor grep -a -c hunter2 /tmp/n.txt
```

```lab
1
0
```

서버 자리의 `cap`은 1번, 옆 컨테이너는 0번이다. 1장 1-7절의 브리지 규칙 그대로다. 브리지는 프레임의 출발지 MAC을 배워 두고, 목적지 MAC을 아는 유니캐스트는 그 포트로만 보낸다. `client`와 `web` 사이의 TCP 세그먼트는 모두 서로를 목적지로 하는 유니캐스트라 `neighbor`의 포트로는 오지 않는다. 캡처 프로그램을 켜도 자기 포트로 오지 않은 프레임은 볼 수 없다.

그러니 "평문이면 누구나 본다"는 말은 정확하지 않다. 정확히는 **경로 위에 있는 누구나** 본다. 경로 위란 이런 자리다.

| 자리 | 예 | 이 장의 실험 |
|---|---|---|
| 양 끝의 컴퓨터 | 서버, 사용자 PC | `cap`(서버의 네트워크를 함께 씀) |
| 가운데의 장치 | 공유기와 라우터처럼 패킷을 받아 다음 홉으로 넘기는 장치(2장), 실험망 브리지를 가진 내 PC(Docker 호스트) | (캡처하지 않음. 1장 1-7절 참고) |
| 경로로 끼어든 자리 | 거짓 ARP 응답으로 스위치를 속인 컴퓨터 | 14장에서 한다(→14장) |

같은 브리지의 다른 포트에 있다는 것만으로는 경로 위가 아니다. 그러나 1장 1-9절에서 본 것처럼 링크 계층은 같은 망 안의 장치를 서로 믿는다. 공격자가 그 믿음을 이용해 스스로 경로 위에 서면, 지금 `cap`이 본 것을 그대로 본다.

::quiz{id="ch04-i10"}

## 4-9. 막는 방법과 남는 흔적

4-7절의 문제를 나눠 보면 셋이다. 비밀번호와 세션 ID가 평문으로 보였다. 얻은 세션 ID가 다른 컴퓨터에서도 통했다. DNS 질문으로 어느 이름에 접속하는지 드러났다. 각각을 막는 방법은 다음과 같다.

| 문제 | 막는 방법 | 어디서 배우나 |
|---|---|---|
| 본문과 쿠키가 평문 | TLS로 HTTP를 감싼다(HTTPS). 경로 위 관찰자에게는 암호문만 보인다 | 8장(→8장) |
| 쿠키가 평문 HTTP로도 나간다 | 쿠키에 `Secure` 속성을 붙인다. RFC 6265는 이 속성이 붙은 쿠키를 안전한 통로로 가는 요청에만 싣는다고 정한다 | 13장(→13장) |
| 훔친 세션 ID가 계속 통한다 | 로그아웃하면 서버 쪽 표에서 지우고, 오래된 세션은 끝낸다 | 아래 실험, 13장 |
| 세션 ID를 짐작한다 | `secrets`처럼 짐작할 수 없는 난수로 만든다 | 4-6절 |
| DNS 질문이 보인다 | 이 장에서는 다루지 않는다. 8장에서 HTTPS로 바꾸어도 접속하는 서버 이름은 여전히 드러난다는 것을 본다 | 8장 |

셋째 줄을 실험한다. kim이 로그아웃한 뒤 `neighbor`가 같은 세션 ID를 다시 보낸다.

```bash
docker compose -p ns04 exec client curl -sS -b /tmp/jar2 -X POST http://www.lab.test/logout
docker compose -p ns04 exec neighbor curl -sS -b "$SID" http://10.77.4.3/memo
```

```lab
로그아웃
먼저 로그인한다
```

서버 쪽 표에서 세션을 지우자 같은 쿠키가 더는 통하지 않았다. 쿠키 값은 여전히 공격자의 손에 있지만, 그 값이 가리키던 세션이 사라졌다. 그러나 로그아웃 전까지는 통했다는 점을 기억한다. 평문으로 보낸 비밀번호는 이 방법으로 되돌릴 수 없다. 근본 대책은 첫째 줄의 TLS다.

흔적은 어디에 남을까? 엿보기 자체는 패킷을 보내지 않으므로 서버가 알아챌 방법이 없다. 반면 훔친 쿠키를 쓰는 순간은 서버의 접근 기록에 남는다.

```bash
docker compose -p ns04 logs web --no-log-prefix | tail -4
```

```sample
10.77.4.4 - - [30/Dec/2026 10:46:50] "GET /memo HTTP/1.1" 200 -
10.77.4.5 - - [30/Dec/2026 10:46:59] "GET /memo HTTP/1.1" 200 -
10.77.4.4 - - [30/Dec/2026 10:46:59] "POST /logout HTTP/1.1" 200 -
10.77.4.5 - - [30/Dec/2026 10:46:59] "GET /memo HTTP/1.1" 401 -
```

Python 문서는 `log_message`가 클라이언트 IP 주소와 시각을 앞에 붙여 표준 오류로 기록한다고 적는다. kim의 메모를 `10.77.4.4`와 `10.77.4.5` 두 곳에서 읽은 것이 보인다. 다만 이 기록에는 세션 ID가 없어서, 두 줄이 같은 세션이었다는 것까지는 알 수 없다. 무엇을 기록해야 이런 일을 탐지할 수 있는지는 17장에서 다룬다(→17장).

실험이 끝나면 지운다.

```bash
docker compose -p ns04 down -v
```

::quiz{id="ch04-i11"}

## 4-10. 실습과 문제

[문제 노트북](/notebooks/netsec/문제/ch04_DNS와_HTTP_쿠키와_세션_평문의_문제.ipynb)에서 DNS 메시지를 바이트로 만들고 해석하며, HTTP 요청과 쿠키 머리를 나눈다. 막히면 [해설 노트북](/notebooks/netsec/해설/ch04_DNS와_HTTP_쿠키와_세션_평문의_문제.ipynb)과 비교한다. 노트북은 네트워크에 접속하지 않는다.

| 번호 | 과제 | 확인할 점 |
|---|---|---|
| 1 | 이름을 라벨 바이트로 | 끝에 길이 0 바이트를 붙였는가, 63바이트를 넘는 라벨을 거절했는가 |
| 2 | A 질의 만들기 | 4-2절과 같은 30바이트가 나오는가 |
| 3 | 플래그 풀기 | `dig`의 `qr aa rd ra`와 응답 코드가 맞는가 |
| 4 | 질문 칸 읽기 | 라벨을 읽고 다음 칸의 위치를 돌려주는가 |
| 5 | HTTP 요청 나누기 | 빈 줄에서 나누고 `Content-Length`만큼 본문을 읽었는가 |
| 6 | 쿠키 머리 읽기 | `; `로 나눈 쌍을 `SimpleCookie`와 같게 풀었는가 |
| 7 | 평문 캡처에서 비밀 찾기 | 비밀번호와 세션 ID를 모두 찾았는가 |

## 4-11. 자주 나는 문제

| 증상(실제 문구) | 원인 | 해결 |
|---|---|---|
| `curl: (6) Could not resolve host: www.lab.test` | `neighbor`처럼 `dns:`를 두지 않은 컨테이너에서 이름으로 접속했다. Docker 내장 DNS가 물어볼 곳이 실험망의 `dns`가 아니다 | `dns: [10.77.4.2]`를 둔 `client`에서 접속하거나 주소로 접속한다 |
| `status: REFUSED` | 실험망 DNS에 바깥 이름을 물었다. `no-resolv`로 위쪽 서버를 두지 않았다 | 정상이다. 실험망 이름(`*.lab.test`)만 묻는다 |
| `web`이 바로 멈추고 `docker compose -p ns04 ps`에 보이지 않는다 | `web.py`를 compose.yaml과 같은 폴더에 두지 않았다 | `ls ~/netsec-lab/ch04`로 세 파일(compose.yaml, dnsmasq.conf, web.py)을 확인하고 다시 `up -d`한다 |
| 훔친 쿠키 요청이 `먼저 로그인한다`로 끝난다 | `$SID`가 비었거나, 4-9절의 로그아웃을 이미 했다 | `echo "[$SID]"`로 값을 확인한다. 로그아웃했다면 4-7절부터 다시 한다 |
| `grep -c`가 `0`을 찍고 종료 코드가 1이다 | `grep -c`는 맞는 줄이 없으면 1로 끝난다 | 4-8절의 `neighbor` 결과처럼 0이 답이면 정상이다 |

첫째와 둘째 줄의 문구는 작성 환경에서 재현했다. 셋째 줄의 증상은 확인하지 못했다(미검증).

## 4-12. 공식 문서와 참고 자료

- RFC 1035, Domain Names: Implementation and Specification(메시지 헤더, 질문 칸, TYPE, RCODE, 4.2절 UDP·TCP 53): <https://rfc-editor.org/rfc/rfc1035.html>
- RFC 5452, Measures for Making DNS More Resilient against Forged Answers(3절 응답을 받아들이는 조건): <https://www.rfc-editor.org/rfc/rfc5452>
- RFC 3596, DNS Extensions to Support IP Version 6(AAAA): <https://rfc-editor.org/rfc/rfc3596.html>
- RFC 9112, HTTP/1.1(메시지 형식, 요청 줄, 상태 줄, Host, 6.3절 본문 길이): <https://rfc-editor.org/rfc/rfc9112.html>
- RFC 6265, HTTP State Management Mechanism(Set-Cookie, Cookie, Secure, 보안 고려 사항): <https://rfc-editor.org/rfc/rfc6265.html>
- dnsmasq(8) 매뉴얼, Ubuntu 24.04: <https://manpages.ubuntu.com/manpages/noble/man8/dnsmasq.8.html>
- dig(1) 매뉴얼, Ubuntu 24.04(`@server`, `-b`, `+noall`, `+answer`, `+short`, `+noedns`, `+noadflag`): <https://manpages.ubuntu.com/manpages/noble/man1/dig.1.html>
- tcpdump(1) 매뉴얼(DNS 출력 형식, `-A`, `-U`, `-w`, `-r`): <https://www.tcpdump.org/manpages/tcpdump.1.html>
- curl 매뉴얼(`-c`, `-b`, `-d`): <https://curl.se/docs/manpage.html>
- Docker 문서, Networking overview(내장 DNS 서버): <https://docs.docker.com/engine/network/>
- MDN, 401 Unauthorized: <https://developer.mozilla.org/docs/Web/HTTP/Reference/Status/401>
- Python 3.12, http.server: <https://docs.python.org/3.12/library/http.server.html>
- Python 3.12, http.cookies: <https://docs.python.org/3.12/library/http.cookies.html>
- Python 3.12, secrets: <https://docs.python.org/3.12/library/secrets.html>
- Python 3.12, urllib.parse(`parse_qs`): <https://docs.python.org/3.12/library/urllib.parse.html>
