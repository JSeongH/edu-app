#!/bin/sh
# 비밀번호 로그인을 한 번 시도한다. 사용법: sh /lab/try.sh 사용자 비밀번호
# 터미널에서 비밀번호를 손으로 치는 대신, ssh가 SSH_ASKPASS 프로그램에게 비밀번호를 묻게 한다.
printf '#!/bin/sh\necho "$TRY_PW"\n' > /tmp/askpass
chmod 700 /tmp/askpass
TRY_PW="$2" SSH_ASKPASS=/tmp/askpass SSH_ASKPASS_REQUIRE=force \
  ssh -o StrictHostKeyChecking=accept-new -o PubkeyAuthentication=no \
      -o NumberOfPasswordPrompts=1 "$1@server" id -un
