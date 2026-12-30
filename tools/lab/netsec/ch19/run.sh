#!/usr/bin/env bash
# netsec 19장 실험 재실행 스크립트. 원고의 lab 블록 순서대로 @@lab k를 찍는다.
set -euo pipefail
cd "$(dirname "$0")"
C="docker compose -p ns19 -f compose.yaml"
SSH="-o BatchMode=yes -o PreferredAuthentications=none -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=3"
trap '$C down -v >/dev/null 2>&1; rm -rf pki' EXIT

echo "@@lab 1"
mkdir -p pki
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/pki:/pki" -v "$PWD/make-certs.sh:/make-certs.sh:ro" netsec-lab:1 sh /make-certs.sh
$C up -d >/dev/null 2>&1
for s in "shop-before 8080" "shop-before 22" "shop-after 8443" "shop-after 9443" "shop-after 22"; do
  set -- $s
  for i in $(seq 1 30); do $C exec -T "$1" sh -c "ss -tln | grep -q ':$2 '" 2>/dev/null && break; sleep 1; done
done

echo "@@lab 2"
$C exec -T auditor nmap -n -sS -p 1-10000 shop-before shop-after | grep -E "report for|open|Not shown"

echo "@@lab 3"
$C exec -T auditor ssh $SSH root@shop-before 2>&1 || true
$C exec -T auditor ssh $SSH root@shop-after 2>&1 || true

echo "@@lab 4"
$C exec -T -d cap-before tcpdump -n -i eth0 -w /tmp/login.pcap tcp port 8080
$C exec -T -d cap-after tcpdump -n -i eth0 -w /tmp/login.pcap tcp port 8443
sleep 1
$C exec -T auditor curl -s -o /dev/null -w '%{http_code}\n' -d 'user=alice&password=correct-horse' http://shop-before:8080/login
$C exec -T auditor curl -s -o /dev/null -w '%{http_code}\n' --cacert /pki/ca.pem -d 'user=alice&password=correct-horse' https://shop-after:8443/login
sleep 1
$C exec -T cap-before pkill tcpdump
$C exec -T cap-after pkill tcpdump
sleep 1
$C exec -T cap-before sh -c 'tcpdump -n -A -r /tmp/login.pcap 2>/dev/null | grep -c "correct-horse"' || true
$C exec -T cap-after sh -c 'tcpdump -n -A -r /tmp/login.pcap 2>/dev/null | grep -c "correct-horse"' || true

echo "@@lab 5"
$C exec -T auditor curl -s "http://shop-before:8080/search?q=%25'%20OR%20hidden=1%20--"
$C exec -T auditor curl -s --cacert /pki/ca.pem "https://shop-after:8443/search?q=%25'%20OR%20hidden=1%20--"
$C exec -T auditor curl -s "http://shop-before:8080/search?q=%3Cscript%3Ex%3C/script%3E"
$C exec -T auditor curl -s --cacert /pki/ca.pem "https://shop-after:8443/search?q=%3Cscript%3Ex%3C/script%3E"

echo "@@lab 6"
$C exec -T auditor python3 /lab/audit.py

echo "@@lab 7"
$C exec -T auditor curl -sS -m 3 http://shop-before:9000/
$C exec -T auditor nc -zv -w 2 10.77.19.18 9443 2>&1 || true
$C exec -T admin curl -sS -m 3 --cacert /pki/ca.pem https://shop-after:9443/ 2>&1 || true
$C exec -T admin curl -sS --cacert /pki/ca.pem --cert /pki/admin.pem --key /pki/admin.key https://shop-after:9443/

echo "@@lab 8"
$C exec -T admin ssh $SSH root@shop-after 2>&1 || true
$C exec -T admin ssh -i /pki/admin_ssh -o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR root@shop-after id -un
$C exec -T shop-before sshd -T | grep -E "^(passwordauthentication|listenaddress)"
$C exec -T shop-after sshd -T | grep -E "^(passwordauthentication|listenaddress)"

echo "@@lab 9"
$C logs --no-log-prefix shop-before | grep -c "password=correct-horse" || true
$C logs --no-log-prefix shop-after | grep -c "correct-horse" || true
$C logs --no-log-prefix shop-before | grep "result=failure" | grep -o "src=[0-9.]*" | sort | uniq -c
$C logs --no-log-prefix shop-after | grep -E '"result": "(failure|limited)"' | grep -o '"src": "[^"]*"' | sort | uniq -c
$C logs --no-log-prefix shop-after | grep -o '"result": "[a-z]*"' | sort | uniq -c
