---
title: ssh로 원격 서버 쓰기
description: ssh로 다른 컴퓨터에 접속해 명령을 실행하고, 키로 로그인하고, 파일을 옮기고, 원격 서버의 포트를 내 컴퓨터로 가져온다.
chapter: 13
order: 13
minutes:
  read: 35
  practice: 30
prerequisites: [0, 1, 2, 4, 9, 11, 12]
objectives:
  - text: 처음 접속할 때 서버의 지문을 확인하는 이유를 설명한다.
    check: quiz
  - text: 키 한 쌍으로 비밀번호 없이 로그인하고 개인 키를 지킨다.
    check: quiz
  - text: 접속 설정에 이름을 붙이고 원격 명령과 파일 복사를 실행한다.
    check: quiz
  - text: 포트 전달로 원격 서버를 내 컴퓨터에서 열고, 접속을 끊어도 서버를 유지한다.
    check: quiz
---

AI 모델을 학습하거나 서비스를 띄우는 컴퓨터는 대개 내 노트북이 아니다. 학교 GPU 서버, 클라우드의 가상 컴퓨터처럼 멀리 있는 컴퓨터에 들어가 명령을 실행한다. 이때 쓰는 도구가 **ssh**(secure shell)다. 9-4절에서 Git 원격 저장소에 SSH 키를 등록했던 바로 그 도구다. 이번에는 원격 컴퓨터의 셸을 직접 쓴다.

이 장의 명령은 접속할 서버가 있어야 실행할 수 있다. 학교나 회사에서 받은 서버 주소와 사용자 이름을 쓴다. 예에서는 사용자 `student`, 서버 `lab.example.com`이라고 적는다. 서버가 없으면 읽고 문제를 푼 뒤, 서버가 생겼을 때 따라 한다. Windows Git Bash, macOS, Linux에는 ssh가 들어 있다. 읽기 35분, 따라 하기 30분을 잡는다.

![내 컴퓨터에는 개인 키와 known_hosts가, 원격 서버에는 공개 키를 넣은 authorized_keys가 있다. ssh -N -L 9000:127.0.0.1:8000 lab은 내 컴퓨터의 9000번을 ssh 연결 안으로 보내 원격의 127.0.0.1:8000 서버에 잇는다](/figures/terminal-git/ch13_ssh_tunnel.svg)

**그림 설명.** 위쪽은 13-1·13-2절이다. 내 컴퓨터에는 개인 키 `~/.ssh/id_ed25519`와 서버 지문을 저장한 `~/.ssh/known_hosts`가 있고, 원격 서버에는 공개 키를 넣은 `~/.ssh/authorized_keys`가 있다. 개인 키는 내 컴퓨터를 떠나지 않는다. 아래쪽은 13-4절의 포트 전달이다. 내 컴퓨터의 9000번으로 보낸 요청이 ssh 연결 안을 지나 원격에서 `127.0.0.1:8000`으로만 듣는 서버에 닿는다. 원격 서버는 바깥에 열리지 않는다.

## 13-1. 처음 접속하기: 지문 확인

접속 명령은 `ssh 사용자@서버`다. 서버가 기본 22번이 아닌 포트에서 ssh를 받는다면 `-p 포트`를 붙인다.

~~~bash
ssh student@lab.example.com
~~~

처음 접속하면 아래처럼 묻는다.

~~~output
The authenticity of host 'lab.example.com (203.0.113.10)' can't be established.
ED25519 key fingerprint is SHA256:Wb0s….
This key is not known by any other names.
Are you sure you want to continue connecting (yes/no/[fingerprint])?
~~~

서버도 자기만의 키 한 쌍을 가지고 있고, 접속할 때마다 그 키로 자기가 맞다고 증명한다. **지문**(fingerprint)은 그 서버 키를 짧게 줄인 값이다. 처음에는 내 컴퓨터가 이 서버의 키를 모르므로 사람에게 묻는다. 서버 관리자에게 받은 지문과 같을 때만 `yes`를 친다. 같으면 내 컴퓨터의 `~/.ssh/known_hosts`에 이 서버의 키가 저장되고, 다음부터는 묻지 않는다.

지문을 확인하지 않고 `yes`를 치면, 누군가 중간에서 서버인 척하고 있어도 알 수 없다. 그 가짜 서버에 비밀번호를 입력하게 된다. 반대로 예전에 잘 접속하던 서버에서 갑자기 `REMOTE HOST IDENTIFICATION HAS CHANGED`라는 경고가 나오면 접속을 멈추고 관리자에게 서버를 다시 설치했는지 묻는다. 경고를 없애려고 `known_hosts`의 줄부터 지우지 않는다.

접속하면 프롬프트가 원격 컴퓨터의 것으로 바뀐다. 이제 치는 명령은 원격에서 실행된다. 1장의 `pwd`, `ls`로 어디에 있는지부터 확인한다. 끝낼 때는 `exit`를 친다.

~~~bash
pwd
ls
exit
~~~

::quiz{id="ch13-i01"}

::quiz{id="ch13-i02"}

## 13-2. 키로 로그인하기

비밀번호 대신 **키 한 쌍**으로 로그인할 수 있다. 9-4절에서 만든 것과 같은 키다. 아직 없다면 만든다. 저장 위치는 엔터로 기본값을 받는다. **암호 문구**(passphrase)를 정하면 개인 키 파일을 누가 가져가도 바로 쓰지 못한다.

~~~bash
ssh-keygen -t ed25519 -C "student@laptop"
ls ~/.ssh
~~~

`id_ed25519`(개인 키)와 `id_ed25519.pub`(공개 키)가 생긴다. **공개 키는 서버에 두고, 개인 키는 내 컴퓨터를 떠나지 않는다.** 공개 키는 자물쇠, 개인 키는 그 자물쇠를 여는 열쇠라고 생각하자. 자물쇠는 여러 서버에 달아도 되지만 열쇠는 누구에게도 보내지 않는다. 메신저, 메일, 저장소, 질문 글에 개인 키를 붙여 넣지 않는다.

서버에 공개 키를 두는 곳은 서버 쪽 `~/.ssh/authorized_keys` 파일이다. 아직 비밀번호로 접속할 수 있다면 아래 한 줄로 공개 키를 덧붙인다. 왼쪽은 내 컴퓨터의 공개 키를 읽고, 파이프(4-3절)로 원격 명령에 넘긴다. 원격 명령은 폴더를 만들고 권한을 좁힌 뒤 파일 끝에 덧붙인다.

~~~bash
cat ~/.ssh/id_ed25519.pub | ssh student@lab.example.com 'mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys'
~~~

macOS와 Linux에는 같은 일을 하는 `ssh-copy-id student@lab.example.com`도 있다. 클라우드 서버는 만들 때 화면에서 공개 키를 붙여 넣게 하는 경우가 많다. 어느 쪽이든 `.pub` 파일의 내용만 넘긴다.

이제 `ssh student@lab.example.com`이 비밀번호를 묻지 않는다. 암호 문구를 정했다면 그것을 묻는다. 매번 치기 번거로우면 **ssh 에이전트**에 한 번 등록해 둔다. 에이전트는 이 터미널 세션 동안 풀어 둔 키를 기억한다.

~~~bash
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519
~~~

개인 키 파일의 권한이 넓으면 ssh가 `UNPROTECTED PRIVATE KEY FILE`이라며 쓰지 않는다. 다른 사용자가 읽을 수 있는 키는 이미 안전하지 않다고 보기 때문이다. `chmod 600 ~/.ssh/id_ed25519`로 나만 읽고 쓰게 한다.

::quiz{id="ch13-i03"}

::quiz{id="ch13-i04"}

## 13-3. 접속에 이름 붙이기, 명령과 파일 보내기

서버 주소, 사용자, 포트, 키를 매번 치는 대신 `~/.ssh/config`에 이름을 붙여 둔다. `Host` 뒤의 이름은 내가 정한다.

~~~bash
cat >> ~/.ssh/config <<'EOF'
Host lab
    HostName lab.example.com
    User student
    Port 22
    IdentityFile ~/.ssh/id_ed25519
EOF
chmod 600 ~/.ssh/config
ssh -G lab | grep -E '^(hostname|user|port) '
~~~

~~~output
user student
hostname lab.example.com
port 22
~~~

`cat >> 파일 <<'EOF'`는 `EOF`가 나오는 줄까지를 파일 끝에 덧붙인다. `ssh -G 이름`은 접속하지 않고 그 이름에 적용될 설정을 보여 준다. 설정 파일에 오타가 없는지 확인할 때 쓴다. 이제 `ssh lab`만 치면 된다. 이 설정은 `scp`와 Git의 SSH 주소에도 그대로 쓰인다.

ssh 뒤에 명령을 붙이면 로그인한 셸을 열지 않고 그 명령만 원격에서 실행한 뒤 돌아온다. 결과는 내 화면에 나온다.

~~~bash
ssh lab 'pwd; df -h ~'
~~~

명령을 작은따옴표로 감싸야 `~`나 `$변수`가 내 컴퓨터가 아니라 원격에서 펼쳐진다. 11-4절의 따옴표 규칙과 같다.

파일을 옮길 때는 `scp 보낼곳 받을곳`을 쓴다. 원격 쪽은 `이름:경로`로 적는다. `cp`(2장)와 순서가 같다.

~~~bash
cd ~/terminal-git-course
printf '%s\n' '실험 메모' > notes.txt
scp notes.txt lab:~/
ssh lab 'cat ~/notes.txt'
scp lab:~/notes.txt ./copy.txt
cat copy.txt
~~~

~~~output
실험 메모
실험 메모
~~~

`scp`는 받는 쪽에 같은 이름의 파일이 있으면 묻지 않고 덮어쓴다. 폴더 전체를 보낼 때는 `scp -r`을 쓴다. 파일이 많거나 자주 맞춰야 하면 바뀐 부분만 보내는 `rsync`를 쓰기도 한다. Git으로 관리하는 코드라면 scp로 옮기기보다 원격에서 `git clone`이나 `git pull`(9장)을 하는 편이 어떤 판이 올라갔는지 분명하다.

::quiz{id="ch13-i05"}

::quiz{id="ch13-i06"}

## 13-4. 원격 서버를 내 컴퓨터에서 열기: 포트 전달

원격 컴퓨터에서 AI 과목 50장의 API나 Jupyter를 띄웠다고 하자. 12-4절대로 `127.0.0.1`에만 열었다면 원격 컴퓨터 자신만 접속할 수 있다. 공개 주소로 열면 인터넷의 누구나 시도할 수 있다. 둘 다 원하지 않을 때 쓰는 방법이 **포트 전달**(port forwarding)이다.

~~~bash
ssh -N -L 9000:127.0.0.1:8000 lab
~~~

`-L 9000:127.0.0.1:8000`은 “내 컴퓨터의 9000번 포트로 들어온 연결을 ssh 연결 안으로 보내, **원격에서 본** `127.0.0.1:8000`으로 이어라”는 뜻이다. `-N`은 원격 셸을 열지 않고 전달만 한다. 이 창을 열어 둔 채 다른 창에서 내 컴퓨터의 9000번으로 요청하면 원격 서버가 답한다.

~~~bash
curl -s http://127.0.0.1:9000/health
~~~

연결은 ssh로 암호화되고, 원격 서버는 여전히 바깥에 열리지 않는다. 다 쓰면 ssh 창에서 Ctrl+C로 전달을 끝낸다. 내 컴퓨터의 9000번을 다른 프로그램이 쓰고 있으면 12-3절처럼 `Address already in use`가 나오므로 다른 번호를 고른다.

::quiz{id="ch13-i07"}

## 13-5. 접속을 끊어도 서버 유지하기

ssh로 들어가 서버를 앞에서 띄우면 접속을 끊을 때 서버도 함께 끝난다. 12-5절의 `nohup`을 원격에서 쓴다. 원격 명령으로 한 번에 띄울 때는 표준 입력도 `/dev/null`로 돌려야 한다. 그러지 않으면 ssh가 원격 프로세스의 입력이 닫히기를 기다리며 돌아오지 않는다.

~~~bash
ssh lab 'cd ~/web-demo && nohup python3 -m http.server 8000 --bind 127.0.0.1 > server.log 2>&1 < /dev/null &'
ssh lab 'tail -n 3 ~/web-demo/server.log'
~~~

끌 때는 원격에서 12-3절처럼 PID를 찾아 `kill`한다. 접속을 끊었다가 같은 화면으로 돌아오고 싶다면 원격에서 `tmux`를 띄우고 그 안에서 작업한다. 서버가 계속 돌아야 하는 서비스라면 12-5절처럼 서비스 관리자나 Docker Compose에 맡긴다. 원격 Ubuntu 서버를 처음부터 준비하는 과정은 [Linux 9장](/linux/ch09/)에서 이어 한다.

원격 서버를 쓸 때 지킬 것을 모아 둔다.

| 할 일 | 하지 않을 일 |
|---|---|
| 처음 접속할 때 지문을 관리자에게 받은 값과 비교한다 | 지문 경고를 없애려고 `known_hosts`부터 지운다 |
| 공개 키(`.pub`)만 서버와 서비스에 등록한다 | 개인 키를 복사해 보내거나 저장소에 넣는다 |
| 개인 키와 설정 파일을 `chmod 600`으로 둔다 | 암호 문구 없는 키를 여러 사람이 쓰는 컴퓨터에 둔다 |
| 서버는 `127.0.0.1`로 열고 포트 전달로 본다 | 시험용 서버를 공개 주소로 열어 둔다 |
| 다 쓴 서버 프로세스를 끈다 | GPU 서버에 끄지 않은 학습을 남긴다 |

::quiz{id="ch13-i08"}
