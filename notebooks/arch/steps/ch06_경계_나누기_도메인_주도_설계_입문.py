CELLS = [
    ("md", """# 6장 실습 · 경계 맥락, 애그리거트, 데이터 소유권

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 모든 문제는 책방 서비스의 여섯 맥락(catalog, cart, ordering, payment, inventory, notification)을 쓴다. 표준 라이브러리만 쓴다."""),
    ("run", """from collections import Counter
from dataclasses import dataclass, field, fields, FrozenInstanceError
from itertools import combinations

@dataclass
class CatalogBook:        # catalog: 찾고 고르는 책
    book_id: str
    title: str
    author: str
    price: int

@dataclass
class StockItem:          # inventory: 창고에 쌓인 책
    book_id: str
    on_hand: int
    reserved: int

@dataclass(frozen=True)
class OrderLine:          # ordering: 주문서에 적힌 책 한 줄
    book_id: str
    title: str
    unit_price: int
    quantity: int

print('준비 완료')"""),
    ("md", """## 1. 맥락마다 다른 "책"

dataclass 여러 개를 받아, 모두에게 있는 필드 이름을 정렬한 리스트로 돌려주는 `shared_fields(*classes)`를 만든다. 클래스가 하나도 없으면 빈 리스트를 돌려준다.

<details><summary>힌트</summary>

`{f.name for f in fields(cls)}`로 필드 이름 집합을 만들고 `set.intersection`으로 겹치는 것만 남긴다. 집합은 순서가 없으니 마지막에 `sorted`한다.

</details>"""),
    ("todo", """def shared_fields(*classes):
    return ...""", """def shared_fields(*classes):
    if not classes:
        return []
    names = [{f.name for f in fields(c)} for c in classes]
    return sorted(set.intersection(*names))"""),
    ("run", """assert shared_fields(CatalogBook, StockItem, OrderLine) == ['book_id']
assert shared_fields(CatalogBook, OrderLine) == ['book_id', 'title']
assert shared_fields(StockItem) == ['book_id', 'on_hand', 'reserved']
assert shared_fields() == []
print('통과')"""),
    ("sol", """셋이 함께 쓰는 필드는 `book_id` 하나다. catalog와 ordering은 `title`도 함께 갖지만 `price`와 `unit_price`는 이름도 뜻도 다르다. 한 클래스로 합치면 이 차이가 사라진다."""),
    ("md", """## 2. 하위 도메인 나누기

`classify(differentiates, can_buy)`는 본문 6-3절과 같다. 차별점이면 `"핵심"`, 아니면서 살 수 있으면 `"일반"`, 둘 다 아니면 `"지원"`이다. 기능 이름 → (차별점인가, 살 수 있는가) 딕셔너리를 받아, 종류 → 기능 이름 목록(정렬) 딕셔너리를 돌려주는 `by_kind(answers)`를 만든다. 세 종류 키는 기능이 없어도 빈 리스트로 늘 있어야 한다.

<details><summary>힌트</summary>

`{"핵심": [], "지원": [], "일반": []}`에서 시작해 기능마다 `classify`의 결과 키에 이름을 더하고, 끝에 목록을 정렬한다.

</details>"""),
    ("run", """def classify(differentiates, can_buy):
    if differentiates:
        return "핵심"
    return "일반" if can_buy else "지원"
print('classify 준비')"""),
    ("todo", """def by_kind(answers):
    return ...""", """def by_kind(answers):
    out = {"핵심": [], "지원": [], "일반": []}
    for name, (diff, buy) in answers.items():
        out[classify(diff, buy)].append(name)
    return {k: sorted(v) for k, v in out.items()}"""),
    ("run", """store = {"catalog": (True, False), "cart": (False, False), "ordering": (False, False),
         "inventory": (False, False), "payment": (False, True), "notification": (False, True)}
assert by_kind(store) == {"핵심": ["catalog"], "지원": ["cart", "inventory", "ordering"], "일반": ["notification", "payment"]}
same_day = dict(store, inventory=(True, False))   # 당일 배송으로 경쟁한다면
assert by_kind(same_day)["핵심"] == ["catalog", "inventory"]
assert by_kind({}) == {"핵심": [], "지원": [], "일반": []}
print('통과')"""),
    ("sol", """분류는 경쟁 가정에서 나온 판단이다. 가정이 "당일 배송"으로 바뀌면 inventory가 핵심으로 옮겨 간다. 그래서 분류 결과와 함께 그 가정을 적어 둔다."""),
    ("md", """## 3. 경계에서 옮겨 적기

catalog의 책과 수량을 받아 ordering의 `OrderLine`을 만드는 `to_order_line(book, quantity)`를 만든다. 주문한 순간의 가격을 복사해야 한다. 수량이 1보다 작으면 `ValueError`를 낸다.

<details><summary>힌트</summary>

`OrderLine(book.book_id, book.title, book.price, quantity)`. 정수는 바뀌지 않는 값이라 복사한 뒤 catalog의 가격이 바뀌어도 `OrderLine`은 그대로다.

</details>"""),
    ("todo", """def to_order_line(book, quantity):
    return ...""", """def to_order_line(book, quantity):
    if quantity < 1:
        raise ValueError("수량은 1 이상이다")
    return OrderLine(book.book_id, book.title, book.price, quantity)"""),
    ("run", """b = CatalogBook("b1", "파이썬 입문", "김가온", 18000)
line = to_order_line(b, 2)
assert isinstance(line, OrderLine) and line.unit_price == 18000 and line.quantity == 2
b.price = 20000
assert line.unit_price * line.quantity == 36000
try:
    to_order_line(b, 0)
    raise AssertionError("수량 0을 막지 못했다")
except ValueError:
    pass
print('통과')"""),
    ("sol", """ordering이 catalog 객체를 그대로 가리키면 catalog의 가격 인상이 지난 주문 합계까지 바꾼다. 경계에서 받는 쪽의 말로 옮겨 적으면 catalog 안의 올바른 변경이 ordering의 규칙을 깨지 않는다."""),
    ("md", """## 4. 함께 바뀐 쌍 세기와 묶기

변경 기록은 (설명, 건드린 부분 집합) 목록이다.

- `co_change(changes)`: 두 부분씩 고른 쌍(알파벳 순으로 정렬한 튜플) → 함께 바뀐 횟수의 `Counter`를 돌려준다.
- `group(changes, threshold)`: 함께 바뀐 횟수가 `threshold` 이상인 쌍을 같은 묶음으로 합친다(이어진 쌍은 모두 한 묶음). 기록에 나온 모든 부분이 어느 묶음엔가 들어가야 한다. 각 묶음을 정렬하고, 묶음 목록도 정렬해 돌려준다.

<details><summary>힌트</summary>

쌍은 `combinations(sorted(parts), 2)`로 만든다. 묶기는 부분마다 `{p}` 집합으로 시작해, 기준을 넘는 쌍의 두 집합이 다르면 합친다.

</details>"""),
    ("todo", """def co_change(changes):
    return ...

def group(changes, threshold):
    return ...""", """def co_change(changes):
    pairs = Counter()
    for _, parts in changes:
        pairs.update(combinations(sorted(parts), 2))
    return pairs

def group(changes, threshold):
    parts = sorted(set().union(*(p for _, p in changes)))
    groups = [{p} for p in parts]
    for (a, b), n in co_change(changes).items():
        ga = next(g for g in groups if a in g)
        gb = next(g for g in groups if b in g)
        if n >= threshold and ga is not gb:
            ga |= gb
            groups.remove(gb)
    return sorted(sorted(g) for g in groups)"""),
    ("run", """CHANGES = [
    ("저자 필터", {"search", "book_info"}), ("출판사 추가", {"book_info", "search"}),
    ("판매량 순위", {"search", "book_info"}), ("수량 바꾸기", {"cart", "order_form"}),
    ("주문 취소", {"order_form", "stock", "notice"}), ("결제 수단", {"payment"}),
    ("결제 실패 안내", {"payment", "notice"}), ("예약 주문", {"stock", "order_form"}),
    ("입고 기록", {"stock"}), ("문자 알림", {"notice"}),
    ("바뀐 가격 표시", {"cart", "book_info"}), ("배송비", {"order_form", "cart"}),
]
pairs = co_change(CHANGES)
assert pairs[("book_info", "search")] == 3 and pairs[("cart", "order_form")] == 2
assert pairs[("notice", "order_form")] == 1 and ("search", "book_info") not in pairs
assert sum(pairs.values()) == 11
assert group(CHANGES, 3) == [["book_info", "search"], ["cart"], ["notice"], ["order_form"], ["payment"], ["stock"]]
assert group(CHANGES, 2) == [["book_info", "search"], ["cart", "order_form", "stock"], ["notice"], ["payment"]]
assert group(CHANGES, 1) == [["book_info", "cart", "notice", "order_form", "payment", "search", "stock"]]
print('통과')"""),
    ("sol", """기준값 1에서는 모든 부분이 한 묶음이 된다. order_form처럼 흐름을 잇는 부분이 묶음들을 이어 붙이기 때문이다. 숫자는 후보를 고르는 데 쓰고, 마지막 판단은 변경 이유를 읽어서 한다."""),
    ("md", """## 5. 부패 방지 계층

가짜 결제 회사는 `{"resCd": "0000", "payAmt": "36000"}` 같은 응답을 준다. `resCd`가 `"0000"`이면 승인, 그 밖은 거절이다. 거절일 때만 `"errMsg"` 키가 있을 수 있다. 응답을 payment 맥락의 `PaymentResult(approved, amount, reason)`로 옮기는 `translate(raw)`를 만든다. `amount`는 정수, `reason`은 승인이면 `""`, 거절이면 `errMsg`(없으면 `"알 수 없음"`)이다.

<details><summary>힌트</summary>

`raw.get("errMsg", "알 수 없음")`을 쓴다. 바깥 이름(`resCd`, `payAmt`, `errMsg`)은 이 함수 안에만 나와야 한다.

</details>"""),
    ("run", """@dataclass(frozen=True)
class PaymentResult:
    approved: bool
    amount: int
    reason: str
print('PaymentResult 준비')"""),
    ("todo", """def translate(raw):
    return ...""", """def translate(raw):
    ok = raw["resCd"] == "0000"
    reason = "" if ok else raw.get("errMsg", "알 수 없음")
    return PaymentResult(ok, int(raw["payAmt"]), reason)"""),
    ("run", """assert translate({"resCd": "0000", "payAmt": "36000"}) == PaymentResult(True, 36000, "")
assert translate({"resCd": "E102", "payAmt": "150000", "errMsg": "한도 초과"}) == PaymentResult(False, 150000, "한도 초과")
assert translate({"resCd": "E999", "payAmt": "5000"}) == PaymentResult(False, 5000, "알 수 없음")
print('통과')"""),
    ("sol", """결제 회사가 필드 이름을 바꾸면 이 함수 하나만 고친다. ordering은 `PaymentResult`의 필드만 읽으므로 바깥 모양을 모른다."""),
    ("md", """## 6. 주문 애그리거트

`Order`를 완성한다. 불변 조건은 셋이다.

1. `total`은 늘 항목의 `unit_price × quantity` 합이다.
2. 상태가 `"작성 중"`일 때만 `add_line`과 `remove_line(book_id)`가 된다. 그 밖에는 `OrderError`를 낸다.
3. 빈 주문은 `confirm`할 수 없다(`OrderError`).

`lines`는 바깥에서 고칠 수 없게 튜플로 돌려준다. `remove_line`은 그 `book_id`의 항목을 모두 뺀다. 그런 항목이 없으면 `OrderError`를 낸다.

<details><summary>힌트</summary>

상태 검사를 한 메서드로 모아 두면 `add_line`과 `remove_line`에서 함께 쓸 수 있다. `total`은 저장하지 말고 `@property`로 계산한다.

</details>"""),
    ("run", """class OrderError(Exception):
    pass
print('OrderError 준비')"""),
    ("todo", """class Order:
    def __init__(self, order_id):
        self.order_id = order_id
        self._lines = []
        self._status = "작성 중"

    @property
    def lines(self):
        ...

    @property
    def status(self):
        ...

    @property
    def total(self):
        ...

    def add_line(self, line):
        ...

    def remove_line(self, book_id):
        ...

    def confirm(self):
        ...""", """class Order:
    def __init__(self, order_id):
        self.order_id = order_id
        self._lines = []
        self._status = "작성 중"

    @property
    def lines(self):
        return tuple(self._lines)

    @property
    def status(self):
        return self._status

    @property
    def total(self):
        return sum(l.unit_price * l.quantity for l in self._lines)

    def _require_draft(self):
        if self._status != "작성 중":
            raise OrderError(f"{self._status} 주문은 항목을 바꿀 수 없다")

    def add_line(self, line):
        self._require_draft()
        self._lines.append(line)

    def remove_line(self, book_id):
        self._require_draft()
        kept = [l for l in self._lines if l.book_id != book_id]
        if len(kept) == len(self._lines):
            raise OrderError(f"{book_id} 항목이 없다")
        self._lines = kept

    def confirm(self):
        if not self._lines:
            raise OrderError("빈 주문은 확정할 수 없다")
        self._status = "확정\""""),
    ("run", """def raises(fn, exc):
    try:
        fn()
    except exc:
        return True
    return False

o = Order("o1")
assert o.total == 0 and o.status == "작성 중" and o.lines == ()
assert raises(o.confirm, OrderError)
o.add_line(OrderLine("b1", "파이썬 입문", 18000, 2))
o.add_line(OrderLine("b2", "설계의 기초", 24000, 1))
o.add_line(OrderLine("b1", "파이썬 입문", 18000, 1))
assert o.total == 78000
o.remove_line("b1")
assert o.total == 24000 and [l.book_id for l in o.lines] == ["b2"]
assert raises(lambda: o.remove_line("zz"), OrderError)
o.confirm()
assert o.status == "확정"
assert raises(lambda: o.add_line(OrderLine("b3", "x", 1, 1)), OrderError)
assert raises(lambda: o.remove_line("b2"), OrderError)
assert raises(lambda: o.lines.append(None), AttributeError)
assert raises(lambda: setattr(o, "total", 0), AttributeError)
assert raises(lambda: setattr(o.lines[0], "quantity", 9), FrozenInstanceError)
assert o.total == 24000
print('통과')"""),
    ("sol", """상태 검사를 `_require_draft` 한 곳에 모으면, 새 변경 메서드를 더할 때도 같은 규칙을 빠뜨리지 않는다. 합계를 계산으로 두었으니 항목을 빼도 합계가 어긋날 일이 없다. 밑줄로 시작하는 `_lines`를 바깥에서 직접 고치는 것까지는 Python이 막지 못한다. 이 약속을 검사로 강제하는 방법은 9장에서 다룬다."""),
    ("md", """## 7. 데이터 소유권 위반 찾기

`OWNER`는 표 → 주인 맥락이다. 접근 목록은 (맥락, 표, `"read"` 또는 `"write"`) 튜플이다. 주인이 아닌 맥락의 쓰기를 접근 목록 순서대로 돌려주는 `violations(access)`를 만든다. 결과는 (맥락, 표) 튜플의 리스트다. `OWNER`에 없는 표에 접근하면 `KeyError`가 나도 된다.

<details><summary>힌트</summary>

`op == "write" and OWNER[table] != module`인 것만 고른다. 읽기는 위반으로 세지 않는다.

</details>"""),
    ("run", """OWNER = {"BOOKS": "catalog", "CARTS": "cart", "ORDERS": "ordering",
         "PAYMENTS": "payment", "STOCK": "inventory", "NOTICES": "notification"}
print('OWNER 준비')"""),
    ("todo", """def violations(access):
    return ...""", """def violations(access):
    return [(m, t) for m, t, op in access if op == "write" and OWNER[t] != m]"""),
    ("run", """ACCESS = [
    ("cart", "CARTS", "write"), ("ordering", "CARTS", "write"), ("ordering", "BOOKS", "read"),
    ("ordering", "STOCK", "write"), ("ordering", "ORDERS", "write"),
    ("payment", "PAYMENTS", "write"), ("notification", "NOTICES", "write"),
    ("notification", "ORDERS", "write"), ("inventory", "STOCK", "write"),
]
assert violations(ACCESS) == [("ordering", "CARTS"), ("ordering", "STOCK"), ("notification", "ORDERS")]
assert violations([("ordering", "BOOKS", "read")]) == []
assert violations([]) == []
print('통과')"""),
    ("sol", """ordering의 CARTS 쓰기(장바구니 비우기)는 cart가 공개한 함수로, STOCK 쓰기는 inventory가 공개한 `reserve(book_id, quantity)` 같은 함수로, notification의 ORDERS 쓰기는 ordering의 공개 함수나 notification 자기 표(NOTICES)로 바꾼다. 접근 목록이 있으면 이 규칙을 기계적으로 검사할 수 있다."""),
]
