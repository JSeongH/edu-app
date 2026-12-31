#!/bin/bash
# netsec 8장 실험: nginx TLS 서버, openssl s_client와 curl로 성공·실패 확인, 서버 쪽 캡처에서 평문과 TLS 비교.
# 인증서는 7장과 같은 명령(mkcert.sh)으로 이 장에서 새로 만든다. 키는 이름 붙은 볼륨 pki에만 있고 down -v로 지워진다.
set -euo pipefail
cd "$(dirname "$0")"
P="docker compose -p ns08 -f compose.yaml"
cleanup() { $P down -v >/dev/null 2>&1 || true; }
trap cleanup EXIT
ex() { $P exec -T "$@"; }

$P up -d client >/dev/null 2>&1
echo "@@lab 1"
ex client bash /lab/mkcert.sh 2>&1
$P up -d >/dev/null 2>&1
sleep 2

echo "@@lab 2"
ex client bash -c 'openssl s_client -connect 10.77.8.2:443 -servername www.lab.test \
  -CAfile /pki/root.crt -verify_hostname www.lab.test -verify_return_error -brief </dev/null 2>&1'

echo "@@lab 3"
ex client bash -c "openssl s_client -connect 10.77.8.2:443 -servername www.lab.test -CAfile /pki/root.crt -msg </dev/null 2>/dev/null \
  | grep -E '^(<<<|>>>)' | grep -v RecordHeader | grep -v InnerContent | sed -E 's/ \[length [0-9a-f]+\]//'"

echo "@@lab 4"
ex client bash -c "openssl s_client -connect 10.77.8.2:443 -servername www.lab.test -CAfile /pki/root.crt -showcerts </dev/null 2>/dev/null \
  | grep -E '^ *[0-9] s:|^ *i:'"

echo "@@lab 5"
ex client curl -sS --cacert /pki/root.crt --resolve www.lab.test:443:10.77.8.2 https://www.lab.test/
ex client bash -c "curl -sS -v --cacert /pki/root.crt --resolve www.lab.test:443:10.77.8.2 https://www.lab.test/ 2>&1 \
  | grep -E 'SSL connection|subjectAltName|SSL certificate verify'"

echo "@@lab 6"
ex client bash -c 'curl -sS --resolve www.lab.test:443:10.77.8.2 https://www.lab.test/ 2>&1 | head -1
curl -sS --cacert /pki/root.crt --resolve evil.lab.test:443:10.77.8.2 https://evil.lab.test/ 2>&1 | head -1
curl -sS --cacert /pki/root.crt https://10.77.8.2/ 2>&1 | head -1' || true

echo "@@lab 7"
ex client bash -c 'LATER=$(( $(date +%s) + 40*86400 ))
openssl s_client -connect 10.77.8.2:443 -servername www.lab.test -CAfile /pki/root.crt \
  -verify_return_error -attime $LATER -brief </dev/null 2>&1 | head -2' || true

echo "@@lab 8"
ex client bash -c 'curl -sS -k --resolve www.lab.test:443:10.77.8.2 https://www.lab.test/'

echo "@@lab 9"
ex -d cap tcpdump -i eth0 -n -U -w /cap/web.pcap tcp port 80 or tcp port 443
sleep 2
ex client bash -c 'curl -sS -d "user=kim&password=hunter2" http://10.77.8.2/login
curl -sS --cacert /pki/root.crt --resolve www.lab.test:443:10.77.8.2 -d "user=kim&password=hunter2" https://www.lab.test/login'
sleep 1
ex cap pkill -INT tcpdump
sleep 1
ex cap bash -c 'for port in 80 443; do
  echo "$port 비밀번호 $(tcpdump -r /cap/web.pcap -A tcp port $port 2>/dev/null | grep -c hunter2)회, 서버 이름 $(tcpdump -r /cap/web.pcap -A tcp port $port 2>/dev/null | grep -c www.lab.test)회"
done'
