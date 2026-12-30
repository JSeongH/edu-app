# 19장 종합 실습의 작은 쇼핑몰. MODE=before는 고치기 전, MODE=after는 앞 장의 대책을 넣은 판이다.
import hashlib, hmac, html, json, os, secrets, sqlite3, ssl, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

AFTER = os.environ["MODE"] == "after"
SALT = b"ch19-lab-salt"  # 실험을 짧게 하려는 고정 솔트. 실제로는 사용자마다 무작위로 만든다(11장)

db = sqlite3.connect(":memory:", check_same_thread=False)
db.executescript("""
CREATE TABLE items(name TEXT, hidden INTEGER);
INSERT INTO items VALUES ('pen', 0), ('notebook', 0), ('staff-salary.xlsx', 1);
CREATE TABLE users(name TEXT, pw BLOB);
""")


def pw_hash(pw):
    if AFTER:  # 11장: 느린 해시로 저장
        return hashlib.scrypt(pw.encode(), salt=SALT, n=2**14, r=8, p=1)
    return pw.encode()  # 고치기 전: 평문 저장


db.execute("INSERT INTO users VALUES (?, ?)", ("alice", pw_hash("correct-horse")))
buckets, lock = {}, threading.Lock()


def allow(ip, rate=1 / 600, capacity=3):  # 15장: 주소마다 토큰 버킷(10분에 1개, 통 크기 3)
    now = time.monotonic()
    with lock:
        tokens, last = buckets.get(ip, (capacity, now))
        tokens = min(capacity, tokens + (now - last) * rate)
        buckets[ip] = (tokens - 1 if tokens >= 1 else tokens, now)
        return tokens >= 1


def log(**event):
    event = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **event}
    if AFTER:  # 17장: JSON 한 줄, 비밀번호는 남기지 않는다
        event.pop("password", None)
        print(json.dumps(event, ensure_ascii=False), flush=True)
    else:  # 고치기 전: 문자열 로그에 비밀번호까지
        print(" ".join(f"{k}={v}" for k, v in event.items()), flush=True)


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, cookie=None):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class Shop(Handler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/search":
            return self.send(404, "없음\n")
        q = parse_qs(url.query).get("q", [""])[0]
        if AFTER:  # 12장: 매개변수화
            rows = db.execute("SELECT name FROM items WHERE hidden = 0 AND name LIKE ?", (f"%{q}%",)).fetchall()
        else:
            rows = db.execute(f"SELECT name FROM items WHERE hidden = 0 AND name LIKE '%{q}%'").fetchall()
        shown = html.escape(q) if AFTER else q  # 12장: 출력 인코딩
        names = ", ".join(html.escape(r[0]) for r in rows)
        self.send(200, f"<p>검색어: {shown}</p><p>결과 {len(rows)}건: {names}</p>\n")

    def do_POST(self):
        ip = self.client_address[0]
        if self.path != "/login":
            return self.send(404, "없음\n")
        if AFTER and not allow(ip):
            log(src=ip, event="login", result="limited")
            return self.send(429, "잠시 뒤 다시 시도\n")
        form = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
        user, pw = form.get("user", [""])[0], form.get("password", [""])[0]
        row = db.execute("SELECT pw FROM users WHERE name = ?", (user,)).fetchone()
        ok = row is not None and hmac.compare_digest(row[0], pw_hash(pw))
        log(src=ip, event="login", user=user, password=pw, result="success" if ok else "failure")
        if not ok:
            return self.send(401, "실패\n")
        attrs = "; HttpOnly; Secure; SameSite=Strict; Path=/" if AFTER else "; Path=/"  # 13장: 쿠키 속성
        self.send(200, "환영\n", cookie=f"session={secrets.token_urlsafe(16)}{attrs}")


class Admin(Handler):  # 고치기 전: 인증 없는 디버그 페이지 / 고친 뒤: 상호 TLS 관리 페이지(18장)
    def do_GET(self):
        caller = "-"
        if AFTER:
            cert = self.connection.getpeercert()
            caller = dict(rdn[0] for rdn in cert["subject"])["commonName"]
            if caller != "admin":
                return self.send(403, "거부\n")
        name, pw = db.execute("SELECT name, pw FROM users").fetchone()
        log(src=self.client_address[0], event="admin", caller=caller)
        self.send(200, f"user={name} stored={pw[:8].hex() if AFTER else pw.decode()}\n")


class TLSServer(ThreadingHTTPServer):  # 18장: 핸드셰이크는 연결마다의 스레드에서, 5초 동안 말이 없으면 끊는다
    tls = None

    def finish_request(self, request, client_address):
        request.settimeout(5)
        try:
            conn = self.tls.wrap_socket(request, server_side=True)
        except OSError:  # 인증서가 없거나 핸드셰이크 중 5초 동안 말이 없는 연결
            return
        try:
            super().finish_request(conn, client_address)
        finally:
            self.shutdown_request(conn)  # 쓰기 쪽부터 닫아, 읽지 않은 요청이 남아도 응답이 먼저 간다


def serve(port, handler, host="0.0.0.0", tls=None):
    server = (TLSServer if tls else ThreadingHTTPServer)((host, port), handler)
    server.tls = tls
    threading.Thread(target=server.serve_forever, daemon=True).start()


if AFTER:  # 8장: TLS만 쓴다. 관리 페이지는 back 구역 주소에서만, 클라이언트 인증서를 요구한다
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain("/pki/shop-after.pem", "/pki/shop-after.key")
    mtls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    mtls.load_cert_chain("/pki/shop-after.pem", "/pki/shop-after.key")
    mtls.load_verify_locations("/pki/ca.pem")
    mtls.verify_mode = ssl.CERT_REQUIRED
    serve(8443, Shop, tls=tls)
    serve(9443, Admin, "10.77.19.18", mtls)
else:
    serve(8080, Shop)
    serve(9000, Admin)
threading.Event().wait()
