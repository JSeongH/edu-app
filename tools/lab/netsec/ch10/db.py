# 데이터베이스 흉내. 연결을 받을 때마다 한 줄 남기고 바로 끊는다.
# 사용법: python3 -u db.py 듣는주소
import socket, sys
srv = socket.create_server((sys.argv[1], 5432))
while True:
    conn, (ip, port) = srv.accept()
    print("db: 연결 받음", ip, flush=True)
    conn.close()
