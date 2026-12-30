#!/bin/bash
# 7·8장과 같은 방법으로 루트 CA가 서버 인증서(CN=www.lab.test)를 서명한다.
# 그리고 공격자가 쓸 자체 서명 인증서(같은 이름, 루트와 무관)를 따로 만든다.
set -euo pipefail
cd /pki
newkey() { openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$1"; }
newkey root.key
openssl req -x509 -new -key root.key -subj "/CN=NetSec Lab Root CA" -days 3650 -set_serial 1 \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -out root.crt
newkey server.key
openssl req -new -key server.key -subj "/CN=www.lab.test" -out server.csr
printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:www.lab.test\n' > server.ext
openssl x509 -req -in server.csr -CA root.crt -CAkey root.key -set_serial 2 -days 30 -extfile server.ext -out server.crt
# 공격자의 자체 서명 인증서(루트가 서명하지 않았다)
newkey evil.key
openssl req -x509 -new -key evil.key -subj "/CN=www.lab.test" -days 30 \
  -addext "subjectAltName=DNS:www.lab.test" -out evil.crt
chmod 644 server.key evil.key
