# 8080번에서 듣기만 하고 accept()는 하지 않는 서버. listen()의 대기열 길이는 8이다.
import socket, time

s = socket.socket()
s.bind(("0.0.0.0", 8080))
s.listen(8)
time.sleep(10**6)
