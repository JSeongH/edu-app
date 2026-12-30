#!/bin/bash
# netsec 11장 실험 재실행 스크립트. 원고의 lab 블록 순서대로 @@lab k를 찍는다.
# sshd 기본 설정과 로그, 손으로 재현한 로그인 실패 세기, 키 인증과 StrictModes,
# 비밀번호 로그인 끄기와 그 뒤의 로그.
set -euo pipefail
cd "$(dirname "$0")"
P="docker compose -p ns11 -f compose.yaml"
cleanup() { $P down -v >/dev/null 2>&1 || true; }
trap cleanup EXIT
$P up -d >/dev/null 2>&1
for i in $(seq 1 20); do $P logs server 2>/dev/null | grep -q "Server listening" && break; sleep 1; done
ex() { $P exec -T "$@"; }
# 원고 11-6절의 sshlog와 같다. 출발지 포트(5자리)와 키 지문은 실행마다 달라 바꾼다.
sshlog() { $P logs --no-log-prefix server 2>&1 | sed -E 's/port [0-9]{5}/port N/; s/SHA256:[A-Za-z0-9+\/]+/SHA256:…/'; }
KEYS='^(passwordauthentication|kbdinteractiveauthentication|pubkeyauthentication|permitrootlogin|maxauthtries|allowusers|strictmodes) '

echo "@@lab 1"
sshlog
ex server sshd -T | grep -E "$KEYS"

echo "@@lab 2"
ex client sh /lab/try.sh lab lab-pass-2025 2>&1 || true
ex client sh /lab/try.sh lab lab-pass-2026 2>&1

echo "@@lab 3"
for u in root admin test lab; do ex intruder sh /lab/try.sh $u lab-guess 2>&1 || true; done

echo "@@lab 4"
sleep 1
sshlog | grep -E "Failed|Invalid|Accepted"

echo "@@lab 5"
sshlog | grep "Failed password" | awk '{print $(NF-3)}' | sort | uniq -c

echo "@@lab 6"
ex client ssh-keygen -t ed25519 -N '' -q -f /root/.ssh/id_ed25519
ex client cat /root/.ssh/id_ed25519.pub | ex server sh -c 'install -d -m 700 -o lab -g lab /home/lab/.ssh && cat > /home/lab/.ssh/authorized_keys && chown lab:lab /home/lab/.ssh/authorized_keys && chmod 600 /home/lab/.ssh/authorized_keys'
ex server stat -c '%a %U %n' /home/lab/.ssh /home/lab/.ssh/authorized_keys
ex client ssh -o BatchMode=yes lab@server id -un

echo "@@lab 7"
ex server chmod 666 /home/lab/.ssh/authorized_keys
ex client ssh -o BatchMode=yes lab@server id -un 2>&1 || true
sleep 1
sshlog | grep "Authentication refused"
ex server chmod 600 /home/lab/.ssh/authorized_keys

echo "@@lab 8"
ex server sh -c 'cp /lab/hardening.conf /etc/ssh/sshd_config.d/50-hardening.conf && sshd -t && kill -HUP 1'
sleep 2
ex server sshd -T | grep -E "$KEYS"

echo "@@lab 9"
ex client sh /lab/try.sh lab lab-pass-2026 2>&1 || true
for u in root admin lab; do ex intruder sh /lab/try.sh $u lab-guess 2>&1 || true; done
ex client ssh -o BatchMode=yes lab@server id -un

echo "@@lab 10"
sleep 1
sshlog | sed -n '/Received SIGHUP/,$p' | grep -vE "Received disconnect|Disconnected from"

echo "@@lab 11"
sshlog | sed -n '/Received SIGHUP/,$p' | grep -c "Failed password" || true
sshlog | sed -n '/Received SIGHUP/,$p' | grep "\[preauth\]" | awk '{print $(NF-3)}' | sort | uniq -c
