#!/bin/bash
# netsec 10장 실험: 대상 목록 확인, 안에서 본 듣는 소켓, 연결 스캔과 SYN 스캔, 응답 판정,
# 스캔 흔적 세기, 9장 방화벽 전후 비교, 버전 탐지, 불필요한 서비스 닫기.
set -euo pipefail
cd "$(dirname "$0")"
P="docker compose -p ns10 -f compose.yaml"
cleanup() { $P down -v >/dev/null 2>&1 || true; }
trap cleanup EXIT
$P up -d >/dev/null 2>&1
sleep 2
ex() { $P exec -T "$@"; }
PORTS=22,80,5432,6379,8080
SHOW='^PORT|/tcp|/udp|Not shown'
flags() { ex cap bash -c "tcpdump -r $1 -n -t 2>/dev/null | awk '{print \$2, \$3, \$4, \$5, \$6}' | sed -E 's/10\.77\.10\.3\.[0-9]+/10.77.10.3.N/'"; }

echo "@@lab 1"
ex scanner bash -c 'nmap -sL -n server scanner | grep "scan report"; nmap -sL -n 10.77.10.0/30 | grep "scan report"'

echo "@@lab 2"
ex server bash -c "ss -Htuln | awk '{print \$1, \$5}' | grep -v ' 127.0.0.11:' | sort"

echo "@@lab 3"
ex scanner nmap -n -sT -p $PORTS server | grep -E "$SHOW"

echo "@@lab 4"
ex -d cap tcpdump -i eth0 -n -U -w /tmp/connect.pcap 'tcp port 80'
sleep 2
ex scanner nmap -n -sT -p 80 server >/dev/null
sleep 1
ex cap pkill -INT tcpdump
sleep 1
flags /tmp/connect.pcap

echo "@@lab 5"
ex -d cap tcpdump -i eth0 -n -U -w /tmp/syn.pcap 'tcp port 80'
sleep 2
ex scanner nmap -n -sS -g 40000 -p 80 server >/dev/null
sleep 1
ex cap pkill -INT tcpdump
sleep 1
flags /tmp/syn.pcap

echo "@@lab 6"
$P logs --no-log-prefix server | grep -c "연결 받음"
ex scanner nmap -n -sS -p 5432 server | grep 5432/tcp
sleep 1
$P logs --no-log-prefix server | grep -c "연결 받음"

echo "@@lab 7"
ex scanner nmap -n -sS --reason -p $PORTS server | grep -E "$SHOW"

echo "@@lab 8"
ex scanner nmap -n -sU --reason -p 9998,9999 server | grep -E "$SHOW"

echo "@@lab 9"
ex -d cap tcpdump -i eth0 -n -U -w /tmp/sweep.pcap 'src host 10.77.10.3 and tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn'
sleep 2
ex scanner nmap -n -sS -p 1-1024 server | grep -E "$SHOW"
sleep 1
ex cap pkill -INT tcpdump
sleep 1
ex cap bash -c "tcpdump -r /tmp/sweep.pcap -n -t 2>/dev/null | awk '{split(\$2, s, \".\"); split(\$4, d, \".\"); print s[1] \".\" s[2] \".\" s[3] \".\" s[4], d[5]}' | sort -u | awk '{print \$1}' | uniq -c"

echo "@@lab 10"
ex server nft -f /lab/ruleset.nft
ex scanner nmap -n -sS --reason -p $PORTS server | grep -E "$SHOW"

echo "@@lab 11"
ex -d cap tcpdump -i eth0 -n -U -w /tmp/fw.pcap 'tcp port 8080 or tcp port 5432'
sleep 2
ex scanner nmap -n -sS -g 40000 -p 8080 server >/dev/null
ex scanner nmap -n -sS -g 40000 -p 5432 server >/dev/null
sleep 1
ex cap pkill -INT tcpdump
sleep 1
flags /tmp/fw.pcap

echo "@@lab 12"
ex scanner nmap -n -sU --reason -p 9998,9999 server | grep -E "$SHOW"

echo "@@lab 13"
ex scanner nmap -n -sV -p 80 server | grep -E "$SHOW"

echo "@@lab 14"
ex server pkill -f "http.server 8080"
ex server pkill -f echo.py
ex server pkill -f db.py
sleep 1
ex -d server python3 -u /lab/db.py 127.0.0.1
sleep 1
ex server bash -c "ss -Htuln | awk '{print \$1, \$5}' | grep -v ' 127.0.0.11:' | sort"

echo "@@lab 15"
ex server nft delete table inet filter
ex scanner nmap -n -sS --reason -p $PORTS server | grep -E "$SHOW"
ex server nft -f /lab/ruleset.nft
ex scanner nmap -n -sS --reason -p $PORTS server | grep -E "$SHOW"
