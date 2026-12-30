CELLS = [
    ("md", """# 13장 실습 · 세션, CSRF 토큰, 접근 제어를 함수로

13장 메모 앱의 고친 판이 한 일을 함수로 하나씩 만든다. Docker 없이 Python 3.12 표준 라이브러리만 쓰고, 네트워크에는 접속하지 않는다. 사용자와 메모는 13-3절의 앱과 같다. 빈칸 `...`를 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체 실행한다."""),
    ("run", """import hmac
import re
import secrets
from collections import defaultdict
from http.cookies import SimpleCookie

USERS = {"alice": "user", "bob": "user", "admin": "admin"}   # 사용자 -> 역할
MEMOS = {1: "alice", 2: "bob", 3: "alice"}                    # 메모 번호 -> 주인
print(len(USERS), "명,", len(MEMOS), "개 메모")"""),
    ("md", """## 1. 세션 쿠키 헤더 만들기

세션 ID를 받아 고친 판이 보내는 `Set-Cookie` 헤더 한 줄을 문자열로 돌려준다. 쿠키 이름은 `sid`이고, `Path=/`, `HttpOnly`, `SameSite=Lax`가 모두 붙어야 한다. 실험망이 평문 HTTP라 `Secure`는 붙이지 않는다(13-4절).

<details><summary>힌트</summary>

13-4절처럼 `SimpleCookie()`를 만들고 `c["sid"]["httponly"] = True`처럼 속성을 넣은 뒤 `c.output()`을 돌려준다.

</details>"""),
    ("todo", """def session_cookie(sid):
    return ...""", """def session_cookie(sid):
    c = SimpleCookie()
    c["sid"] = sid
    c["sid"]["path"] = "/"
    c["sid"]["httponly"] = True
    c["sid"]["samesite"] = "Lax"
    return c.output()"""),
    ("run", """line = session_cookie("abc123")
assert line.startswith("Set-Cookie: sid=abc123;"), line
parts = [p.strip() for p in line.split(";")]
assert "HttpOnly" in parts and "Path=/" in parts and "SameSite=Lax" in parts, parts
assert "Secure" not in parts, "평문 실험망에서는 Secure를 붙이지 않는다"
print("통과")"""),
    ("sol", """`SimpleCookie`는 `HttpOnly`처럼 값 없는 속성을 이름만 적는다. 결과는 13-4절 고친 판의 `Set-Cookie: sid=(무작위 22자); HttpOnly; Path=/; SameSite=Lax`와 같은 모양이다. 실제 서비스는 TLS 위에서 돌며 `c["sid"]["secure"] = True`도 넣는다."""),
    ("md", """## 2. 로그인 때 세션 ID 새로 만들기

`login(sessions, old_sid, user)`는 비밀번호 확인을 통과한 사용자의 세션을 만든다. 요청에 들어 있던 옛 ID `old_sid`(없으면 `""`)는 `sessions`에서 지우고 **쓰지 않는다**. 새 ID는 `secrets.token_urlsafe(16)`으로 만들고, `sessions[새 ID] = {"user": user, "csrf": 새 토큰}`으로 적는다. CSRF 토큰도 `secrets.token_urlsafe(16)`이다. 새 ID를 돌려준다.

<details><summary>힌트</summary>

`sessions.pop(old_sid, None)`은 키가 없어도 오류를 내지 않는다.

</details>"""),
    ("todo", """def login(sessions, old_sid, user):
    return ...""", """def login(sessions, old_sid, user):
    sessions.pop(old_sid, None)
    sid = secrets.token_urlsafe(16)
    sessions[sid] = {"user": user, "csrf": secrets.token_urlsafe(16)}
    return sid"""),
    ("run", """sessions = {}
sid = login(sessions, "chosen-by-mallory", "alice")
assert sid != "chosen-by-mallory" and "chosen-by-mallory" not in sessions, "공격자가 고른 ID를 쓰지 않는다"
assert len(sid) == 22 and sessions[sid]["user"] == "alice"
assert len(sessions[sid]["csrf"]) == 22 and sessions[sid]["csrf"] != sid
sessions["chosen-by-mallory"] = {"user": "alice", "csrf": "x"}      # 옛 세션이 서버에 남아 있던 경우
sid2 = login(sessions, "chosen-by-mallory", "alice")
assert "chosen-by-mallory" not in sessions and sid2 in sessions, "옛 세션은 지운다"
print("통과")"""),
    ("sol", """취약한 판은 `sid = self.cookie("sid") or ...`로 요청에 든 ID를 그대로 썼다. 그래서 공격자가 심어 둔 ID가 로그인한 alice의 세션이 됐다(세션 고정, 13-5절). 로그인할 때마다 새 ID를 만들면 공격자가 아는 ID는 서버 표에 남지 않는다."""),
    ("md", """## 3. 서버 쪽 로그아웃

`logout(sessions, sid)`는 서버 표에서 그 세션을 지운다. 없는 ID나 `""`가 와도 오류를 내지 않는다. 돌려주는 값은 없다(`None`).

<details><summary>힌트</summary>

2번과 같은 `pop(키, None)` 한 줄이다.

</details>"""),
    ("todo", """def logout(sessions, sid):
    ...""", """def logout(sessions, sid):
    sessions.pop(sid, None)"""),
    ("run", """sessions = {"s-alice": {"user": "alice", "csrf": "t1"}, "s-bob": {"user": "bob", "csrf": "t2"}}
stolen = "s-alice"                             # 공격자가 미리 복사해 둔 alice의 ID
logout(sessions, "s-alice")
assert sessions.get(stolen) is None, "옛 ID로 다시 찾으면 없어야 한다"
assert "s-bob" in sessions, "다른 사람의 세션은 그대로 둔다"
logout(sessions, "no-such-id")
logout(sessions, "")
print("통과")"""),
    ("sol", """두 판 모두 `Max-Age=0` 쿠키로 브라우저의 쿠키를 지웠지만, 공격자가 복사해 둔 값은 그대로 남는다. 서버 표에서 지워야 그 값이 더는 통하지 않는다(13-5절)."""),
    ("md", """## 4. CSRF 토큰 검사

`csrf_ok(session, form)`은 폼의 `csrf` 값이 세션의 토큰과 같을 때만 `True`다. 폼에 `csrf`가 없거나, 세션이 `None`이면 오류 없이 `False`다. 비교에는 `hmac.compare_digest`를 쓴다.

<details><summary>힌트</summary>

`session is None`이면 먼저 `False`. 그다음 `hmac.compare_digest(form.get("csrf", ""), session["csrf"])`.

</details>"""),
    ("todo", """def csrf_ok(session, form):
    return ...""", """def csrf_ok(session, form):
    if session is None:
        return False
    return hmac.compare_digest(form.get("csrf", ""), session["csrf"])"""),
    ("run", """s = {"user": "alice", "csrf": secrets.token_urlsafe(16)}
assert csrf_ok(s, {"email": "mallory@evil.example"}) is False, "토큰 없는 위조 요청"
assert csrf_ok(s, {"email": "x", "csrf": "guess"}) is False
assert csrf_ok(s, {"email": "x", "csrf": ""}) is False
assert csrf_ok(None, {"csrf": "anything"}) is False
assert csrf_ok(s, {"email": "alice@new.example", "csrf": s["csrf"]}) is True
print("통과")"""),
    ("sol", """미끼 폼은 메모 앱으로 요청을 보낼 수는 있어도, 설정 화면의 응답을 읽지 못해 토큰을 모른다(13-6절). `form["csrf"]`처럼 쓰면 토큰 없는 요청에서 `KeyError`가 나 500 오류가 된다. 거절은 오류가 아니라 정상 동작으로 처리한다."""),
    ("md", """## 5. 기본 거부 권한 검사

`can(user, action, memo_id=None)`을 만든다. 허용하는 경우는 셋뿐이고 나머지는 모두 거부(`False`)다.

| 동작 | 허용 조건 |
|---|---|
| `read_memo` | 메모가 있고, 주인이 `user`이거나 `user`의 역할이 `admin` |
| `delete_memo` | 메모가 있고, 주인이 `user` |
| `open_admin` | `user`의 역할이 `admin` |

`USERS`에 없는 사용자, 없는 메모 번호, 표에 없는 동작은 모두 거부한다.

<details><summary>힌트</summary>

13-7절의 `can`에 `delete_memo` 갈래를 더한다. 함수의 마지막 줄은 `return False`다.

</details>"""),
    ("todo", """def can(user, action, memo_id=None):
    return ...""", """def can(user, action, memo_id=None):
    role = USERS.get(user)
    if role is None:
        return False
    if action == "read_memo" and memo_id in MEMOS:
        return MEMOS[memo_id] == user or role == "admin"
    if action == "delete_memo" and memo_id in MEMOS:
        return MEMOS[memo_id] == user
    if action == "open_admin":
        return role == "admin"
    return False"""),
    ("run", """assert can("alice", "read_memo", 1) and not can("alice", "read_memo", 2)
assert can("admin", "read_memo", 2) and not can("admin", "delete_memo", 2)
assert can("bob", "delete_memo", 2) and not can("alice", "delete_memo", 2)
assert can("admin", "open_admin") and not can("alice", "open_admin")
assert not can("alice", "read_memo", 99), "없는 메모"
assert not can("mallory", "read_memo", 1), "등록되지 않은 사용자"
assert not can("admin", "export_all"), "표에 없는 동작"
assert not can("alice", "read_memo"), "번호 없는 요청"
print("통과")"""),
    ("sol", """`return False`로 끝나면 규칙을 정하지 않은 동작은 저절로 거부된다. 반대로 `return True`로 끝내면 `export_all`처럼 새로 생긴 동작이 누구에게나 열린다. 9장 방화벽의 기본 정책 drop과 같은 생각이다."""),
    ("md", """## 6. 사용자·경로 표에서 권한 누락 찾기

아래 `APP`은 메모 앱에 경로 두 개를 더한 판을 흉내 낸 것이다. 경로마다 사용자 이름을 받아 상태 코드(200 허용, 403 거부)를 돌려준다. `SHOULD`는 각 경로를 허용해야 하는 사용자 집합이다. `find_missing(app, should)`는 **허용하면 안 되는 사용자에게 200을 준 경로**를 `app`의 순서대로 모아 돌려준다. 시험할 사용자는 `USERS`의 세 명이다. 허용해야 하는데 403을 준 경우는 이 함수가 찾는 대상이 아니다.

<details><summary>힌트</summary>

경로마다 `for user in USERS`로 돌며 `user not in should[route]`인데 `app[route](user) == 200`인 사용자가 하나라도 있으면 그 경로를 담는다.

</details>"""),
    ("run", """APP = {
    "GET /memo?id=2": lambda user: 200 if can(user, "read_memo", 2) else 403,
    "GET /admin": lambda user: 200 if can(user, "open_admin") else 403,
    "POST /memo/delete?id=2": lambda user: 200,                  # 로그인만 확인했다
    "GET /export": lambda user: 200 if user in USERS else 403,   # 역할을 확인하지 않았다
}
SHOULD = {
    "GET /memo?id=2": {"bob", "admin"},
    "GET /admin": {"admin"},
    "POST /memo/delete?id=2": {"bob"},
    "GET /export": {"admin"},
}"""),
    ("todo", """def find_missing(app, should):
    return ...""", """def find_missing(app, should):
    return [route for route, handler in app.items()
            if any(handler(user) == 200 and user not in should[route] for user in USERS)]"""),
    ("run", """assert find_missing(APP, SHOULD) == ["POST /memo/delete?id=2", "GET /export"]
fixed = dict(APP)
fixed["POST /memo/delete?id=2"] = lambda user: 200 if can(user, "delete_memo", 2) else 403
fixed["GET /export"] = lambda user: 200 if USERS.get(user) == "admin" else 403
assert find_missing(fixed, SHOULD) == [], "고친 판에는 누락이 없다"
too_strict = dict(fixed, **{"GET /admin": lambda user: 403})
assert find_missing(too_strict, SHOULD) == [], "지나친 거부는 이 함수가 찾는 대상이 아니다"
print("통과")"""),
    ("sol", """13-8절의 표는 "검사를 적었는가"를 봤고, 이 함수는 "실제로 거부하는가"를 시험한다. 삭제 경로는 로그인한 누구에게나 200을 줘 alice와 admin이 걸렸고, 내보내기 경로는 alice와 bob이 걸렸다. 거부되어야 하는 칸을 시험에 넣어 두면, 누군가 검사를 지웠을 때 바로 드러난다."""),
    ("md", """## 7. 거부 로그에서 번호 훑기 찾기

고친 판의 거부 로그(13-9절 형식)를 받아, **서로 다른** 메모 번호를 `threshold`개 이상 거부당한 사용자를 찾는다. 결과는 `{사용자: 거부당한 번호의 정렬된 목록}` 사전이다. 같은 번호를 여러 번 연 것은 한 번으로 센다. `memo id=` 줄만 보고 `settings`, `admin` 거부 줄은 세지 않는다.

<details><summary>힌트</summary>

13-9절의 정규식 `r"거부: user=(\\S+) memo id=(\\d+)"`로 찾고, 사용자마다 `set`에 번호를 모은다.

</details>"""),
    ("run", """LOG = \"\"\"\\
10.77.13.4 거부: user=alice settings csrf
10.77.13.4 거부: user=alice memo id=2
10.77.13.4 거부: user=alice memo id=2
10.77.13.4 거부: user=alice memo id=2
10.77.13.4 거부: user=alice memo id=2
10.77.13.4 거부: user=alice memo id=2
10.77.13.4 거부: user=alice admin
10.77.13.9 거부: user=bob memo id=1
10.77.13.9 거부: user=bob memo id=3
10.77.13.9 거부: user=bob memo id=4
10.77.13.9 거부: user=bob memo id=5
10.77.13.9 거부: user=bob memo id=6
\"\"\""""),
    ("todo", """def scan_alerts(log, threshold=5):
    return ...""", """def scan_alerts(log, threshold=5):
    tried = defaultdict(set)
    for m in re.finditer(r"거부: user=(\\S+) memo id=(\\d+)", log):
        tried[m.group(1)].add(int(m.group(2)))
    return {user: sorted(ids) for user, ids in tried.items() if len(ids) >= threshold}"""),
    ("run", """assert scan_alerts(LOG) == {"bob": [1, 3, 4, 5, 6]}, "alice는 같은 번호 2만 다섯 번 열었다"
assert scan_alerts(LOG, threshold=1) == {"alice": [2], "bob": [1, 3, 4, 5, 6]}
assert scan_alerts(LOG, threshold=6) == {}
assert scan_alerts("") == {}
print("통과")"""),
    ("sol", """줄 수로 세면 alice도 거부 다섯 줄이라 경보가 난다. 그러나 같은 번호를 거듭 연 것은 새로 고침이나 실수일 수 있다. 번호를 차례로 바꿔 가며 쌓인 거부가 남의 객체를 찾는 IDOR 탐색의 신호다. 기준 5는 이 연습에서 정한 값이고, 실제 기준은 평소 기록을 보고 정한다(→17장)."""),
]
