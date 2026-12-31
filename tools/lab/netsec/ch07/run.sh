#!/bin/bash
# netsec 7장 실험: 전자 서명, 실험용 루트 CA → 중간 CA → 서버 인증서, openssl verify의 성공과 실패.
# 원고의 bash 블록은 컨테이너 셸 안에서 치는 명령이다. 여기서는 블록마다 bash -c로 같은 명령을 실행한다.
set -euo pipefail
cd "$(dirname "$0")"
P="docker compose -p ns07 -f compose.yaml"
cleanup() { $P down -v >/dev/null 2>&1 || true; }
trap cleanup EXIT
$P up -d >/dev/null 2>&1
step() { $P exec -T pki bash -c "$1" 2>&1; }

echo "@@lab 1"
step "openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out alice.key
openssl pkey -in alice.key -pubout -out alice.pub
printf 'to=bob amount=100\n' > order.txt
openssl dgst -sha256 -sign alice.key -out order.sig order.txt
openssl dgst -sha256 -verify alice.pub -signature order.sig order.txt
printf 'to=eve amount=900\n' > forged.txt
openssl dgst -sha256 -verify alice.pub -signature order.sig forged.txt 2>/dev/null || true"

echo "@@lab 2"
step "openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out root.key
openssl req -x509 -new -key root.key -subj '/CN=NetSec Lab Root CA' -days 3650 -set_serial 1 \\
  -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign' -out root.crt
openssl x509 -in root.crt -noout -subject -issuer -ext basicConstraints"

echo "@@lab 3"
step "openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out inter.key
openssl req -new -key inter.key -subj '/CN=NetSec Lab Intermediate CA' -out inter.csr
printf 'basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign\n' > inter.ext
openssl x509 -req -in inter.csr -CA root.crt -CAkey root.key -set_serial 2 -days 1825 -extfile inter.ext -out inter.crt"

echo "@@lab 4"
step "openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out server.key
openssl req -new -key server.key -subj '/CN=www.lab.test' -out server.csr
printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:www.lab.test,DNS:lab.test\n' > server.ext
openssl x509 -req -in server.csr -CA inter.crt -CAkey inter.key -set_serial 3 -days 30 -extfile server.ext -out server.crt
openssl x509 -in server.crt -noout -subject -issuer -ext basicConstraints,subjectAltName"

echo "@@lab 5"
step "openssl verify -CAfile root.crt -untrusted inter.crt -show_chain server.crt"

echo "@@lab 6"
step "openssl verify -CAfile root.crt server.crt || true
openssl verify -untrusted inter.crt server.crt || true"

echo "@@lab 7"
step "openssl verify -CAfile root.crt -untrusted inter.crt -verify_hostname evil.lab.test server.crt || true
LATER=\$(( \$(date +%s) + 40*86400 ))
openssl verify -CAfile root.crt -untrusted inter.crt -attime \$LATER server.crt || true"

echo "@@lab 8"
step "openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out fake.key
openssl req -x509 -new -key fake.key -subj '/CN=NetSec Lab Root CA' -days 3650 -set_serial 1 \\
  -addext 'basicConstraints=critical,CA:TRUE' -out fake-root.crt
openssl x509 -in inter.crt -noout -ext authorityKeyIdentifier | sed -n 1p
openssl verify -CAfile fake-root.crt -untrusted inter.crt server.crt || true"
