---
title: TCP와 UDP
description: 포트와 소켓으로 응용을 가리키는 법을 보고, nc 연결 하나를 캡처해 3방향 핸드셰이크, 순서 번호, 연결 종료와 상태, 닫힌 포트의 RST, UDP와 ICMP의 차이를 확인한다.
chapter: 3
order: 3
minutes:
  read: 45
  practice: 40
prerequisites: [0, 1, 2]
objectives:
  - text: "포트와 소켓, 연결을 가리키는 네 값(주소와 포트 두 쌍)을 설명하고 듣는 서버를 확인한다"
    check: quiz
  - text: "3방향 핸드셰이크와 연결 종료를 캡처의 플래그(S, S., ., P., F., R.)로 읽고, 순서 번호와 확인 응답 번호를 계산한다"
    check: quiz
  - text: "연결 상태(LISTEN, ESTABLISHED, TIME-WAIT)를 ss로 확인하고, 닫힌 포트가 TCP와 UDP에서 각각 어떻게 응답하는지 설명한다"
    check: quiz
  - text: "TCP 헤더의 플래그 바이트를 비트로 해석한다"
    check: quiz
  - text: "실습 노트북 03을 끝낸다"
    check: notebook
---

웹 브라우저가 서버에 접속하면 화면에는 곧바로 페이지가 뜬다. 그런데 첫 데이터가 오가기 전에 선 위로는 패킷이 몇 개 먼저 오갈까? 그리고 **아무도 듣지 않는 포트에 접속하면 상대는 무엇이라고 답할까?** 답을 먼저 적어 보자. 이 장은 `nc`로 연결 하나를 맺고 끊으며 서버 쪽에서 캡처한다. [2장](/netsec/ch02/)의 IP 헤더에서 프로토콜 칸 6과 17이 가리키던 TCP와 UDP의 헤더를 연다. [터미널과 Git 12장](/terminal-git/ch12/)에서 본 포트와 듣는 주소(`127.0.0.1`, `0.0.0.0`)가 패킷에서 어떻게 보이는지도 확인한다. 읽기 45분, 실습 40분을 잡는다.

![클라이언트와 서버 사이의 시퀀스 다이어그램. 위에서 아래로 SYN, SYN-ACK, ACK의 3방향 핸드셰이크, 데이터 hello(`seq 1:7`)와 그 ACK(ack 7), FIN, FIN-ACK, ACK의 종료가 차례로 오간다. 양쪽 옆에 LISTEN, ESTABLISHED, TIME-WAIT 같은 상태가 적혀 있다](/figures/netsec/ch03_tcp_handshake.svg)

**그림 설명.** 3-4~3-6절 캡처의 여덟 줄을 시간 순서대로 그린 시퀀스 다이어그램이다. 왼쪽 세로줄이 클라이언트(`10.77.3.3:40000`), 오른쪽이 서버(`10.77.3.2:9000`)이고 아래로 갈수록 나중이다. 화살표 옆의 `S`, `S.`, `.`, `P.`, `F.`는 tcpdump가 찍는 플래그 표기다. 순서 번호는 tcpdump처럼 상대 번호로 적었다. 처음 세 화살표가 3방향 핸드셰이크(3-4절), 가운데 두 화살표가 데이터 6바이트와 그 확인 응답(3-5절), 마지막 세 화살표가 연결 종료(3-6절)다. 양 끝의 상자는 그때의 연결 상태이고, 먼저 끊은 클라이언트가 마지막에 TIME-WAIT에 남는다.

## 3-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 포트와 소켓 | 한 연결을 가리키는 네 값을 캡처 한 줄에서 찾고, `ss -tln`으로 듣는 서버를 확인한다 |
| 핸드셰이크와 순서 번호 | 캡처 여덟 줄에 SYN·ACK·FIN의 역할을 붙이고, `ack 7`과 `ack 8`이 나온 까닭을 계산한다 |
| 상태와 닫힌 포트 | 끊은 뒤 어느 쪽에 TIME-WAIT가 남는지 말하고, 닫힌 TCP 포트의 RST와 닫힌 UDP 포트의 ICMP를 구별한다 |
| 플래그 비트 | 플래그 바이트 `0x12`가 SYN과 ACK임을 비트로 보인다 |
| 실습 노트북 03 | 로컬 에코 서버·클라이언트를 만들고 플래그 비트를 해석한다 |

## 3-2. 포트와 소켓

2장의 IP는 패킷을 **호스트**까지 나른다. 그런데 한 호스트에는 웹 서버, DNS 서버, SSH 서버가 함께 돈다. 받은 데이터를 어느 프로그램에 줄지는 전송 계층이 정한다. 그 표시가 **포트**(port)다. 전송 계층의 대표 프로토콜은 **TCP**(Transmission Control Protocol)와 **UDP**(User Datagram Protocol)다. TCP와 UDP 헤더의 첫 두 칸이 출발지 포트와 목적지 포트이고, 각각 16비트라 0~65535다.

IP 주소와 포트 번호의 짝을 **소켓**(socket) 주소라 하고, 프로그램이 이 주소로 데이터를 주고받는 창구도 소켓이라 부른다. TCP 연결 하나는 네 값으로 정해진다. 출발지 주소·포트와 목적지 주소·포트다. 같은 서버 포트 9000에 클라이언트 둘이 붙어도, 클라이언트 쪽 포트가 달라 연결이 섞이지 않는다.

Python의 `socket` 모듈로 내 컴퓨터 안에서 확인한다. 포트를 0으로 주면 운영체제가 빈 포트를 골라 준다. `getsockname()`으로 실제 번호를 읽는다. 번호는 실행마다 달라 찍지 않는다.

```python
import socket
import threading

srv = socket.create_server(("127.0.0.1", 0))      # 듣는 소켓
host, port = srv.getsockname()


seen = {}


def echo_once():
    conn, peer = srv.accept()                      # 연결 하나를 받는다
    with conn:
        data = conn.recv(1024)
        conn.sendall(data.upper())
    seen["peer"] = peer


t = threading.Thread(target=echo_once)
t.start()
with socket.create_connection(("127.0.0.1", port)) as c:
    c.sendall(b"hello")
    reply = c.recv(1024)
t.join()
srv.close()
print("서버가 본 상대 주소:", seen["peer"][0], "포트 번호가 서버와 다른가:", seen["peer"][1] != port)
print("클라이언트가 받은 것:", reply)
```

```output
서버가 본 상대 주소: 127.0.0.1 포트 번호가 서버와 다른가: True
클라이언트가 받은 것: b'HELLO'
```

`create_server`는 주소에 묶여(bind) 연결을 기다리는(listen) TCP 소켓을 만든다. `accept()`는 연결이 하나 올 때까지 기다렸다가, 그 연결 전용 소켓 `conn`과 상대의 소켓 주소 `peer`를 돌려준다. 서버는 별도 스레드에서 돌리고, 출력은 두 쪽이 끝난 뒤 한꺼번에 찍어 순서가 섞이지 않게 했다. 클라이언트의 포트는 운영체제가 따로 골랐으므로 서버 포트와 다르다. 서버가 `127.0.0.1`로 들었으므로 이 컴퓨터 자신만 접속할 수 있다([터미널과 Git 12장](/terminal-git/ch12/)).

::quiz{id="ch03-i01"}

## 3-3. 실험망과 듣는 서버

3장 실험망은 `ns03`, `10.77.3.0/28`이다. `server`, `client`와 서버의 네트워크를 함께 쓰는 캡처 컨테이너 `cap`이다(1장과 같은 구성). `~/netsec-lab/ch03/compose.yaml`을 만든다.

```compose
services:
  server:
    image: netsec-lab:1
    hostname: server
    networks:
      lab:
        ipv4_address: 10.77.3.2
        mac_address: "02:00:0a:4d:03:02"
  client:
    image: netsec-lab:1
    hostname: client
    networks:
      lab:
        ipv4_address: 10.77.3.3
        mac_address: "02:00:0a:4d:03:03"
  cap:
    image: netsec-lab:1
    network_mode: "service:server"
networks:
  lab:
    internal: true
    ipam:
      config:
        - subnet: 10.77.3.0/28
          gateway: 10.77.3.1
```

`server`에서 `nc -l 9000`으로 9000번 포트를 듣게 하고, 받은 데이터를 파일에 쓴다. `nc`(netcat)는 TCP·UDP 연결을 맺거나 기다리는 작은 도구다. `-l`은 연결을 기다리는 쪽이 되라는 뜻이다.

```bash
cd ~/netsec-lab/ch03
docker compose -p ns03 up -d
docker compose -p ns03 exec -d server sh -c 'nc -l 9000 > /tmp/got.txt'
docker compose -p ns03 exec server ss -tln 'sport = :9000'
```

```lab
State  Recv-Q Send-Q Local Address:Port Peer Address:PortProcess
LISTEN 0      1            0.0.0.0:9000      0.0.0.0:*
```

`ss`의 `-t`는 TCP, `-l`은 듣는 소켓만, `-n`은 번호 그대로 보이라는 뜻이다([Linux 7장](/linux/ch07/)). 끝의 `'sport = :9000'`은 출발지(자기) 포트가 9000인 줄만 고르는 거르개다. `0.0.0.0:9000`은 이 컨테이너의 모든 주소에서 9000번을 듣는다는 뜻이다. `LISTEN`은 연결을 기다리는 상태다. 상대 쪽 `0.0.0.0:*`은 아직 정해진 상대가 없다는 표시다.

::quiz{id="ch03-i02"}

## 3-4. 3방향 핸드셰이크

`client`가 `hello` 한 줄을 보내고 끊는다. 패킷이 몇 개 오갈지 먼저 예측한다. 캡처는 `-w`로 파일에 저장하고 `-r`로 다시 읽는다. `-U`는 패킷마다 바로 파일에 쓰게 하고, `-c 8`은 8개를 받으면 끝낸다.

```bash
docker compose -p ns03 exec -d cap sh -c 'tcpdump -n -t -i eth0 -U -c 8 -w /tmp/hs.pcap tcp port 9000 2>/dev/null'
sleep 2
printf 'hello\n' | docker compose -p ns03 exec -T client nc -N -p 40000 server 9000
docker compose -p ns03 exec server cat /tmp/got.txt
```

```lab
hello
```

`nc -N`은 보낼 입력이 끝나면 연결을 닫는다. `-p 40000`은 클라이언트 쪽 포트를 40000으로 고정해 출력이 매번 같게 한다. `exec -T`는 터미널을 붙이지 않아 `printf`의 출력을 `nc`의 입력으로 넘긴다. 서버가 `hello`를 받았다. 저장한 캡처를 읽는다.

```bash
docker compose -p ns03 exec cap tcpdump -n -t -r /tmp/hs.pcap
```

```sample
reading from file /tmp/hs.pcap, link-type EN10MB (Ethernet), snapshot length 262144
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [S], seq 2480710588, win 64240, options [mss 1460,sackOK,TS val 1335193204 ecr 0,nop,wscale 10], length 0
IP 10.77.3.2.9000 > 10.77.3.3.40000: Flags [S.], seq 2877598484, ack 2480710589, win 65160, options [mss 1460,sackOK,TS val 1583740191 ecr 1335193204,nop,wscale 10], length 0
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [.], ack 1, win 63, options [nop,nop,TS val 1335193204 ecr 1583740191], length 0
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [P.], seq 1:7, ack 1, win 63, options [nop,nop,TS val 1335193204 ecr 1583740191], length 6
IP 10.77.3.2.9000 > 10.77.3.3.40000: Flags [.], ack 7, win 64, options [nop,nop,TS val 1583740191 ecr 1335193204], length 0
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [F.], seq 7, ack 1, win 63, options [nop,nop,TS val 1335193205 ecr 1583740191], length 0
IP 10.77.3.2.9000 > 10.77.3.3.40000: Flags [F.], seq 1, ack 8, win 64, options [nop,nop,TS val 1583740192 ecr 1335193205], length 0
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [.], ack 2, win 63, options [nop,nop,TS val 1335193205 ecr 1583740192], length 0
```

첫 두 줄의 `seq` 숫자와 `TS val` 숫자는 연결마다 달라 내 화면과 다르다(3-5절에서 이유를 본다). 그래서 이 출력은 `sample`이다. 매번 같은 부분, 곧 각 줄의 주소와 플래그만 잘라 본다.

```bash
docker compose -p ns03 exec cap sh -c 'tcpdump -n -t -r /tmp/hs.pcap 2>/dev/null' | cut -d, -f1
```

```lab
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [S]
IP 10.77.3.2.9000 > 10.77.3.3.40000: Flags [S.]
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [.]
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [P.]
IP 10.77.3.2.9000 > 10.77.3.3.40000: Flags [.]
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [F.]
IP 10.77.3.2.9000 > 10.77.3.3.40000: Flags [F.]
IP 10.77.3.3.40000 > 10.77.3.2.9000: Flags [.]
```

`10.77.3.3.40000`은 주소 `10.77.3.3`의 포트 40000이다. tcpdump는 마지막 점 뒤에 포트를 붙인다. `Flags [...]`는 TCP 헤더의 제어 비트다. tcpdump 매뉴얼은 `S`(SYN), `F`(FIN), `P`(PSH), `R`(RST), `.`(ACK)으로 적는다고 정한다. `S.`처럼 둘이 붙으면 SYN과 ACK가 함께 켜진 것이다.

데이터 6바이트를 보내기 전에 세 패킷이 먼저 오갔다. 이것이 **3방향 핸드셰이크**(three-way handshake)다. RFC 9293은 연결을 맺는 절차를 이렇게 부른다.

1. **SYN**: 클라이언트가 "연결하자, 내 순서 번호는 여기서 시작한다"고 보낸다.
2. **SYN-ACK**(`S.`): 서버가 "받았다(ACK), 내 순서 번호는 여기서 시작한다(SYN)"고 답한다.
3. **ACK**(`.`): 클라이언트가 서버의 시작 번호를 받았다고 알린다.

그 뒤 넷째 줄 `P.`가 데이터를 실은 패킷이다(PSH는 "받는 대로 응용에 넘기라"는 표시다). 첫 두 줄의 `mss 1460`은 "한 세그먼트에 데이터를 1460바이트까지 받겠다"는 선언이다. RFC 9293은 MSS가 실제 MTU에서 IP와 TCP 고정 헤더를 뺀 값이어야 한다고 적는다. 1장의 MTU 1500에서 IP 헤더 20과 TCP 헤더 20을 빼면 1460이다.

::quiz{id="ch03-i03"}

::quiz{id="ch03-i04"}

## 3-5. 순서 번호와 확인 응답

TCP는 보내는 바이트마다 번호를 붙인다. **순서 번호**(sequence number)는 그 세그먼트에 실린 첫 바이트의 번호이고, **확인 응답 번호**(acknowledgment number)는 "여기까지 받았으니 다음엔 이 번호를 달라"는 값이다. 둘 다 32비트다.

`sample` 출력의 첫 줄에서 클라이언트는 시작 번호(ISN, initial sequence number) 2480710588을 골랐다. 서버의 SYN-ACK에는 `ack 2480710589`가 있다. SYN이 번호 하나를 쓰므로 ISN + 1이다. 셋째 줄부터 tcpdump는 번호를 ISN에서 뺀 상대 번호로 찍는다. 매뉴얼은 처음 본 연결은 원래 번호를 찍고 그 뒤로는 첫 번호와의 차이를 찍으며, `-S`를 주면 원래 번호를 그대로 찍는다고 적는다. 상대 번호로 넷째 줄 이후를 계산해 본다.

```python
client_isn = 2480710588            # sample 첫 줄 SYN의 seq
data = b"hello\n"

first = client_isn + 1             # SYN이 번호 하나를 쓴다
after_data = first + len(data)     # 다음에 받고 싶은 번호
print("데이터 seq(상대)", f"{first - client_isn}:{after_data - client_isn}")
print("서버의 ack(상대)", after_data - client_isn, "절대", after_data)
print("FIN 뒤 서버의 ack(상대)", after_data + 1 - client_isn)
```

```output
데이터 seq(상대) 1:7
서버의 ack(상대) 7 절대 2480710595
FIN 뒤 서버의 ack(상대) 8
```

`seq 1:7`은 상대 번호 1부터 7 앞까지, 곧 6바이트다. 서버의 `ack 7`은 "6번까지 받았으니 7번부터 달라"는 뜻이다. 확인 응답 번호는 받은 마지막 바이트가 아니라 **다음에 받을 바이트의 번호**다. 클라이언트의 FIN은 `seq 7`이었고, FIN이 번호 하나를 쓰므로 서버는 `ack 8`로 답했다(3-6절). 서버 쪽 번호도 같은 규칙이다. 서버는 데이터를 보내지 않았으니 FIN만 번호 하나를 써서, 클라이언트의 마지막 ACK가 `ack 2`다.

시작 번호가 연결마다 다른 데는 까닭이 있다. RFC 9293은 경로 밖의 공격자가 ISN을 짐작하거나 맞힐 수 있으면 보안 문제가 생긴다고 적는다. 번호를 맞힌 공격자는 남의 연결에 끼워 넣을 가짜 세그먼트를 만들 수 있기 때문이다. 그래서 ISN을 만드는 함수는 바깥에서 계산할 수 없어야 한다고 정한다.

::quiz{id="ch03-i05"}

## 3-6. 연결 종료와 상태

캡처의 마지막 세 줄이 연결 종료다. 클라이언트가 보낼 것이 끝나 **FIN**(`F.`)을 보냈다. 서버는 그 FIN을 받았다는 ACK와 자기 FIN을 한 패킷(`F.`, `ack 8`)에 실어 보냈다. 클라이언트가 마지막 ACK(`ack 2`)를 보내고 끝난다. FIN도 SYN처럼 번호 하나를 쓴다. 그래서 클라이언트의 FIN이 `seq 7`이었고, 서버의 ACK는 8이다.

끊은 뒤 양쪽의 상태를 본다. 먼저 끊자고 한 쪽은 클라이언트다.

```bash
docker compose -p ns03 exec client ss -tan state time-wait
```

```lab
Recv-Q Send-Q Local Address:Port  Peer Address:PortProcess
0      0          10.77.3.3:40000    10.77.3.2:9000
```

클라이언트에 `10.77.3.3:40000 ↔ 10.77.3.2:9000` 연결이 TIME-WAIT로 남았다. RFC 9293은 먼저 끊은 쪽이 TIME-WAIT 상태에서 2 × MSL 동안 머물러야 한다고 정하고, MSL을 2분으로 잡는다. 늦게 도착한 옛 패킷이 같은 네 값으로 새로 맺은 연결에 섞이지 않게 하는 장치다. 이 시간은 운영체제마다 실제 값이 다를 수 있다. 작성 환경에서 직접 재지는 않았다(미검증).

연결이 살아 있는 동안의 상태도 본다. `client`가 5초 동안 끊지 않는 연결을 하나 만든다.

```bash
docker compose -p ns03 exec -d server sh -c 'nc -l 9001 > /dev/null'
docker compose -p ns03 exec -d client sh -c 'sleep 5 | nc -p 40001 server 9001'
docker compose -p ns03 exec server ss -tan state established
docker compose -p ns03 exec client ss -tan state established
```

```lab
Recv-Q Send-Q Local Address:Port Peer Address:Port Process
0      0          10.77.3.2:9001    10.77.3.3:40001
Recv-Q Send-Q Local Address:Port  Peer Address:PortProcess
0      0          10.77.3.3:40001    10.77.3.2:9001
```

두 쪽 모두 같은 연결을 ESTABLISHED로 보고, 자기 쪽과 상대 쪽이 뒤바뀌어 적혀 있다. RFC 9293이 정한 연결 상태는 다음과 같다. 이 장에서 직접 본 것은 굵게 적었다.

| 상태 | 뜻 |
|---|---|
| **LISTEN** | 연결을 기다린다 |
| SYN-SENT | SYN을 보내고 SYN-ACK를 기다린다 |
| SYN-RECEIVED | SYN을 받고 SYN-ACK를 보낸 뒤 마지막 ACK를 기다린다(→15장) |
| **ESTABLISHED** | 연결이 맺어져 데이터를 주고받는다 |
| FIN-WAIT-1, FIN-WAIT-2 | 먼저 FIN을 보내고 상대의 ACK·FIN을 기다린다 |
| CLOSE-WAIT, LAST-ACK | 상대의 FIN을 받은 뒤 내 쪽을 닫는 중이다 |
| CLOSING | 양쪽이 동시에 FIN을 보냈다 |
| **TIME-WAIT** | 먼저 끊은 쪽이 옛 패킷이 사라질 때까지 기다린다 |
| CLOSED | 연결이 없다. RFC는 연결 기록이 없다는 뜻의 가상의 상태라고 적는다 |

::quiz{id="ch03-i06"}

## 3-7. 닫힌 포트에 접속하면: RST

아무도 듣지 않는 9002번에 TCP로 접속한다. 이어서 UDP로 듣는 9003번과 아무도 듣지 않는 9004번에 한 줄씩 보낸다. 무엇이 돌아올지 먼저 예측한다.

```bash
docker compose -p ns03 exec -d cap sh -c 'tcpdump -n -t -i eth0 -U -c 5 -w /tmp/misc.pcap "tcp port 9002 or udp or icmp" 2>/dev/null'
docker compose -p ns03 exec -d server sh -c 'nc -u -l 9003 > /tmp/udp.txt'
sleep 2
docker compose -p ns03 exec client nc -z -v -w 1 -p 40002 server 9002
printf 'ping\n' | docker compose -p ns03 exec -T client nc -u -w 1 -p 40003 server 9003
echo "종료 코드 $?"
printf 'ping\n' | docker compose -p ns03 exec -T client nc -u -w 1 -p 40004 server 9004
echo "종료 코드 $?"
```

```lab
nc: connect to server (10.77.3.2) port 9002 (tcp) failed: Connection refused
종료 코드 0
종료 코드 0
```

`nc -z`는 데이터를 보내지 않고 연결만 시도한다. TCP는 `Connection refused`로 바로 실패했다. UDP 두 번은 듣는 포트든 닫힌 포트든 똑같이 종료 코드 0으로 끝났다. 보내는 쪽 `nc`는 차이를 몰랐다. 선 위에서는 무슨 일이 있었을까?

```bash
docker compose -p ns03 exec cap sh -c 'tcpdump -n -t -r /tmp/misc.pcap 2>/dev/null' | cut -d, -f1
docker compose -p ns03 exec server cat /tmp/udp.txt
```

```lab
IP 10.77.3.3.40002 > 10.77.3.2.9002: Flags [S]
IP 10.77.3.2.9002 > 10.77.3.3.40002: Flags [R.]
IP 10.77.3.3.40003 > 10.77.3.2.9003: UDP
IP 10.77.3.3.40004 > 10.77.3.2.9004: UDP
IP 10.77.3.2 > 10.77.3.3: ICMP 10.77.3.2 udp port 9004 unreachable
ping
```

TCP의 SYN에 서버 커널은 **RST**(`R.`)로 답했다. RFC 9293은 연결이 없는(CLOSED) 포트에 온 세그먼트에는 RST를 보내고, 맞는 연결이 없는 SYN은 이 방법으로 거절한다고 정한다. `nc`의 `Connection refused`가 이 RST를 받은 결과다.

UDP는 다르다. 9003번은 서버가 `ping`을 받았고 아무 답도 보내지 않았다. 9004번에는 서버 커널이 ICMP "udp port 9004 unreachable"을 돌려보냈다. 2장의 traceroute가 끝에 닿은 것을 알 때 쓰는 응답이 이것이다. 그런데 보내는 쪽 `nc`는 이 ICMP를 읽지 않고 끝나 종료 코드가 0이었다. 정리하면 다음과 같다.

| 목적지 포트 | TCP | UDP |
|---|---|---|
| 듣는다 | SYN-ACK가 오고 연결이 맺어진다 | 데이터를 받는다. 응용이 답하지 않으면 아무것도 오지 않는다 |
| 닫혔다 | RST가 온다(`Connection refused`) | ICMP port unreachable이 온다. 보내는 프로그램은 모를 수 있다 |

Linux 커널은 port unreachable 같은 ICMP 오류를 상대마다 속도 제한한다(커널 문서의 `icmp_ratelimit`, `icmp_ratemask`). 그래서 닫힌 UDP 포트에 짧은 간격으로 여러 번 보내면 일부에만 ICMP가 온다. 작성 환경에서 한 컨테이너가 다른 컨테이너의 닫힌 포트로 UDP 20개를 한꺼번에 보내자 ICMP는 6개만 왔다. 이 개수는 커널과 설정에 따라 다르다. UDP 스캔(→10장)의 결과를 읽을 때 이 점을 기억한다.

::quiz{id="ch03-i07"}

## 3-8. UDP: 연결 없이 보내기

UDP는 핸드셰이크도, 순서 번호도, 확인 응답도 없이 데이터를 한 덩어리씩 보낸다. RFC 768의 UDP 헤더는 출발지 포트, 목적지 포트, 길이, 체크섬의 네 칸, 각 16비트로 모두 8바이트다. RFC 768은 "delivery and duplicate protection are not guaranteed"라고 적는다. 순서대로 확실히 가야 하는 응용은 TCP를 쓰라고 덧붙인다. 그래서 짧은 질문과 답 하나로 끝나는 DNS(→4장)처럼, 빨리 보내고 잃으면 다시 묻는 응용이 UDP를 쓴다. TCP는 그 반대로 연결을 맺고, 모든 바이트에 번호를 붙여 빠짐없이 순서대로 전한다.

3-7절에서 보낸 쪽이 ICMP를 몰랐던 것을 Python으로 다시 본다. 닫힌 포트를 하나 구해 UDP로 보낸다. `connect()`를 하지 않은 소켓과 한 소켓을 비교한다.

```python
import socket

probe = socket.socket()
probe.bind(("127.0.0.1", 0))
closed = probe.getsockname()[1]          # 방금 쓰고 닫은, 아무도 듣지 않는 포트
probe.close()

u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
u.settimeout(0.5)
u.sendto(b"ping", ("127.0.0.1", closed))
print("sendto 성공")
try:
    u.recvfrom(100)
except OSError as e:
    print("연결 안 한 소켓:", type(e).__name__)

u.connect(("127.0.0.1", closed))
u.send(b"ping")
try:
    u.recv(100)
except OSError as e:
    print("connect한 소켓:", type(e).__name__)
u.close()

try:
    socket.create_connection(("127.0.0.1", closed), timeout=0.5)
except OSError as e:
    print("TCP:", type(e).__name__)
```

```pc
sendto 성공
연결 안 한 소켓: TimeoutError
connect한 소켓: ConnectionRefusedError
TCP: ConnectionRefusedError
```

보내기(`sendto`)는 닫힌 포트에도 성공한다. 연결하지 않은 UDP 소켓은 답을 기다리다 시간이 다 되어 `TimeoutError`가 났다. `connect()`로 상대를 정한 UDP 소켓은 돌아온 ICMP를 오류로 받아 `ConnectionRefusedError`가 났다. TCP는 RST를 받아 같은 오류가 났다. 이 출력은 작성 환경(Linux)의 결과라 `pc`로 두었다. Windows의 Python에서 UDP 두 줄이 같은지는 확인하지 못했다(미검증).

::quiz{id="ch03-i08"}

## 3-9. TCP 헤더의 플래그 비트

TCP 헤더의 14번째 바이트(0부터 세면 13번째)가 제어 비트다. RFC 9293은 현재 정해진 제어 비트를 CWR, ECE, URG, ACK, PSH, RST, SYN, FIN의 여덟 개로 적고, 헤더 그림에서 이 순서로 높은 비트부터 낮은 비트까지 채운다. 그래서 FIN이 가장 낮은 비트(1), SYN이 그다음(2)이다. 바이트 하나를 비트로 풀어 이름을 붙여 본다.

```python
NAMES = ["FIN", "SYN", "RST", "PSH", "ACK", "URG", "ECE", "CWR"]   # 낮은 비트부터


def flags(byte):
    return [name for i, name in enumerate(NAMES) if byte >> i & 1]


for b in (0x02, 0x12, 0x10, 0x18, 0x11, 0x14):
    print(f"{b:#04x} {b:08b} {'+'.join(flags(b))}")
```

```output
0x02 00000010 SYN
0x12 00010010 SYN+ACK
0x10 00010000 ACK
0x18 00011000 PSH+ACK
0x11 00010001 FIN+ACK
0x14 00010100 RST+ACK
```

`byte >> i & 1`은 i번째 비트만 꺼낸다. 위 여섯 바이트는 3-4절과 3-7절 캡처의 `S`, `S.`, `.`, `P.`, `F.`, `R.`과 차례로 같다. 10장의 스캐너는 이 비트를 일부러 조합한 패킷을 보내고, 돌아온 플래그로 포트 상태를 판정한다(→10장).

::quiz{id="ch03-i09"}

## 3-10. 보안으로 다시 보기와 정리

| 관찰 | 보안으로 보면 |
|---|---|
| `ss -tln`에 `0.0.0.0:9000`이 보였다 | 듣는 소켓 하나가 바깥에서 닿을 수 있는 입구다. `0.0.0.0`으로 들으면 모든 주소에서 열린다. 듣는 소켓 목록이 공격 표면의 출발점이다(→5장) |
| 닫힌 TCP 포트는 RST, 닫힌 UDP 포트는 ICMP로 답했다 | 응답의 종류로 포트가 열렸는지 닫혔는지 알 수 있다. 포트 스캔이 이것을 이용한다(→10장) |
| 서버는 SYN을 받으면 상태를 만들고 마지막 ACK를 기다린다 | 마지막 ACK를 보내지 않는 SYN을 대량으로 보내면 서버가 기다리는 연결로 가득 찬다(→15장) |
| 시작 번호(ISN)가 연결마다 달랐다 | 짐작할 수 없는 ISN이 남의 연결에 가짜 세그먼트를 끼워 넣는 공격을 어렵게 한다(3-5절) |
| `hello`가 캡처에 그대로 보였다 | TCP는 데이터를 숨기지 않는다. 내용을 지키는 일은 TLS가 한다(→8장) |

::quiz{id="ch03-i10"}

실험이 끝나면 지운다.

```bash
docker compose -p ns03 down -v
```

## 3-11. 실습과 문제

[문제 노트북](/notebooks/netsec/문제/ch03_TCP와_UDP.ipynb)에서 로컬 에코 서버와 클라이언트를 만들고, 플래그 비트와 순서 번호를 계산한다. 막히면 [해설 노트북](/notebooks/netsec/해설/ch03_TCP와_UDP.ipynb)과 비교한다. 노트북의 소켓은 `127.0.0.1`의 빈 포트에만 연다.

| 번호 | 과제 | 확인할 점 |
|---|---|---|
| 1 | 플래그 바이트를 이름으로 | 낮은 비트가 FIN인가 |
| 2 | 이름을 플래그 바이트로 | 같은 이름이 둘이어도 한 번만 켰는가 |
| 3 | tcpdump 표기로 | ACK만 켜지면 `.`인가 |
| 4 | 다음 확인 응답 번호 | SYN과 FIN이 번호 하나를 쓰는가 |
| 5 | TCP 헤더 꺼내기 | 데이터 오프셋을 4배 했는가 |
| 6 | 로컬 에코 서버 | 포트 0으로 빈 포트를 받았는가 |

## 3-12. 자주 나는 문제

| 증상(실제 문구) | 원인 | 해결 |
|---|---|---|
| `-v`를 붙인 `nc`가 `nc: connect to server (10.77.3.2) port 9000 (tcp) failed: Connection refused`를 낸다(`-v`가 없으면 아무 말 없이 종료 코드 1로 끝난다) | 서버의 `nc -l`이 이미 끝났다. `nc -l`은 연결 하나를 받고 끝난다 | `exec -d server sh -c 'nc -l 9000 > /tmp/got.txt'`를 다시 실행한다 |
| `tcpdump: truncated dump file; tried to read 4 file header bytes, only got 0` | `-U` 없이 `-w`로 썼고 tcpdump가 아직 끝나지 않아 파일이 비었다 | `-U`를 붙이거나 `-c`만큼 패킷을 다 받을 때까지 기다린다 |
| `nc: bind failed: Address already in use` | 같은 출발지 포트(`-p 40000`)의 이전 연결이 아직 TIME-WAIT에 있다 | 잠시 기다리거나 다른 포트를 준다 |
| `printf … \| docker compose … exec client nc …`에 아무것도 가지 않는다 | `exec`에 `-T`가 없어 터미널이 붙었다 | `exec -T`를 쓴다 |

첫째부터 셋째 줄의 문구는 작성 환경에서 재현했다.

## 3-13. 공식 문서와 참고 자료

- RFC 9293, Transmission Control Protocol(핸드셰이크, 상태, MSS, RST, ISN): <https://www.rfc-editor.org/rfc/rfc9293.html>
- RFC 768, User Datagram Protocol: <https://www.rfc-editor.org/rfc/rfc768.html>
- tcpdump(1) 매뉴얼(`-w`, `-r`, `-U`, 상대 순서 번호, 플래그 표기): <https://www.tcpdump.org/manpages/tcpdump.1.html>
- ss(8) 매뉴얼(`-t`, `-l`, `-n`, `state` 거르개): <https://man7.org/linux/man-pages/man8/ss.8.html>
- nc(1) 매뉴얼(OpenBSD, `-l`, `-p`, `-u`, `-z`, `-w`, `-N`): <https://man.openbsd.org/nc.1>
- Python 3.12, socket: <https://docs.python.org/3.12/library/socket.html>
- Linux 커널 문서, IP Sysctl(`icmp_ratelimit`, `icmp_ratemask`): <https://docs.kernel.org/networking/ip-sysctl.html>
