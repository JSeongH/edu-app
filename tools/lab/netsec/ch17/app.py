# 17장 실험용 로그인 앱. 사건마다 JSON 한 줄을 표준 출력에 남긴다(docker compose logs로 모은다).
import hashlib, hmac, json, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

SALT = b"ch17-lab-salt"
STORED = {"alice": hashlib.scrypt(b"correct-horse", salt=SALT, n=2**14, r=8, p=1)}


def log(**event):
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **event}
    print(json.dumps(record, ensure_ascii=False), flush=True)


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/login":
            log(src=self.client_address[0], event="request", path=self.path, status=404)
            return self.reply(404, "없음\n")
        size = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(size).decode())
        user = form.get("user", [""])[0]
        password = form.get("password", [""])[0].encode()
        want = STORED.get(user)
        got = hashlib.scrypt(password, salt=SALT, n=2**14, r=8, p=1)
        ok = want is not None and hmac.compare_digest(want, got)
        log(src=self.client_address[0], event="login", user=user, result="success" if ok else "failure")
        self.reply(200 if ok else 401, "환영\n" if ok else "실패\n")

    def do_GET(self):
        log(src=self.client_address[0], event="request", path=self.path, status=404)
        self.reply(404, "없음\n")

    def log_message(self, *args):
        pass  # 기본 접근 로그 대신 위의 JSON 로그만 남긴다


HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
