---
title: "암호의 기초: 해시, MAC, 대칭 암호"
description: 해시의 성질과 한계, 키가 있는 HMAC으로 변조를 찾는 법, AES의 ECB·CBC 운용 방식과 암호문 비트 뒤집기, 암호화 후 MAC과 인증 암호, 안전한 난수를 openssl과 Python으로 확인한다.
chapter: 6
order: 6
minutes:
  read: 55
  practice: 45
prerequisites: [0, 4, 5]
objectives:
  - text: "해시의 세 저항성과 고정 길이 출력을 설명하고, 해시만으로는 변조를 막지 못하는 이유를 말한다"
    check: quiz
  - text: "HMAC으로 메시지 변조를 찾고, 태그를 compare_digest로 비교한다"
    check: quiz
  - text: "ECB와 CBC의 차이와 패딩을 암호문 길이와 모양으로 확인한다"
    check: quiz
  - text: "암호화만 한 메시지가 바뀔 수 있음을 보이고, 암호화 후 MAC이나 인증 암호로 막는다"
    check: quiz
  - text: "키와 IV를 secrets로 만들고, 같은 키스트림을 두 번 쓰면 생기는 일을 설명한다"
    check: quiz
  - text: "실습 노트북 06을 끝낸다"
    check: notebook
---

5장의 위협 모델 표에서 로그인 비밀번호의 대책 칸에 TLS(→8장)를 적었다. TLS는 결국 해시, MAC, 대칭 암호, 공개 키 암호(→7장)를 조립한 것이다. 그러면 조립하기 전의 부품은 각각 무엇을 지켜 줄까? **송금 요청 `amount=0000100`을 AES로 암호화해 보냈다. 경로 위의 누군가가 키를 모르고도 이 숫자를 `9000100`으로 바꿀 수 있을까?** 많은 사람이 "암호화했으니 못 바꾼다"고 예측한다. 이 장에서 직접 바꿔 보고, 무엇을 더해야 막히는지 확인한다. [5장](/netsec/ch05/)의 기밀성과 무결성을 부품마다 다시 따지고, [4장](/netsec/ch04/)에서 본 평문 캡처의 문제를 어떤 부품이 푸는지 정리한다. 읽기 55분, 실습 45분을 잡는다.

![해시, HMAC, 대칭 암호, 암호화 후 MAC, 인증 암호 다섯 부품을 입력(키 유무)과 지키는 성질(무결성, 기밀성)로 비교한 그림](/figures/netsec/ch06_crypto_parts.svg)

**그림 설명.** 가로줄은 이 장에서 다루는 다섯 부품이다. 왼쪽 칸은 입력이다. 해시는 메시지만, HMAC은 메시지와 비밀 키를 받는다. 대칭 암호(AES-CBC)는 메시지와 비밀 키에 IV를 더 받는다. 오른쪽 두 칸은 지켜 주는 성질(무결성은 변조 찾기, 기밀성은 내용 숨기기)이다. 해시는 우연한 손상만 찾고 공격자의 변조는 막지 못한다(6-2절). HMAC은 키 없는 사람의 변조를 찾지만 내용을 숨기지 않는다(6-3절). 대칭 암호는 내용을 숨기지만 변조를 막지 못한다(6-4·6-5절). 마지막 두 줄은 두 성질을 함께 준다(6-6절). 암호화 후 MAC은 대칭 암호와 HMAC을 합친 것이라 암호 키와 MAC 키를 따로 받고, 대칭 암호처럼 IV(또는 논스)도 받는다. 인증 암호(AES-GCM)는 한 번에 둘을 해 주는 방식으로, 키 하나와 논스를 받는다.

## 6-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 해시의 성질과 한계 | 비슷한 두 메시지의 다이제스트가 절반쯤 다른 비트를 보이고, 공격자가 해시를 다시 계산하면 검사가 통과하는 이유를 말한다 |
| HMAC으로 변조 찾기 | openssl과 Python의 HMAC 값이 같음을 확인하고, `compare_digest`로 비교한다 |
| ECB와 CBC | 같은 평문 블록 셋이 ECB에서는 같은 암호문 셋, CBC에서는 서로 다른 암호문이 되는 것을 보이고, 32바이트가 48바이트가 되는 이유를 말한다 |
| 변조와 그 대책 | CBC 암호문 한 바이트를 바꿔 금액을 바꾼 뒤, 암호화 후 MAC이 그것을 거르는 것을 확인한다 |
| 안전한 난수 | `secrets`로 키를 만들고, 키스트림을 두 번 쓰면 두 평문의 XOR이 드러남을 보인다 |
| 실습 노트북 06 | [문제 노트북](/notebooks/netsec/문제/ch06_암호의_기초_해시_MAC_대칭_암호.ipynb)의 점검 셀이 모두 통과한다. 막히면 [해설 노트북](/notebooks/netsec/해설/ch06_암호의_기초_해시_MAC_대칭_암호.ipynb)을 본다 |

이 장의 실험은 컨테이너 하나로 한다. 작업 폴더 `~/netsec-lab/ch06`에 compose.yaml을 저장하고 띄운 뒤, 컨테이너 셸로 들어간다. 6-2절부터 나오는 `bash` 블록은 **이 컨테이너 셸 안에서** 친다.

```compose
services:
  crypto:
    image: netsec-lab:1
    hostname: crypto
    working_dir: /work
    tmpfs:
      - /work
    networks:
      lab:
        ipv4_address: 10.77.6.2
        mac_address: "02:00:0a:4d:06:02"

networks:
  lab:
    internal: true
    ipam:
      config:
        - subnet: 10.77.6.0/28
          gateway: 10.77.6.1
```

```bash
cd ~/netsec-lab/ch06
docker compose -p ns06 up -d
docker compose -p ns06 exec crypto bash
```

`/work`는 메모리 위의 임시 폴더(`tmpfs`)라서 컨테이너를 내리면 이 장에서 만든 키와 파일이 모두 사라진다.

## 6-2. 해시: 지문은 만들지만 변조는 못 막는다

**해시 함수**(hash function)는 길이가 제각각인 입력을 받아 정해진 길이의 값을 낸다. 그 값을 **다이제스트**(digest)라고 한다. 끝 단어 하나(세 글자)만 다른 두 메시지의 SHA-256 다이제스트는 얼마나 다를까? 몇 글자 차이니 거의 같을 것이라고 예측하기 쉽다.

```bash
printf 'attack at dawn\n' > a.txt
printf 'attack at dusk\n' > b.txt
openssl dgst -sha256 a.txt b.txt
```

```lab
SHA2-256(a.txt)= 4e8803396cacc79c25865cf06f9572380e0e081332332905c74a5a63e43d30eb
SHA2-256(b.txt)= 4e34736a9441a4ace64a8b706190d380148fd006f22bc1319cf8dd1aab3776a2
```

앞 두 글자 `4e`가 우연히 같을 뿐 나머지는 전혀 다르다. Python의 `hashlib`으로 같은 값을 만들고 다른 비트를 센다.

```python
import hashlib

a = hashlib.sha256(b"attack at dawn\n").digest()
b = hashlib.sha256(b"attack at dusk\n").digest()
print(a.hex()[:16], b.hex()[:16])
print("다이제스트 길이:", len(a), "바이트")
diff = sum(bin(x ^ y).count("1") for x, y in zip(a, b))
print("다른 비트:", diff, "/", len(a) * 8)
print(len(hashlib.sha256(b"x").digest()), len(hashlib.sha256(b"x" * 1_000_000).digest()))
```

```output
4e8803396cacc79c 4e34736a9441a4ac
다이제스트 길이: 32 바이트
다른 비트: 110 / 256
32 32
```

openssl과 Python의 값이 같다. 256비트 중 110비트가 다르다. 세 글자를 바꿨는데 절반 가까운 비트가 바뀐 것이다. 입력이 1바이트든 100만 바이트든 다이제스트는 늘 32바이트다.

암호에 쓰는 해시는 세 가지 성질을 기대한다. NIST 용어집은 세 성질을 모두 "계산으로 찾기가 사실상 불가능하다"는 말로 정의한다.

| 성질 | 찾기 어려워야 하는 것 |
|---|---|
| 역상 저항성(preimage resistance) | 다이제스트만 보고 그 다이제스트를 내는 입력 |
| 제2 역상 저항성(second preimage resistance) | 주어진 메시지와 같은 다이제스트를 내는 **다른** 메시지 |
| 충돌 저항성(collision resistance) | 다이제스트가 같은 아무 메시지 두 개 |

Python `hashlib` 문서는 MD5와 SHA1에 알려진 충돌 약점이 있다고 경고하고, openssl dgst 매뉴얼은 새로 만드는 프로그램에 SHA-256을 권한다. 이 과목은 SHA-256을 쓴다.

그러면 메시지 옆에 다이제스트를 붙여 보내면 변조를 막을 수 있을까? 받는 쪽이 다이제스트를 다시 계산해 비교하면 될 것 같다. 그런데 경로 위의 공격자도 해시 함수를 안다.

```python
def send(msg):
    return msg, hashlib.sha256(msg).hexdigest()

def receive(msg, digest):
    return hashlib.sha256(msg).hexdigest() == digest

msg, d = send(b"to=bob amount=100\n")
print("정상:", receive(msg, d))
forged = b"to=eve amount=900\n"
print("공격자가 다이제스트까지 새로 계산:", receive(forged, hashlib.sha256(forged).hexdigest()))
print("메시지만 바꿈:", receive(forged, d))
```

```output
정상: True
공격자가 다이제스트까지 새로 계산: True
메시지만 바꿈: False
```

메시지만 바꾸면 들킨다. 하지만 다이제스트까지 다시 계산하면 검사를 통과한다. 해시에는 비밀이 없으니 누구나 올바른 다이제스트를 만들 수 있기 때문이다. 해시는 내려받은 파일이 전송 중에 우연히 깨졌는지 확인하는 데는 쓸모 있다. 하지만 다이제스트가 메시지와 같은 길로 오면 공격자의 변조는 막지 못한다.

::quiz{id="ch06-i01"}

::quiz{id="ch06-i02"}

## 6-3. MAC과 HMAC: 키가 있어야 만들 수 있는 태그

해시의 문제는 비밀이 없다는 것이었다. 보내는 쪽과 받는 쪽만 아는 키를 섞으면 공격자는 올바른 값을 만들 수 없다. 키와 메시지로 만든 짧은 값을 **메시지 인증 코드**(message authentication code, MAC)라고 하고, 그 값을 **태그**(tag)라고 부른다. 해시 함수로 MAC을 만드는 표준 방법이 **HMAC**(hash-based MAC)이다. RFC 2104는 HMAC을 해시 H, 키 K, 메시지 text로 `H(K XOR opad, H(K XOR ipad, text))`라고 정의한다. `ipad`는 바이트 `0x36`, `opad`는 바이트 `0x5C`를 블록 길이만큼 늘어놓은 값이다. 키를 안팎 두 번 섞는 이 구조를 외울 필요는 없다. 기억할 것은 **키를 모르면 태그를 만들 수 없다**는 점이다. 컨테이너에서 금액만 다른 두 메시지의 태그를 만든다. openssl dgst 매뉴얼은 `-hmac` 대신 `openssl mac` 명령을 권하므로 그것을 쓴다.

```bash
printf 'to=bob amount=100\n' > m1.txt
printf 'to=bob amount=900\n' > m2.txt
openssl mac -digest SHA256 -macopt key:lab-secret -in m1.txt HMAC
openssl mac -digest SHA256 -macopt key:lab-secret -in m2.txt HMAC
openssl mac -digest SHA256 -macopt key:other-key -in m1.txt HMAC
```

```lab
4E5ED78A15CDC1BA6A9329712BDA6D65930C48406AEA4B962A3EAF561EC2F26D
2DFB3BC6432BB3E6DA6E36341B54B51B63AAE5814196312DE627CBA29882A579
D4B21AE0530C44EE8BD31B020F3F5FF1249EBBDA39E3AD170BCDB14851581ACA
```

메시지가 바뀌어도, 키가 바뀌어도 태그가 완전히 달라진다. 같은 계산을 Python의 `hmac` 모듈로 해서 첫 줄과 같은지 본다.

```python
import hmac

key = b"lab-secret"
m1 = b"to=bob amount=100\n"
tag = hmac.new(key, m1, "sha256").hexdigest()
print(tag.upper())

def verify(key, msg, tag_hex):
    expected = hmac.new(key, msg, "sha256").hexdigest()
    return hmac.compare_digest(expected, tag_hex)

print("정상:", verify(key, m1, tag))
forged = b"to=eve amount=900\n"
guess = hmac.new(b"attacker-guess", forged, "sha256").hexdigest()
print("키를 모르는 공격자:", verify(key, forged, guess))
```

```output
4E5ED78A15CDC1BA6A9329712BDA6D65930C48406AEA4B962A3EAF561EC2F26D
정상: True
키를 모르는 공격자: False
```

openssl의 첫 줄과 Python의 값이 같다(openssl은 대문자로 찍는다). 공격자가 메시지를 바꾸고 아무 키로 태그를 만들어도 받는 쪽의 키로 계산한 값과 다르므로 들킨다.

비교에 `==` 대신 `hmac.compare_digest`를 썼다. Python 문서는 이 함수가 내용에 따라 일찍 멈추는 동작을 피해 시간 분석을 막도록 만들어졌다고 설명하고, 바깥에서 받은 태그를 검증할 때는 `==` 대신 이 함수를 쓰라고 권한다. `==`는 처음 다른 글자에서 바로 멈출 수 있어서, 비교에 걸린 시간을 재면 몇 글자까지 맞았는지 새어 나갈 여지가 있다.

HMAC은 무결성을 지키지만 기밀성은 주지 않는다. 태그 옆의 메시지 `to=bob amount=100`은 여전히 누구나 읽는다. 또 키를 아는 쪽은 누구나 태그를 만들 수 있으므로, 두 사람이 같은 키를 나눠 가졌다면 둘 중 누가 만든 태그인지는 가릴 수 없다. 이 문제는 전자 서명(→7장)이 푼다.

::quiz{id="ch06-i03"}

## 6-4. 대칭 암호와 운용 방식: ECB와 CBC

내용을 숨기려면 암호화가 필요하다. 같은 키로 암호화하고 복호화하는 방식을 **대칭 키 암호**(symmetric-key cipher)라고 한다. 이 과목은 AES를 쓴다. FIPS 197은 AES가 128비트(16바이트) **블록** 단위로 데이터를 바꾼다고 적고, 키 길이에 따라 AES-128, AES-192, AES-256으로 부른다. 정해진 크기의 블록 하나를 바꾸는 암호를 **블록 암호**(block cipher)라고 한다.

메시지는 보통 16바이트보다 길다. 블록 여러 개를 어떻게 이어 암호화할지 정한 규칙을 **운용 방식**(mode of operation)이라고 한다. NIST SP 800-38A는 기밀성을 위한 운용 방식 다섯 가지(ECB, CBC, CFB, OFB, CTR)를 정의한다. 가장 단순한 ECB는 블록마다 따로 암호화한다. **같은 평문 블록 셋을 ECB로 암호화하면 암호문은 어떻게 보일까?**

```bash
K=000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f
IV=0f0e0d0c0b0a09080706050403020100
printf 'YELLOW SUBMARINEYELLOW SUBMARINEYELLOW SUBMARINE' > p.txt
wc -c < p.txt
openssl enc -aes-256-ecb -K $K -nopad -in p.txt | od -An -v -tx1 -w16
echo ---
openssl enc -aes-256-cbc -K $K -iv $IV -nopad -in p.txt | od -An -v -tx1 -w16
```

```lab
48
 ad 94 ff 22 79 3f 53 e7 ea 13 e4 9c 3c f7 06 58
 ad 94 ff 22 79 3f 53 e7 ea 13 e4 9c 3c f7 06 58
 ad 94 ff 22 79 3f 53 e7 ea 13 e4 9c 3c f7 06 58
---
 13 4d ee e4 fb 08 e5 e8 07 b2 42 cc 54 95 20 fa
 f0 3c 77 c9 8e cc 12 9b 0c eb ed 64 ad cb 4c 44
 6e ef de cf 0e 2f 73 cf f6 2d 64 55 6e f1 a9 c3
```

`K`는 32바이트(AES-256 키), `IV`는 16바이트 값을 16진수로 적은 것이다. **이 장의 키와 IV는 결과를 재현하려고 일부러 고정했다.** 실제로는 6-7절처럼 `secrets`로 만든다. `-nopad`는 패딩(아래 설명)을 끄고, `od -An -v -tx1 -w16`은 16바이트씩 한 줄로 보여 준다.

`YELLOW SUBMARINE`은 딱 16바이트라 평문 48바이트는 같은 블록 셋이다. ECB 암호문은 같은 줄 셋이다. 암호를 풀지 않고도 "같은 블록이 반복된다"는 정보가 새어 나간다. CBC는 각 평문 블록을 암호화하기 전에 바로 앞 암호문 블록과 XOR한다. 첫 블록에는 앞 블록이 없으므로 **초기화 벡터**(initialization vector, IV)를 대신 쓴다. 그래서 같은 평문 블록이라도 앞 블록이 다르면 암호문이 달라진다.

이번에는 패딩을 켜고 32바이트 메시지를 CBC로 암호화한다.

```bash
printf 'from=alice;to=bob;amount=0000100' > t.txt
openssl enc -aes-256-cbc -K $K -iv $IV -in t.txt -out t.enc
wc -c < t.txt
wc -c < t.enc
openssl enc -d -aes-256-cbc -K $K -iv $IV -in t.enc | tail -c 16; echo
```

```lab
32
48
b;amount=0000100
```

32바이트가 48바이트가 되었다. **패딩**(padding)은 평문 길이를 블록 크기의 배수로 맞추려고 끝에 붙이는 바이트다. openssl enc 매뉴얼은 블록 암호가 보통 PKCS#5 패딩(표준 블록 패딩)을 쓴다고 적는다. 길이가 블록의 배수여도 블록 하나를 패딩으로 더 붙이기 때문에, 복호화하는 쪽은 마지막 블록을 보고 패딩이 어디서 시작하는지 안다. 복호화한 마지막 16바이트는 원래 평문 `b;amount=0000100`이다.

::quiz{id="ch06-i04"}

::quiz{id="ch06-i05"}

## 6-5. 암호화만으로는 변조를 못 막는다

도입부의 질문으로 돌아간다. 키를 모르는 공격자가 `t.enc`의 금액을 바꿀 수 있을까? CBC 복호화에서 둘째 평문 블록은 "둘째 암호문 블록을 복호화한 값"과 "첫째 암호문 블록"의 XOR이다. 그러니 첫째 암호문 블록의 한 바이트를 바꾸면 둘째 평문 블록의 **같은 자리** 바이트가 같은 비트만큼 바뀐다.

평문에서 `amount=` 뒤의 첫 `0`은 32바이트 중 26번째, 곧 둘째 블록의 10번째 바이트(0부터 세면 9)에 있다. 그래서 첫째 암호문 블록의 9번 바이트에 `'0' XOR '9'`를 XOR한다. 이 연산에는 키가 필요 없다.

```bash
python3 -c '
d = bytearray(open("t.enc", "rb").read())
d[9] ^= ord("0") ^ ord("9")
open("t2.enc", "wb").write(d)'
openssl enc -d -aes-256-cbc -K $K -iv $IV -in t2.enc -out t2.txt; echo "종료 코드 $?"
tail -c 16 t2.txt; echo
head -c 16 t2.txt | od -An -tx1
```

```lab
종료 코드 0
b;amount=9000100
 9a 4b 27 e1 f2 f4 86 6c fb fd a6 6a f3 67 20 03
```

복호화는 오류 없이 끝났고(종료 코드 0) 금액은 `9000100`이 되었다. 대신 첫째 평문 블록은 알아볼 수 없는 바이트로 깨졌다. 받는 프로그램이 첫 블록을 확인하지 않고 `amount=`만 읽는다면 아무것도 모른 채 9백만 원을 보낸다. 대칭 암호는 기밀성을 주지만 **무결성은 따로 지켜야 한다.**

키스트림을 만들어 평문과 XOR하는 스트림 방식에서는 더 쉽다. 아래는 SHA-256으로 키스트림을 만드는 **학습용 모형**이다. 실제로 쓰는 암호가 아니다. 실제로는 AES의 CTR 방식처럼 블록 암호로 키스트림을 만드는 검증된 방법을 쓴다. NIST SP 800-38A는 CTR이 카운터 블록을 블록 암호로 암호화한 출력을 평문과 XOR한다고 적는다. 평문 한 바이트와 암호문 한 바이트가 1대1로 대응하므로, 암호문을 바꾸면 그 자리의 평문이 그대로 바뀐다.

```python
def keystream(key, nonce, n):
    out = b""
    counter = 0
    while len(out) < n:
        out += hashlib.sha256(key + nonce + counter.to_bytes(8, "big")).digest()
        counter += 1
    return out[:n]

def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

key, nonce = b"k" * 32, b"n" * 12
plain = b"to=bob amount=0000100"
cipher = xor(plain, keystream(key, nonce, len(plain)))
pos = plain.index(b"0")
tampered = bytearray(cipher)
tampered[pos] ^= ord("0") ^ ord("9")
print(xor(bytes(tampered), keystream(key, nonce, len(plain))))
```

```output
b'to=bob amount=9000100'
```

이번에는 다른 바이트가 하나도 깨지지 않았다. 공격자는 평문의 형식(`amount=` 뒤 자리)만 알면 된다. 이처럼 암호문을 바꿔 평문을 원하는 대로 바꿀 수 있는 성질을 흔히 "변형 가능하다(malleable)"고 한다. 다음 절에서 이 변조를 막는다.

::quiz{id="ch06-i06"}

## 6-6. 막기: 암호화 후 MAC과 인증 암호

6-3절의 HMAC과 6-4절의 암호화를 합친다. 순서는 **먼저 암호화하고, 그 암호문에 MAC을 붙인다.** RFC 7366은 TLS에서 오래 쓰던 "MAC 먼저, 암호화 나중"(MAC-then-encrypt) 방식이 여러 해 동안 많은 취약점의 원인이었다고 적고, 더 안전한 암호화 후 MAC(encrypt-then-MAC)으로 바꾸는 방법을 정한다. 받는 쪽은 태그를 먼저 검사하고, 맞지 않으면 복호화하지 않는다. 암호화 키 `K`와 다른 MAC 키 `MK`를 쓴다.

```bash
MK=a0a1a2a3a4a5a6a7a8a9aaabacadaeafb0b1b2b3b4b5b6b7b8b9babbbcbdbebf
openssl mac -digest SHA256 -macopt hexkey:$MK -in t.enc HMAC > t.tag
openssl mac -digest SHA256 -macopt hexkey:$MK -in t2.enc HMAC > t2.tag
cat t.tag t2.tag
if cmp -s t.tag t2.tag; then echo '태그 같음: 복호화한다'; else echo '태그 다름: 복호화하지 않고 버린다'; fi
```

```lab
6535BF4F8DDE7AAE771234BC32A1A9D6F224133CAE25C2468EC75256B376BB4B
183D9D7FABDAC5A334E9F6E9F44570FBF1E5D320CB028F92709A15950FEFBA20
태그 다름: 복호화하지 않고 버린다
```

보내는 쪽은 `t.enc`와 `t.tag`를 함께 보낸다. 공격자가 `t2.enc`로 바꿔도 `MK`가 없으니 맞는 태그를 만들 수 없고, 받는 쪽은 복호화 전에 버린다. Python으로 같은 규칙을 함수로 만들어 둔다.

```python
def seal(enc_key, mac_key, nonce, plain):
    c = xor(plain, keystream(enc_key, nonce, len(plain)))
    return c, hmac.new(mac_key, nonce + c, "sha256").digest()

def open_sealed(enc_key, mac_key, nonce, c, tag):
    if not hmac.compare_digest(hmac.new(mac_key, nonce + c, "sha256").digest(), tag):
        return None
    return xor(c, keystream(enc_key, nonce, len(c)))

ek, mk = b"e" * 32, b"m" * 32
c, tag = seal(ek, mk, nonce, plain)
print(open_sealed(ek, mk, nonce, c, tag))
bad = bytearray(c)
bad[pos] ^= ord("0") ^ ord("9")
print(open_sealed(ek, mk, nonce, bytes(bad), tag))
```

```output
b'to=bob amount=0000100'
None
```

태그에 논스(nonce)까지 넣었으므로 논스를 바꿔치기해도 들킨다. 직접 조립하면 이런 세부 사항을 하나씩 챙겨야 하고, 빠뜨리기 쉽다. 그래서 요즘은 암호화와 인증을 한 번에 하는 **인증 암호**(authenticated encryption)를 쓴다. RFC 5116은 연관 데이터가 있는 인증 암호(AEAD, authenticated encryption with associated data)를 정의한다. 연관 데이터는 암호화하지 않고 변조 여부만 함께 확인하는 데이터다. 숨길 필요는 없지만 바뀌면 안 되는 헤더가 그 예다. RFC 5116은 AEAD를 키, 논스, 평문, 연관 데이터를 받아 기밀성과 함께 무결성과 진위까지 확인하게 해 주는 암호로 정의하고, 복호화가 진짜가 아닌 입력에는 평문 대신 실패(FAIL)를 돌려준다고 적는다. AES-GCM이 대표적이며, TLS 1.3(→8장)도 이런 암호를 쓴다.

그런데 `openssl enc`로 GCM을 쓰려 하면 거절된다.

```bash
openssl enc -aes-256-gcm -K $K -iv $IV -in t.txt -out t.gcm; echo "종료 코드 $?"
```

```lab
enc: AEAD ciphers not supported
enc: Use -help for summary.
종료 코드 1
```

openssl enc 매뉴얼은 이 명령이 출력을 흘려보내기 시작한 뒤에야 인증 태그를 검사할 수 있어서 CCM과 GCM 같은 인증 암호 방식을 지원하지 않으며 앞으로도 지원하지 않겠다고 적는다. 인증 암호가 쓸모없어서가 아니라, 검사 전에 평문을 내보내는 도구에는 맞지 않기 때문이다. 이 장에서는 GCM을 직접 돌려 보지 않고(미검증), 8장의 TLS 연결에서 협상된 이름으로 확인한다.

::quiz{id="ch06-i07"}

## 6-7. 안전한 난수와 키·논스 관리

지금까지 키와 IV를 일부러 고정했다. 실제 키는 공격자가 짐작할 수 없어야 한다. Python의 `random` 모듈은 시드가 같으면 같은 수열을 낸다.

```python
import random

r1, r2 = random.Random(2026), random.Random(2026)
print(r1.getrandbits(64) == r2.getrandbits(64))
```

```output
True
```

시드를 아는 사람은 "무작위" 키를 똑같이 만든다. Python `secrets` 문서는 `random` 모듈이 모델링과 시뮬레이션용이지 보안이나 암호용이 아니라고 적고, 비밀번호, 인증, 보안 토큰 같은 비밀에는 `secrets`를 쓰라고 한다. 같은 문서는 2015년 기준으로 32바이트(256비트)면 보통의 쓰임에 충분하다고 본다.

```python
import secrets

enc_key = secrets.token_bytes(32)
mac_key = secrets.token_bytes(32)
iv = secrets.token_bytes(16)
print(len(enc_key), len(mac_key), len(iv), enc_key != mac_key)
print(secrets.token_hex(16))
```

```sample
32 32 16 True
4eb7a052c6126cedc6b302e8c8e51f87
```

둘째 줄은 실행할 때마다 다르다. 길이와 "두 키가 다르다"는 사실만 고정이다. 셸에서는 `openssl rand -hex 32`가 같은 일을 한다.

키만큼 중요한 것이 **같은 키로 같은 논스를 두 번 쓰지 않는 것**이다. RFC 5116도 같은 키로 하는 서로 다른 암호화에는 서로 다른 논스를 줘야 한다(MUST)고 적는다. 6-5절의 모형으로 논스를 재사용하면 어떻게 되는지 본다.

```python
p1 = b"pin=4821;to=bob"
p2 = b"pin=0000;to=eve"
ks = keystream(b"k" * 32, b"same-nonce!!", len(p1))
c1, c2 = xor(p1, ks), xor(p2, ks)
print(xor(c1, c2) == xor(p1, p2))
print(xor(xor(c1, c2), p2))
```

```output
True
b'pin=4821;to=bob'
```

두 암호문을 XOR하면 키스트림이 지워지고 두 평문의 XOR만 남는다. 공격자가 한쪽 평문(`p2`)을 알거나 짐작하면 다른 쪽 평문이 그대로 나온다. 키를 몰라도 된다. openssl enc 매뉴얼이 인증 암호를 막은 이유로 키, IV, 논스 재사용의 치명적인 실패를 든 것도 이 때문이다. 정리하면 키는 `secrets`로 만든다. 논스는 같은 키에서 겹치지 않게 정한다. CBC의 IV는 매번 새로 만드는 것만으로는 모자라고 짐작할 수 없어야 하므로, 이것도 `secrets`로 만든다. NIST SP 800-38A 부록 C는 CBC와 CFB의 IV가 예측할 수 없어야 한다(must be unpredictable)고 적는다.

::quiz{id="ch06-i08"}

## 6-8. 실험 정리

컨테이너 셸에서 `exit`로 나온 뒤 실험을 지운다. `/work`는 tmpfs라서 키와 파일도 함께 사라진다.

```bash
exit
docker compose -p ns06 down -v
docker ps -a --filter name=ns06
docker network ls --filter name=ns06
```

두 목록에 제목 줄만 남으면 다 지운 것이다.

::quiz{id="ch06-i09"}

## 6-9. 자주 나는 문제

| 증상(실제 문구) | 원인 | 해결 |
|---|---|---|
| `enc: AEAD ciphers not supported` | `openssl enc`는 GCM·CCM을 지원하지 않는다 | 인증 암호는 라이브러리나 TLS로 쓰고, 셸에서는 6-6절처럼 암호화 후 MAC을 시연한다 |
| 복호화할 때 `bad decrypt` | 키가 암호화할 때와 다르거나, 패딩을 켜고 끈 설정이 다르다. IV만 다르면 오류 없이 첫 블록만 깨진다 | 같은 `K`, `IV`, `-nopad` 여부로 복호화한다. 셸을 새로 열었으면 변수를 다시 정한다 |
| `-nopad`로 암호화할 때 `bad encrypt`와 `wrong final block length` | 패딩을 끄면 입력 길이가 16바이트의 배수여야 한다(openssl enc 매뉴얼) | 길이를 맞추거나 패딩을 켠다 |
| openssl과 Python의 HMAC이 다르다 | `printf`의 `\n`처럼 줄바꿈 한 바이트가 다르거나, 대문자·소문자 표기만 다르다 | 바이트열을 같게 하고, 비교할 때 `.upper()`로 맞춘다 |
| `TypeError: Missing required argument 'digestmod'.` | Python 3.12의 `hmac.new`는 해시 이름을 꼭 받는다 | `hmac.new(key, msg, "sha256")`처럼 적는다 |

## 6-10. 공식 문서와 참고 자료

- Python 3.12, hashlib: <https://docs.python.org/3.12/library/hashlib.html>
- Python 3.12, hmac(compare_digest): <https://docs.python.org/3.12/library/hmac.html>
- Python 3.12, secrets: <https://docs.python.org/3.12/library/secrets.html>
- RFC 2104, HMAC: Keyed-Hashing for Message Authentication: <https://www.rfc-editor.org/rfc/rfc2104>
- RFC 5116, An Interface and Algorithms for Authenticated Encryption: <https://www.rfc-editor.org/rfc/rfc5116>
- RFC 7366, Encrypt-then-MAC for TLS and DTLS: <https://www.rfc-editor.org/rfc/rfc7366>
- NIST FIPS 197, Advanced Encryption Standard(AES): <https://csrc.nist.gov/pubs/fips/197/final>
- NIST SP 800-38A, Block Cipher Modes of Operation: <https://csrc.nist.gov/publications/detail/sp/800-38a/final>
- NIST SP 800-38A 본문 PDF(6.5절 CTR, 부록 C IV 만들기): <https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38a.pdf>
- NIST CSRC Glossary, preimage resistance: <https://csrc.nist.gov/glossary/term/preimage_resistance>
- NIST CSRC Glossary, second preimage resistance: <https://csrc.nist.gov/glossary/term/second_preimage_resistance>
- NIST CSRC Glossary, collision resistance: <https://csrc.nist.gov/glossary/term/collision_resistance>
- openssl-enc(1), Ubuntu 24.04 매뉴얼(OpenSSL 3.0): <https://manpages.ubuntu.com/manpages/noble/man1/openssl-enc.1ssl.html>
- openssl-dgst(1), Ubuntu 24.04 매뉴얼: <https://manpages.ubuntu.com/manpages/noble/man1/openssl-dgst.1ssl.html>
- openssl-mac(1), Ubuntu 24.04 매뉴얼: <https://manpages.ubuntu.com/manpages/noble/man1/openssl-mac.1ssl.html>
