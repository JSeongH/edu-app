#!/usr/bin/env bash
# netsec 2장 실험 재실행 스크립트(작성 환경 전용). tools/check_lab.py가 원고의 lab 블록과 대조한다.
# 라우터 컨테이너 안에 네임스페이스 호스트 h1, h2를 만들고 라우팅, TTL, 포워딩, 최장 접두사 일치, NAT를 확인한다.
set -euo pipefail
cd "$(dirname "$0")"
P=ns02
dc() { docker compose -p "$P" -f compose.yaml "$@"; }
trap 'dc down -v >/dev/null 2>&1 || true' EXIT
dc up -d >/dev/null 2>&1
dc exec -T router bash < topo.sh
dc exec -T router-nofwd bash < topo.sh
r() { dc exec -T router "$@" 2>&1 || true; }
h1() { dc exec -T router ip netns exec h1 "$@" 2>&1 || true; }

echo "@@lab 1"
r ip route
h1 ip route

echo "@@lab 2"
r ip -n h1 route add unreachable 172.16.2.128/25
h1 ip route get 172.16.2.100 | head -1
h1 ping -c 1 -W 1 172.16.2.200

echo "@@lab 3"
h1 ping -c 1 -W 1 -e 7 172.16.1.1 | grep -o 'ttl=[0-9]*'
h1 ping -c 1 -W 1 -e 7 172.16.2.20 | grep -o 'ttl=[0-9]*'

echo "@@lab 4"
h1 ping -c 1 -W 1 -e 7 -t 1 172.16.2.20 | grep From
h1 traceroute -n -q 1 -w 1 172.16.2.20 | tail -n +2 | awk '{print $1, $2}'

echo "@@lab 5"
dc exec -T router sysctl net.ipv4.ip_forward
dc exec -T router-nofwd sysctl net.ipv4.ip_forward
dc exec -T router-nofwd ip netns exec h1 ping -c 1 -W 1 -e 7 172.16.2.20 | grep -o '[0-9]* received' || true

echo "@@lab 6"
dc exec -T -d router sh -c 'ip netns exec h2 tcpdump -n -t -l -i eth0 -c 2 icmp > /tmp/before.txt 2>/dev/null'
sleep 2
h1 ping -c 1 -W 1 -e 8 172.16.2.20 > /dev/null
sleep 1
r cat /tmp/before.txt

echo "@@lab 7"
r nft add table ip lab
r nft add chain ip lab post '{ type nat hook postrouting priority srcnat; }'
r nft add rule ip lab post oifname "r-h2" masquerade
r nft list table ip lab
dc exec -T -d router sh -c 'ip netns exec h2 tcpdump -n -t -l -i eth0 -c 2 icmp > /tmp/after.txt 2>/dev/null'
sleep 2
h1 ping -c 1 -W 1 -e 9 172.16.2.20 > /dev/null
sleep 1
r cat /tmp/after.txt

echo "@@lab 8"
r grep 'id=9 ' /proc/net/nf_conntrack | awk '{print $6, $7, $11, $12}'
dc exec -T router ip netns exec h2 ping -c 1 -W 1 -e 10 172.16.1.10 | grep -o 'ttl=[0-9]*'

echo "@@lab 9"
r ip netns delete h1
r ip netns delete h2
r ip netns list
dc exec -T router ip -br link | awk '{print $1}' | cut -d@ -f1
