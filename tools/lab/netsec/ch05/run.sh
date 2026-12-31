#!/bin/bash
# netsec 5장 실험: 공격 표면 찾기·줄이기, 최소 권한 비교. 원고의 lab 블록 순서대로 @@lab k를 찍는다.
set -euo pipefail
cd "$(dirname "$0")"
P="docker compose -p ns05 -f compose.yaml"
cleanup() { $P down -v >/dev/null 2>&1 || true; }
trap cleanup EXIT
$P up -d >/dev/null 2>&1
sleep 2
ex() { $P exec -T "$@"; }

echo "@@lab 1"
ex server bash -c "ss -tlnH | awk '{print \$4}' | grep -v '^127.0.0.11:' | sort"

SCAN='for p in 22 80 5000 8080 9000; do
  if nc -z -w 1 10.77.5.2 $p 2>/dev/null; then echo "$p 열림"; else echo "$p 닫힘"; fi
done'
echo "@@lab 2"
ex client bash -c "$SCAN"

echo "@@lab 3"
ex client curl -s http://10.77.5.2:5000/
ex server curl -s http://127.0.0.1:9000/

echo "@@lab 4"
ex server pkill -f 'http.server 5000'
sleep 1
ex client bash -c "$SCAN"

echo "@@lab 5"
ex server id
ex server grep CapEff /proc/self/status
ex hardened id
ex hardened grep CapEff /proc/self/status

RAW='import socket
try:
    socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
    print("패킷 소켓 열림")
except PermissionError as e:
    print("거절:", e)'
echo "@@lab 6"
ex server python3 -c "$RAW"
ex hardened python3 -c "$RAW"
ex hardened tcpdump -c 1 -i eth0 2>&1 || true
ex hardened touch /tmp/note.txt 2>&1 || true
