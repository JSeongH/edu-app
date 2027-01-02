CELLS = [
    ("md", """# 10장 실습 · 호출 사슬, 메서드의 약속, 상태 코드, 커서, 계약과 버전

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 수치(일하는 시간, 가용성, 느린 호출 확률)는 모두 본문과 같은 가정값이다. 표준 라이브러리만 쓴다."""),
    ("run", """import base64, json, math
print('준비 완료')"""),
    ("md", """## 1. 사슬의 지연과 느린 호출

- `chain_latency(bases)`: 서비스 이름 → 일하는 시간(ms) 딕셔너리를 받아, 직렬 사슬에서 클라이언트가 기다리는 시간(ms)을 돌려준다.
- `p_any_slow(p, n)`: 서비스마다 확률 `p`로 느린 호출이 생기고 서로 독립일 때, n단계 사슬이 느린 호출을 하나 이상 만날 확률을 소수 넷째 자리로 반올림해 돌려준다.

<details><summary>힌트</summary>

사슬에서는 앞 서비스가 뒤 서비스의 답을 기다리므로 지연이 더해진다. 하나 이상 느릴 확률은 1에서 "모두 느리지 않을 확률" $(1-p)^n$을 뺀다.

</details>"""),
    ("todo", """def chain_latency(bases):
    return ...

def p_any_slow(p, n):
    return ...""", """def chain_latency(bases):
    return sum(bases.values())

def p_any_slow(p, n):
    return round(1 - (1 - p) ** n, 4)"""),
    ("run", """assert chain_latency({"ordering": 20, "payment": 60, "inventory": 30}) == 110
assert chain_latency({"ordering": 20}) == 20
assert p_any_slow(0.04, 3) == 0.1153
assert p_any_slow(0.04, 1) == 0.04
assert p_any_slow(0.02, 5) == 0.0961
print('통과')"""),
    ("sol", """세 단계에서 11.5%이면 5%보다 크므로, 사슬의 p95는 느린 요청 쪽에 떨어진다. 서비스마다 p95 목표를 지켜도 사슬 전체는 목표를 넘을 수 있는 이유다."""),
    ("md", """## 2. 직렬 사슬의 가용성과 허용 중단

- `serial(*availabilities)`: 직렬 사슬의 가용성(장애가 서로 독립이라는 가정).
- `allowed_downtime(availability, days=30)`: 그 가용성이 `days`일 동안 허용하는 중단을 분 단위로, 소수 첫째 자리로 반올림해 돌려준다.
- `per_step_needed(target, n)`: n단계가 모두 같은 가용성일 때, 사슬이 `target`을 지키려면 단계마다 필요한 가용성을 소수 여섯째 자리로 반올림해 돌려준다.

<details><summary>힌트</summary>

`math.prod`로 곱한다. 허용 중단은 `days * 24 * 60 * (1 - availability)`다. 같은 값 $a$를 n번 곱해 target이 되려면 $a = target^{1/n}$이다.

</details>"""),
    ("todo", """def serial(*availabilities):
    return ...

def allowed_downtime(availability, days=30):
    return ...

def per_step_needed(target, n):
    return ...""", """def serial(*availabilities):
    return math.prod(availabilities)

def allowed_downtime(availability, days=30):
    return round(days * 24 * 60 * (1 - availability), 1)

def per_step_needed(target, n):
    return round(target ** (1 / n), 6)"""),
    ("run", """assert round(serial(0.999, 0.999, 0.999), 6) == 0.997003
assert allowed_downtime(0.999) == 43.2
assert allowed_downtime(serial(0.999, 0.999, 0.999)) == 129.5
assert allowed_downtime(0.999, days=31) == 44.6
assert per_step_needed(0.999, 1) == 0.999
assert per_step_needed(0.999, 10) == 0.9999
print('통과')"""),
    ("sol", """10단계 사슬이 99.9%를 지키려면 단계마다 약 99.99%가 필요하다. 이 계산은 장애가 독립일 때만 맞는다. 같은 데이터베이스를 나눠 쓰는 서비스는 함께 멈추므로 곱보다 높게 나온다(본문 10-4절)."""),
    ("md", """## 3. 응답을 잃었을 때 다시 보내도 되는 요청

`can_resend(request)`는 `(메서드, 경로)` 튜플을 받아, 응답을 잃었을 때 별다른 장치 없이 그대로 다시 보내도 되면 `True`를 돌려준다. 기준은 MDN 표의 멱등성이다. `resend_plan(requests)`는 요청 목록을 받아 `{"다시 보낸다": [...], "확인 먼저": [...]}`를 돌려준다. 두 목록은 받은 순서를 지킨다.

<details><summary>힌트</summary>

멱등 메서드는 GET, HEAD, OPTIONS, PUT, DELETE다. POST와 PATCH는 멱등이 아니다. 메서드 이름은 대문자로 맞춘 뒤 비교한다.

</details>"""),
    ("todo", """IDEMPOTENT = {"GET", "HEAD", "OPTIONS", "PUT", "DELETE"}

def can_resend(request):
    return ...

def resend_plan(requests):
    return ...""", """IDEMPOTENT = {"GET", "HEAD", "OPTIONS", "PUT", "DELETE"}

def can_resend(request):
    method, _path = request
    return method.upper() in IDEMPOTENT

def resend_plan(requests):
    plan = {"다시 보낸다": [], "확인 먼저": []}
    for r in requests:
        plan["다시 보낸다" if can_resend(r) else "확인 먼저"].append(r)
    return plan"""),
    ("run", """REQS = [("POST", "/v1/orders"), ("PUT", "/v1/carts/kim/items/b7"), ("get", "/v1/orders/o011"),
        ("PATCH", "/v1/orders/o011"), ("DELETE", "/v1/carts/kim/items/b7")]
assert can_resend(("PUT", "/v1/carts/kim/items/b7")) is True
assert can_resend(("POST", "/v1/orders")) is False
plan = resend_plan(REQS)
assert plan["다시 보낸다"] == [("PUT", "/v1/carts/kim/items/b7"), ("get", "/v1/orders/o011"), ("DELETE", "/v1/carts/kim/items/b7")]
assert plan["확인 먼저"] == [("POST", "/v1/orders"), ("PATCH", "/v1/orders/o011")]
print('통과')"""),
    ("sol", """"확인 먼저"에 든 주문 만들기는 다시 보내면 주문이 둘이 될 수 있다. 다시 보내기 전에 주문 목록을 조회하거나, 요청마다 고유 번호를 붙이는 멱등 키(16장)를 쓴다. 메서드가 멱등이라는 것은 서버 코드가 그 약속을 지킬 때만 참이다."""),
    ("md", """## 4. 상태 코드와 문제 상세

주문 한 줄을 검사하는 `order_error(book_id, qty, stock)`를 만든다. `stock`은 책 id → 남은 권수 딕셔너리다. 문제가 없으면 `None`, 있으면 RFC 9457 꼴의 딕셔너리를 돌려준다. 검사 순서와 값은 다음과 같다.

1. 수량이 1보다 작다: `status` 422, `type` `"/problems/invalid-quantity"`, `title` `"수량 오류"`.
2. 본문의 책 id가 없는 책이다: `status` 422, `type` `"/problems/no-such-book"`, `title` `"없는 책"`. 경로(`/v1/orders`)가 가리키는 자원은 있으므로 404가 아니라, 본문의 뜻이 틀린 422다(본문 10-6절).
3. 재고가 모자라다: `status` 409, `type` `"/problems/out-of-stock"`, `title` `"재고 부족"`, 더한 필드 `available`(남은 권수).

모든 문제 딕셔너리에는 `type`, `title`, `status`, `detail` 넷이 있고, `detail`은 비지 않은 문자열이다.

<details><summary>힌트</summary>

앞 조건에 걸리면 바로 `return`한다. 수량 0은 창고 사정과 상관없이 늘 틀린 요청이므로 재고보다 먼저 검사한다.

</details>"""),
    ("todo", """def order_error(book_id, qty, stock):
    return ...""", """def order_error(book_id, qty, stock):
    if qty < 1:
        return {"type": "/problems/invalid-quantity", "title": "수량 오류", "status": 422,
                "detail": f"수량은 1 이상이어야 하는데 {qty}이 왔다."}
    if book_id not in stock:
        return {"type": "/problems/no-such-book", "title": "없는 책", "status": 422,
                "detail": f"{book_id}라는 책이 없다."}
    if qty > stock[book_id]:
        return {"type": "/problems/out-of-stock", "title": "재고 부족", "status": 409,
                "detail": f"{book_id}은 {stock[book_id]}권 남았는데 {qty}권을 주문했다.",
                "available": stock[book_id]}
    return None"""),
    ("run", """STOCK = {"b1": 5, "b7": 1}
assert order_error("b1", 2, STOCK) is None
e = order_error("b7", 2, STOCK)
assert (e["status"], e["type"], e["available"]) == (409, "/problems/out-of-stock", 1)
assert order_error("b7", 0, STOCK)["status"] == 422
assert order_error("b9", 0, STOCK)["type"] == "/problems/invalid-quantity"
assert (order_error("b9", 1, STOCK)["status"], order_error("b9", 1, STOCK)["type"]) == (422, "/problems/no-such-book")
for bad in (order_error("b7", 2, STOCK), order_error("b7", 0, STOCK), order_error("b9", 1, STOCK)):
    assert {"type", "title", "status", "detail"} <= set(bad) and isinstance(bad["detail"], str) and bad["detail"]
    json.dumps(bad, ensure_ascii=False)
print('통과')"""),
    ("sol", """클라이언트는 `type`으로 문제 종류를 가리고, `available` 같은 더한 필드로 안내 문구를 만든다. 409는 창고 사정이 바뀌면 같은 주문이 성공할 수 있지만, 422는 요청을 고치기 전에는 늘 실패한다. 같은 422인 수량 오류와 없는 책은 `type`으로 가린다. `GET /v1/books/b9`처럼 경로가 가리키는 책이 없을 때라면 404다."""),
    ("md", """## 5. 커서 페이지 나누기

`items`는 주문 id의 내림차순 목록이다(새 주문이 앞). `page_by_cursor(items, cursor, limit)`는 `(쪽, 다음 커서)`를 돌려준다.

- `cursor`가 `None`이면 맨 앞부터, 아니면 커서가 가리키는 id보다 작은 것부터 `limit`개를 준다.
- 커서는 `{"before": 마지막 id}`를 JSON으로 적고 `base64.urlsafe_b64encode`로 옮긴 문자열이다. 준비된 `encode_cursor`, `decode_cursor`를 쓴다.
- 더 줄 항목이 없으면 다음 커서는 `None`이다.

<details><summary>힌트</summary>

`rest = [i for i in items if before is None or i < before]`로 남은 항목을 고르고, `rest[:limit]`를 쪽으로 준다. 다음 커서는 `len(rest) > limit`일 때만 만든다.

</details>"""),
    ("run", """def encode_cursor(last_id):
    return base64.urlsafe_b64encode(json.dumps({"before": last_id}).encode()).decode()

def decode_cursor(cursor):
    return json.loads(base64.urlsafe_b64decode(cursor))["before"]

print(encode_cursor("o008"), decode_cursor(encode_cursor("o008")))"""),
    ("todo", """def page_by_cursor(items, cursor, limit):
    return ...""", """def page_by_cursor(items, cursor, limit):
    before = decode_cursor(cursor) if cursor else None
    rest = [i for i in items if before is None or i < before]
    page = rest[:limit]
    return page, (encode_cursor(page[-1]) if len(rest) > limit else None)"""),
    ("run", """ids = [f"o{i:03d}" for i in range(10, 0, -1)]
p1, c1 = page_by_cursor(ids, None, 3)
assert p1 == ["o010", "o009", "o008"] and decode_cursor(c1) == "o008"
ids.insert(0, "o011")          # 1쪽을 본 뒤 새 주문
ids.remove("o007")             # 그리고 주문 하나가 지워졌다
p2, c2 = page_by_cursor(ids, c1, 3)
assert p2 == ["o006", "o005", "o004"]
p3, c3 = page_by_cursor(ids, c2, 3)
assert p3 == ["o003", "o002", "o001"] and c3 is None
assert page_by_cursor([], None, 3) == ([], None)
print('통과')"""),
    ("sol", """새 주문 o011이 앞에 끼고 o007이 지워져도 2쪽은 "o008보다 작은 것"부터라 겹치거나 빠지지 않는다. 지워진 o007은 원래 볼 수 없는 항목이다. 오프셋 방식이라면 같은 상황에서 2쪽이 o008을 다시 주었을 것이다."""),
    ("md", """## 6. 역호환 변경 판정기

계약은 `{"request": {이름: (형, 필수 여부)}, "response": {이름: 형}}`이다. `breaking_changes(old, new)`는 old 계약을 쓰는 클라이언트가 new 서버에서 깨지는 변경을 본문 10-8절과 같은 문구로 모은 목록을 돌려준다. 본문과 같은 순서로 검사한다.

1. old 응답 필드마다: new에 없으면 `"응답 필드 삭제: 이름"`, 형이 다르면 `"응답 필드 형 바뀜: 이름"`.
2. new 요청 필드마다: old에 없고 필수면 `"필수 요청 필드 추가: 이름"`, old와 형이 다르면 `"요청 필드 형 바뀜: 이름"`, old에서 선택이던 것이 필수가 되면 `"선택 요청 필드가 필수로: 이름"`.

<details><summary>힌트</summary>

본문 10-8절의 코드를 보지 않고 먼저 써 본다. `old["request"].get(name)`이 `None`이면 새로 더한 필드다.

</details>"""),
    ("todo", """def breaking_changes(old, new):
    return ...""", """def breaking_changes(old, new):
    problems = []
    for name, kind in old["response"].items():
        if name not in new["response"]:
            problems.append(f"응답 필드 삭제: {name}")
        elif new["response"][name] != kind:
            problems.append(f"응답 필드 형 바뀜: {name}")
    for name, (kind, required) in new["request"].items():
        before = old["request"].get(name)
        if before is None and required:
            problems.append(f"필수 요청 필드 추가: {name}")
        elif before is not None and before[0] != kind:
            problems.append(f"요청 필드 형 바뀜: {name}")
        elif before is not None and required and not before[1]:
            problems.append(f"선택 요청 필드가 필수로: {name}")
    return problems"""),
    ("run", """V1 = {"request": {"book_id": ("str", True), "qty": ("int", True), "coupon": ("str", False)},
      "response": {"order_id": "str", "total": "int", "title": "str"}}
def with_(part, **fields):
    new = {k: dict(v) for k, v in V1.items()}
    new[part] = {k: v for k, v in {**new[part], **fields}.items() if v is not None}
    return new
assert breaking_changes(V1, V1) == []
assert breaking_changes(V1, with_("response", currency="str")) == []
assert breaking_changes(V1, with_("request", gift_wrap=("bool", False))) == []
assert breaking_changes(V1, with_("response", title=None, book_title="str")) == ["응답 필드 삭제: title"]
assert breaking_changes(V1, with_("response", total="str")) == ["응답 필드 형 바뀜: total"]
assert breaking_changes(V1, with_("request", coupon=("str", True), address=("str", True))) == [
    "선택 요청 필드가 필수로: coupon", "필수 요청 필드 추가: address"]
assert breaking_changes(V1, with_("request", qty=("str", True))) == ["요청 필드 형 바뀜: qty"]
print('통과')"""),
    ("sol", """더하기만 하고(응답 필드, 선택 요청 필드) 지우거나 바꾸지 않으면 빈 목록이 나온다. 이 판정기는 클라이언트가 모르는 응답 필드를 무시한다는 약속을 전제로 한다. 그 약속이 없으면 응답 필드 추가도 깨지는 변경이 된다."""),
    ("md", """## 7. 다음 버전 번호

`next_version(version, old, new, adds_feature)`는 `주.부.수` 꼴의 지금 버전과 두 계약을 받아 다음 버전을 돌려준다. 문제 6의 `breaking_changes`가 빈 목록이 아니면 주 버전을, 아니고 `adds_feature`가 참이면 부 버전을, 둘 다 아니면 수 버전을 올린다. 올린 자리보다 오른쪽 자리는 0으로 돌린다.

<details><summary>힌트</summary>

`map(int, version.split("."))`로 세 자리를 정수로 나눈다. 부 버전 9 다음은 10이다.

</details>"""),
    ("todo", """def next_version(version, old, new, adds_feature):
    return ...""", """def next_version(version, old, new, adds_feature):
    major, minor, patch = map(int, version.split("."))
    if breaking_changes(old, new):
        return f"{major + 1}.0.0"
    if adds_feature:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}\""""),
    ("run", """assert next_version("1.4.2", V1, with_("response", currency="str"), True) == "1.5.0"
assert next_version("1.4.2", V1, with_("response", title=None), True) == "2.0.0"
assert next_version("1.4.2", V1, V1, False) == "1.4.3"
assert next_version("0.9.3", V1, V1, True) == "0.10.0"
print('통과')"""),
    ("sol", """경로에는 주 버전만 넣는다(`/v1/`). 2.0.0이 나오면 `/v1`과 `/v2`를 한동안 함께 운영하고, 옛 클라이언트가 옮겨 갈 기간을 알린다. `/v1`을 언제 닫을지는 누가 아직 쓰는지 재야 정할 수 있다(18장)."""),
]
