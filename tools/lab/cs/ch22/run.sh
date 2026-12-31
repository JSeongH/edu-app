#!/usr/bin/env bash
# cs 22장 lab 블록 재실행 스크립트(작성 환경 전용).
# 원고의 bash 블록은 학습자가 WSL·Linux에서 sudo로 친다. 이 스크립트는 작성 환경의 호스트(root)에서
# 같은 명령을 sudo 없이 실행한다. 마지막 블록만 Docker를 쓰며, --rm으로 띄운 컨테이너는 끝나면 지워진다.
set -euo pipefail
export LC_ALL=C.UTF-8

echo "@@lab 1"
ls /proc/self/ns

echo "@@lab 2"
unshare --fork --pid --mount-proc ps -o pid,ppid,comm

echo "@@lab 3"
unshare --fork --pid --mount-proc sh -c 'sleep 1 & ps -o pid,ppid,comm; wait'

echo "@@lab 4"
unshare --uts sh -c 'hostname lab-demo; echo "안: $(hostname)"'
if [ "$(hostname)" = lab-demo ]; then echo "밖: 바뀜"; else echo "밖: 그대로"; fi

echo "@@lab 5"
unshare --net awk -F: 'NR > 2 { gsub(/ /, "", $1); print $1 }' /proc/net/dev

echo "@@lab 6"
for pair in uts:--uts net:--net mnt:--mount ipc:--ipc; do
  ns=${pair%%:*}; flag=${pair#*:}
  before=$(readlink /proc/self/ns/$ns)
  after=$(unshare $flag readlink /proc/self/ns/$ns)
  if [ "$before" = "$after" ]; then echo "$ns 같음"; else echo "$ns 다름"; fi
done

docker pull -q ubuntu:24.04 >/dev/null 2>&1 || true   # 처음 받을 때 나오는 안내가 출력에 섞이지 않게 한다
echo "@@lab 7"
docker run --rm ubuntu:24.04 unshare --fork --pid --mount-proc ps 2>&1 || true
