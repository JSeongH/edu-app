#!/bin/bash
# netsec 6장 실험: 해시, HMAC, ECB와 CBC, CBC 비트 뒤집기, 암호화 후 MAC, GCM 미지원.
# 원고의 bash 블록은 컨테이너 셸 안에서 치는 명령이다. 여기서는 블록마다 bash -c로 같은 명령을 실행한다.
set -euo pipefail
cd "$(dirname "$0")"
P="docker compose -p ns06 -f compose.yaml"
cleanup() { $P down -v >/dev/null 2>&1 || true; }
trap cleanup EXIT
$P up -d >/dev/null 2>&1
# 원고에서 앞 블록에 정한 셸 변수(K, IV, MK)는 학습자의 셸에 남아 있다. 여기서는 블록마다 다시 정한다.
KEYS='K=000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f
IV=0f0e0d0c0b0a09080706050403020100
MK=a0a1a2a3a4a5a6a7a8a9aaabacadaeafb0b1b2b3b4b5b6b7b8b9babbbcbdbebf'
step() { $P exec -T crypto bash -c "$KEYS
$1" 2>&1; }

echo "@@lab 1"
step "printf 'attack at dawn\n' > a.txt
printf 'attack at dusk\n' > b.txt
openssl dgst -sha256 a.txt b.txt"

echo "@@lab 2"
step "printf 'to=bob amount=100\n' > m1.txt
printf 'to=bob amount=900\n' > m2.txt
openssl mac -digest SHA256 -macopt key:lab-secret -in m1.txt HMAC
openssl mac -digest SHA256 -macopt key:lab-secret -in m2.txt HMAC
openssl mac -digest SHA256 -macopt key:other-key -in m1.txt HMAC"

echo "@@lab 3"
step "printf 'YELLOW SUBMARINEYELLOW SUBMARINEYELLOW SUBMARINE' > p.txt
wc -c < p.txt
openssl enc -aes-256-ecb -K \$K -nopad -in p.txt | od -An -v -tx1 -w16
echo ---
openssl enc -aes-256-cbc -K \$K -iv \$IV -nopad -in p.txt | od -An -v -tx1 -w16"

echo "@@lab 4"
step "printf 'from=alice;to=bob;amount=0000100' > t.txt
openssl enc -aes-256-cbc -K \$K -iv \$IV -in t.txt -out t.enc
wc -c < t.txt
wc -c < t.enc
openssl enc -d -aes-256-cbc -K \$K -iv \$IV -in t.enc | tail -c 16; echo"

echo "@@lab 5"
step "python3 -c '
d = bytearray(open(\"t.enc\", \"rb\").read())
d[9] ^= ord(\"0\") ^ ord(\"9\")
open(\"t2.enc\", \"wb\").write(d)'
openssl enc -d -aes-256-cbc -K \$K -iv \$IV -in t2.enc -out t2.txt; echo \"종료 코드 \$?\"
tail -c 16 t2.txt; echo
head -c 16 t2.txt | od -An -tx1"

echo "@@lab 6"
step "openssl mac -digest SHA256 -macopt hexkey:\$MK -in t.enc HMAC > t.tag
openssl mac -digest SHA256 -macopt hexkey:\$MK -in t2.enc HMAC > t2.tag
cat t.tag t2.tag
if cmp -s t.tag t2.tag; then echo '태그 같음: 복호화한다'; else echo '태그 다름: 복호화하지 않고 버린다'; fi"

echo "@@lab 7"
step "openssl enc -aes-256-gcm -K \$K -iv \$IV -in t.txt -out t.gcm; echo \"종료 코드 \$?\"" || true
