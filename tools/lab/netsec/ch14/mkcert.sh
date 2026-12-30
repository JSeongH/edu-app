#!/bin/bash
# server 안에서 실행한다. 7·8장과 같은 방법으로 루트 CA가 서버 인증서(CN=www.lab.test)를 서명한다.
# 개인 키는 server만 붙인 /pki에 두고, client가 믿을 루트 인증서만 /trust에 복사한다.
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
# 서명을 마친 루트 키와 중간 파일은 지운다(실제 CA의 키는 서버에 두지 않는다)
rm root.key server.csr server.ext
cp root.crt /trust/root.crt
