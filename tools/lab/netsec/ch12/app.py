"""netsec 12장 실험용 메모 앱. 취약한 판(SAFE=0)과 고친 판(SAFE=1)을 한 파일에 둔다.

실험망(internal) 밖에서 띄우지 않는다. 표준 라이브러리만 쓴다.
"""
import html, os, sqlite3, subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

SAFE = os.environ.get("SAFE") == "1"
DATA = "/lab/data"
FILES = {"report.txt", "todo.txt"}  # 고친 판이 허용하는 파일 이름 목록
db = sqlite3.connect(":memory:", check_same_thread=False)
db.executescript("""
CREATE TABLE memos (owner TEXT, title TEXT);
INSERT INTO memos VALUES ('alice', '장보기 목록'), ('alice', '회의 메모'), ('bob', '급여 명세');
""")
comments = []


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="text/plain"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/memos":
            owner = q.get("owner", "")
            try:
                if SAFE:
                    rows = db.execute("SELECT owner, title FROM memos WHERE owner = ?", (owner,)).fetchall()
                else:
                    rows = db.execute(f"SELECT owner, title FROM memos WHERE owner = '{owner}'").fetchall()
            except sqlite3.Error as e:
                self.log_message("SQL 오류: %s", e)
                return self.reply(500, "서버 오류\n")
            return self.reply(200, "".join(f"{o}: {t}\n" for o, t in rows) or "메모 없음\n")
        if url.path == "/lines":
            name = q.get("name", "")
            if SAFE:
                if name not in FILES:
                    self.log_message("거부: lines name=%r", name)
                    return self.reply(400, "허용하지 않는 파일\n")
                with open(f"{DATA}/{name}", encoding="utf-8") as f:
                    return self.reply(200, f"{sum(1 for _ in f)} {name}\n")
            out = subprocess.run(f"wc -l {name}", shell=True, cwd=DATA, capture_output=True, text=True)
            return self.reply(200, out.stdout + out.stderr)
        if url.path == "/search":
            word = q.get("q", "")
            shown = html.escape(word) if SAFE else word
            return self.reply(200, f"<p>{shown} 검색 결과 0건</p>\n", "text/html")
        if url.path == "/board":
            items = "".join(f"<li>{html.escape(c) if SAFE else c}</li>\n" for c in comments)
            return self.reply(200, f"<ul>\n{items}</ul>\n", "text/html")
        self.reply(404, "없는 주소\n")

    def do_POST(self):
        if self.path != "/comment":
            return self.reply(404, "없는 주소\n")
        size = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(size).decode("utf-8"))
        comments.append(form.get("text", [""])[0])
        self.reply(200, "댓글을 저장했다\n")


HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
