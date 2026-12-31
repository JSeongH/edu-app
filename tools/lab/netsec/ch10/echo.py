# UDP 9999번에서 받은 것을 그대로 돌려준다.
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("0.0.0.0", 9999))
while True:
    data, addr = s.recvfrom(512)
    s.sendto(data, addr)
