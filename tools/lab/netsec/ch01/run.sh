#!/usr/bin/env bash
# netsec 1장 실험 재실행 스크립트(작성 환경 전용). tools/check_lab.py가 원고의 lab 블록과 대조한다.
# ping 한 번의 ARP와 ICMP를 서버 쪽과 옆 컨테이너 쪽에서 캡처해 비교하고, MTU 경계를 확인한다.
set -euo pipefail
cd "$(dirname "$0")"
P=ns01
dc() { docker compose -p "$P" -f compose.yaml "$@"; }
trap 'dc down -v >/dev/null 2>&1 || true' EXIT
dc up -d >/dev/null 2>&1
sleep 10   # 컨테이너가 막 떴을 때 보내는 ARP 알림이 끝날 때까지 기다린다

echo "@@lab 1"
dc exec -T client cat /sys/class/net/eth0/address /sys/class/net/eth0/mtu

echo "@@lab 2"
dc exec -T client ip neigh | wc -l

dc exec -T -d cap sh -c 'tcpdump -n -t -e -l -i eth0 -c 4 arp or icmp > /tmp/server.txt 2>/dev/null'
dc exec -T -d neighbor sh -c 'timeout 8 tcpdump -n -t -e -l -i eth0 arp or icmp > /tmp/neighbor.txt 2>/dev/null'
sleep 2
dc exec -T client ping -c 1 -W 1 -e 7 server > /dev/null
CLIENT_NEIGH=$(dc exec -T client ip neigh)
SERVER_NEIGH=$(dc exec -T server ip neigh | cut -d' ' -f1-5)
NEIGHBOR_NEIGH=$(dc exec -T neighbor ip neigh | wc -l)
sleep 1

echo "@@lab 3"
dc exec -T cap cat /tmp/server.txt

echo "@@lab 4"
echo "$CLIENT_NEIGH"
echo "$SERVER_NEIGH"

echo "@@lab 5"
dc exec -T neighbor cat /tmp/neighbor.txt
echo "$NEIGHBOR_NEIGH"

echo "@@lab 6"
dc exec -T client ping -c 1 -W 1 -M do -s 1472 server > /dev/null && echo "1472 통과"
dc exec -T client ping -c 1 -W 1 -M do -s 1473 server 2>&1 > /dev/null || true
