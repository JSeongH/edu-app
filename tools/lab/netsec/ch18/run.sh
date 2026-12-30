#!/usr/bin/env bash
# netsec 18장 실험 재실행 스크립트. 원고의 lab 블록 순서대로 @@lab k를 찍는다.
set -euo pipefail
cd "$(dirname "$0")"
C="docker compose -p ns18 -f compose.yaml"
trap '$C down -v >/dev/null 2>&1; rm -rf pki' EXIT

echo "@@lab 1"
mkdir -p pki
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/pki:/pki" -v "$PWD/make-certs.sh:/make-certs.sh:ro" netsec-lab:1 sh /make-certs.sh
$C up -d >/dev/null 2>&1
for i in $(seq 1 20); do $C exec -T api sh -c 'ss -tln | grep -q ":8443 "' 2>/dev/null && break; sleep 1; done
for i in $(seq 1 20); do $C exec -T db sh -c 'ss -tln | grep -q ":5432 "' 2>/dev/null && break; sleep 1; done

echo "@@lab 2"
$C exec -T client ip route | cut -d' ' -f1,8,9
$C exec -T api ip route | cut -d' ' -f1,8,9

echo "@@lab 3"
$C exec -T client nc -zv -w 2 10.77.18.19 8443 2>&1 || true
$C exec -T client nc -zv -w 2 10.77.18.35 5432 2>&1 || true
$C exec -T web nc -zv -w 2 10.77.18.35 5432 2>&1 || true
$C exec -T api nc -w 2 10.77.18.35 5432 < /dev/null

echo "@@lab 4"
docker run --rm --cap-add NET_ADMIN --network ns18_front --ip 10.77.18.4 netsec-lab:1 sh -c '
  ip route add 10.77.18.32/28 via 10.77.18.1
  nc -zv -w 2 10.77.18.35 5432 2>&1' || true

echo "@@lab 5"
$C exec -T rogue nc -zv -w 2 api 8443 2>&1

echo "@@lab 6"
$C exec -T rogue curl -sS --cacert /pki/ca.pem https://api:8443/ 2>&1 || true
$C exec -T web curl -sS --cacert /pki/ca.pem --cert /pki/web.pem --key /pki/web.key https://api:8443/
$C exec -T batch curl -sS --cacert /pki/ca.pem --cert /pki/batch.pem --key /pki/batch.key -w '%{http_code}\n' https://api:8443/

echo "@@lab 7"
$C logs --no-log-prefix api

echo "@@lab 8"
$C exec -T -d rogue sh -c 'sleep 30 | nc api 8443'
sleep 1
$C exec -T api sh -c 'echo "맺어진 연결 $(ss -Htn state established "( sport = :8443 )" | wc -l)개"'
$C exec -T web curl -sS -m 3 --cacert /pki/ca.pem --cert /pki/web.pem --key /pki/web.key https://api:8443/
sleep 6
$C exec -T api sh -c 'echo "맺어진 연결 $(ss -Htn state established "( sport = :8443 )" | wc -l)개"'
