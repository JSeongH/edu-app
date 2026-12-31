#!/bin/sh
# 18장 실험용 CA와 인증서를 /pki(작업 폴더의 ./pki)에 만든다(7장의 방법). 서명 요청은 컨테이너의 /tmp에 둔다.
set -e
cd /pki
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
  -keyout ca.key -out ca.pem -days 1 -subj "/CN=ch18 lab CA" 2>/dev/null
issue() {
  openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
    -keyout "$1.key" -out "/tmp/$1.csr" -subj "/CN=$1" 2>/dev/null
  printf '%s\n' "$2" > "/tmp/$1.ext"
  openssl x509 -req -in "/tmp/$1.csr" -CA ca.pem -CAkey ca.key -CAcreateserial \
    -days 1 -out "$1.pem" -extfile "/tmp/$1.ext" 2>/dev/null
}
issue api "subjectAltName=DNS:api
extendedKeyUsage=serverAuth"
issue web "extendedKeyUsage=clientAuth"
issue batch "extendedKeyUsage=clientAuth"
ls
