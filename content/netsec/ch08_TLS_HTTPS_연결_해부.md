---
title: "TLS: HTTPS 연결 해부"
description: 실험망의 nginx에 7장 방식으로 만든 인증서를 달고, openssl s_client와 curl로 TLS 1.3 핸드셰이크와 서버 인증을 관찰한 뒤, 모르는 CA·이름 불일치·만료로 실패시키고 서버 쪽 캡처에서 무엇이 숨고 무엇이 보이는지 확인한다.
chapter: 8
order: 8
minutes:
  read: 50
  practice: 50
prerequisites: [0, 3, 4, 5, 6, 7]
objectives:
  - text: "TLS가 주는 세 성질과 TLS 1.3 핸드셰이크의 메시지 순서를 말하고, 어느 메시지부터 암호화되는지 구별한다"
    check: quiz
  - text: "s_client와 curl 출력에서 협상된 버전, 암호 모음, 키 교환, 서버 인증서 체인을 읽는다"
    check: quiz
  - text: "모르는 CA, 이름 불일치, 만료로 실패한 연결의 오류를 읽고 원인을 고른다"
    check: quiz
  - text: "TLS가 숨기는 것과 숨기지 않는 것을 캡처로 확인하고, 검증을 끄면 무엇을 잃는지 설명한다"
    check: quiz
  - text: "실습 노트북 08을 끝낸다"
    check: notebook
---

4장에서는 서버 쪽 캡처에 로그인 비밀번호 `hunter2`가 그대로 보였다. 5장의 위협 모델 표는 그 대책으로 TLS를 적었고, 6장과 7장에서 TLS의 부품(인증 암호, 키 교환, 서명, 인증서)을 하나씩 만들었다. 이제 부품을 조립한 실제 연결을 연다. **같은 로그인 요청을 HTTPS로 보내면 서버 쪽 캡처에는 무엇이 남을까? 비밀번호는 사라질 것이다. 그러면 접속한 사이트 이름은?** 이 장은 그 답을 캡처로 확인하고, 인증서 검증이 실패하는 세 경우를 일부러 만든다. [7장](/netsec/ch07/)의 인증서 체인과 오류 번호, [6장](/netsec/ch06/)의 인증 암호, [4장](/netsec/ch04/)의 캡처 위치(서버 네임스페이스를 공유한 관찰자)를 그대로 쓴다. 읽기 50분, 실습 50분을 잡는다.

![클라이언트와 서버 사이의 TLS 1.3 핸드셰이크. ClientHello와 ServerHello는 평문이고, EncryptedExtensions, Certificate, CertificateVerify, Finished부터는 핸드셰이크 키로 암호화된다. 그 뒤 HTTP 요청과 응답은 애플리케이션 키로 암호화된다](/figures/netsec/ch08_tls13_handshake.svg)

**그림 설명.** 왼쪽 세로선이 클라이언트(`10.77.8.3`), 가운데 세로선이 nginx 서버(`10.77.8.2`)다. 시간은 위에서 아래로 흐른다. 맨 위의 ClientHello와 ServerHello에는 키 교환 값(`key_share`)이 들어 있고 평문이다(흰 상자). ClientHello에는 서버 이름(SNI)도 들어 있다. 그다음 서버가 보내는 EncryptedExtensions, Certificate, CertificateVerify, Finished와 클라이언트의 Finished는 핸드셰이크 키로 암호화된다(노란 상자, `{ }`). 그 뒤 HTTP 요청과 응답이 애플리케이션 키로 암호화되어 오간다(초록 상자, `[ ]`). 괄호 표기는 RFC 9846의 그림을 따랐다. 오른쪽 칸은 각 단계가 6·7장의 어느 부품을 쓰는지 적었다. 8-4절에서 `openssl s_client -msg`로 이 순서를 그대로 관찰한다.

## 8-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 세 성질과 메시지 순서 | ClientHello부터 Finished까지 순서를 적고, 평문인 메시지 둘을 고른다 |
| 연결 정보 읽기 | `Protocol version`, `Ciphersuite`, `Server Temp Key`, 체인의 `s:`와 `i:`가 각각 무엇인지 말한다 |
| 실패 원인 고르기 | curl의 `(60)` 오류 세 가지와 s_client의 `num=10`을 7장의 오류 20, 62, 10과 짝짓는다 |
| 숨는 것과 보이는 것 | 캡처에서 비밀번호 횟수와 서버 이름 횟수를 세고, `curl -k`가 왜 위험한지 말한다 |
| 실습 노트북 08 | [문제 노트북](/notebooks/netsec/문제/ch08_TLS_HTTPS_연결_해부.ipynb)의 점검 셀이 모두 통과한다. 막히면 [해설 노트북](/notebooks/netsec/해설/ch08_TLS_HTTPS_연결_해부.ipynb)을 본다 |

## 8-2. TLS가 약속하는 것

**TLS**(Transport Layer Security)는 TCP 연결 위에서 두 쪽 사이의 통로를 보호한다. RFC 9110은 `https` 주소를 HTTP 통신용으로 보호된 TLS 연결을 맺을 수 있는 서버에 쓰고, 클라이언트는 서버의 신원이 주소의 이름과 맞는지 반드시 검증해야 한다고 정한다. TLS 1.3은 처음 RFC 8446으로 정해졌고, 2026년 7월에 나온 RFC 9846이 RFC 8446을 대체(obsolete)했다. RFC 9846은 TLS가 통로에 세 성질을 준다고 적는다.

| 성질 | RFC 9846의 설명 | 이 과목의 부품 |
|---|---|---|
| 인증 | 서버 쪽은 항상 인증되고, 클라이언트 쪽은 선택이다 | 인증서와 서명(7장) |
| 기밀성 | 연결이 맺어진 뒤 보낸 데이터는 양 끝만 볼 수 있다 | 키 교환(7장)과 인증 암호(6장) |
| 무결성 | 연결이 맺어진 뒤 보낸 데이터는 공격자가 들키지 않고 바꿀 수 없다 | 인증 암호(6장) |

RFC 9846은 TLS 연결을 맺는 과정인 **TLS 핸드셰이크**(TLS handshake)를 세 단계로 나눈다. 이 장에서 그냥 핸드셰이크라고 하면 TLS 핸드셰이크를 뜻한다. 키 교환 단계는 공통 키 재료를 만들고 암호 설정을 고른다. 서버 매개변수 단계는 나머지 설정을 정한다. 인증 단계는 서버(선택적으로 클라이언트)를 인증하고 핸드셰이크가 바뀌지 않았는지 확인한다. 같은 문서는 TLS 1.2와 달라진 점으로 ServerHello 뒤의 모든 핸드셰이크 메시지를 암호화하고, 정적(static) RSA와 정적 디피-헬만 암호 모음을 없애 모든 공개 키 기반 키 교환이 **전방 비밀성**(forward secrecy)을 제공하게 했다고 적는다. 연결마다 새 키 교환 값(8-4절의 `Server Temp Key`)을 쓰므로, 이 성질은 흔히 "서버의 오래 쓰는 개인 키가 나중에 새어도 이미 끝난 연결의 키를 되살릴 수 없다"는 뜻으로 설명된다. 이 장에서 실험으로 확인하지는 않았다(미검증).

그림의 순서를 데이터로 두고, 경로 위의 관찰자가 평문으로 볼 수 있는 메시지를 고른다. 규칙은 하나다. ServerHello 뒤의 핸드셰이크 메시지는 암호화된다.

```python
flight = [
    ("C", "ClientHello"), ("S", "ServerHello"), ("S", "EncryptedExtensions"),
    ("S", "Certificate"), ("S", "CertificateVerify"), ("S", "Finished"),
    ("C", "Finished"), ("C", "HTTP 요청"), ("S", "HTTP 응답"),
]

def visible_to_observer(messages):
    seen, encrypted = [], False
    for who, name in messages:
        if not encrypted:
            seen.append(f"{who}:{name}")
        if name == "ServerHello":
            encrypted = True
    return seen

print(visible_to_observer(flight))
print("평문 비율:", len(visible_to_observer(flight)), "/", len(flight))
```

```output
['C:ClientHello', 'S:ServerHello']
평문 비율: 2 / 9
```

관찰자는 아홉 메시지 중 두 개만 평문으로 본다. 서버 인증서(Certificate)도 암호화되어 간다. 그러면 관찰자는 접속한 서버가 어디인지 모를까? 8-8절에서 캡처로 확인한다.

::quiz{id="ch08-i01"}

## 8-3. 실험망: nginx에 인증서 달기

웹 서버 `web`(nginx), 서버의 네트워크 네임스페이스를 공유하는 캡처 관찰자 `cap`, 클라이언트 `client`를 띄운다. 인증서와 키는 이름 붙은 볼륨 `pki`에 두어 `web`과 `client`가 함께 읽는다. 작업 폴더 `~/netsec-lab/ch08`에 아래 세 파일을 저장한다. 첫째는 compose.yaml이다. nginx 이미지는 [Docker 과목](/docker/ch05/)과 같은 `nginx:1.27`이고, 결과를 재현하려고 내려받은 이미지의 다이제스트까지 고정했다. 이 이미지는 처음 띄울 때 Docker가 내려받는다(실험망이 internal이어도 이미지는 Docker 데몬이 받는다).

```compose
services:
  web:
    image: nginx:1.27@sha256:6784fb0834aa7dbbe12e3d7471e69c290df3e6ba810dc38b34ae33d3c1c05f7d
    hostname: web
    volumes:
      - ./default.conf:/etc/nginx/conf.d/default.conf:ro
      - pki:/pki:ro
    networks:
      lab:
        ipv4_address: 10.77.8.2
        mac_address: "02:00:0a:4d:08:02"
  cap:
    image: netsec-lab:1
    network_mode: "service:web"
    volumes:
      - cap:/cap
  client:
    image: netsec-lab:1
    hostname: client
    volumes:
      - pki:/pki
      - ./mkcert.sh:/lab/mkcert.sh:ro
    networks:
      lab:
        ipv4_address: 10.77.8.3
        mac_address: "02:00:0a:4d:08:03"

networks:
  lab:
    internal: true
    ipam:
      config:
        - subnet: 10.77.8.0/28
          gateway: 10.77.8.1

volumes:
  pki:
  cap:
```

둘째는 nginx 설정 `default.conf`다. 80번은 평문 HTTP, 443번은 TLS다. nginx 문서는 `ssl_certificate` 파일에 서버 인증서를 먼저, 중간 인증서를 그다음에 넣으라고 적는다. 그래서 두 인증서를 이어 붙인 `server-chain.crt`를 쓴다. 같은 문서에 따르면 `ssl_protocols`의 기본값은 `TLSv1.2 TLSv1.3`이다.

```conf
server {
    listen 80;
    listen 443 ssl;
    server_name www.lab.test;

    ssl_certificate     /pki/server-chain.crt;
    ssl_certificate_key /pki/server.key;

    location / {
        return 200 "hello over $scheme\n";
    }
}
```

셋째는 7장의 명령을 모은 `mkcert.sh`다. 루트 CA → 중간 CA → 서버 인증서를 `/pki`에 만든다.

```conf
#!/bin/bash
# 7장과 같은 방법으로 루트 CA → 중간 CA → 서버 인증서를 /pki에 만든다.
set -euo pipefail
cd /pki
newkey() { openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$1"; }
newkey root.key
openssl req -x509 -new -key root.key -subj "/CN=NetSec Lab Root CA" -days 3650 -set_serial 1 \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -out root.crt
newkey inter.key
openssl req -new -key inter.key -subj "/CN=NetSec Lab Intermediate CA" -out inter.csr
printf 'basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n' > inter.ext
openssl x509 -req -in inter.csr -CA root.crt -CAkey root.key -set_serial 2 -days 1825 -extfile inter.ext -out inter.crt
newkey server.key
openssl req -new -key server.key -subj "/CN=www.lab.test" -out server.csr
printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:www.lab.test,DNS:lab.test\n' > server.ext
openssl x509 -req -in server.csr -CA inter.crt -CAkey inter.key -set_serial 3 -days 30 -extfile server.ext -out server.crt
cat server.crt inter.crt > server-chain.crt
chmod 644 server.key
```

nginx는 인증서 파일이 없으면 시작하지 못하므로 클라이언트를 먼저 띄워 인증서를 만들고, 그다음 나머지를 띄운다. `chmod 644`는 nginx가 읽을 수 있게 하려는 것으로, 실험 볼륨 안에서만 쓰는 설정이다. 실제 서버의 개인 키는 서버 프로세스만 읽게 둔다.

```bash
cd ~/netsec-lab/ch08
docker compose -p ns08 up -d client
docker compose -p ns08 exec client bash /lab/mkcert.sh
docker compose -p ns08 up -d
```

```lab
Certificate request self-signature ok
subject=CN = NetSec Lab Intermediate CA
Certificate request self-signature ok
subject=CN = www.lab.test
```

출력은 7장과 같다. `up -d`의 진행 표시는 생략했다.

::quiz{id="ch08-i02"}

## 8-4. 핸드셰이크 관찰

클라이언트에서 `openssl s_client`로 443번에 접속한다. **이 연결은 TLS 몇 버전이고, 어떤 키 교환과 암호를 쓸까?**

```bash
docker compose -p ns08 exec client bash -c 'openssl s_client -connect 10.77.8.2:443 -servername www.lab.test \
  -CAfile /pki/root.crt -verify_hostname www.lab.test -verify_return_error -brief </dev/null 2>&1'
```

```lab
CONNECTION ESTABLISHED
Protocol version: TLSv1.3
Ciphersuite: TLS_AES_256_GCM_SHA384
Peer certificate: CN = www.lab.test
Hash used: SHA256
Signature type: ECDSA
Verification: OK
Verified peername: www.lab.test
Server Temp Key: X25519, 253 bits
DONE
```

옵션의 뜻은 openssl-s_client 매뉴얼에 있다. `-servername`은 ClientHello의 SNI(Server Name Indication) 확장에 서버 이름을 넣는다. `-verify_return_error`는 검증 오류가 나면 연결을 계속하지 않고 멈추게 한다(기본은 오류를 보여 주고 계속한다). `-brief`는 연결 정보 요약만 보인다. `</dev/null`은 연결이 열리자마자 입력을 닫아 명령을 끝낸다.

| 출력 줄 | 뜻 | 이 과목의 부품 |
|---|---|---|
| `Protocol version: TLSv1.3` | 협상된 버전 | |
| `Ciphersuite: TLS_AES_256_GCM_SHA384` | 본문을 보호하는 인증 암호(AES-256-GCM)와, 핸드셰이크에서 키를 만드는 함수 HKDF에 쓰는 해시(SHA-384) | AES-GCM(6-6절) |
| `Server Temp Key: X25519, 253 bits` | 이 연결에서만 쓴 키 교환 값의 종류 | 디피-헬만 키 교환(7-3절)의 타원 곡선판 |
| `Signature type: ECDSA` | 서버가 핸드셰이크에 서명한 방식 | 전자 서명(7-4절) |
| `Verification: OK`, `Verified peername` | 체인과 이름 검증 결과 | 인증서 체인(7-7절) |

메시지 순서는 `-msg`로 본다. 출력에는 레코드 헤더와 길이가 섞여 있어 `grep`과 `sed`로 메시지 이름만 남겼다. 길이는 인증서와 서명 값에 따라 실행마다 조금씩 다르다.

```bash
docker compose -p ns08 exec client bash -c "openssl s_client -connect 10.77.8.2:443 -servername www.lab.test -CAfile /pki/root.crt -msg </dev/null 2>/dev/null \
  | grep -E '^(<<<|>>>)' | grep -v RecordHeader | grep -v InnerContent | sed -E 's/ \[length [0-9a-f]+\]//'"
```

```lab
>>> TLS 1.3, Handshake, ClientHello
<<< TLS 1.3, Handshake, ServerHello
<<< TLS 1.3, Handshake, EncryptedExtensions
<<< TLS 1.3, Handshake, Certificate
<<< TLS 1.3, Handshake, CertificateVerify
<<< TLS 1.3, Handshake, Finished
>>> TLS 1.3, ChangeCipherSpec
>>> TLS 1.3, Handshake, Finished
>>> TLS 1.3, Alert, warning close_notify
```

`>>>`는 클라이언트가 보낸 것, `<<<`는 받은 것이다. 그림과 같은 순서다. 클라이언트가 ClientHello를 보내고, 서버의 응답 한 묶음(ServerHello부터 Finished까지)을 받은 뒤 자기 Finished를 보낸다. 서버의 Certificate에는 서버와 중간 인증서가 들어 있다. RFC 9846에 따르면 CertificateVerify에는 그때까지 주고받은 핸드셰이크 메시지의 해시(transcript hash)에 대한 서명이 들어 있다. 서명은 서버 인증서의 개인 키로만 만들 수 있으므로, 인증서만 훔쳐 온 공격자는 이 메시지를 만들 수 없다. 클라이언트의 ChangeCipherSpec은 RFC 9846이 중간 장비와의 호환을 위해서만 남겨 둔 메시지다. 작성 환경의 OpenSSL 3.0.13에서 `openssl s_client -trace`로 레코드를 보니, 이 레코드는 ServerHello 뒤에 오는데도, 그 뒤의 핸드셰이크 메시지와 달리 암호화 레코드(`ApplicationData`)에 싸이지 않은 평문이었고 내용은 1바이트(`change_cipher_spec (1)`)였다. 평문이지만 핸드셰이크 메시지가 아니고 담긴 정보도 없으므로, 8-2절의 모형은 이 레코드를 세지 않았다. 마지막 `close_notify`는 입력이 닫힌 클라이언트가 연결을 끝낸다고 알리는 경고(Alert) 메시지다.

::quiz{id="ch08-i03"}

::quiz{id="ch08-i04"}

## 8-5. 서버 인증: 체인 전달과 curl

7장에서는 `-untrusted inter.crt`로 중간 인증서를 손으로 줬다. TLS에서는 서버가 Certificate 메시지에 중간 인증서를 실어 보낸다. `-showcerts`로 서버가 보낸 인증서 목록을 본다.

```bash
docker compose -p ns08 exec client bash -c "openssl s_client -connect 10.77.8.2:443 -servername www.lab.test -CAfile /pki/root.crt -showcerts </dev/null 2>/dev/null \
  | grep -E '^ *[0-9] s:|^ *i:'"
```

```lab
 0 s:CN = www.lab.test
   i:CN = NetSec Lab Intermediate CA
 1 s:CN = NetSec Lab Intermediate CA
   i:CN = NetSec Lab Root CA
```

`s:`는 주체, `i:`는 발급자다. 서버는 0번(자기 인증서)과 1번(중간 CA)을 보냈고 루트는 보내지 않았다. 루트는 클라이언트가 이미 믿고 있어야 하는 신뢰 앵커이기 때문이다. 이 클라이언트에서는 `-CAfile /pki/root.crt`가 그 역할을 한다.

웹 클라이언트인 curl로도 접속한다. 실험망에는 `www.lab.test`를 풀어 줄 DNS가 없으므로 `--resolve`로 이름과 주소를 직접 짝짓는다. curl 매뉴얼에 따르면 `--cacert`는 검증에 쓸 CA 인증서 파일이다.

```bash
docker compose -p ns08 exec client curl -sS --cacert /pki/root.crt --resolve www.lab.test:443:10.77.8.2 https://www.lab.test/
docker compose -p ns08 exec client bash -c "curl -sS -v --cacert /pki/root.crt --resolve www.lab.test:443:10.77.8.2 https://www.lab.test/ 2>&1 \
  | grep -E 'SSL connection|subjectAltName|SSL certificate verify'"
```

```lab
hello over https
* SSL connection using TLSv1.3 / TLS_AES_256_GCM_SHA384 / X25519 / id-ecPublicKey
*  subjectAltName: host "www.lab.test" matched cert's "www.lab.test"
*  SSL certificate verify ok.
```

nginx의 `$scheme`이 `https`로 바뀌었다. curl은 주소창의 이름 `www.lab.test`를 SAN과 비교했다. 7-7절의 이름 검사가 TLS 클라이언트 안에서 자동으로 일어난 것이다.

Python의 `ssl` 모듈도 같은 검사를 기본으로 켠다. Python 문서는 `create_default_context()`가 서버 인증용(`SERVER_AUTH`)일 때 `verify_mode`를 `CERT_REQUIRED`로 두고, 그 바탕인 `PROTOCOL_TLS_CLIENT`가 이름 검사(`check_hostname`)를 기본으로 켠다고 적는다.

```python
import ssl

ctx = ssl.create_default_context()
print(ctx.verify_mode.name, ctx.check_hostname)
```

```output
CERT_REQUIRED True
```

```python
print(ssl.OPENSSL_VERSION)
```

```pc
OpenSSL 3.5.10 1 Dec 2026
```

두 번째 출력은 Python이 링크한 OpenSSL 버전이라 컴퓨터마다 다르다. 실험실 이미지의 openssl 명령은 3.0.13이고, 이 원고를 검사한 Python은 다른 OpenSSL을 쓴다. 로컬 TLS 서버와 클라이언트를 `ssl`로 직접 띄우는 연습은 실습 노트북에서 한다.

::quiz{id="ch08-i05"}

## 8-6. 검증이 실패하는 세 경우

7-7절의 실패를 TLS 연결로 다시 만든다. 첫째는 CA를 주지 않은 경우, 둘째는 인증서에 없는 이름으로 접속한 경우, 셋째는 이름 대신 IP 주소로 접속한 경우다.

```bash
docker compose -p ns08 exec client bash -c 'curl -sS --resolve www.lab.test:443:10.77.8.2 https://www.lab.test/ 2>&1 | head -1
curl -sS --cacert /pki/root.crt --resolve evil.lab.test:443:10.77.8.2 https://evil.lab.test/ 2>&1 | head -1
curl -sS --cacert /pki/root.crt https://10.77.8.2/ 2>&1 | head -1'
```

```lab
curl: (60) SSL certificate problem: unable to get local issuer certificate
curl: (60) SSL: no alternative certificate subject name matches target host name 'evil.lab.test'
curl: (60) SSL: no alternative certificate subject name matches target host name '10.77.8.2'
```

세 경우 모두 curl 종료 코드 60(인증서 검증 실패)이고, 본문(`hello over https`)은 오지 않았다. 첫째는 Ubuntu 기본 신뢰 저장소에 실험용 루트가 없어서 7장의 오류 20과 같다. 둘째와 셋째는 이름 불일치로 7장의 오류 62와 같다. 셋째에서 보듯 IP 주소로 접속하면 인증서의 SAN에 그 IP가 없는 한 실패한다. 각 줄의 `head -1`은 curl이 덧붙이는 안내문을 줄였다.

만료는 s_client의 `-attime`으로 시각을 40일 뒤로 옮겨 확인한다.

```bash
docker compose -p ns08 exec client bash -c 'LATER=$(( $(date +%s) + 40*86400 ))
openssl s_client -connect 10.77.8.2:443 -servername www.lab.test -CAfile /pki/root.crt \
  -verify_return_error -attime $LATER -brief </dev/null 2>&1 | head -2'
```

```lab
depth=0 CN = www.lab.test
verify error:num=10:certificate has expired
```

| 증상 | 7장의 오류 | 원인 |
|---|---|---|
| `curl: (60) SSL certificate problem: unable to get local issuer certificate` | 20 | 클라이언트가 체인 끝의 루트를 믿지 않는다 |
| `curl: (60) SSL: no alternative certificate subject name matches target host name` | 62 | 접속한 이름(또는 IP)이 SAN에 없다 |
| `verify error:num=10:certificate has expired` | 10 | 검증 시각이 notAfter를 지났다 |

실패는 TLS가 제 할 일을 한 결과다. 고칠 곳은 연결을 받아들이게 하는 옵션이 아니라 인증서나 클라이언트의 신뢰 설정이다.

::quiz{id="ch08-i06"}

## 8-7. 검증을 끄면 무엇을 잃나

오류가 귀찮아 검증을 끄는 경우가 많다. curl 매뉴얼은 `-k`(`--insecure`)가 연결 전의 검증 단계를 건너뛴다고 적는다.

```bash
docker compose -p ns08 exec client bash -c 'curl -sS -k --resolve www.lab.test:443:10.77.8.2 https://www.lab.test/'
```

```lab
hello over https
```

CA를 주지 않았는데도 본문이 왔다. 연결은 여전히 암호화되어 있다. 그러면 무엇을 잃은 걸까? 7-5절에서 맬러리는 자기 공개 키를 앨리스의 것처럼 내밀었다. 검증을 끈 클라이언트에게는 맬러리가 아무 이름으로나 자체 서명 인증서를 만들어 내밀어도 통과한다. 그러면 클라이언트는 **맬러리와** 암호화된 통로를 만들고 비밀번호를 보낸다. 암호화는 "선 위의 관찰자"를 막지만, 통로의 반대편이 누구인지는 인증이 정한다. 경로 위에 서서 양쪽과 따로 통로를 맺는 공격은 중간자 공격(→14장)에서 실험한다.

막는 방법은 단순하다. 검증을 끄지 않는다. 실험망처럼 사설 CA를 쓰는 곳에서는 `-k` 대신 `--cacert`로 **그 CA만** 믿게 한다. 그러면 8-6절의 첫째 실패가 사라지고 이름과 기간 검사는 그대로 남는다.

::quiz{id="ch08-i07"}

## 8-8. 캡처로 확인: 숨는 것과 보이는 것

서버 네임스페이스를 공유한 `cap`에서 80번과 443번을 캡처하는 동안, 클라이언트가 같은 로그인 요청을 HTTP와 HTTPS로 한 번씩 보낸다.

```bash
docker compose -p ns08 exec -d cap tcpdump -i eth0 -n -U -w /cap/web.pcap tcp port 80 or tcp port 443
docker compose -p ns08 exec client bash -c 'curl -sS -d "user=kim&password=hunter2" http://10.77.8.2/login
curl -sS --cacert /pki/root.crt --resolve www.lab.test:443:10.77.8.2 -d "user=kim&password=hunter2" https://www.lab.test/login'
docker compose -p ns08 exec cap pkill -INT tcpdump
docker compose -p ns08 exec cap bash -c 'for port in 80 443; do
  echo "$port 비밀번호 $(tcpdump -r /cap/web.pcap -A tcp port $port 2>/dev/null | grep -c hunter2)회, 서버 이름 $(tcpdump -r /cap/web.pcap -A tcp port $port 2>/dev/null | grep -c www.lab.test)회"
done'
```

```lab
hello over http
hello over https
80 비밀번호 1회, 서버 이름 0회
443 비밀번호 0회, 서버 이름 1회
```

처음 두 줄은 두 curl의 응답이다. `-U`는 패킷을 받는 대로 파일에 쓰게 하고, `pkill -INT`로 캡처를 끝낸다. `-A`는 패킷 내용을 글자로 찍는다. HTTP(80)에서는 비밀번호가 한 번 보였다. HTTPS(443)에서는 비밀번호가 보이지 않는다. 대신 서버 이름 `www.lab.test`가 한 번 보였다. 서버 인증서는 암호화되어 가므로, 이 한 번은 ClientHello의 SNI다. 클라이언트가 어느 이름의 인증서를 원하는지 서버에 알리려고 평문으로 보낸 것이다. HTTP 쪽 0회는 이름 대신 IP 주소로 접속해 `Host` 머리에 IP가 들어갔기 때문이다.

정리하면 TLS가 숨기지 않는 것도 있다.

| 경로 위 관찰자가 보는 것 | 이유 |
|---|---|
| 양쪽 IP 주소와 포트 | IP·TCP 헤더는 TLS 아래 계층이다(2·3장) |
| SNI의 서버 이름 | ClientHello는 평문이다 |
| 연결 시각과 주고받은 양 | 패킷의 크기와 시각은 숨겨지지 않는다 |
| (숨는 것) URL 경로, 머리, 쿠키, 본문 | 모두 애플리케이션 키로 암호화된다 |

5장의 말로 하면 TLS는 본문의 기밀성과 무결성을 지키지만, "누가 어느 서버와 언제 통신했나"까지 숨기지는 않는다.

::quiz{id="ch08-i08"}

## 8-9. 실험 정리

```bash
docker compose -p ns08 down -v
docker ps -a --filter name=ns08
docker volume ls --filter name=ns08
```

`-v`가 이름 붙은 볼륨 `pki`와 `cap`까지 지우므로 개인 키와 캡처 파일이 함께 사라진다. 볼륨 목록에 `ns08_`로 시작하는 줄이 없으면 다 지운 것이다.

::quiz{id="ch08-i09"}

## 8-10. 자주 나는 문제

| 증상(실제 문구) | 원인 | 해결 |
|---|---|---|
| nginx가 바로 꺼지고 `docker compose -p ns08 logs web`에 인증서 파일을 열 수 없다는 오류가 있다 | 인증서를 만들기 전에 web을 띄웠다 | `up -d client`, `mkcert.sh`, `up -d` 순서로 다시 띄운다 |
| `curl: (60) SSL certificate problem: unable to get local issuer certificate` | `--cacert`를 빼먹었거나 다른 루트를 줬다 | `--cacert /pki/root.crt`를 준다. `-k`로 덮지 않는다 |
| `curl: (60) SSL: no alternative certificate subject name matches target host name '10.77.8.2'` | IP 주소로 접속했다 | `--resolve www.lab.test:443:10.77.8.2`와 이름으로 접속한다 |
| `curl: (6) Could not resolve host: www.lab.test` | 실험망에 이 이름의 DNS가 없다 | `--resolve`를 붙인다 |
| 캡처 횟수가 0, 0으로 나온다 | tcpdump가 시작되기 전에 요청을 보냈거나, `cap`이 아닌 다른 컨테이너에서 캡처했다 | `exec -d cap tcpdump` 뒤 1~2초 기다렸다가 요청한다 |

## 8-11. 공식 문서와 참고 자료

- RFC 9846, The Transport Layer Security (TLS) Protocol Version 1.3: <https://www.rfc-editor.org/rfc/rfc9846>
- RFC 8446, The Transport Layer Security (TLS) Protocol Version 1.3(RFC 9846으로 대체됨): <https://www.rfc-editor.org/rfc/rfc8446>
- RFC 9525, Service Identity in TLS: <https://www.rfc-editor.org/rfc/rfc9525>
- IANA, Transport Layer Security (TLS) Parameters(암호 모음 번호): <https://www.iana.org/assignments/tls-parameters/tls-parameters.xhtml>
- nginx, Module ngx_http_ssl_module: <https://nginx.org/en/docs/http/ngx_http_ssl_module.html>
- openssl-s_client(1), Ubuntu 24.04 매뉴얼(OpenSSL 3.0): <https://manpages.ubuntu.com/manpages/noble/man1/openssl-s_client.1ssl.html>
- curl(1), Ubuntu 24.04 매뉴얼: <https://manpages.ubuntu.com/manpages/noble/man1/curl.1.html>
- Python 3.12, ssl: <https://docs.python.org/3.12/library/ssl.html>
