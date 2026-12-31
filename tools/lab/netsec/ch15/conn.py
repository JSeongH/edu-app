# 같은 주소에서 연결을 n개 열고, 끝날 때까지 닫지 않는다. 사용법: python3 /lab/conn.py 대상IP 개수
import socket, sys

host, n = sys.argv[1], int(sys.argv[2])
kept = []
for i in range(1, n + 1):
    s = socket.socket()
    s.settimeout(3)
    try:
        s.connect((host, 8080))
        kept.append(s)
        print(f"연결 {i}: 성공")
    except OSError as e:
        print(f"연결 {i}: 실패 ({e.strerror})")
