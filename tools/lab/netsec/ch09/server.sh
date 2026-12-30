#!/bin/bash
# 서버에 서비스 셋: 웹(80), 개발용 웹(8080), 데이터베이스 흉내(5432)
mkdir -p /srv/www && echo "web ok" > /srv/www/index.html
python3 -m http.server 80 --bind 0.0.0.0 --directory /srv/www >/dev/null 2>&1 &
python3 -m http.server 8080 --bind 0.0.0.0 --directory /srv/www >/dev/null 2>&1 &
python3 -m http.server 5432 --bind 0.0.0.0 --directory /srv/www >/dev/null 2>&1 &
exec sleep infinity
