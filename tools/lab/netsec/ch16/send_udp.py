# 터널 안쪽 주소 192.168.42.2:5000에서 192.168.42.1:6000으로 UDP 한 개를 보낸다.
import socket

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("192.168.42.2", 5000))
s.sendto(b"password=hunter2", ("192.168.42.1", 6000))
print("UDP 1개 보냄")
