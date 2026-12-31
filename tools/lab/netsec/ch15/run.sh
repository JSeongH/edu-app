#!/usr/bin/env bash
# netsec 15장 실험 재실행 스크립트. 원고의 lab 블록 순서대로 @@lab k를 찍는다.
set -euo pipefail
cd "$(dirname "$0")"
C="docker compose -p ns15 -f compose.yaml"
trap '$C down -v >/dev/null 2>&1' EXIT
$C up -d >/dev/null 2>&1
sleep 2

echo "@@lab 1"
$C exec -T -d cap-off tcpdump -n -i eth0 -w /tmp/off.pcap tcp port 8080
sleep 1
$C exec -T attacker python3 /lab/syn.py 20 10.77.15.2 8080
sleep 2
$C exec -T srv-off ss -tan state syn-recv | tail -n +2 | wc -l

echo "@@lab 2"
$C exec -T cap-off pkill tcpdump
sleep 1
$C exec -T cap-off sh -c "tcpdump -n -t -r /tmp/off.pcap 2>/dev/null | grep -o 'Flags \[[^]]*\]' | sort | uniq -c"

echo "@@lab 3"
$C exec -T attacker nft -f /lab/attacker.nft
$C exec -T attacker python3 /lab/syn.py 20 10.77.15.2 8080
sleep 2
$C exec -T srv-off sh -c "ss -tan state syn-recv | awk 'NR>1 {split(\$4, a, \":\"); print a[1]}' | sort | uniq -c"
$C exec -T srv-off nstat -az TcpExtTCPReqQFullDrop

echo "@@lab 4"
$C exec -T client nc -zv -w 3 10.77.15.2 8080 2>&1 || true

echo "@@lab 5"
$C exec -T attacker python3 /lab/syn.py 20 10.77.15.3 8080
sleep 2
$C exec -T srv-on sh -c "ss -tan state syn-recv | tail -n +2 | wc -l"
$C exec -T client nc -zv -w 3 10.77.15.3 8080 2>&1 || true
$C exec -T srv-on nstat -az TcpExtSyncookiesSent TcpExtSyncookiesRecv

echo "@@lab 6"
$C exec -T client python3 /lab/conn.py 10.77.15.6 5

echo "@@lab 7"
$C exec -T client sh -c 'ping -c 20 -i 0.2 -q 10.77.15.6 | grep -o "[0-9]* received"'
$C exec -T guard nft list chain inet guard input
