"""실험망 전용 로그인 서버(netsec 14장). 평문 HTTP로 비밀번호를 받는다.
실험망 밖에서 띄우지 않는다. 비밀번호를 코드에 적은 것은 실험용이라서다.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

USERS = {"kim": "hunter2"}


class Handler(BaseHTTPRequestHandler):
    def send_text(self, code, text):
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        ok = USERS.get(form.get("user", [""])[0]) == form.get("password", [""])[0]
        self.send_text(200 if ok else 401, "로그인 성공\n" if ok else "로그인 실패\n")

    def log_message(self, *a):
        pass


HTTPServer(("0.0.0.0", 80), Handler).serve_forever()
