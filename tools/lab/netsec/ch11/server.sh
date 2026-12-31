#!/bin/bash
# 실험용 SSH 서버. 사용자 lab의 비밀번호는 이 실험에서만 쓰는 값이다.
useradd -m -s /bin/bash lab
echo 'lab:lab-pass-2026' | chpasswd
mkdir -p /run/sshd && ssh-keygen -A >/dev/null
# -D: 데몬이 되지 않고 앞에서 돈다. -e: 로그를 표준 오류로 보낸다(docker logs로 읽는다). -4: IPv4 주소만 쓴다.
exec /usr/sbin/sshd -D -e -4
