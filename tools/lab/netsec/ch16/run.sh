#!/usr/bin/env bash
# netsec 16장 실험 재실행 스크립트. 원고의 lab 블록 순서대로 @@lab k를 찍는다.
set -euo pipefail
cd "$(dirname "$0")"
C="docker compose -p ns16 -f compose.yaml"
trap '$C down -v >/dev/null 2>&1' EXIT
$C up -d >/dev/null 2>&1
for i in $(seq 1 20); do $C logs server 2>/dev/null | grep -q "Server listening" && break; sleep 1; done
$C cp send_udp.py client:/root/send_udp.py >/dev/null 2>&1

echo "@@lab 1"
$C exec -T server sh -c 'ip link add vx0 address 02:00:00:00:42:01 type vxlan id 42 remote 10.77.16.3 dstport 4789 srcport 4789 4790 dev eth0 2>/dev/null && ip addr add 192.168.42.1/24 dev vx0 && ip link set vx0 up'
$C exec -T client sh -c 'ip link add vx0 address 02:00:00:00:42:02 type vxlan id 42 remote 10.77.16.2 dstport 4789 srcport 4789 4790 dev eth0 2>/dev/null && ip addr add 192.168.42.2/24 dev vx0 && ip link set vx0 up'
$C exec -T -d capture tcpdump -n -i eth0 -c 3 -w /tmp/vx.pcap 'udp port 4789 and udp[28:2] != 0x86dd'
sleep 1
$C exec -T client python3 /root/send_udp.py
sleep 2
$C exec -T capture sh -c 'tcpdump -n -t -r /tmp/vx.pcap 2>/dev/null'

echo "@@lab 2"
$C exec -T capture sh -c 'tcpdump -n -A -r /tmp/vx.pcap 2>/dev/null | grep -c hunter2'

echo "@@lab 3"
$C exec -T client sh -c 'ip link show vx0 | grep -o "mtu [0-9]*"'
$C exec -T client sh -c 'ping -c 1 -W 1 -M do -s 1422 192.168.42.1 | grep -o "[0-9]* received"'
$C exec -T client sh -c 'ping -c 1 -W 1 -M do -s 1423 192.168.42.1 2>&1 | grep "local error"' || true

echo "@@lab 4"
$C exec -T client curl -sS -m 3 http://10.77.16.2:8080/ 2>&1 || true
$C exec -T client ssh-keygen -t ed25519 -N '' -q -f /root/.ssh/id_ed25519
$C exec -T client cat /root/.ssh/id_ed25519.pub | $C exec -T server sh -c 'install -d -m 700 -o lab -g lab /home/lab/.ssh && cat > /home/lab/.ssh/authorized_keys && chown lab:lab /home/lab/.ssh/authorized_keys && chmod 600 /home/lab/.ssh/authorized_keys'
$C exec -T -d capture tcpdump -n -i eth0 -w /tmp/eth0.pcap tcp
$C exec -T -d capture tcpdump -n -i lo -w /tmp/lo.pcap tcp
sleep 1
$C exec -T client ssh -f -N -o StrictHostKeyChecking=accept-new -o ExitOnForwardFailure=yes -L 9000:127.0.0.1:8080 lab@10.77.16.2 2>&1
$C exec -T client curl -sS http://127.0.0.1:9000/

echo "@@lab 5"
sleep 1
$C exec -T capture pkill tcpdump
sleep 1
$C exec -T capture sh -c 'for f in eth0 lo; do printf "%s: " "$f"; tcpdump -n -A -r /tmp/$f.pcap 2>/dev/null | grep -c "REPORT-Q4"; done'

echo "@@lab 6"
$C exec -T client pkill -f "ssh -f"
echo "AllowTcpForwarding no" | $C exec -T server sh -c 'cat > /etc/ssh/sshd_config.d/10-lab.conf && sshd -t && kill -HUP 1'
sleep 2
$C exec -T client ssh -f -N -o ExitOnForwardFailure=yes -L 9000:127.0.0.1:8080 lab@10.77.16.2 2>&1
$C exec -T client curl -sS -m 3 http://127.0.0.1:9000/ 2>&1 || true
sleep 1
$C logs --no-log-prefix server 2>&1 | grep "refused local port forward" | sed -E 's/originator 127\.0\.0\.1 port [0-9]+/originator 127.0.0.1 port N/'
