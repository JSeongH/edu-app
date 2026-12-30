#!/usr/bin/env bash
# netsec 14장 실험 재실행 스크립트(작성 환경 전용). tools/check_lab.py가 원고의 lab 블록과 대조한다.
# 같은 망에서 거짓 ARP 응답(scapy)으로 클라이언트의 ARP 표를 바꾸고, 경로에 선 공격자가
# 평문 HTTP를 보는 것, HTTPS는 인증서 검증으로 막히는 것, ARP 표 변화로 탐지하는 것을 확인한다.
# 공격자 컨테이너에는 서버 키와 루트 키가 없다(pki·trust 볼륨을 붙이지 않는다).
set -euo pipefail
cd "$(dirname "$0")"
C="docker compose -p ns14 -f compose.yaml"
trap '$C down -v >/dev/null 2>&1 || true' EXIT

$C up -d >/dev/null 2>&1
$C exec -T server bash /lab/mkcert.sh >/dev/null 2>&1
$C exec -T attacker sh -c 'cd /tmp && openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out evil.key && openssl req -x509 -new -key evil.key -subj "/CN=www.lab.test" -days 30 -addext "subjectAltName=DNS:www.lab.test" -out evil.crt' >/dev/null 2>&1
$C exec -T -d server openssl s_server -accept 443 -cert /pki/server.crt -key /pki/server.key -www -quiet
$C exec -T -d attacker openssl s_server -accept 443 -cert /tmp/evil.crt -key /tmp/evil.key -www -quiet
sleep 2

echo "@@lab 1"
$C exec -T server ls /pki
$C exec -T client ls /trust
$C exec -T attacker sh -c 'ls /tmp; ls /pki /trust 2>&1' || true
$C exec -T attacker cat /proc/sys/net/ipv4/conf/all/send_redirects /proc/sys/net/ipv4/conf/eth0/send_redirects

echo "@@lab 2"
$C exec -T client ping -c1 -W1 server >/dev/null
$C exec -T client ip neigh show 10.77.14.2 | cut -d' ' -f1-5

echo "@@lab 3"
$C exec -T -d attacker sh -c 'while true; do
  python3 /lab/poison.py 10.77.14.3 02:00:0a:4d:0e:03 10.77.14.2 1 >/dev/null
  python3 /lab/poison.py 10.77.14.2 02:00:0a:4d:0e:02 10.77.14.3 1 >/dev/null
  sleep 0.3
done'
$C exec -T attacker python3 /lab/poison.py 10.77.14.3 02:00:0a:4d:0e:03 10.77.14.2 3
$C exec -T attacker python3 /lab/poison.py 10.77.14.2 02:00:0a:4d:0e:02 10.77.14.3 3
$C exec -T client ping -c2 -W1 server >/dev/null
sleep 1
$C exec -T client ip neigh show 10.77.14.2 | cut -d' ' -f1-5

echo "@@lab 4"
$C exec -T -d attacker sh -c 'tcpdump -n -i eth0 -w /tmp/a.pcap tcp port 80 2>/dev/null'
sleep 1
$C exec -T client curl -sS -d "user=kim&password=hunter2" http://10.77.14.2/login
sleep 1
$C exec -T attacker pkill -INT tcpdump
sleep 1
$C exec -T attacker sh -c 'echo "공격자 캡처에서 hunter2 $(tcpdump -n -A -r /tmp/a.pcap tcp port 80 2>/dev/null | grep -c hunter2)회"'

echo "@@lab 5"
$C exec -T client sh -c 'curl -sS --cacert /trust/root.crt \
  --resolve www.lab.test:443:10.77.14.2 -o /dev/null -w "정상 서버(10.77.14.2): %{http_code}\n" https://www.lab.test/'
$C exec -T client sh -c 'echo -n "공격자(10.77.14.4): "; curl -sS --cacert /trust/root.crt \
  --resolve www.lab.test:443:10.77.14.4 https://www.lab.test/ 2>&1 | head -1'

echo "@@lab 6"
AFTER=$($C exec -T client ip neigh show 10.77.14.2 | awk '{print $5}')
printf 't1 10.77.14.2 02:00:0a:4d:0e:02\nt2 10.77.14.2 %s\n' "$AFTER" \
  | $C exec -T client python3 /lab/watch_arp.py
