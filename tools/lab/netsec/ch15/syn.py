# 실험망 안의 서버에만 SYN을 n개 보낸다. 사용법: python3 /lab/syn.py 개수 대상IP 포트
import sys
from scapy.all import IP, TCP, send

n, dst, dport = int(sys.argv[1]), sys.argv[2], int(sys.argv[3])
if not dst.startswith("10.77.15."):
    sys.exit("실험망(10.77.15.0/28) 안의 주소만 쓴다")
send([IP(dst=dst) / TCP(sport=40000 + i, dport=dport, flags="S", seq=1000) for i in range(n)], verbose=False)
print(f"SYN {n}개 보냄")
