# ARP 기록을 지켜보며 한 IP의 MAC이 바뀌면 알린다. 표준 입력으로 "표시 IP MAC" 줄들을 받는다.
import sys

seen = {}
for line in sys.stdin:
    parts = line.split()
    if len(parts) != 3:
        continue
    when, ip, mac = parts
    if ip in seen and seen[ip] != mac:
        print(f"[경고] {when} {ip}의 MAC이 {seen[ip]} -> {mac}로 바뀜")
    seen[ip] = mac
print("검사 끝")
