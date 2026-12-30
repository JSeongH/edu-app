# 18장 실험용 데이터 서버 흉내. 5432번에서 연결마다 한 줄을 돌려준다.
import socketserver


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.sendall(b"db: hello\n")


socketserver.ThreadingTCPServer(("0.0.0.0", 5432), Handler).serve_forever()
