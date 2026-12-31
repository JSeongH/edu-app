#!/usr/bin/env bash
# netsec 0장 실험 재실행 스크립트(작성 환경 전용). tools/check_lab.py가 원고의 lab 블록과 대조한다.
# 실험망을 띄우고, 닿는 곳과 닿지 않는 곳을 확인한 뒤 지운다.
set -euo pipefail
cd "$(dirname "$0")"
P=ns00
WWW=$(mktemp -d)
SRV1=""
SRV2=""
cleanup() {
  if [ -n "$SRV1" ]; then kill "$SRV1" 2>/dev/null || true; fi
  if [ -n "$SRV2" ]; then kill "$SRV2" 2>/dev/null || true; fi
  docker compose -p "$P" -f compose.yaml down -v >/dev/null 2>&1 || true
  rm -rf "$WWW"
}
trap cleanup EXIT
docker compose -p "$P" -f compose.yaml up -d >/dev/null 2>&1
x() { docker compose -p "$P" -f compose.yaml exec -T "$@" 2>&1 || true; }

echo "@@lab 1"
docker compose -p "$P" -f compose.yaml ps --format '{{.Service}} {{.State}}'

echo "@@lab 2"
x alpha hostname -I
x alpha cat /sys/class/net/eth0/address
x alpha ip route

echo "@@lab 3"
x alpha getent hosts beta
docker compose -p "$P" -f compose.yaml exec -T alpha ping -c 1 -W 1 beta > /dev/null && echo "닿음"

echo "@@lab 4"
x alpha ping -c 1 -W 1 8.8.8.8
x alpha curl -sS -m 3 http://example.com/

echo "@@lab 5"
printf '%s\n' 'hello from host' > "$WWW/index.html"
python3 -m http.server 18000 --bind 10.77.0.1 --directory "$WWW" > /dev/null 2>&1 &
SRV1=$!
python3 -m http.server 18001 --bind 127.0.0.1 --directory "$WWW" > /dev/null 2>&1 &
SRV2=$!
sleep 1
x alpha curl -s -m 3 http://10.77.0.1:18000/
x alpha curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://10.77.0.1:18001/

echo "@@lab 6"
docker compose -p "$P" -f compose.yaml down -v > /dev/null 2>&1
docker ps -a --filter name=ns00
docker network ls --filter name=ns00
