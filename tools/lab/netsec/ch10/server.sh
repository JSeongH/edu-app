#!/bin/bash
# 점검 대상 서버. 웹(80), 개발용 웹(8080), 데이터베이스 흉내(5432)는 모든 주소에서 듣고,
# 캐시 흉내(6379)는 127.0.0.1에서만 듣는다. UDP 9999번은 받은 것을 그대로 돌려준다.
mkdir -p /srv/www && echo "web ok" > /srv/www/index.html
python3 -m http.server 80 --bind 0.0.0.0 --directory /srv/www >/dev/null 2>&1 &
python3 -m http.server 8080 --bind 0.0.0.0 --directory /srv/www >/dev/null 2>&1 &
python3 -m http.server 6379 --bind 127.0.0.1 --directory /srv/www >/dev/null 2>&1 &
python3 -u /lab/db.py 0.0.0.0 &
python3 /lab/echo.py &
exec sleep infinity
