import hmac
import json
import os
import signal
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TITLE = os.environ.get("APP_TITLE", "config-lab")
LOG_LEVEL = os.environ.get("APP_LOG_LEVEL", "info")
TOKEN_FILE = os.environ.get("ADMIN_TOKEN_FILE", "/run/secrets/admin_token")


def admin_token():
    with open(TOKEN_FILE, encoding="utf-8") as f:
        return f.read().strip()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/admin":
            sent = self.headers.get("X-Admin-Token", "")
            if hmac.compare_digest(sent, admin_token()):
                status, body = 200, {"admin": "ok"}
            else:
                status, body = 403, {"error": "forbidden"}
        else:
            status, body = 200, {"title": TITLE, "log_level": LOG_LEVEL}
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)


signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))
ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
