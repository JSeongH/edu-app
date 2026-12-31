#!/bin/sh
# 실험망의 web에만 로그인 시도 12번. 비밀번호 후보는 모두 틀린 값이다.
for pw in 123456 password qwerty admin letmein welcome monkey dragon master sunshine iloveyou princess; do
  curl -s -o /dev/null -w '%{http_code}\n' -d "user=alice&password=$pw" http://10.77.17.2:8080/login
done
