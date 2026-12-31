#!/usr/bin/env bash
# netsec 4장 실험 재실행 스크립트(작성 환경 전용). tools/check_lab.py가 원고의 lab 블록과 대조한다.
# 실험망 DNS(dnsmasq)에 이름을 묻고, 평문 HTTP 세션 로그인을 서버 쪽(cap)과 옆 컨테이너(neighbor)에서 캡처해 비교한다.
set -euo pipefail
cd "$(dirname "$0")"
P=ns04
dc() { docker compose -p "$P" -f compose.yaml "$@"; }
trap 'dc down -v >/dev/null 2>&1 || true' EXIT
dc up -d >/dev/null 2>&1
sleep 3

echo "@@lab 1"
dc exec -T client dig @10.77.4.2 www.lab.test +noall +answer
dc exec -T client dig @10.77.4.2 shop.lab.test +noall +answer

echo "@@lab 2"
dc exec -T client sh -c 'dig @10.77.4.2 www.lab.test | grep -o -E "status: [A-Z]+|flags: [a-z ]+"
dig @10.77.4.2 nope.lab.test | grep -o -E "status: [A-Z]+|flags: [a-z ]+"
dig @10.77.4.2 example.com | grep -o "status: [A-Z]*"'

echo "@@lab 3"
dc logs dns --no-log-prefix | grep -E "upstream|query|config"

dc exec -T -d dns sh -c 'tcpdump -n -t -i eth0 -U -c 2 -w /tmp/dns.pcap udp port 53 2>/dev/null'
sleep 2
dc exec -T client dig @10.77.4.2 -b 10.77.4.4#40053 +noedns +noadflag +short www.lab.test >/dev/null   # 원고에서는 sample
sleep 1

echo "@@lab 4"
dc exec -T dns sh -c 'tcpdump -n -t -r /tmp/dns.pcap 2>/dev/null' | cut -d' ' -f1-4,6-

echo "@@lab 5"
dc exec -T client sh -c 'curl -sS -v http://www.lab.test/memo 2>&1 | grep -E "^[<>]" | grep -v "^< Date"'

echo "@@lab 6"
dc exec -T client sh -c 'curl -sS -c /tmp/jar -d "user=kim&password=hunter2" http://www.lab.test/login
curl -sS http://www.lab.test/memo
curl -sS -b /tmp/jar http://www.lab.test/memo'

echo "@@lab 7"
dc exec -T -d cap tcpdump -n -i eth0 -U -w /tmp/web.pcap tcp port 80
dc exec -T -d neighbor sh -c 'timeout 10 tcpdump -n -l -A -i eth0 > /tmp/n.txt 2>/dev/null'
sleep 2
dc exec -T client sh -c 'curl -sS -c /tmp/jar2 -d "user=kim&password=hunter2" http://www.lab.test/login
curl -sS -b /tmp/jar2 http://www.lab.test/memo'
sleep 1
dc exec -T cap pkill -INT tcpdump
sleep 1

echo "@@lab 8"
dc exec -T cap sh -c 'tcpdump -n -A -r /tmp/web.pcap 2>/dev/null | grep -a -o -E "password=[a-z0-9]+|Set-Cookie: sid=|^Cookie: sid="'
dc exec -T cap sh -c 'tcpdump -n -A -r /tmp/web.pcap 2>/dev/null | grep -a -o "sid=[0-9a-f]*" | sort -u | wc -l'

echo "@@lab 9"
SID=$(dc exec -T cap sh -c 'tcpdump -n -A -r /tmp/web.pcap 2>/dev/null | grep -a -o -m1 "sid=[0-9a-f]*"')
dc exec -T neighbor curl -sS -b "$SID" http://10.77.4.3/memo

echo "@@lab 10"
sleep 10   # neighbor의 timeout 10 캡처가 끝날 때까지
dc exec -T cap sh -c 'tcpdump -n -A -r /tmp/web.pcap 2>/dev/null | grep -a -c hunter2'
dc exec -T neighbor grep -a -c hunter2 /tmp/n.txt || true

echo "@@lab 11"
dc exec -T client curl -sS -b /tmp/jar2 -X POST http://www.lab.test/logout
dc exec -T neighbor curl -sS -b "$SID" http://10.77.4.3/memo
