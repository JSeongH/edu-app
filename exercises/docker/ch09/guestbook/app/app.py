import hmac, json, os, signal, sqlite3, sys
from http.server import BaseHTTPRequestHandler, HTTPServer

VERSION = os.environ.get("APP_VERSION", "dev")
with open(os.environ["ADMIN_TOKEN_FILE"], encoding="utf-8") as f:
    TOKEN = f.read().strip()
db = sqlite3.connect(os.environ.get("DB_PATH", "/data/guestbook.db"))
db.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, text TEXT NOT NULL)")


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            db.execute("SELECT 1")
            self.reply(200, {"status": "ok", "version": VERSION})
        elif self.path == "/api/notes":
            rows = db.execute("SELECT id, text FROM notes ORDER BY id").fetchall()
            self.reply(200, [{"id": i, "text": t} for i, t in rows])
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/notes":
            return self.reply(404, {"error": "not found"})
        if not hmac.compare_digest(self.headers.get("X-Admin-Token", ""), TOKEN):
            return self.reply(401, {"error": "token required"})
        size = int(self.headers.get("Content-Length", 0))
        text = str(json.loads(self.rfile.read(size) or b"{}").get("text", "")).strip()
        if not text:
            return self.reply(400, {"error": "text required"})
        cur = db.execute("INSERT INTO notes (text) VALUES (?)", (text,))
        db.commit()
        self.reply(201, {"id": cur.lastrowid, "text": text})


signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
print(f"guestbook {VERSION} listening on 8000", flush=True)
HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
