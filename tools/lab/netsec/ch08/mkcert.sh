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
