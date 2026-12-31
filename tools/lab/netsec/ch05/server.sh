#!/bin/bash
# 서버 하나에 서비스 셋: 웹(8080), 관리 화면(9000, 127.0.0.1만), 잊고 둔 디버그 서버(5000)
mkdir -p /srv/www /srv/admin /srv/debug
echo "public page" > /srv/www/index.html
echo "admin page" > /srv/admin/index.html
echo "debug page" > /srv/debug/index.html
python3 -m http.server 8080 --bind 0.0.0.0 --directory /srv/www >/dev/null 2>&1 &
python3 -m http.server 9000 --bind 127.0.0.1 --directory /srv/admin >/dev/null 2>&1 &
python3 -m http.server 5000 --bind 0.0.0.0 --directory /srv/debug >/dev/null 2>&1 &
exec sleep infinity
