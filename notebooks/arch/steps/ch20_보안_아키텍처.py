CELLS = [
    ("md", """# 20장 실습 · 보안 아키텍처

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 키와 비밀값은 모두 연습용 가짜 값이다. 표준 라이브러리만 쓴다."""),
    ("run", """import hashlib
import hmac
import json
import re
from dataclasses import dataclass
print('준비 완료')"""),
    ("md", """## 1. 경계를 넘는 선 고르기와 확인·암호화 검사

20-2절의 모형을 준다. 두 함수를 완성한다.

- `crossing(relations, zone)`: 양 끝의 구역(`zone[이름]`)이 다른 관계만 원래 순서대로 돌려준다.
- `check_boundaries(relations, zone)`: 경계를 넘는 관계마다 `check`가 비었으면 `"확인 없음: 보낸 쪽 -> 받는 쪽"`을, 기술에 `"HTTPS"`도 `"TLS"`도 없으면 `"암호화 없음: 보낸 쪽 -> 받는 쪽 [기술]"`을 차례로 목록에 넣는다.

점검 셀은 구역을 요소마다 따로 준 제로 트러스트 판(20-7절)도 확인한다.

<details><summary>힌트</summary>

`where = f"{r.source} -> {r.target}"`를 먼저 만들고, 한 관계에서 두 문제가 모두 나올 수 있다.

</details>"""),
    ("run", """@dataclass(frozen=True)
class Element:
    name: str
    kind: str
    zone: str

@dataclass(frozen=True)
class Relation:
    source: str
    target: str
    label: str
    technology: str
    check: str = ""

ELEMENTS = [
    Element("고객", "사람", "인터넷"),
    Element("책방 직원", "사람", "인터넷"),
    Element("웹 앱", "컨테이너", "책방 운영망"),
    Element("작업 프로세스", "컨테이너", "책방 운영망"),
    Element("데이터베이스", "컨테이너", "책방 운영망"),
    Element("메시지 브로커", "컨테이너", "책방 운영망"),
    Element("결제 시스템", "바깥 소프트웨어 시스템", "바깥 회사"),
    Element("배송 시스템", "바깥 소프트웨어 시스템", "바깥 회사"),
    Element("메일 서비스", "바깥 소프트웨어 시스템", "바깥 회사"),
]
RELATIONS = [
    Relation("고객", "웹 앱", "책을 찾고 주문한다", "HTTPS", "로그인 세션"),
    Relation("책방 직원", "웹 앱", "책 정보와 재고를 관리한다", "HTTPS", "로그인 세션"),
    Relation("배송 시스템", "웹 앱", "배송 상태를 알려 준다", "HTTPS, JSON"),
    Relation("웹 앱", "데이터베이스", "책·재고·주문을 읽고 쓴다", "SQL", "DB 계정"),
    Relation("웹 앱", "결제 시스템", "결제를 요청한다", "HTTPS, JSON", "API 키"),
    Relation("웹 앱", "배송 시스템", "배송을 요청한다", "HTTPS, JSON", "API 키"),
    Relation("작업 프로세스", "데이터베이스", "outbox와 처리 기록을 읽고 쓴다", "SQL", "DB 계정"),
    Relation("작업 프로세스", "메시지 브로커", "메시지를 보내고 가져온다", "미정"),
    Relation("작업 프로세스", "메일 서비스", "배송 알림 메일을 보낸다", "SMTP", "메일 계정"),
]
ZONE = {e.name: e.zone for e in ELEMENTS}
print('준비 완료')"""),
    ("todo", """def crossing(relations, zone):
    return ...

def check_boundaries(relations, zone):
    return ...""", """def crossing(relations, zone):
    return [r for r in relations if zone[r.source] != zone[r.target]]

def check_boundaries(relations, zone):
    problems = []
    for r in crossing(relations, zone):
        where = f"{r.source} -> {r.target}"
        if not r.check:
            problems.append(f"확인 없음: {where}")
        if "HTTPS" not in r.technology and "TLS" not in r.technology:
            problems.append(f"암호화 없음: {where} [{r.technology}]")
    return problems"""),
    ("run", """assert len(crossing(RELATIONS, ZONE)) == 6
assert check_boundaries(RELATIONS, ZONE) == [
    "확인 없음: 배송 시스템 -> 웹 앱",
    "암호화 없음: 작업 프로세스 -> 메일 서비스 [SMTP]",
]
fixed = [Relation(r.source, r.target, r.label, "HTTPS, JSON", "서명") if r.source == "배송 시스템" else
         Relation(r.source, r.target, r.label, "SMTP, TLS", r.check) if r.target == "메일 서비스" else r
         for r in RELATIONS]
assert check_boundaries(fixed, ZONE) == []
EACH = {e.name: e.name for e in ELEMENTS}
assert len(crossing(RELATIONS, EACH)) == 9
assert len(check_boundaries(fixed, EACH)) == 4          # 운영망 안의 선 셋에서 문제 넷
print('통과')"""),
    ("sol", """구역 안의 선은 검사하지 않는다. 그것이 "믿기로 한 선"이라는 뜻이다. 구역을 요소마다 나누면(제로 트러스트) 같은 검사가 운영망 안의 선에서도 문제를 찾는다."""),
    ("md", """## 2. 서명한 신원의 확인과 데이터 주인의 인가 규칙

- `verify(token, key)`: 토큰은 `본문 + "." + HMAC-SHA256 16진 서명`이다. 마지막 `.`으로 나눠, 서명이 맞으면 본문을 `json.loads`한 값을, 틀리면 `None`을 돌려준다. 비교에는 `hmac.compare_digest`를 쓴다.
- `owner_rule(order_id, user, role)`: `ORDERS`에 없는 주문이면 404, 주인이거나 역할이 `"직원"`이면 200, 아니면 403(20-3절).

<details><summary>힌트</summary>

`body, _, mac = token.rpartition(".")`, `good = hmac.new(key, body.encode(), hashlib.sha256).hexdigest()`.

</details>"""),
    ("run", """ORDERS = {"o1": "kim", "o2": "lee"}
KEY = b"demo-gateway-key"

def sign(claims, key):
    body = json.dumps(claims, sort_keys=True, ensure_ascii=False)
    return body + "." + hmac.new(key, body.encode(), hashlib.sha256).hexdigest()
print('준비 완료')"""),
    ("todo", """def verify(token, key):
    return ...

def owner_rule(order_id, user, role):
    return ...""", """def verify(token, key):
    body, _, mac = token.rpartition(".")
    good = hmac.new(key, body.encode(), hashlib.sha256).hexdigest()
    return json.loads(body) if hmac.compare_digest(mac, good) else None

def owner_rule(order_id, user, role):
    owner = ORDERS.get(order_id)
    if owner is None:
        return 404
    return 200 if owner == user or role == "직원" else 403"""),
    ("run", """token = sign({"user": "kim", "role": "고객"}, KEY)
assert verify(token, KEY) == {"user": "kim", "role": "고객"}
assert verify(token.replace("고객", "직원"), KEY) is None      # 본문을 바꾸면 서명이 맞지 않는다
assert verify(token, b"other-key") is None
assert verify("", KEY) is None
assert owner_rule("o1", "kim", "고객") == 200
assert owner_rule("o2", "kim", "고객") == 403
assert owner_rule("o2", "park", "직원") == 200
assert owner_rule("o9", "kim", "고객") == 404
print('통과')"""),
    ("sol", """입구가 서명한 신원만 믿으면, 입구를 건너뛴 요청이 직원이라고 주장해도 서명이 없어 거부된다. 주문의 주인은 ordering만 알므로 그 규칙은 ordering이 요청마다 본다."""),
    ("md", """## 3. 저장소에 든 비밀값 찾기

`leaked(repo)`를 완성한다. `repo`는 `파일 이름 → {설정 이름: 값}`이다. 설정 이름에 `KEY`, `PASSWORD`, `TOKEN`, `SECRET` 가운데 하나가 들어 있고 값이 `"${secret:"`로 시작하지 않으면 `(파일 이름, 설정 이름)`을 정의된 순서대로 목록에 넣는다(20-4절).

<details><summary>힌트</summary>

`re.compile(r"KEY|PASSWORD|TOKEN|SECRET").search(name)`. 파일과 설정을 두 겹 반복한다.

</details>"""),
    ("todo", """def leaked(repo):
    return ...""", """SECRET_NAME = re.compile(r"KEY|PASSWORD|TOKEN|SECRET")

def leaked(repo):
    return [(f, k) for f, conf in repo.items() for k, v in conf.items()
            if SECRET_NAME.search(k) and not v.startswith("${secret:")]"""),
    ("run", """REPO = {
    "settings.py": {"DB_HOST": "db.internal", "PAY_API_KEY": "pk_live_demo123", "PAGE_SIZE": "20"},
    "deploy.env": {"SHIP_API_KEY": "${secret:ship_api_key}", "LOG_LEVEL": "info"},
    "docker-compose.yml": {"DB_PASSWORD": "demo-pass", "WORKERS": "4"},
}
assert leaked(REPO) == [("settings.py", "PAY_API_KEY"), ("docker-compose.yml", "DB_PASSWORD")]
assert leaked({"a.ini": {"SESSION_SECRET": "x", "MAIL_TOKEN": "${secret:mail}"}}) == [("a.ini", "SESSION_SECRET")]
assert leaked({"ci.yml": {"api_token": "t-123"}}) == []        # 이름으로 찾는 검사의 한계
print('통과')"""),
    ("sol", """값이 비밀값 저장소를 가리키면 코드 저장소를 공개해도 새지 않는다. 이름으로만 찾는 검사는 소문자 이름이나 주소 안의 비밀번호를 놓치므로, 커밋 전 비밀값 탐지 도구와 함께 쓴다."""),
    ("md", """## 4. 키 id로 서명과 확인, 키 교체 단계의 판정

- `sign_kid(claims, kid, keys)`: 본문에 `"kid": kid`를 더해 `json.dumps(..., sort_keys=True, ensure_ascii=False)`로 만들고, `keys[kid]`로 HMAC-SHA256 서명을 붙인다.
- `verify_kid(token, keys)`: 본문의 `kid`가 `keys`에 없으면 `False`. 있으면 그 키로 다시 계산한 서명과 `hmac.compare_digest`로 비교한 결과.

점검 셀은 20-4절의 확장·이전·축소 단계와 "한 번에 바꾸기"를 확인한다.

<details><summary>힌트</summary>

`body = json.dumps(dict(claims, kid=kid), ...)`. 확인할 때는 `json.loads(body).get("kid")`로 키 id를 먼저 읽는다. 본문이 비면 `kid`는 `None`이다.

</details>"""),
    ("todo", """def sign_kid(claims, kid, keys):
    return ...

def verify_kid(token, keys):
    return ...""", """def sign_kid(claims, kid, keys):
    body = json.dumps(dict(claims, kid=kid), sort_keys=True, ensure_ascii=False)
    return body + "." + hmac.new(keys[kid], body.encode(), hashlib.sha256).hexdigest()

def verify_kid(token, keys):
    body, _, mac = token.rpartition(".")
    kid = json.loads(body).get("kid") if body else None
    if kid not in keys:
        return False
    return hmac.compare_digest(mac, hmac.new(keys[kid], body.encode(), hashlib.sha256).hexdigest())"""),
    ("run", """STORE = {"k1": b"demo-key-1", "k2": b"demo-key-2"}
old = sign_kid({"user": "kim"}, "k1", STORE)

def step(accepts, signer):
    keys = {k: STORE[k] for k in accepts}
    return verify_kid(old, keys), verify_kid(sign_kid({"user": "lee"}, signer, STORE), keys)

assert step(["k1"], "k1") == (True, True)
assert step(["k1", "k2"], "k1") == (True, True)           # 확장
assert step(["k1", "k2"], "k2") == (True, True)           # 이전
assert step(["k2"], "k2") == (False, True)                # 축소: 옛 토큰은 이제 거부된다
assert step(["k2"], "k1") == (False, False)               # 한 번에 바꾸기
assert verify_kid("", STORE) is False
print('통과')"""),
    ("sol", """받는 쪽이 먼저 넓히고, 보내는 쪽이 옮기고, 옛 키는 그 키로 낸 토큰이 만료된 뒤에 지운다. 19장의 확장·이전·축소와 같은 순서다."""),
    ("md", """## 5. 프로세스별 계정에서 필요 없는 권한 세기

`extra(grants, needs)`를 완성한다. `grants`는 `프로세스 → 쓸 수 있는 표 집합`, `needs`는 `프로세스 → 실제로 쓰는 표 집합`이다. 프로세스마다 필요 없는 표를 이름 순 목록으로 담은 사전을 `grants`의 순서로 돌려준다(20-5절).

<details><summary>힌트</summary>

`{p: sorted(tables - needs[p]) for p, tables in grants.items()}`.

</details>"""),
    ("run", """TABLES = {"books", "sales", "sales_processed", "carts", "orders", "order_lines",
          "outbox", "payments", "stock", "notify_processed"}
NEEDS = {
    "웹 앱": {"books", "carts", "orders", "order_lines", "outbox", "payments", "stock"},
    "메시지 릴레이": {"outbox"},
    "알림 작업자": {"notify_processed"},
    "판매 집계 작업자": {"sales", "sales_processed"},
}
print('준비 완료')"""),
    ("todo", """def extra(grants, needs):
    return ...""", """def extra(grants, needs):
    return {p: sorted(tables - needs[p]) for p, tables in grants.items()}"""),
    ("run", """shared = {p: set(TABLES) for p in NEEDS}
counts = {p: len(t) for p, t in extra(shared, NEEDS).items()}
assert counts == {"웹 앱": 3, "메시지 릴레이": 9, "알림 작업자": 9, "판매 집계 작업자": 8}
assert "payments" in extra(shared, NEEDS)["알림 작업자"]
assert extra(shared, NEEDS)["웹 앱"] == ["notify_processed", "sales", "sales_processed"]
least = {p: set(t) for p, t in NEEDS.items()}
assert all(v == [] for v in extra(least, NEEDS).values())
assert list(extra(least, NEEDS)) == list(NEEDS)
print('통과')"""),
    ("sol", """공유 계정에서는 알림 작업자가 뚫리면 `payments`까지 쓴다. 프로세스별 계정으로 나누면 필요 없는 권한이 0이 되지만, 한 프로세스인 웹 앱 안의 다섯 맥락은 계정으로 나뉘지 않는다."""),
    ("md", """## 6. 해시 사슬이 처음 끊긴 기록 찾기

20-6절의 `digest`와 `append`를 준다. `first_broken(log)`를 완성한다. 기록마다 `prev`가 앞 기록의 `hash`(첫 기록은 `GENESIS`)와 같고, `hash`를 뺀 나머지의 `digest`가 `hash`와 같은지 본다. 처음 어긋난 기록의 번호를, 어긋난 곳이 없으면 `None`을 돌려준다.

<details><summary>힌트</summary>

`prev = GENESIS`로 시작해 `enumerate(log)`로 돈다. 맞으면 `prev = rec["hash"]`.

</details>"""),
    ("run", """GENESIS = "0" * 64

def digest(rec):
    return hashlib.sha256(json.dumps(rec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def append(log, when, who, what):
    rec = {"when": when, "who": who, "what": what, "prev": log[-1]["hash"] if log else GENESIS}
    log.append(dict(rec, hash=digest(rec)))
print('준비 완료')"""),
    ("todo", """def first_broken(log):
    return ...""", """def first_broken(log):
    prev = GENESIS
    for i, rec in enumerate(log):
        body = {k: v for k, v in rec.items() if k != "hash"}
        if rec["prev"] != prev or digest(body) != rec["hash"]:
            return i
        prev = rec["hash"]
    return None"""),
    ("run", """log = []
append(log, "2027-01-03T09:00", "park", "가격 변경")
append(log, "2027-01-03T09:05", "lee", "로그인 실패")
append(log, "2027-01-03T09:07", "park", "재고 변경")
assert first_broken(log) is None
bad = [dict(r) for r in log]
bad[2]["who"] = "lee"
assert first_broken(bad) == 2
bad = [dict(r) for r in log]
bad[0]["what"] = "역할 변경"
bad[0]["hash"] = digest({k: v for k, v in bad[0].items() if k != "hash"})
assert first_broken(bad) == 1                       # 자기 해시만 다시 계산하면 다음 기록에서 끊긴다
assert first_broken(log[1:]) == 0                   # 앞 기록을 지워도 드러난다
print('통과')"""),
    ("sol", """사슬은 기록 하나를 고치거나 지운 것을 찾는다. 다만 기록을 쓸 수 있는 사람이 사슬 전체를 다시 계산하면 찾지 못하므로, 마지막 해시를 다른 계정의 저장소에 따로 적는다(20-6절)."""),
]
