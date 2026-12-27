import json
import os
import signal
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))


def redis(*words):
    """Redis에 명령 하나를 보내고 답 한 줄을 돌려준다."""
    msg = f"*{len(words)}\r\n" + "".join(f"${len(w)}\r\n{w}\r\n" for w in words)
    with socket.create_connection((REDIS_HOST, REDIS_PORT), timeout=2) as s:
        s.sendall(msg.encode())
        return s.recv(1024).decode().strip()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = {"redis": redis("PING")}       # 정상이면 "+PONG"
        else:
            body = {"visits": int(redis("INCR", "visits")[1:])}  # ":3" -> 3
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)


# docker stop이 보내는 TERM 신호를 받으면 바로 끝낸다(PID 1은 기본 처리가 없다)
signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))
ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
