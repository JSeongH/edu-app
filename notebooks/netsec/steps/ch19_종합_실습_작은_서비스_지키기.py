CELLS = [
    ("md", """# 19장 실습 · 점검 보고서 항목 자동 확인

19장의 점검 항목 일부를 판정하는 함수를 직접 만든다. 준비 셀이 이 컴퓨터의 `127.0.0.1` 빈 포트에 고치기 전(`before`)과 고친 뒤(`after`)의 작은 쇼핑몰을 띄운다. 19장의 `shop.py`를 줄인 것으로 TLS, 관리 페이지, SSH는 없다. 실험망, Docker, 바깥 네트워크는 쓰지 않는다. 표준 라이브러리만 쓴다.

빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 처음부터 모두 실행한다. 고친 뒤 판의 속도 제한은 메모리에 있으므로, 처음부터 다시 실행하면 새 서버가 떠서 초기화된다."""),
    ("run", """import html, http.client, sqlite3, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlsplit


def make_shop(after):
    db = sqlite3.connect(':memory:', check_same_thread=False)
    db.executescript(\"\"\"
    CREATE TABLE items(name TEXT, hidden INTEGER);
    INSERT INTO items VALUES ('pen', 0), ('notebook', 0), ('staff-salary.xlsx', 1);
    \"\"\")
    tokens = {}
    lock = threading.Lock()

    class Shop(BaseHTTPRequestHandler):
        def send(self, code, body, cookie=None):
            data = body.encode()
            self.send_response(code)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            if cookie:
                self.send_header('Set-Cookie', cookie)
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url = urlsplit(self.path)
            q = parse_qs(url.query).get('q', [''])[0]
            with lock:
                if after:
                    rows = db.execute('SELECT name FROM items WHERE hidden = 0 AND name LIKE ?', (f'%{q}%',)).fetchall()
                else:
                    rows = db.execute(f\"SELECT name FROM items WHERE hidden = 0 AND name LIKE '%{q}%'\").fetchall()
            shown = html.escape(q) if after else q
            self.send(200, f'<p>검색어: {shown}</p><p>결과 {len(rows)}건: ' + ', '.join(r[0] for r in rows) + '</p>')

        def do_POST(self):
            form = parse_qs(self.rfile.read(int(self.headers.get('Content-Length', 0))).decode())
            ip = self.client_address[0]
            if after:
                with lock:
                    left = tokens.get(ip, 3)
                    tokens[ip] = max(left - 1, 0)
                if left < 1:
                    return self.send(429, '잠시 뒤 다시 시도')
            if form.get('password', [''])[0] != 'correct-horse':
                return self.send(401, '실패')
            attrs = '; HttpOnly; Secure; SameSite=Strict; Path=/' if after else '; Path=/'
            self.send(200, '환영', cookie='session=demo' + attrs)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Shop)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1]


def get(port, path):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
    conn.request('GET', path)
    resp = conn.getresponse()
    body = resp.read().decode()
    conn.close()
    return resp.status, body


def post(port, path, body):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=3)
    conn.request('POST', path, body=body, headers={'Content-Type': 'application/x-www-form-urlencoded'})
    resp = conn.getresponse()
    resp.read()
    conn.close()
    return resp.status, resp.getheader('Set-Cookie') or ''


BEFORE = make_shop(after=False)
AFTER = make_shop(after=True)
print(get(BEFORE, '/search?q=pen'))
print(get(AFTER, '/search?q=pen'))"""),
    ("md", """## 1. 허용하지 않은 열린 포트 찾기(A1)

`found`는 스캔에서 열림으로 나온 포트 목록, `allowed`는 앞단에 열어도 되는 포트 집합이다. 허용하지 않았는데 열린 포트를 작은 수부터 정렬한 목록으로 반환한다. 19-4절의 고치기 전 판이라면 `[22, 8080, 9000]`에서 허용 `{8443}`을 빼고 셋이 모두 나온다.

<details><summary>힌트</summary>

`sorted(p for p in found if p not in allowed)`처럼 거른다. 같은 포트가 두 번 들어와도 한 번만 나오게 `set`을 먼저 쓴다.

</details>"""),
    ("todo", """def unexpected_ports(found, allowed):
    return ...""", """def unexpected_ports(found, allowed):
    return sorted(set(found) - set(allowed))"""),
    ("run", """assert unexpected_ports([22, 8080, 9000], {8443}) == [22, 8080, 9000]
assert unexpected_ports([8443], {8443}) == []
assert unexpected_ports([9000, 22, 22, 8443], {8443}) == [22, 9000]
print('통과')"""),
    ("sol", """빈 목록이면 A1 통과다. 19장의 `audit.py`는 `open_ports(host) == [port]`로 같은 판정을 한 줄에 했다. 목록으로 돌려주면 보고서에 어느 포트가 문제인지 그대로 적을 수 있다."""),
    ("md", """## 2. 쿠키 속성 판정(A5)

`Set-Cookie` 머리 값 하나를 받아, `HttpOnly`, `Secure`, `SameSite` 세 속성이 모두 있으면 `True`를 반환한다. 19장 장 끝 문제에서 본 것처럼 `in`은 대소문자를 구별하므로, 속성 이름은 대소문자를 무시하고 찾는다. 속성은 `;`로 나뉘고, `SameSite=Strict`처럼 `=` 뒤에 값이 붙을 수 있다. 첫 조각(`session=...`)은 쿠키의 이름과 값이라 속성이 아니다.

<details><summary>힌트</summary>

`value.split(';')[1:]`의 각 조각에서 `=` 앞부분을 `strip().lower()`해 집합에 모은다.

</details>"""),
    ("todo", """def cookie_ok(value):
    ...""", """def cookie_ok(value):
    names = {part.split('=', 1)[0].strip().lower() for part in value.split(';')[1:]}
    return {'httponly', 'secure', 'samesite'} <= names"""),
    ("run", """assert cookie_ok('session=abc; HttpOnly; Secure; SameSite=Strict; Path=/') is True
assert cookie_ok('session=abc; httponly; secure; samesite=Lax') is True
assert cookie_ok('session=abc; Path=/') is False
assert cookie_ok('session=Secure; HttpOnly; SameSite=Strict') is False
assert cookie_ok(post(AFTER, '/login', 'user=alice&password=correct-horse')[1]) is True
assert cookie_ok(post(BEFORE, '/login', 'user=alice&password=correct-horse')[1]) is False
print('통과')"""),
    ("sol", """넷째 점검은 쿠키 값이 우연히 `Secure`라는 글자인 경우다. 첫 조각을 빼지 않으면 속성이 없는데도 있다고 판정한다. 마지막 두 줄은 실제 서버의 응답으로 두 판을 판정한다. 이 셀은 고친 뒤 판의 로그인 토큰을 하나 쓴다."""),
    ("md", """## 3. SQL 삽입과 출력 인코딩 점검(A3, A4)

`port`의 서버에 두 검색어를 보내 판정한다. `check_sqli`는 검색어 `%' OR hidden=1 --`를 넣었을 때 응답에 `staff-salary`가 **없으면** `True`, `check_escape`는 검색어 `<script>x</script>`를 넣었을 때 응답에 `<script>`가 **없으면** `True`를 반환한다. 주소에 넣을 때는 `quote()`로 인코딩한다. 준비 셀의 `get(port, path)`는 `(상태 코드, 본문)`을 돌려준다.

<details><summary>힌트</summary>

`get(port, '/search?q=' + quote(payload))[1]`이 본문이다.

</details>"""),
    ("todo", """def check_sqli(port):
    ...


def check_escape(port):
    ...""", """def check_sqli(port):
    body = get(port, '/search?q=' + quote("%' OR hidden=1 --"))[1]
    return 'staff-salary' not in body


def check_escape(port):
    body = get(port, '/search?q=' + quote('<script>x</script>'))[1]
    return '<script>' not in body"""),
    ("run", """assert check_sqli(BEFORE) is False
assert check_sqli(AFTER) is True
assert check_escape(BEFORE) is False
assert check_escape(AFTER) is True
print('통과')"""),
    ("sol", """19-6절의 표와 같은 결과다. 통과는 이 두 입력에 대해서만 통과했다는 뜻이다. 다른 모양의 입력이나 브라우저 안의 동작은 이 함수가 확인하지 않는다."""),
    ("md", """## 4. 로그인 실패 제한 점검(A6)

틀린 비밀번호(`user=alice&password=wrong`)로 `/login`에 `tries`번 POST해, 상태 코드 가운데 429가 한 번이라도 있으면 `True`를 반환한다. 준비 셀의 `post(port, path, body)`는 `(상태 코드, Set-Cookie 값)`을 돌려준다.

<details><summary>힌트</summary>

상태 코드를 목록에 모은 뒤 `429 in codes`를 반환한다.

</details>"""),
    ("todo", """def check_rate_limit(port, tries=5):
    ...""", """def check_rate_limit(port, tries=5):
    codes = [post(port, '/login', 'user=alice&password=wrong')[0] for _ in range(tries)]
    return 429 in codes"""),
    ("run", """assert check_rate_limit(BEFORE) is False
assert check_rate_limit(AFTER) is True
print('통과')"""),
    ("sol", """고친 뒤 판은 주소마다 토큰 3개를 준다. 2번 문제에서 하나를 썼으므로 이번 5번 가운데 앞의 2번은 401, 뒤의 3번은 429다. 19장처럼 점검 자체가 토큰을 쓴다는 점을 기억한다. 이 노트북의 서버는 토큰을 다시 채우지 않는다."""),
    ("md", """## 5. 로그 줄에서 비밀값 찾기(B4)

`lines`는 로그 줄의 목록, `secrets`는 로그에 남으면 안 되는 문자열의 목록이다. 비밀값이 하나라도 들어 있는 줄의 번호를 **1부터** 세어 목록으로 반환한다.

<details><summary>힌트</summary>

`enumerate(lines, 1)`과 `any(s in line for s in secrets)`를 쓴다.

</details>"""),
    ("todo", """def leaking_lines(lines, secrets):
    ...""", """def leaking_lines(lines, secrets):
    return [n for n, line in enumerate(lines, 1) if any(s in line for s in secrets)]"""),
    ("run", """before_log = [
    'ts=2026-12-30T10:00:00+0000 src=10.77.19.4 event=login user=alice password=correct-horse result=success',
    'ts=2026-12-30T10:00:01+0000 src=10.77.19.4 event=login user=alice password=wrong result=failure',
    'ts=2026-12-30T10:00:02+0000 src=10.77.19.4 event=admin caller=-',
]
after_log = [
    '{"ts": "2026-12-30T10:00:00+0000", "src": "10.77.19.4", "event": "login", "user": "alice", "result": "success"}',
    '{"ts": "2026-12-30T10:00:01+0000", "src": "10.77.19.4", "event": "login", "result": "limited"}',
]
assert leaking_lines(before_log, ['correct-horse']) == [1]
assert leaking_lines(before_log, ['correct-horse', 'password=']) == [1, 2]
assert leaking_lines(after_log, ['correct-horse', 'password']) == []
assert leaking_lines([], ['x']) == []
print('통과')"""),
    ("sol", """틀린 비밀번호(2번 줄)도 남기면 안 된다. 사용자가 비밀번호를 한 글자만 틀리게 넣었다면 그 줄이 거의 정답을 알려 준다. 그래서 `password=`처럼 칸 이름 자체를 찾는 편이 안전하다. 고친 뒤 판은 그 칸을 아예 남기지 않는다."""),
    ("md", """## 6. 심각도 매기기와 보고서 정렬

`severity(impact, likelihood)`는 19-9절의 OWASP 표에 따라 심각도를 반환한다. 아래 `SEVERITY` 사전을 쓴다. `report(findings)`는 `(항목, 영향, 가능성)` 튜플의 목록을 받아, 심각도가 높은 것부터, 같은 심각도 안에서는 항목 이름 순으로 정렬한 `'[심각도] 항목'` 문자열 목록을 반환한다.

<details><summary>힌트</summary>

`sorted(findings, key=lambda f: (ORDER.index(severity(f[1], f[2])), f[0]))`로 정렬한 뒤 문자열로 바꾼다.

</details>"""),
    ("run", """SEVERITY = {
    ('높음', '높음'): '치명', ('높음', '중간'): '높음', ('높음', '낮음'): '중간',
    ('중간', '높음'): '높음', ('중간', '중간'): '중간', ('중간', '낮음'): '낮음',
    ('낮음', '높음'): '중간', ('낮음', '중간'): '낮음', ('낮음', '낮음'): '참고',
}
ORDER = ['치명', '높음', '중간', '낮음', '참고']
print(len(SEVERITY), '칸')"""),
    ("todo", """def severity(impact, likelihood):
    ...


def report(findings):
    ...""", """def severity(impact, likelihood):
    return SEVERITY[impact, likelihood]


def report(findings):
    rows = sorted(findings, key=lambda f: (ORDER.index(severity(f[1], f[2])), f[0]))
    return [f'[{severity(i, l)}] {item}' for item, i, l in rows]"""),
    ("run", """assert severity('높음', '낮음') == '중간'
assert severity('중간', '높음') == '높음'
findings = [('B3', '높음', '낮음'), ('A5', '중간', '낮음'), ('A3', '중간', '높음'), ('A1', '높음', '높음'), ('A4', '중간', '중간')]
assert report(findings) == ['[치명] A1', '[높음] A3', '[중간] A4', '[중간] B3', '[낮음] A5']
assert report([]) == []
print('통과')"""),
    ("sol", """A4와 B3는 둘 다 중간이라 항목 이름 순으로 A4가 먼저다. 영향과 가능성은 보고서를 쓰는 사람이 매기는 값이므로, 보고서에는 등급과 함께 그렇게 매긴 이유를 적는다. 19-9절의 B3처럼 영향이 높아도 가능성이 낮으면 심각도는 중간이 된다."""),
]
