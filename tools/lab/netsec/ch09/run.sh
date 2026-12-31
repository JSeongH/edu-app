#!/bin/bash
# netsec 9장 실험: nftables 상태 기반 입력 필터, inet 계열 규칙 번역, 규칙 순서, 출발지 NAT(마스커레이드), forward 필터, Docker가 넣은 nat 표.
set -euo pipefail
cd "$(dirname "$0")"
P="docker compose -p ns09 -f compose.yaml"
cleanup() { $P down -v >/dev/null 2>&1 || true; }
trap cleanup EXIT
$P up -d >/dev/null 2>&1
sleep 2
ex() { $P exec -T "$@"; }
PROBE='for p in 80 8080 5432; do nc -zv -w 2 10.77.9.2 $p 2>&1; done'

echo "@@lab 1"
ex server nft list tables
ex client bash -c "$PROBE"

echo "@@lab 2"
ex server nft -f /lab/ruleset.nft
ex server nft list table inet filter

echo "@@lab 3"
ex server bash -c 'nft -c --debug=netlink add rule inet filter input ip protocol icmp accept | sed -n 2,3p'
ex server bash -c 'nft -c --debug=netlink add rule inet filter input tcp dport 80 accept | sed -n 2,3p'

echo "@@lab 4"
ex client bash -c "$PROBE" || true

echo "@@lab 5"
ex -d cap tcpdump -i eth0 -n -U -w /tmp/fw.pcap 'tcp port 8080 or tcp port 5432'
sleep 2
ex client bash -c 'nc -z -w 2 -p 40080 10.77.9.2 8080; nc -z -w 2 -p 40432 10.77.9.2 5432' || true
sleep 1
ex cap pkill -INT tcpdump
sleep 1
ex cap bash -c "tcpdump -r /tmp/fw.pcap -n -t 2>/dev/null | awk '{print \$2, \$3, \$4, \$5, \$6}'"

echo "@@lab 6"
ex server nft list chain inet filter input | grep counter

echo "@@lab 7"
ex server nft insert rule inet filter input tcp dport 80 drop
ex server nft list chain inet filter input | sed -n 3,5p
ex client nc -zv -w 2 10.77.9.2 80 2>&1 || true
ex server nft -f /lab/ruleset.nft
ex client nc -zv -w 2 10.77.9.2 80 2>&1

# 원고의 출력은 호스트의 bridge-nf-call-iptables가 1일 때의 것이다(9-9절). 아니면 lab 8에 SYN 한 줄이 더 나온다.
echo "@@lab 8"
ex gw bash /lab/gw.sh
ex gw sysctl net.ipv4.ip_forward
ex -d cap tcpdump -i eth0 -n -U -w /tmp/nat.pcap 'tcp port 80 and tcp[tcpflags] & tcp-syn != 0'
sleep 2
ex gw ip netns exec inside nc -zv -w 2 -p 40050 10.77.9.2 80 2>&1 || true
sleep 1
ex cap pkill -INT tcpdump
sleep 1
ex cap bash -c "tcpdump -r /tmp/nat.pcap -n -t 2>/dev/null | awk '{print \$2, \$3, \$4, \$5, \$6}' | sort -u"

echo "@@lab 9"
ex gw nft -f /lab/nat.nft
ex gw nft list table ip lab_nat
ex -d cap tcpdump -i eth0 -n -U -w /tmp/nat2.pcap 'tcp port 80 and tcp[tcpflags] & tcp-syn != 0'
sleep 2
ex gw ip netns exec inside nc -zv -w 2 -p 40051 10.77.9.2 80 2>&1
sleep 1
ex cap pkill -INT tcpdump
sleep 1
ex cap bash -c "tcpdump -r /tmp/nat2.pcap -n -t 2>/dev/null | awk '{print \$2, \$3, \$4, \$5, \$6}' | sort -u"

echo "@@lab 10"
ex -d gw ip netns exec inside python3 -m http.server 8000 --bind 192.168.50.2
sleep 2
ex gw ip netns exec outside nc -zv -w 2 192.168.50.2 8000 2>&1
ex gw nft -f /lab/forward.nft
ex gw ip netns exec outside nc -zv -w 2 192.168.50.2 8000 2>&1 || true
ex gw ip netns exec inside nc -zv -w 2 -p 40052 10.77.9.2 80 2>&1
ex gw nft list chain inet lab_fwd forward | grep counter

echo "@@lab 11"
ex gw bash -c 'nft list tables; getent hosts server || echo "이름 풀이 실패"
nft flush ruleset; nft list tables; getent hosts server || echo "이름 풀이 실패"'
