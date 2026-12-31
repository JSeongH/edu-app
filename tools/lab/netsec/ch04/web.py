"""실험망 전용 로그인 서버(netsec 4장). 평문 HTTP로 세션 쿠키 로그인을 흉내 낸다.

실험망 밖에서 띄우지 않는다. 비밀번호를 코드에 적은 것은 실험용이라서다.
"""
import secrets
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

USERS = {"kim": "hunter2"}
SESSIONS = {}  # 세션 ID -> 사용자 이름


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def send_text(self, code, text, headers=()):
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def session(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        sid = cookie["sid"].value if "sid" in cookie else ""
        return sid, SESSIONS.get(sid)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        if self.path == "/login":
            user = form.get("user", [""])[0]
            password = form.get("password", [""])[0]
            if USERS.get(user) != password:
                return self.send_text(401, "로그인 실패\n")
            sid = secrets.token_hex(16)
            SESSIONS[sid] = user
            return self.send_text(200, "로그인 성공\n", [("Set-Cookie", f"sid={sid}; Path=/")])
        if self.path == "/logout":
            sid, _ = self.session()
            SESSIONS.pop(sid, None)
            return self.send_text(200, "로그아웃\n")
        self.send_text(404, "없는 주소\n")

    def do_GET(self):
        if self.path != "/memo":
            return self.send_text(404, "없는 주소\n")
        _, user = self.session()
        if user is None:
            return self.send_text(401, "먼저 로그인한다\n")
        self.send_text(200, f"{user}의 비밀 메모: 내일 9시 회의\n")


HTTPServer(("0.0.0.0", 80), Handler).serve_forever()
