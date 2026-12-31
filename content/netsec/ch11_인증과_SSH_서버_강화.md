---
title: 인증과 SSH 서버 강화
description: 비밀번호를 솔트와 느린 해시(scrypt)로 저장하고 검증한 뒤, 다요소 인증이 막는 것과 못 막는 것을 구별하고, 실험망의 sshd 로그에서 실패한 로그인을 세어 반복 실패를 찾고, 비밀번호 로그인과 root 로그인을 끈 설정을 sshd -T와 로그로 확인한다.
chapter: 11
order: 11
minutes:
  read: 50
  practice: 50
prerequisites: [0, 5, 6, 7, 10]
objectives:
  - text: "인증 요소 세 종류를 구별하고, 다요소 인증이 막는 공격과 피싱처럼 막지 못하는 공격을 설명한다"
    check: quiz
  - text: "솔트와 느린 해시(scrypt)로 비밀번호를 저장·검증하고, 평문이나 빠른 해시로 저장하면 무엇이 위험한지 설명한다"
    check: quiz
  - text: "sshd 로그에서 실패한 로그인을 출발지별로 세어 반복 실패를 찾고, 설정에 따라 로그 문구가 바뀌는 것을 고려한다"
    check: quiz
  - text: "키 인증의 파일 권한을 맞추고, 비밀번호 로그인과 root 로그인을 끈 설정을 sshd -T와 로그로 확인한다"
    check: quiz
  - text: "실습 노트북 11을 끝낸다"
    check: notebook
---

어느 날 서비스의 사용자 표가 통째로 새어 나갔다. 표에는 아이디와 비밀번호 칸이 있다. 같은 주에 관리용 SSH 서버의 로그에는 처음 보는 주소에서 `root`, `admin`, `test`로 로그인에 실패한 줄이 쌓였다. **비밀번호 칸에 무엇을 적어 두었어야 새어 나가도 덜 위험했을까? 그리고 SSH 로그의 실패 줄은 몇 번째부터 공격으로 봐야 할까?** 이 장은 두 질문에 차례로 답한다. 먼저 Python으로 비밀번호를 저장하는 방법 셋을 비교하고, 그다음 실험망에 SSH 서버를 띄워 손으로 몇 번 로그인에 실패해 본 뒤 그 흔적을 로그에서 센다. 마지막으로 비밀번호 로그인을 끄고 같은 시도가 어떻게 달라지는지 본다. [5장](/netsec/ch05/)에서 미뤄 둔 인증을 여기서 정의하고, [6장](/netsec/ch06/)의 해시와 `hmac.compare_digest`, [7장](/netsec/ch07/)의 개인 키와 서명, [10장](/netsec/ch10/)의 노출 점검을 그대로 쓴다. ssh 클라이언트로 키 로그인하는 법은 [터미널과 Git 13장](/terminal-git/ch13/)에서, `~/.ssh`의 권한은 [Linux 2장](/linux/ch02/) 2-8절에서 배웠다. 로그를 세는 `sort`, `uniq`, `awk`는 [Linux 4장](/linux/ch04/)의 것이다. 읽기 50분, 실습 50분을 잡는다.

![가입 때 비밀번호와 16바이트 솔트를 scrypt에 넣어 매개변수·솔트·결과를 한 줄로 저장하고, 로그인 때 저장한 줄의 매개변수와 솔트로 입력한 비밀번호를 다시 계산해 compare_digest로 비교하는 흐름. 같으면 허락, 다르면 거절하고 로그에 남긴다](/figures/netsec/ch11_password_verify.svg)

**그림 설명.** 위쪽은 가입 때의 저장 흐름이다. 사용자가 고른 비밀번호와 `os.urandom(16)`으로 만든 솔트 16바이트를 scrypt(`n=2**17`, `r=8`, `p=1`)에 넣는다. 매개변수, 솔트, 결과를 이어 붙인 한 줄만 저장하고 비밀번호 자체는 저장하지 않는다(11-3·11-4절). 아래쪽은 로그인 때의 검증 흐름이다. 초록 점선처럼 저장한 줄에서 매개변수와 솔트를 꺼내, 입력한 비밀번호로 scrypt를 다시 계산한다. 그 결과를 저장한 결과와 `hmac.compare_digest`로 비교해 같으면 허락하고 다르면 거절한다(11-4절). 거절은 로그에 한 줄 남는다. 그 줄을 출발지별로 세는 것이 11-8절의 탐지이고, 비밀번호 로그인을 끄고 키로 바꾸는 것이 11-10절의 방어다.

## 11-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 인증 요소와 다요소 인증 | 예로 든 로그인 방식마다 쓰인 인증 요소를 고르고, 다요소 인증인지와 피싱에 버티는지를 말한다 |
| 비밀번호 저장 | 평문, 해시, 솔트와 해시의 차이를 출력으로 보이고, `hashlib.scrypt`로 저장한 줄을 만들어 맞는 비밀번호와 틀린 비밀번호를 검증한다 |
| 반복 실패 탐지 | `docker logs`로 읽은 sshd 로그에서 실패 줄을 출발지별로 세고, 비밀번호 로그인을 끈 뒤에는 무엇을 세야 하는지 고른다 |
| sshd 강화 | 키 인증이 되는 권한(700, 600)을 맞추고, 강화 설정을 넣은 뒤 `sshd -T`와 로그로 비밀번호 로그인과 root 로그인이 막힌 것을 확인한다 |
| 실습 노트북 11 | [문제 노트북](/notebooks/netsec/문제/ch11_인증과_SSH_서버_강화.ipynb)의 점검 셀이 모두 통과한다. 막히면 [해설 노트북](/notebooks/netsec/해설/ch11_인증과_SSH_서버_강화.ipynb)을 본다 |

## 11-2. 인증과 인증 요소

**인증**(authentication)은 상대가 자기가 주장하는 그 사람(계정)이 맞는지 확인하는 일이다. NIST SP 800-63B는 인증을 요청자가 계정에 묶인 인증 수단을 가지고 다룰 수 있음을 증명하는 과정으로 정의한다. 5장에서 구별해 둔 인가(→13장)는 인증을 통과한 사람이 무엇을 해도 되는지 정하는 일이다. 이 장은 인증만 다룬다.

무엇으로 증명할까? 같은 문서는 **인증 요소**(authentication factor)를 세 종류로 나눈다.

| 인증 요소 | 예 |
|---|---|
| 아는 것(something you know) | 비밀번호 |
| 가진 것(something you have) | 일회용 코드를 만드는 기기나 앱, 개인 키가 든 보안 키 |
| 나 자신(something you are) | 지문, 얼굴 같은 생체 정보 |

요소마다 남의 손에 넘어가는 길이 다르다. 아는 것은 엿보이기만 해도 남이 쓸 수 있다. 4장의 평문 캡처에 비밀번호가 그대로 보였던 것이 그 예다. 가진 것은 그 물건이나 키 파일을 손에 넣어야 쓸 수 있다. 같은 문서는 생체 정보를 다요소 인증의 일부로만 쓰고, 가진 것과 함께 써야 한다고 정한다.

SSH의 키 로그인은 어디에 들까? 터미널과 Git 13장에서 개인 키는 내 컴퓨터를 떠나지 않는다고 했다. 서버는 그 키를 가졌는지 확인한다. RFC 4252는 공개 키 방식에서 개인 키를 가지고 있다는 사실이 곧 인증이라고 적는다. 그래서 키 로그인은 가진 것에 든다. 개인 키에 암호 문구를 걸면, 키 파일을 쓰려면 아는 것도 있어야 한다.

::quiz{id="ch11-i01"}

## 11-3. 비밀번호를 무엇으로 저장하나

비밀번호 로그인을 받는 서버는 사용자마다 무엇인가를 저장해 두고, 입력이 그것과 맞는지 본다. 그 표가 새어 나간다고 가정하자. **예측해 보자.** 비밀번호를 그대로 저장한 표, SHA-256 다이제스트를 저장한 표에서 공격자는 각각 무엇을 알아낼까?

평문으로 저장한 표는 읽는 순간 모든 비밀번호가 드러난다. 6장의 해시는 어떨까? 해시 함수는 역상 저항성이 있어 다이제스트에서 입력을 되돌려 구하기 어렵다. 사용자 셋의 다이제스트를 만들어 본다. 두 사람이 우연히 같은 비밀번호를 골랐다.

```python
import hashlib

users = {"kim": "sunny-day-42", "lee": "sunny-day-42", "park": "blue-river-7"}
for name, pw in users.items():
    print(name, hashlib.sha256(pw.encode()).hexdigest()[:16])
```

```output
kim 8dc3d727c79f6f1e
lee 8dc3d727c79f6f1e
park f3106d9bd7debc40
```

출력을 줄이려고 다이제스트의 앞 16자리만 찍었다. kim과 lee의 값이 같다. 표만 봐도 두 사람의 비밀번호가 같다는 것이 드러난다. 더 큰 문제도 있다. 해시는 누가 계산해도 같은 입력에 같은 값을 낸다. 공격자는 흔한 비밀번호의 다이제스트를 미리 계산해 둔 표를 만들어, 새어 나간 값을 찾아보기만 하면 된다.

그래서 사용자마다 다른 값을 비밀번호에 붙여 해시한다. 이 값을 **솔트**(salt)라 한다. NIST 용어집은 솔트를 계산 결과를 공격자가 다시 쓰지 못하게 하려고 넣는 비밀이 아닌 값으로 정의한다. 솔트는 저장한 줄에 함께 적어 둔다. 아래에서는 출력을 고정하려고 솔트를 손으로 정했다. 실제로는 사용자마다 무작위로 만든다(11-4절).

```python
salts = {"kim": bytes.fromhex("a1" * 16), "lee": bytes.fromhex("b2" * 16), "park": bytes.fromhex("c3" * 16)}
for name, pw in users.items():
    print(name, salts[name].hex()[:8], hashlib.sha256(salts[name] + pw.encode()).hexdigest()[:16])
```

```output
kim a1a1a1a1 294c59c30bef528c
lee b2b2b2b2 13cd646af58da42a
park c3c3c3c3 6bce6014250c136a
```

kim과 lee의 값이 이제 다르다. 미리 계산한 표도 쓸모가 없어진다. 솔트마다 표를 새로 만들어야 하기 때문이다. OWASP 비밀번호 저장 지침도 솔트가 사용자마다 다르므로 공격자는 해시를 하나씩 풀어야 하고, 미리 계산한 표를 쓰는 공격도 막는다고 설명한다.

그런데 남은 길이 하나 있다. 사용자 한 명의 솔트와 값을 들고, 후보 비밀번호를 하나씩 넣어 계산해 보는 것이다. 가능한 값을 차례로 모두 넣어 보는 공격을 **무차별 대입**(brute-force attack)이라 한다. 이 공격의 속도는 해시 한 번에 드는 시간이 정한다. SHA-256은 빠르게 만든 함수다. 작성 환경에서 재 보았다.

```python
import time

t = time.perf_counter()
for i in range(100_000):
    hashlib.sha256(b"try-%d" % i).digest()
print(f"SHA-256 10만 번: {time.perf_counter() - t:.3f}초")
```

```sample
SHA-256 10만 번: 0.047초
```

작성 환경에서 0.05초쯤 걸렸다. 이 환경에서는 1초에 200만 번쯤 시도할 수 있다는 뜻이다. Python hashlib 문서는 `sha1(password)` 같은 단순한 방법이 무차별 대입에 버티지 못한다고 적는다. 같은 문서의 BLAKE2 절(Randomized hashing 예)은 SHA-256 같은 범용 해시로 솔트를 붙여 해시하는 것도 비밀번호 해시에 알맞지 않다고 경고한다. 솔트는 표를 막고, 무차별 대입을 늦추는 일은 다음 절의 느린 해시가 맡는다.

::quiz{id="ch11-i02"}

::quiz{id="ch11-i03"}

## 11-4. 느린 해시: scrypt로 저장하고 검증하기

Python hashlib 문서는 좋은 비밀번호 해시 함수가 조절할 수 있고, 느리고, 솔트를 넣어야 한다고 적는다. 이 일을 하도록 만든 것이 **키 유도 함수**(key derivation function)다. 비밀번호에서 정해진 길이의 값을 만들어 내되, 일부러 비용을 들인다. 표준 라이브러리에는 `hashlib.pbkdf2_hmac`과 `hashlib.scrypt`가 있다. 이 장은 scrypt를 쓴다. RFC 7914는 scrypt가 메모리를 많이 쓰게 만든 함수라서, 전용 하드웨어로 병렬 대입하는 공격자의 이점을 줄인다고 설명한다.

먼저 RFC 7914의 시험 벡터로 이 환경의 `hashlib.scrypt`가 표준대로 계산하는지 확인한다. 시험 벡터는 같은 입력이면 누구의 구현이든 같은 결과가 나와야 하는 값이다.

```python
dk = hashlib.scrypt(b"password", salt=b"NaCl", n=1024, r=8, p=16, dklen=64)
print(dk.hex()[:32])
print(dk.hex() == "fdbabe1c9d3472007856e7190d01e9fe7c6ad7cbc8237830e77376634b3731622eaf30d92e22a3886ff109279d9830dac727afb94a83ee6d8360cbdfa2cc0640")
```

```output
fdbabe1c9d3472007856e7190d01e9fe
True
```

`n`은 CPU와 메모리 비용, `r`은 블록 크기, `p`는 병렬 정도다. 이렇게 계산 비용을 정하는 값을 OWASP 지침은 **작업 계수**(work factor)라고 부른다. 같은 지침은 scrypt의 최소 설정으로 `N=2**17`(128 MiB), `r=8`, `p=1`을 든다. 그대로 넣어 보자.

```python
try:
    hashlib.scrypt(b"sunny-day-42", salt=bytes(16), n=2**17, r=8, p=1)
except ValueError as e:
    print(type(e).__name__)
    print(e)
```

```pc
ValueError
[digital envelope routines] memory limit exceeded
```

메모리 한도에 걸렸다. hashlib 문서에 따르면 `maxmem`이 메모리를 제한하고, OpenSSL 1.1.0의 기본값은 32 MiB다. 128 MiB가 필요한 설정이므로 한도를 올려야 한다. 작성 환경에서는 `maxmem`을 정확히 128 MiB(`2**27`)로 주어도 같은 오류가 났고, 그보다 조금 넉넉하게 주자 계산이 됐다. 이 장은 `2**28`(256 MiB)로 둔다. 오류 문구는 OpenSSL 판마다 다를 수 있다.

이제 그림의 두 흐름을 함수로 만든다. 저장하는 한 줄에는 알고리즘 이름, 작업 계수, 솔트, 결과를 `$`로 이어 적는다. 작업 계수를 함께 적어 두어야 나중에 계수를 올려도 옛 줄을 검증할 수 있다. 솔트는 hashlib 문서가 권하는 대로 `os.urandom`으로 16바이트를 만든다.

```python
import hmac, os

N_LOG2, R, P = 17, 8, 1        # OWASP 최소 설정: N=2**17(128 MiB), r=8, p=1
MAXMEM = 2**28                 # 기본 한도(32 MiB)로는 모자라 256 MiB로 올린다

def hash_password(password, salt=None):
    if salt is None:
        salt = os.urandom(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=2**N_LOG2, r=R, p=P, maxmem=MAXMEM, dklen=32)
    return f"scrypt${N_LOG2}${R}${P}${salt.hex()}${dk.hex()}"

def verify_password(password, record):
    alg, n_log2, r, p, salt_hex, dk_hex = record.split("$")
    dk = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**int(n_log2),
                        r=int(r), p=int(p), maxmem=MAXMEM, dklen=len(dk_hex) // 2)
    return hmac.compare_digest(dk, bytes.fromhex(dk_hex))

fixed = hash_password("sunny-day-42", salt=bytes(16))
print(fixed[:16], "…", fixed[-16:])
rec_kim = hash_password("sunny-day-42")
rec_lee = hash_password("sunny-day-42")
print("kim과 lee의 줄이 같은가:", rec_kim == rec_lee)
print("맞는 비밀번호:", verify_password("sunny-day-42", rec_kim))
print("틀린 비밀번호:", verify_password("sunny-day-43", rec_kim))
```

```output
scrypt$17$8$1$00 … 4afa114e3d920598
kim과 lee의 줄이 같은가: False
맞는 비밀번호: True
틀린 비밀번호: False
```

첫 줄은 솔트를 0으로 고정한 결과라 매번 같다. 둘째 줄부터는 솔트가 무작위다. 같은 비밀번호인데도 kim과 lee의 줄이 다르다. 검증은 저장한 줄에서 매개변수와 솔트를 꺼내 똑같이 다시 계산하고, 6장처럼 `==` 대신 `hmac.compare_digest`로 비교한다. 비밀번호는 어디에도 저장하지 않았다.

느려진 만큼을 재 본다.

```python
t = time.perf_counter()
hash_password("sunny-day-42")
print(f"scrypt(n=2**17) 한 번: {time.perf_counter() - t:.2f}초")
```

```sample
scrypt(n=2**17) 한 번: 0.42초
```

작성 환경에서 한 번에 0.4초쯤 걸렸다. 11-3절의 SHA-256이라면 같은 시간에 90만 번쯤 계산한다. 후보 하나를 시험하는 비용이 그만큼 커진다. 사용자는 로그인할 때 한 번만 기다리지만, 공격자는 후보마다 기다려야 한다. OWASP 지침은 해시 계산이 대체로 1초보다 짧아야 한다고 하고, 계수가 너무 높으면 로그인 요청만으로 CPU를 소진시키는 서비스 거부(→15장)가 가능하다고 경고한다. 계수를 올릴 때는 사용자가 다음에 로그인할 때 새 계수로 다시 해시해 저장하는 방법이 가장 흔하다고 같은 지침은 적는다. 그 순간에만 서버가 비밀번호를 알기 때문이다.

NIST SP 800-63B도 같은 방향이다. 비밀번호는 솔트를 넣어 알맞은 비밀번호 해시 방식으로 저장해야 하고, 솔트는 32비트 이상이어야 하며, 비용 계수는 검증 성능을 해치지 않는 선에서 되도록 높게 고르라고 한다. OWASP 지침은 Argon2id를 첫째로, 그것을 쓸 수 없을 때 scrypt를 권한다. Argon2id는 표준 라이브러리에 없어서 이 장에서는 다루지 않는다.

::quiz{id="ch11-i04"}

::quiz{id="ch11-i05"}

## 11-5. 다요소 인증: 비밀번호가 새어도

느린 해시는 새어 나간 표를 풀기 어렵게 만들 뿐이다. 사용자가 다른 사이트와 같은 비밀번호를 쓰다가 그 사이트에서 새면 소용이 없다. OWASP는 다른 사이트에서 새어 나간 아이디와 비밀번호 쌍을 그대로 넣어 보는 공격을 **크리덴셜 스터핑**(credential stuffing)이라 부른다. 같은 문서는 흔한 약한 비밀번호 하나를 많은 계정에 넣어 보는 패스워드 스프레이(password spraying)도 함께 든다. 11-7절의 실험에서 한 출발지가 같은 비밀번호 하나를 여러 계정에 한 번씩 넣어 보는 모습이 이것이다.

**다요소 인증**(multi-factor authentication)은 서로 다른 종류의 인증 요소를 둘 이상 요구하는 인증이다(NIST 용어집). 비밀번호가 새어도 공격자에게 휴대폰의 일회용 코드나 보안 키가 없으면 들어오지 못한다. OWASP 다요소 인증 지침은 이것이 비밀번호와 관련된 공격 대부분에 대한 가장 좋은 방어라고 적고, 무차별 대입, 크리덴셜 스터핑, 패스워드 스프레이를 예로 든다. 같은 지침은 같은 종류의 요소를 여럿 요구하는 것은 다요소 인증이 아니라고 적는다. OWASP 지침은 보안 질문을 아는 것에 넣는다. 비밀번호 다음에 보안 질문을 하나 더 묻는 것은 아는 것 둘이다.

다요소 인증도 모든 것을 막지는 못한다. 가짜 로그인 페이지가 사용자에게서 비밀번호와 일회용 코드를 받아, 코드가 끝나기 전에 진짜 서비스에 그대로 넣는 경우다. NIST SP 800-63B는 사람이 출력을 옮겨 적는 방식(일회용 코드, 다른 경로로 받은 코드)은 그 출력이 지금 인증하는 세션에 묶이지 않으므로 피싱에 저항하지 않는다고 정한다. 가짜 검증자에게 인증 비밀이 넘어가는 것을 사용자의 주의에 기대지 않고 막는 성질을 **피싱 저항성**(phishing resistance)이라 한다. 같은 문서는 이를 이루는 방법으로 채널 묶기와 검증자 이름 묶기를 인정하고, 예로 클라이언트 인증서를 쓰는 TLS와 WebAuthn을 든다. **WebAuthn**(Web Authentication)은 W3C 표준으로, 웹 애플리케이션이 공개 키 기반 자격 증명을 만들고 써서 사용자를 인증하게 하는 API를 정한다. 같은 표준은 로그인을 요청한 쪽의 출처(→13장)가 서명되는 값에 들어간다고 적는다. 7장의 전자 서명으로 로그인하되, 서명을 요청한 사이트에 묶는 셈이다. 클라이언트 인증서를 쓰는 TLS는 상호 TLS(→18장)에서 다시 본다.

SSH의 두 방식을 이 눈으로 비교한다. RFC 4252에 따르면 비밀번호 방식은 패킷 안에 비밀번호를 평문으로 싣고, 그 패킷 전체를 전송 계층이 암호화한다. 그러니 접속한 서버는 비밀번호 자체를 받는다. [터미널과 Git 13장](/terminal-git/ch13/)에서 지문을 확인하지 않고 가짜 서버에 접속하면 그 서버에 비밀번호를 입력하게 된다고 한 이유다. 공개 키 방식에서 클라이언트가 보내는 것은 세션 식별자를 포함한 데이터에 개인 키로 만든 서명이다. 개인 키는 보내지 않는다.

| 로그인 방식 | 요소 | 다요소인가 | 피싱에 버티나 |
|---|---|---|---|
| 비밀번호만 | 아는 것 | 아니다 | 아니다 |
| 비밀번호 + 보안 질문 | 아는 것 둘 | 아니다 | 아니다 |
| 비밀번호 + 앱의 일회용 코드 | 아는 것, 가진 것 | 그렇다 | 아니다(코드를 옮겨 적는다) |
| WebAuthn 보안 키 + PIN | 가진 것, 아는 것 | 그렇다 | 그렇다(검증자 이름 묶기) |

::quiz{id="ch11-i06"}

## 11-6. 실험망의 SSH 서버

이제 서버 쪽으로 간다. 실험망에 SSH 서버 `server`(`10.77.11.2`)와, 로그인을 시도할 컨테이너 둘을 띄운다. `client`(`10.77.11.3`)는 정상 사용자, `intruder`(`10.77.11.4`)는 계정을 짐작해 보는 쪽이다. 작업 폴더 `~/netsec-lab/ch11`에 네 파일을 저장한다. 첫째는 compose.yaml이다.

```compose
services:
  server:
    image: netsec-lab:1
    hostname: server
    command: ["bash", "/lab/server.sh"]
    volumes:
      - ./server.sh:/lab/server.sh:ro
      - ./hardening.conf:/lab/hardening.conf:ro
    networks:
      lab:
        ipv4_address: 10.77.11.2
        mac_address: "02:00:0a:4d:0b:02"
  client:
    image: netsec-lab:1
    hostname: client
    volumes:
      - ./try.sh:/lab/try.sh:ro
    networks:
      lab:
        ipv4_address: 10.77.11.3
        mac_address: "02:00:0a:4d:0b:03"
  intruder:
    image: netsec-lab:1
    hostname: intruder
    volumes:
      - ./try.sh:/lab/try.sh:ro
    networks:
      lab:
        ipv4_address: 10.77.11.4
        mac_address: "02:00:0a:4d:0b:04"

networks:
  lab:
    internal: true
    ipam:
      config:
        - subnet: 10.77.11.0/28
          gateway: 10.77.11.1
```

둘째 `server.sh`는 사용자 `lab`을 만들고 sshd를 앞에서 돌린다. 비밀번호는 이 실험에서만 쓰는 값이다.

```conf
#!/bin/bash
# 실험용 SSH 서버. 사용자 lab의 비밀번호는 이 실험에서만 쓰는 값이다.
useradd -m -s /bin/bash lab
echo 'lab:lab-pass-2026' | chpasswd
mkdir -p /run/sshd && ssh-keygen -A >/dev/null
# -D: 데몬이 되지 않고 앞에서 돈다. -e: 로그를 표준 오류로 보낸다(docker logs로 읽는다). -4: IPv4 주소만 쓴다.
exec /usr/sbin/sshd -D -e -4
```

Ubuntu 매뉴얼의 sshd(8)에 따르면 `-D`를 주면 sshd가 데몬이 되지 않고, `-e`를 주면 로그를 시스템 로그 대신 표준 오류에 쓴다. 컨테이너의 표준 오류는 `docker compose logs`가 모은다. 그래서 이 실험의 sshd 로그는 `docker logs`로 읽는다. `exec`로 띄웠으므로 sshd가 컨테이너의 PID 1이다. 셋째 `try.sh`와 넷째 `hardening.conf`는 각각 11-7절과 11-10절에서 본다.

실험망을 띄운다. sshd가 뜨는 데 1~2초 걸린다. 로그를 읽는 명령은 이 장에서 계속 쓰므로 셸 함수 `sshlog`로 만들어 둔다. 출발지 포트(다섯 자리)와 키 지문은 실행마다 달라 `sed`로 `N`과 `…`으로 바꾼다. `sshd -T`는 sshd(8)에 따르면 설정 파일을 검사하고 실제로 쓰일 설정을 모두 찍은 뒤 끝난다. 그중 이 장에서 볼 키워드만 고른다.

```bash
cd ~/netsec-lab/ch11
docker compose -p ns11 up -d
sshlog() { docker compose -p ns11 logs --no-log-prefix server 2>&1 | sed -E 's/port [0-9]{5}/port N/; s/SHA256:[A-Za-z0-9+\/]+/SHA256:…/'; }
sshlog
docker compose -p ns11 exec server sshd -T | grep -E '^(passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication|permitrootlogin|maxauthtries|allowusers|strictmodes) '
```

```lab
Server listening on 0.0.0.0 port 22.
maxauthtries 6
permitrootlogin without-password
pubkeyauthentication yes
passwordauthentication yes
kbdinteractiveauthentication no
strictmodes yes
```

sshd_config(5)의 기본값과 맞춰 본다. 비밀번호 인증(`passwordauthentication`)과 공개 키 인증(`pubkeyauthentication`)은 기본으로 켜져 있다. `permitrootlogin`의 기본값은 `prohibit-password`이고, `without-password`는 그 옛 별칭이다. root는 비밀번호로는 로그인하지 못하고 키로는 할 수 있다는 뜻이다. 매뉴얼의 기본값이 yes인 `kbdinteractiveauthentication`이 no로 나온 것은 Ubuntu가 넣어 둔 `/etc/ssh/sshd_config`에 그 줄이 있기 때문이다. 작성 환경의 이미지에서 그 파일의 주석을 뺀 첫 줄은 `Include /etc/ssh/sshd_config.d/*.conf`였고, 그 아래에 `KbdInteractiveAuthentication no`가 있었다. `maxauthtries`는 연결 하나에서 허용하는 인증 시도 수다.

::quiz{id="ch11-i07"}

## 11-7. 손으로 로그인에 실패해 보기

이제 이 서버를 노리는 쪽처럼 로그인을 몇 번 틀려 본다. 대상은 이 실험망의 `server` 하나뿐이다. 자동 대입 도구나 비밀번호 목록은 쓰지 않는다. 시도는 한 번에 하나씩 손으로 한다.

손으로 하려면 `docker compose -p ns11 exec client ssh lab@server`를 치고, 처음 접속 질문에 `yes`를 친 뒤 틀린 비밀번호를 넣으면 된다. 다만 사람이 치면 실행할 때마다 똑같이 재현하기 어렵다. 그래서 이 장은 비밀번호 한 번을 대신 넣어 주는 `try.sh`를 쓴다. 터미널 대신 `SSH_ASKPASS` 프로그램에게 비밀번호를 묻게 하는 방법이다. `NumberOfPasswordPrompts=1`이라 연결 하나에 한 번만 시도한다. 비밀번호를 명령줄에 적는 것은 실험이라서 쓰는 방법이다.

```conf
#!/bin/sh
# 비밀번호 로그인을 한 번 시도한다. 사용법: sh /lab/try.sh 사용자 비밀번호
# 터미널에서 비밀번호를 손으로 치는 대신, ssh가 SSH_ASKPASS 프로그램에게 비밀번호를 묻게 한다.
printf '#!/bin/sh\necho "$TRY_PW"\n' > /tmp/askpass
chmod 700 /tmp/askpass
TRY_PW="$2" SSH_ASKPASS=/tmp/askpass SSH_ASKPASS_REQUIRE=force \
  ssh -o StrictHostKeyChecking=accept-new -o PubkeyAuthentication=no \
      -o NumberOfPasswordPrompts=1 "$1@server" id -un
```

먼저 정상 사용자가 비밀번호의 연도를 한 번 잘못 치고, 다시 맞게 친다.

```bash
docker compose -p ns11 exec client sh /lab/try.sh lab lab-pass-2025
docker compose -p ns11 exec client sh /lab/try.sh lab lab-pass-2026
```

```lab
Warning: Permanently added 'server' (ED25519) to the list of known hosts.
lab@server: Permission denied (publickey,password).
lab
```

`StrictHostKeyChecking=accept-new`가 처음 본 서버 키를 묻지 않고 `known_hosts`에 넣었다. 실험망이라서 쓴 옵션이다. 터미널과 Git 13장에서 본 것처럼 실제 서버는 지문을 확인한 뒤 받는다. 괄호 안 `publickey,password`는 서버가 받는 인증 방식 목록이다. 두 번째 시도는 로그인해 `id -un`의 결과 `lab`을 찍었다.

다음은 `intruder`다. 흔히 있을 법한 계정 이름 넷에 같은 비밀번호 `lab-guess`를 한 번씩 넣는다.

```bash
for u in root admin test lab; do docker compose -p ns11 exec intruder sh /lab/try.sh $u lab-guess; done
```

```lab
Warning: Permanently added 'server' (ED25519) to the list of known hosts.
root@server: Permission denied (publickey,password).
admin@server: Permission denied (publickey,password).
test@server: Permission denied (publickey,password).
lab@server: Permission denied (publickey,password).
```

`intruder`가 받은 답은 넷 모두 똑같다. 계정이 있는지 없는지는 이 답만으로는 알 수 없다. 서버 쪽에는 무엇이 남았을까?

::quiz{id="ch11-i08"}

## 11-8. 로그에서 반복 실패 찾기

**예측해 보자.** 지금까지 실패는 `client`에서 1번, `intruder`에서 4번이다. 서버 로그의 실패 줄은 몇 개이고, 계정이 없는 `admin`과 `test`는 어떻게 남을까?

```bash
sshlog | grep -E "Failed|Invalid|Accepted"
```

```lab
Failed password for lab from 10.77.11.3 port N ssh2
Accepted password for lab from 10.77.11.3 port N ssh2
Failed password for root from 10.77.11.4 port N ssh2
Invalid user admin from 10.77.11.4 port N
Failed password for invalid user admin from 10.77.11.4 port N ssh2
Invalid user test from 10.77.11.4 port N
Failed password for invalid user test from 10.77.11.4 port N ssh2
Failed password for lab from 10.77.11.4 port N ssh2
```

`Failed password` 줄이 실패마다 하나씩 다섯 개다. 성공은 `Accepted password`로 남았다. 없는 계정은 `Invalid user` 줄이 하나 더 붙고, 실패 줄에 `invalid user`가 들어간다. 클라이언트는 넷 모두 같은 답을 받았지만, 서버 로그에는 어느 계정이 없는지가 남는다. root 줄도 `Failed password`다. 11-6절에서 본 기본값 `prohibit-password`가 root의 비밀번호 인증을 막으므로, 이 줄만으로는 비밀번호가 틀렸는지 알 수 없다.

같은 실험에서 `try.sh` 대신 비밀번호를 세 번 물어보는 기본 설정으로 한 번 접속해 틀린 값을 세 번 넣었더니, 같은 출발지 포트의 `Failed password` 줄이 세 개 남았다. 이 줄은 연결이 아니라 시도마다 하나다.

출발지별로 센다. 이 실험의 실패 줄은 모두 `from IP port N ssh2`로 끝나므로 IP는 끝에서 넷째 칸이다. `awk`의 `$(NF-3)`가 그 칸이다.

```bash
sshlog | grep "Failed password" | awk '{print $(NF-3)}' | sort | uniq -c
```

```lab
      1 10.77.11.3
      4 10.77.11.4
```

같은 일을 Python으로 해 본다. 위 lab 출력을 그대로 넣고, 출발지마다 실패 수와 시도한 계정을 모은다.

```python
import re

LOG = """Failed password for lab from 10.77.11.3 port N ssh2
Accepted password for lab from 10.77.11.3 port N ssh2
Failed password for root from 10.77.11.4 port N ssh2
Invalid user admin from 10.77.11.4 port N
Failed password for invalid user admin from 10.77.11.4 port N ssh2
Invalid user test from 10.77.11.4 port N
Failed password for invalid user test from 10.77.11.4 port N ssh2
Failed password for lab from 10.77.11.4 port N ssh2"""

FAILED = re.compile(r"^Failed password for (?:invalid user )?(\S+) from (\S+) port ")

def failures(lines):
    by_ip = {}
    for line in lines:
        m = FAILED.match(line)
        if m:
            user, ip = m.groups()
            by_ip.setdefault(ip, []).append(user)
    return by_ip

table = failures(LOG.splitlines())
for ip, names in sorted(table.items()):
    print(ip, "실패", len(names), "계정", sorted(set(names)))
print("실패 3번 이상:", [ip for ip, names in sorted(table.items()) if len(names) >= 3])
```

```output
10.77.11.3 실패 1 계정 ['lab']
10.77.11.4 실패 4 계정 ['admin', 'lab', 'root', 'test']
실패 3번 이상: ['10.77.11.4']
```

정규식의 `(?:invalid user )?`가 없는 계정의 줄도 함께 잡는다. 이 부분을 빼면 `admin`과 `test`의 실패를 놓친다. 출발지별로 센 것도 중요하다. `intruder`는 계정마다 한 번씩만 시도했다. 계정별로 세면 어느 계정도 실패가 1번이라, 11-5절의 패스워드 스프레이 모양을 놓친다. 출발지 하나가 짧은 시간에 여러 계정을 건드렸다는 점이 신호다.

기준 3번은 이 실험을 위해 고른 값이다. `client`처럼 오타를 몇 번 낸 정상 사용자가 걸릴 수도 있다. 몇 번, 몇 분 안을 기준으로 할지와 그 기준이 잘못 잡는 경우는 오탐과 미탐(→17장)으로 따진다. 찾아낸 출발지의 연결을 줄이는 일은 연결 제한(→15장)이 맡는다. sshd의 `MaxAuthTries`는 sshd_config(5)에 따르면 연결 하나에서 허용하는 시도 수일 뿐이다. 연결을 새로 맺으면 다시 시도할 수 있으므로, 연결을 넘나드는 반복은 이렇게 로그에서 세야 보인다.

::quiz{id="ch11-i09"}

::quiz{id="ch11-i10"}

## 11-9. 키 인증과 파일 권한

탐지는 이미 일어난 시도를 볼 뿐이다. 근본 대책은 짐작할 비밀번호를 없애는 것이다. 먼저 **공개 키 인증**(public key authentication)이 되게 만든다. 터미널과 Git 13장에서 한 일을 실험망에서 한다. `client`에 키 한 쌍을 만들고, 공개 키를 서버의 `/home/lab/.ssh/authorized_keys`에 넣는다. `install -d -m 700 -o lab -g lab`은 폴더를 만들면서 권한과 소유자를 한 번에 정한다. 파이프로 이으므로 `exec`에 `-T`를 붙여 터미널을 붙이지 않는다.

```bash
docker compose -p ns11 exec client ssh-keygen -t ed25519 -N '' -q -f /root/.ssh/id_ed25519
docker compose -p ns11 exec -T client cat /root/.ssh/id_ed25519.pub | docker compose -p ns11 exec -T server sh -c 'install -d -m 700 -o lab -g lab /home/lab/.ssh && cat > /home/lab/.ssh/authorized_keys && chown lab:lab /home/lab/.ssh/authorized_keys && chmod 600 /home/lab/.ssh/authorized_keys'
docker compose -p ns11 exec server stat -c '%a %U %n' /home/lab/.ssh /home/lab/.ssh/authorized_keys
docker compose -p ns11 exec client ssh -o BatchMode=yes lab@server id -un
```

```lab
700 lab /home/lab/.ssh
600 lab /home/lab/.ssh/authorized_keys
lab
```

`-N ''`는 실험을 짧게 하려고 암호 문구를 비운 것이다. 실제 키에는 터미널과 Git 13장처럼 암호 문구를 건다. `BatchMode=yes`는 비밀번호를 묻지 말라는 옵션이다. 그래도 로그인됐으므로 키로 들어간 것이다.

**예측해 보자.** `authorized_keys`를 누구나 쓸 수 있는 666으로 바꾸면 어떻게 될까?

```bash
docker compose -p ns11 exec server chmod 666 /home/lab/.ssh/authorized_keys
docker compose -p ns11 exec client ssh -o BatchMode=yes lab@server id -un
sshlog | grep "Authentication refused"
docker compose -p ns11 exec server chmod 600 /home/lab/.ssh/authorized_keys
```

```lab
lab@server: Permission denied (publickey,password).
Authentication refused: bad ownership or modes for file /home/lab/.ssh/authorized_keys
```

같은 키인데 거절됐다. 클라이언트에는 `Permission denied`만 보이고, 까닭은 서버 로그에만 있다. sshd(8)는 이 파일이나 `~/.ssh`, 홈 디렉터리를 다른 사용자가 쓸 수 있으면 누군가 파일을 바꿔치기했을 수 있으므로 쓰지 않는다고 적는다. 이 검사를 켜는 것이 기본값 yes인 `StrictModes`다. 남이 자기 공개 키를 끼워 넣을 수 있는 파일을 믿지 않는 것이다. 마지막 줄에서 권한을 600으로 되돌렸다. Linux 2-8절에서 맞춘 700과 600이 서버 쪽에서는 이렇게 검사된다.

::quiz{id="ch11-i11"}

## 11-10. sshd 강화: 비밀번호 로그인과 root 로그인 끄기

키 로그인이 되는 것을 확인했으니 비밀번호 로그인을 끈다. 순서가 중요하다. Ubuntu 서버 문서는 sshd 설정을 잘못 고치면 다시 시작한 뒤 서버에 들어가지 못할 수 있다고 경고한다. 키 로그인을 먼저 확인하고 끄는 이유다. 넷째 파일 `hardening.conf`다.

```conf
# 11장 sshd 강화. sshd_config 맨 앞의 Include가 이 파일을 먼저 읽으므로 여기 값이 쓰인다.
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
MaxAuthTries 3
AllowUsers lab
```

`PermitRootLogin no`는 root가 어떤 방식으로도 로그인하지 못하게 한다. `AllowUsers`는 적은 이름의 사용자만 로그인을 허락한다. `MaxAuthTries 3`은 연결 하나의 시도를 3번으로 줄인다. sshd_config(5)는 특별한 말이 없으면 키워드마다 처음 얻은 값을 쓴다고 적는다. 11-6절에서 본 것처럼 Ubuntu의 `sshd_config`는 주석을 뺀 첫 줄에서 `sshd_config.d/*.conf`를 읽으므로, 그 폴더에 둔 파일의 값이 아래쪽의 값보다 먼저 정해진다. Ubuntu 서버 문서도 바꾼 설정을 `sshd_config.d/`에 따로 두기를 권한다. 작성 환경에서 `sshd_config` 맨 아래에 `PasswordAuthentication yes`를 더해 보았더니, `sshd -t`는 오류 없이 지나갔고 `sshd -T`는 no를 보였다. 뒤에 적은 값이 앞의 값을 덮어쓰지 않는다.

파일을 제자리에 복사하고, `sshd -t`로 문법을 검사한 뒤 sshd에 SIGHUP을 보낸다. sshd(8)에 따르면 sshd는 SIGHUP을 받으면 처음과 같은 이름과 옵션으로 자신을 다시 실행해 설정을 다시 읽는다. `&&`로 이었으므로 검사가 실패하면 신호를 보내지 않는다. 실제 서버라면 Ubuntu 서버 문서처럼 `sudo sshd -t`로 검사한 뒤 서비스를 다시 시작한다([Linux 6장](/linux/ch06/)).

```bash
docker compose -p ns11 exec server sh -c 'cp /lab/hardening.conf /etc/ssh/sshd_config.d/50-hardening.conf && sshd -t && kill -HUP 1'
docker compose -p ns11 exec server sshd -T | grep -E '^(passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication|permitrootlogin|maxauthtries|allowusers|strictmodes) '
```

```lab
maxauthtries 3
permitrootlogin no
pubkeyauthentication yes
passwordauthentication no
kbdinteractiveauthentication no
strictmodes yes
allowusers lab
```

설정 파일을 읽은 결과가 아니라 sshd가 실제로 쓸 값을 본 것이다. 파일을 고친 뒤에는 이렇게 `sshd -T`로 확인한다. 이제 11-7절과 같은 시도를 되풀이한다. `client`는 맞는 비밀번호를 넣는다.

```bash
docker compose -p ns11 exec client sh /lab/try.sh lab lab-pass-2026
for u in root admin lab; do docker compose -p ns11 exec intruder sh /lab/try.sh $u lab-guess; done
docker compose -p ns11 exec client ssh -o BatchMode=yes lab@server id -un
```

```lab
lab@server: Permission denied (publickey).
root@server: Permission denied (publickey).
admin@server: Permission denied (publickey).
lab@server: Permission denied (publickey).
lab
```

맞는 비밀번호도 거절됐다. 괄호 안의 목록에서 `password`가 사라졌다. 서버가 비밀번호를 아예 받지 않는다. 키를 가진 `client`의 키 로그인만 통과했다. 서버 로그는 어떻게 바뀌었을까? SIGHUP 뒤의 줄만 본다. 로그인한 세션이 끝날 때 남는 두 줄(`Received disconnect`, `Disconnected from`)은 뺐다.

```bash
sshlog | sed -n '/Received SIGHUP/,$p' | grep -vE "Received disconnect|Disconnected from"
```

```lab
Received SIGHUP; restarting.
Server listening on 0.0.0.0 port 22.
Connection closed by authenticating user lab 10.77.11.3 port N [preauth]
User root from 10.77.11.4 not allowed because not listed in AllowUsers
Connection closed by invalid user root 10.77.11.4 port N [preauth]
Invalid user admin from 10.77.11.4 port N
Connection closed by invalid user admin 10.77.11.4 port N [preauth]
Connection closed by authenticating user lab 10.77.11.4 port N [preauth]
Accepted publickey for lab from 10.77.11.3 port N ssh2: ED25519 SHA256:…
```

`Failed password` 줄이 없다. 비밀번호를 받지 않으니 비밀번호가 틀릴 일도 없다. 그 대신 인증을 마치기 전에 연결이 끊겼다는 `[preauth]` 줄이 남았다. root는 `AllowUsers`에 없어서 아예 허락되지 않은 사용자로 처리됐다. `PermitRootLogin no`와 겹치는 대책이다. 5장의 심층 방어처럼 하나가 실수로 빠져도 다른 하나가 남는다. 마지막 줄의 `Accepted publickey`는 어떤 키로 들어왔는지 지문까지 남긴다.

**예측해 보자.** 11-8절의 세기 명령을 그대로 쓰면 강화 뒤의 시도는 몇 번으로 셀까?

```bash
sshlog | sed -n '/Received SIGHUP/,$p' | grep -c "Failed password"
sshlog | sed -n '/Received SIGHUP/,$p' | grep "\[preauth\]" | awk '{print $(NF-3)}' | sort | uniq -c
```

```lab
0
      1 10.77.11.3
      3 10.77.11.4
```

`Failed password`로 세면 0이다. 시도는 그대로 있었는데 규칙이 하나도 잡지 못한다. 설정을 바꾸면 로그 문구가 바뀌고, 탐지 규칙도 함께 바꿔야 한다. `[preauth]` 줄을 세면 시도가 다시 보인다. 이 줄의 IP도 끝에서 넷째 칸이다. 다만 이제 그 시도는 비밀번호를 맞힐 길이 없다. 짐작할 비밀번호가 서버에서 사라졌기 때문이다.

설정 점검도 코드로 할 수 있다. 11-6절과 위의 `sshd -T` 출력을 넣고, 원하는 값과 다른 줄을 찾는다.

```python
BEFORE = """maxauthtries 6
permitrootlogin without-password
pubkeyauthentication yes
passwordauthentication yes
kbdinteractiveauthentication no
strictmodes yes"""
AFTER = """maxauthtries 3
permitrootlogin no
pubkeyauthentication yes
passwordauthentication no
kbdinteractiveauthentication no
strictmodes yes
allowusers lab"""
WANT = {"passwordauthentication": "no", "kbdinteractiveauthentication": "no",
        "permitrootlogin": "no", "pubkeyauthentication": "yes", "strictmodes": "yes"}

def audit(text):
    conf = dict(line.split(" ", 1) for line in text.splitlines())
    return [f"{k}: {conf.get(k, '(없음)')} → {v}" for k, v in WANT.items() if conf.get(k) != v]

print("강화 전:", audit(BEFORE))
print("강화 후:", audit(AFTER))
```

```output
강화 전: ['passwordauthentication: yes → no', 'permitrootlogin: without-password → no']
강화 후: []
```

`without-password`는 root의 비밀번호 로그인을 막지만 키 로그인은 허락하므로 `no`와 다르다. 10장에서 바깥 스캔과 안의 `ss`를 맞춰 본 것처럼, 여기서는 원하는 설정과 sshd가 실제로 쓰는 설정을 맞춰 본다.

::quiz{id="ch11-i12"}

::quiz{id="ch11-i13"}

## 11-11. 실험 정리

```bash
docker compose -p ns11 down -v
docker ps -a --filter name=ns11
docker network ls --filter name=ns11
```

위 블록의 마지막 두 명령이 머리줄만 보이면 컨테이너와 실험망이 모두 지워진 것이다. `client`에서 만든 키와 서버에 복사한 강화 설정도 컨테이너와 함께 사라진다. 작업 폴더의 `hardening.conf`는 남는다.

## 11-12. 자주 나는 문제

| 증상(실제 문구) | 원인 | 해결 |
|---|---|---|
| `ValueError: [digital envelope routines] memory limit exceeded` | `hashlib.scrypt`의 `maxmem` 기본 한도(32 MiB)보다 큰 `n`, `r`을 줬다 | `maxmem`을 필요한 양보다 넉넉하게 준다. `n=2**17`, `r=8`이면 128 MiB가 필요했고 `2**28`을 줬다(11-4절). 문구는 OpenSSL 판마다 다를 수 있다 |
| 키가 있는데 `Permission denied (publickey,password).` | `authorized_keys`나 `~/.ssh`를 남이 쓸 수 있다. 서버 로그에 `Authentication refused: bad ownership or modes`가 남는다 | 700과 600, 소유자를 맞춘다(11-9절). 까닭은 클라이언트가 아니라 서버 로그에서 찾는다 |
| 강화 뒤 맞는 비밀번호로도 `Permission denied (publickey).` | `PasswordAuthentication no`가 적용됐다 | 의도한 결과다. 키를 먼저 넣고 키 로그인을 확인한 뒤 비밀번호를 끈다 |
| `sshd -T`에 고친 값이 안 보인다 | 같은 키워드가 `sshd_config.d/`의 다른 파일이나 더 앞에서 이미 정해졌다. 처음 얻은 값이 쓰인다 | `sshd -T`로 실제 값을 보고, 앞에서 정한 파일을 찾아 고친다 |
| `sshlog`에 아무것도 안 나온다 | 함수를 정의한 터미널이 아니거나 작업 폴더가 다르다 | 11-6절의 `sshlog()` 줄을 다시 치고 `~/netsec-lab/ch11`에서 실행한다 |
| `Failed password`로 세었더니 0인데 시도는 있었다 | 비밀번호 로그인을 끈 뒤에는 실패가 `[preauth]` 줄로 남는다 | 설정을 바꾸면 세는 문구도 바꾼다(11-10절) |

## 11-13. 공식 문서와 참고 자료

- Python 3.12, hashlib(키 유도, `scrypt`, `maxmem`, 솔트 권고): <https://docs.python.org/3.12/library/hashlib.html>
- RFC 7914, The scrypt Password-Based Key Derivation Function(시험 벡터): <https://datatracker.ietf.org/doc/rfc7914/>
- OWASP Cheat Sheet Series, Password Storage(솔트, 작업 계수, scrypt 설정): <https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html>
- OWASP Cheat Sheet Series, Multifactor Authentication: <https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html>
- OWASP Cheat Sheet Series, Credential Stuffing Prevention(크리덴셜 스터핑, 패스워드 스프레이): <https://cheatsheetseries.owasp.org/cheatsheets/Credential_Stuffing_Prevention_Cheat_Sheet.html>
- W3C, Web Authentication: An API for accessing Public Key Credentials Level 3: <https://www.w3.org/TR/webauthn-3/>
- NIST SP 800-63B-4, Authenticators(비밀번호 저장, 생체 정보, 피싱 저항성): <https://pages.nist.gov/800-63-4/sp800-63b/authenticators>
- NIST SP 800-63B-4, Glossary(인증, 인증 요소, 다요소 인증, 솔트): <https://pages.nist.gov/800-63-4/sp800-63b/glossary/>
- RFC 4252, The Secure Shell (SSH) Authentication Protocol(공개 키 방식과 비밀번호 방식): <https://datatracker.ietf.org/doc/html/rfc4252>
- sshd(8), Ubuntu 24.04 매뉴얼(`-D`, `-e`, `-T`, `-t`, SIGHUP, `authorized_keys` 권한): <https://manpages.ubuntu.com/manpages/noble/man8/sshd.8.html>
- sshd_config(5), Ubuntu 24.04 매뉴얼(`PasswordAuthentication`, `PermitRootLogin`, `MaxAuthTries`, `AllowUsers`, `StrictModes`, `Include`): <https://manpages.ubuntu.com/manpages/noble/man5/sshd_config.5.html>
- Ubuntu Server 문서, OpenSSH server: <https://ubuntu.com/server/docs/how-to/security/openssh-server/>
