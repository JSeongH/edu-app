#!/usr/bin/env bash
# netsec 17장 실험 재실행 스크립트. 원고의 lab 블록 순서대로 @@lab k를 찍는다.
set -euo pipefail
cd "$(dirname "$0")"
C="docker compose -p ns17 -f compose.yaml"
trap '$C down -v >/dev/null 2>&1; rm -rf evidence' EXIT
$C up -d >/dev/null 2>&1
for i in $(seq 1 20); do $C exec -T web sh -c 'ss -tln | grep -q ":8080 "' 2>/dev/null && break; sleep 1; done
$C exec -T -d capture tcpdump -n -i eth0 -w /tmp/web.pcap tcp
sleep 1

echo "@@lab 1"
$C exec -T scanner nmap -n -sS -p 1-100,8080 10.77.17.2 | grep -E "open|Not shown"

echo "@@lab 2"
$C exec -T user curl -s -o /dev/null -w '%{http_code}\n' -d 'user=alice&password=correct-hrose' http://10.77.17.2:8080/login
$C exec -T user curl -s -o /dev/null -w '%{http_code}\n' -d 'user=alice&password=correct-horse' http://10.77.17.2:8080/login
$C exec -T guesser sh < guess.sh | sort | uniq -c

echo "@@lab 3"
$C logs --no-log-prefix web | grep '"result": "failure"' | grep -o '"src": "[^"]*"' | sort | uniq -c

echo "@@lab 4"
$C exec -T capture pkill tcpdump
sleep 1
$C exec -T capture sh -c "tcpdump -n -t -r /tmp/web.pcap 'tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn' 2>/dev/null | awk '{split(\$2, s, \".\"); split(\$4, d, \".\"); sub(\":\", \"\", d[5]); print s[1] \".\" s[2] \".\" s[3] \".\" s[4], d[5]}' | sort -u | awk '{print \$1}' | uniq -c"

echo "@@lab 5"
$C exec -T web nft -f - < contain.nft
$C exec -T guesser curl -s -o /dev/null -m 3 -w '%{http_code}\n' http://10.77.17.2:8080/ || true
$C exec -T user curl -s -o /dev/null -m 3 -w '%{http_code}\n' http://10.77.17.2:8080/

echo "@@lab 6"
mkdir -p evidence
$C logs --no-log-prefix web > evidence/web.jsonl
grep -c . evidence/web.jsonl
grep -o '"event": "[a-z]*"' evidence/web.jsonl | sort | uniq -c
