"""netsec 13장 실험용 메모 앱. 세션과 접근 제어의 취약한 판(SAFE=0)과 고친 판(SAFE=1).

실험망(internal) 밖에서 띄우지 않는다. 비밀번호를 코드에 적은 것은 실험용이라서다.
"""
import hmac, html, os, secrets
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

SAFE = os.environ.get("SAFE") == "1"
USERS = {"alice": ("pw-alice", "user"), "bob": ("pw-bob", "user"), "admin": ("pw-admin", "admin")}
MEMOS = {1: ("alice", "장보기 목록"), 2: ("bob", "급여 명세"), 3: ("alice", "회의 메모")}
EMAILS = {"alice": "alice@lab.example", "bob": "bob@lab.example", "admin": "admin@lab.example"}
SESSIONS = {}  # 세션 ID -> {"user": 이름, "csrf": 토큰}


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, cookies=None, kind="text/plain"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        for morsel in (cookies or SimpleCookie()).values():
            self.send_header("Set-Cookie", morsel.OutputString())
        self.end_headers()
        self.wfile.write(data)

    def cookie(self, name):
        jar = SimpleCookie(self.headers.get("Cookie", ""))
        return jar[name].value if name in jar else ""

    def form(self):
        size = int(self.headers.get("Content-Length", 0))
        return {k: v[0] for k, v in parse_qs(self.rfile.read(size).decode("utf-8")).items()}

    def session(self):
        return SESSIONS.get(self.cookie("sid"))

    def deny(self, user, what):
        self.log_message("거부: user=%s %s", user, what)
        self.reply(403, "권한 없음\n")

    def do_POST(self):
        path, f = self.path, self.form()
        if path == "/login":
            user = f.get("user", "")
            if user not in USERS or USERS[user][0] != f.get("password", ""):
                return self.reply(401, "로그인 실패\n")
            if SAFE:
                SESSIONS.pop(self.cookie("sid"), None)
                sid = secrets.token_urlsafe(16)          # 로그인할 때마다 새 무작위 ID
            else:
                sid = self.cookie("sid") or secrets.token_urlsafe(16)  # 받은 ID를 그대로 쓴다
            SESSIONS[sid] = {"user": user, "csrf": secrets.token_urlsafe(16)}
            c = SimpleCookie()
            c["sid"] = sid
            c["sid"]["path"] = "/"
            if SAFE:
                c["sid"]["httponly"] = True
                c["sid"]["samesite"] = "Lax"
            else:
                c["role"] = USERS[user][1]
                c["role"]["path"] = "/"
            return self.reply(200, "로그인 성공\n", c)
        if path == "/logout":
            if SAFE:
                SESSIONS.pop(self.cookie("sid"), None)  # 서버 쪽 세션을 지운다
            c = SimpleCookie()
            c["sid"] = ""
            c["sid"]["path"] = "/"
            c["sid"]["max-age"] = 0
            return self.reply(200, "로그아웃했다\n", c)
        if path == "/settings":
            s = self.session()
            if s is None:
                return self.reply(401, "먼저 로그인한다\n")
            if SAFE and not hmac.compare_digest(f.get("csrf", ""), s["csrf"]):
                return self.deny(s["user"], "settings csrf")
            EMAILS[s["user"]] = f.get("email", "")
            return self.reply(200, f"이메일을 {EMAILS[s['user']]}로 바꿨다\n")
        self.reply(404, "없는 주소\n")

    def do_GET(self):
        url = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        s = self.session()
        if s is None:
            return self.reply(401, "먼저 로그인한다\n")
        user = s["user"]
        if url.path == "/memo":
            memo = MEMOS.get(int(q.get("id", "0")))
            if memo is None:
                return self.reply(404, "없는 메모\n")
            if SAFE and memo[0] != user:
                return self.deny(user, f"memo id={q['id']}")
            return self.reply(200, f"{memo[0]}: {memo[1]}\n")
        if url.path == "/admin":
            role = USERS[user][1] if SAFE else self.cookie("role")
            if role != "admin":
                return self.deny(user, "admin")
            return self.reply(200, "관리 화면: 사용자 3명\n")
        if url.path == "/settings":
            token = f'<input type="hidden" name="csrf" value="{html.escape(s["csrf"])}">' if SAFE else ""
            page = f'<form method="post" action="/settings">{token}<input name="email" value="{html.escape(EMAILS[user])}"></form>\n'
            return self.reply(200, page, kind="text/html")
        self.reply(404, "없는 주소\n")


HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
