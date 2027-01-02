CELLS = [
    ("md", """# 8장 실습 · 포트와 어댑터, 의존성 역전

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 모든 문제는 책방 주문(ordering)의 저장 포트와 결제 포트를 쓴다. 표준 라이브러리만 쓰고, 데이터베이스는 메모리에만 연다(`":memory:"`)."""),
    ("run", """import ast, inspect, io, json, sqlite3, unittest
from dataclasses import dataclass, replace
from typing import Protocol

@dataclass(frozen=True)
class Order:
    order_id: int
    user: str
    items: tuple[str, ...]
    total: int
    status: str = "확정"

    @staticmethod
    def check_items(items):          # 도메인 규칙: 빈 장바구니는 주문할 수 없다
        if not items:
            raise ValueError("장바구니가 비었다")

@dataclass(frozen=True)
class PaymentResult:
    approved: bool
    amount: int

class OrderRepository(Protocol):     # 주도되는 포트: 주문을 저장하고 찾는다
    def next_id(self) -> int: ...
    def save(self, order: Order) -> None: ...
    def get(self, order_id: int) -> Order | None: ...

class PaymentPort(Protocol):         # 주도되는 포트: 주문 금액을 받는다
    def charge(self, user: str, amount: int) -> PaymentResult: ...

class OrderRepositoryContract:       # 저장 포트의 계약 시험(본문 8-5절과 같다)
    def make(self):
        raise NotImplementedError

    def test_save_then_get(self):
        repo = self.make()
        order = Order(repo.next_id(), "민지", ("b1", "b3"), 48000)
        repo.save(order)
        self.assertEqual(repo.get(order.order_id), order)

    def test_missing_is_none(self):
        self.assertIsNone(self.make().get(99))

    def test_ids_grow(self):
        repo = self.make()
        first = repo.next_id()
        repo.save(Order(first, "민지", ("b1",), 18000))
        self.assertEqual(repo.next_id(), first + 1)

    def test_ids_after_gap(self):
        repo = self.make()
        repo.save(Order(5, "민지", ("b1",), 18000))
        self.assertGreater(repo.next_id(), 5)

    def test_save_again_replaces(self):
        repo = self.make()
        order = Order(repo.next_id(), "민지", ("b1",), 18000)
        repo.save(order)
        repo.save(replace(order, status="취소"))
        self.assertEqual(repo.get(order.order_id).status, "취소")

def run(case):
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(case)
    result = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    return result.testsRun, sorted(t._testMethodName for t, _ in result.failures + result.errors)

PRICES = {"b1": 18000, "b2": 24000, "b3": 30000}
print('준비 완료')"""),
    ("md", """## 1. 핵심이 어댑터를 import하는가

모듈 이름 → 소스 문자열 딕셔너리 `sources`와 핵심 모듈 이름 `core`를 받아, `core`의 소스가 import하는 **내부 모듈**(`sources`의 키) 이름을 정렬한 리스트로 돌려주는 `core_imports(sources, core)`를 만든다. `import a.b`와 `from a.b import c`는 모두 `a`로 센다. 바깥 모듈(`typing`, `sqlite3`)은 세지 않는다.

<details><summary>힌트</summary>

`ast.walk(ast.parse(src))`로 노드를 돌며 `ast.Import`이면 `alias.name`을, `ast.ImportFrom`이면 `node.module`을 `.`로 잘라 첫 조각을 모은다. `from . import x`처럼 `module`이 `None`인 경우는 건너뛴다. 마지막에 `sources`의 키와 겹치는 것만 남겨 정렬한다.

</details>"""),
    ("todo", """def core_imports(sources, core):
    return ...""", """def core_imports(sources, core):
    found = set()
    for node in ast.walk(ast.parse(sources[core])):
        if isinstance(node, ast.Import):
            found.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
    return sorted(found & set(sources))"""),
    ("run", """BEFORE = {"ordering": "import sqlite_orders\\nimport payment.client\\n",
          "sqlite_orders": "import sqlite3\\n", "payment": ""}
AFTER = {"ordering": "from typing import Protocol\\nclass OrderRepository(Protocol): ...\\n",
         "sqlite_orders": "import sqlite3\\nfrom ordering import Order\\n",
         "app": "import ordering, sqlite_orders\\n"}
assert core_imports(BEFORE, "ordering") == ["payment", "sqlite_orders"]
assert core_imports(AFTER, "ordering") == []
assert core_imports(AFTER, "app") == ["ordering", "sqlite_orders"]
assert core_imports(AFTER, "sqlite_orders") == ["ordering"]
print('통과')"""),
    ("sol", """포트를 둔 판에서는 ordering이 import하는 내부 모듈이 없고, 어댑터(`sqlite_orders`)와 조립 코드(`app`)가 ordering을 import한다. 실제 ordering은 ADR-0003대로 catalog·cart·inventory도 import하므로, 규칙 "핵심은 어댑터를 import하지 않는다"를 기계로 지키려면 어댑터 모듈 목록과 겹치는지 본다(`set(core_imports(sources, "ordering")) & ADAPTERS`가 빈 집합인지)."""),
    ("md", """## 2. 어댑터의 메서드 모양 검사

`runtime_checkable`은 메서드가 있는지만 본다(본문 8-3절). 포트 클래스와 어댑터 클래스를 받아, 포트의 공개 메서드 가운데 어댑터에 없거나 **매개변수 이름 목록**이 다른 메서드 이름을 정렬한 리스트로 돌려주는 `signature_mismatch(port, adapter)`를 만든다. 포트의 공개 메서드 이름은 아래 `port_methods(port)`가 준다.

<details><summary>힌트</summary>

메서드마다 `getattr(adapter, name, None)`으로 꺼낸다. `None`이면 없는 것이다. 있으면 `list(inspect.signature(f).parameters)`를 포트 쪽과 비교한다. 클래스에서 꺼낸 함수이므로 두 목록 모두 `self`로 시작한다.

</details>"""),
    ("run", """def port_methods(port):
    return sorted(n for n, v in vars(port).items() if callable(v) and not n.startswith("_"))

print(port_methods(OrderRepository), port_methods(PaymentPort))"""),
    ("todo", """def signature_mismatch(port, adapter):
    return ...""", """def signature_mismatch(port, adapter):
    bad = []
    for name in port_methods(port):
        impl = getattr(adapter, name, None)
        want = list(inspect.signature(getattr(port, name)).parameters)
        if impl is None or list(inspect.signature(impl).parameters) != want:
            bad.append(name)
    return bad"""),
    ("run", """class GoodPay:
    def charge(self, user, amount):
        return PaymentResult(True, amount)

class WrongPay:
    def charge(self):
        return True

class HalfRepo:
    def next_id(self):
        return 1
    def save(self, row):
        pass

assert signature_mismatch(PaymentPort, GoodPay) == []
assert signature_mismatch(PaymentPort, WrongPay) == ["charge"]
assert signature_mismatch(OrderRepository, HalfRepo) == ["get", "save"]
print('통과')"""),
    ("sol", """`HalfRepo`는 `get`이 없고 `save`의 매개변수 이름(`row`)이 포트(`order`)와 다르다. 매개변수 이름까지 맞아도 반환값의 뜻은 이 검사로 알 수 없다. 그래서 다음 문제의 계약 시험이 필요하다."""),
    ("md", """## 3. 메모리 저장 어댑터

딕셔너리로 주문을 보관하는 `MemoryOrderRepository`를 완성한다. `next_id()`는 저장된 가장 큰 `order_id` + 1(없으면 1), `save(order)`는 같은 `order_id`면 덮어쓰기, `get(order_id)`는 없으면 `None`이다. 점검 셀은 계약 시험 5개를 돌린다.

<details><summary>힌트</summary>

`self._rows[order.order_id] = order`로 저장하고, 찾을 때는 `self._rows.get(order_id)`를 쓴다. `next_id`는 `max(self._rows, default=0) + 1`이다. 주문 수 + 1로 세면 id 5만 있을 때 2를 주어 `test_ids_after_gap`이 실패한다. `self._rows[order_id]`로 찾으면 없는 주문에서 `KeyError`가 나 `test_missing_is_none`이 실패한다.

</details>"""),
    ("todo", """class MemoryOrderRepository:
    def __init__(self):
        self._rows = {}
    def next_id(self):
        return ...
    def save(self, order):
        ...
    def get(self, order_id):
        return ...""", """class MemoryOrderRepository:
    def __init__(self):
        self._rows = {}
    def next_id(self):
        return max(self._rows, default=0) + 1
    def save(self, order):
        self._rows[order.order_id] = order
    def get(self, order_id):
        return self._rows.get(order_id)"""),
    ("run", """class MemoryTest(OrderRepositoryContract, unittest.TestCase):
    def make(self):
        return MemoryOrderRepository()

assert run(MemoryTest) == (5, []), run(MemoryTest)
print('통과')"""),
    ("sol", """같은 id로 다시 저장하면 딕셔너리 값이 바뀌므로 가장 큰 id도 `next_id`도 그대로다. 이 어댑터는 테스트 대역 가운데 가짜 객체(fake)다. 실제로 동작하지만 프로세스가 끝나면 주문이 사라진다."""),
    ("md", """## 4. SQLite 저장 어댑터

같은 포트를 SQLite로 지키는 `SqliteOrderRepository`의 세 메서드를 완성한다. 표는 `__init__`이 만든다. `items`(튜플)는 `json.dumps`로 문자열로 적고, 읽을 때 `tuple(json.loads(...))`로 되돌린다. 값은 `?` 자리 표시자로 넘긴다. 점검 셀은 3번과 **같은** 계약 시험을 돌린다.

<details><summary>힌트</summary>

`next_id`는 `SELECT COALESCE(MAX(id), 0) + 1 FROM orders`, `save`는 `with self.conn:` 안에서 `INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?)`, `get`은 `SELECT id, user, items, total, status FROM orders WHERE id = ?` 뒤 `fetchone()`이 `None`이면 `None`을 돌려준다.

</details>"""),
    ("todo", """class SqliteOrderRepository:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, user TEXT,"
                          " items TEXT, total INTEGER, status TEXT)")
    def next_id(self):
        return ...
    def save(self, order):
        ...
    def get(self, order_id):
        return ...""", """class SqliteOrderRepository:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, user TEXT,"
                          " items TEXT, total INTEGER, status TEXT)")
    def next_id(self):
        (n,) = self.conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM orders").fetchone()
        return n
    def save(self, order):
        with self.conn:
            self.conn.execute("INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?)",
                              (order.order_id, order.user, json.dumps(order.items),
                               order.total, order.status))
    def get(self, order_id):
        row = self.conn.execute("SELECT id, user, items, total, status FROM orders"
                                " WHERE id = ?", (order_id,)).fetchone()
        if row is None:
            return None
        oid, user, items, total, status = row
        return Order(oid, user, tuple(json.loads(items)), total, status)"""),
    ("run", """class SqliteTest(OrderRepositoryContract, unittest.TestCase):
    def make(self):
        return SqliteOrderRepository(":memory:")

assert run(SqliteTest) == (5, []), run(SqliteTest)
repo = SqliteOrderRepository()
repo.save(Order(1, "민지", ("b1", "b3"), 48000))
assert repo.get(1).items == ("b1", "b3")
print('통과')"""),
    ("sol", """두 어댑터가 같은 시험 5개를 통과했으므로, 계약 시험이 적은 약속 안에서는 주문 규칙을 메모리 어댑터로 시험한 결과를 SQLite 어댑터에도 믿을 수 있다. 시험에 적지 않은 가장자리에서는 여전히 갈릴 수 있다. 표의 열과 JSON으로 적는 형식은 이 클래스 안에만 있다."""),
    ("md", """## 5. 가짜 결제와 결제 거절 흐름

두 가지를 만든다.

- `FakePayment(limit)`: `charge(user, amount)`가 불릴 때마다 `(user, amount)`를 `self.calls`에 더하고, `amount <= limit`이면 승인한 `PaymentResult`를 돌려준다.
- `place_order(orders, payment, prices, user, items)`: 먼저 도메인 규칙 `Order.check_items(items)`를 불러 빈 장바구니를 막는다(`ValueError("장바구니가 비었다")`). 합계를 구해 결제가 거절되면 `ValueError("결제 거절")`을 내고 **저장하지 않는다**. 승인되면 `Order(orders.next_id(), user, tuple(items), total)`을 저장하고 돌려준다.

<details><summary>힌트</summary>

결제를 먼저 부르고 승인 여부(`.approved`)를 본 뒤에 저장한다. 순서를 바꾸면 거절된 주문이 저장소에 남는다.

</details>"""),
    ("todo", """class FakePayment:
    def __init__(self, limit):
        self.limit, self.calls = limit, []
    def charge(self, user, amount):
        return ...

def place_order(orders, payment, prices, user, items):
    return ...""", """class FakePayment:
    def __init__(self, limit):
        self.limit, self.calls = limit, []
    def charge(self, user, amount):
        self.calls.append((user, amount))
        return PaymentResult(amount <= self.limit, amount)

def place_order(orders, payment, prices, user, items):
    Order.check_items(items)
    total = sum(prices[b] for b in items)
    if not payment.charge(user, total).approved:
        raise ValueError("결제 거절")
    order = Order(orders.next_id(), user, tuple(items), total)
    orders.save(order)
    return order"""),
    ("run", """repo, pay = MemoryOrderRepository(), FakePayment(limit=40000)
try:
    place_order(repo, pay, PRICES, "민지", ["b1", "b3"])
    raise AssertionError("48,000원은 거절되어야 한다")
except ValueError as e:
    assert str(e) == "결제 거절"
assert repo.get(1) is None and pay.calls == [("민지", 48000)]
order = place_order(repo, pay, PRICES, "민지", ["b1"])
assert order == Order(1, "민지", ("b1",), 18000) and repo.get(1) == order
assert pay.calls == [("민지", 48000), ("민지", 18000)]
try:
    place_order(repo, pay, {}, "민지", [])     # 가격표는 더미: 읽히지 않는다
    raise AssertionError("빈 장바구니는 거절되어야 한다")
except ValueError as e:
    assert str(e) == "장바구니가 비었다"
assert len(pay.calls) == 2
print('통과')"""),
    ("sol", """`FakePayment`는 한도로 답을 정하고 불린 기록을 남기므로 테스트 대역 가운데 스파이에 가깝다. 빈 장바구니 시험에 넘긴 빈 가격표는 읽히지 않는 더미다. 결제 회사가 실제로 거절할 때까지 기다리지 않고 거절 흐름을 시험했다."""),
    ("md", """## 6. 바깥을 향하는 의존 찾기

정의 → 고리 번호(0이 가장 안쪽) 딕셔너리 `ring`과 (기대는 쪽, 기대는 대상) 간선 리스트를 받아, 안쪽 고리에서 바깥 고리로 향하는 간선만 원래 순서대로 돌려주는 `outward(ring, edges)`를 만든다. 같은 고리 안의 간선과 안쪽으로 향하는 간선은 허용한다.

<details><summary>힌트</summary>

`ring[a] < ring[b]`인 간선이 바깥을 향한다.

</details>"""),
    ("todo", """def outward(ring, edges):
    return ...""", """def outward(ring, edges):
    return [(a, b) for a, b in edges if ring[a] < ring[b]]"""),
    ("run", """RING = {"Order": 0, "PaymentResult": 0, "OrderService": 1, "OrderRepository": 1, "PaymentPort": 1,
        "SqliteOrderRepository": 2, "PgPayment": 2, "cli_adapter": 2, "sqlite3": 2}
EDGES = [("OrderService", "Order"), ("OrderService", "PaymentPort"),
         ("SqliteOrderRepository", "Order"), ("SqliteOrderRepository", "sqlite3"),
         ("PgPayment", "PaymentResult"), ("cli_adapter", "OrderService"),
         ("Order", "OrderRepository"), ("OrderService", "PgPayment")]
assert outward(RING, EDGES) == [("Order", "OrderRepository"), ("OrderService", "PgPayment")]
assert outward(RING, EDGES[:6]) == []
assert outward(RING, []) == []
print('통과')"""),
    ("sol", """`Order → OrderRepository`는 도메인 값이 응용의 포트에 기대는 간선이라 바깥을 향한다. `OrderService → PgPayment`는 핵심이 포트 대신 결제 회사 어댑터를 직접 부르는 간선이다. 이 검사를 변경마다 자동으로 돌리는 방법은 적합도 함수(→21장)에서 다룬다."""),
    ("md", """## 7. 포트를 둘 곳 고르기

포트 후보 → 구현 이름 리스트 딕셔너리 `ports`와, 비싼 결정(저장 형식, 바깥 약속)에 닿는 후보 이름 집합 `expensive`를 받는다. 구현이 둘 이상이거나 `expensive`에 있으면 `"포트를 둔다"`, 아니면 `"직접 부른다"`로 나눈 딕셔너리를 돌려주는 `choose_ports(ports, expensive)`를 만든다. 두 키는 늘 있어야 하고, 값은 후보 이름을 정렬한 리스트다.

<details><summary>힌트</summary>

`{"포트를 둔다": [], "직접 부른다": []}`에서 시작해 후보마다 `len(impls) >= 2 or name in expensive`로 키를 고르고, 끝에 정렬한다.

</details>"""),
    ("todo", """def choose_ports(ports, expensive):
    return ...""", """def choose_ports(ports, expensive):
    out = {"포트를 둔다": [], "직접 부른다": []}
    for name, impls in ports.items():
        key = "포트를 둔다" if len(impls) >= 2 or name in expensive else "직접 부른다"
        out[key].append(name)
    return {k: sorted(v) for k, v in out.items()}"""),
    ("run", """PORTS = {
    "OrderRepository": ["SqliteOrderRepository", "MemoryOrderRepository"],
    "PaymentPort": ["PgPayment", "FakePayment", "BankTransferPayment"],
    "Notifier": ["ShippedNotifier", "RecordingNotifier"],
    "PriceLookup": ["CatalogPrices"],
    "TotalCalculator": ["SumCalculator"],
    "ShippingCompany": ["ShippingApi"],
}
got = choose_ports(PORTS, {"OrderRepository", "PaymentPort", "ShippingCompany"})
assert got == {"포트를 둔다": ["Notifier", "OrderRepository", "PaymentPort", "ShippingCompany"],
               "직접 부른다": ["PriceLookup", "TotalCalculator"]}
assert choose_ports({}, set()) == {"포트를 둔다": [], "직접 부른다": []}
print('통과')"""),
    ("sol", """`ShippingCompany`는 구현이 하나지만 바깥 회사와의 약속이라 포트를 둔다. 본문 8-8절이 구현이 하나라도 곧 바꿀 바깥 약속이면 포트를 먼저 둘 수 있다고 한 경우다. 그 판단은 ADR의 맥락에 적는다. `PriceLookup`과 `TotalCalculator`는 직접 부른다. 이 규칙은 정답이 아니라 이 과목이 쓰는 점검 규칙이다."""),
]
