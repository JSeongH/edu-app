#!/usr/bin/env bash
# netsec 3장 실험 재실행 스크립트(작성 환경 전용). tools/check_lab.py가 원고의 lab 블록과 대조한다.
# nc로 TCP 연결 하나를 맺고 끊으며 서버 쪽에서 캡처하고, 연결 상태, RST, UDP와 ICMP 포트 닫힘을 확인한다.
set -euo pipefail
cd "$(dirname "$0")"
P=ns03
dc() { docker compose -p "$P" -f compose.yaml "$@"; }
trap 'dc down -v >/dev/null 2>&1 || true' EXIT
dc up -d >/dev/null 2>&1
sleep 3

echo "@@lab 1"
dc exec -T -d server sh -c 'nc -l 9000 > /tmp/got.txt'
sleep 1
dc exec -T server ss -tln 'sport = :9000'

echo "@@lab 2"
dc exec -T -d cap sh -c 'tcpdump -n -t -i eth0 -U -c 8 -w /tmp/hs.pcap tcp port 9000 2>/dev/null'
sleep 2
printf 'hello\n' | dc exec -T client nc -N -p 40000 server 9000
sleep 1
dc exec -T server cat /tmp/got.txt

echo "@@lab 3"
dc exec -T cap sh -c 'tcpdump -n -t -r /tmp/hs.pcap 2>/dev/null' | cut -d, -f1

echo "@@lab 4"
dc exec -T client ss -tan state time-wait

echo "@@lab 5"
dc exec -T -d server sh -c 'nc -l 9001 > /dev/null'
sleep 1
dc exec -T -d client sh -c 'sleep 5 | nc -p 40001 server 9001'
sleep 1
dc exec -T server ss -tan state established
dc exec -T client ss -tan state established

echo "@@lab 6"
dc exec -T -d cap sh -c 'tcpdump -n -t -i eth0 -U -c 5 -w /tmp/misc.pcap "tcp port 9002 or udp or icmp" 2>/dev/null'
dc exec -T -d server sh -c 'nc -u -l 9003 > /tmp/udp.txt'
sleep 2
dc exec -T client nc -z -v -w 1 -p 40002 server 9002 2>&1 || true
printf 'ping\n' | dc exec -T client nc -u -w 1 -p 40003 server 9003
echo "종료 코드 $?"
printf 'ping\n' | dc exec -T client nc -u -w 1 -p 40004 server 9004
echo "종료 코드 $?"

echo "@@lab 7"
sleep 1
dc exec -T cap sh -c 'tcpdump -n -t -r /tmp/misc.pcap 2>/dev/null' | cut -d, -f1
dc exec -T server cat /tmp/udp.txt
