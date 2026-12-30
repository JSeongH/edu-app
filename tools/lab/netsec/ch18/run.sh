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
$C exec -T client ip route
$C exec -T api ip route

echo "@@lab 3"
$C exec -T client nc -zv -w 2 10.77.18.19 8443 2>&1 || true
$C exec -T client nc -zv -w 2 10.77.18.35 5432 2>&1 || true
$C exec -T web nc -zv -w 2 10.77.18.35 5432 2>&1 || true
$C exec -T api nc -w 2 10.77.18.35 5432 < /dev/null

echo "@@lab 4"
$C exec -T rogue nc -zv -w 2 api 8443 2>&1

echo "@@lab 5"
$C exec -T rogue curl -sS --cacert /pki/ca.pem https://api:8443/ 2>&1 || true
$C exec -T web curl -sS --cacert /pki/ca.pem --cert /pki/web.pem --key /pki/web.key https://api:8443/
$C exec -T batch curl -sS --cacert /pki/ca.pem --cert /pki/batch.pem --key /pki/batch.key -w '%{http_code}\n' https://api:8443/

echo "@@lab 6"
$C logs --no-log-prefix api
