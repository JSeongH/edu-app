CELLS = [
    ("md", """# 9장 실습 · 모듈러 모놀리스의 경계 지키기

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 모든 문제는 책방 서비스의 여섯 모듈(catalog, cart, ordering, payment, inventory, notification)을 쓴다. 소스 코드는 실제 파일 대신 `경로 → 소스 문자열` 딕셔너리로 다룬다. 경로의 첫 폴더가 모듈 이름이다. 표준 라이브러리만 쓴다."""),
    ("run", """import ast, json, re
from dataclasses import dataclass, asdict, FrozenInstanceError

def is_private(name):  # 본문 9-4절과 같다
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))

print('준비 완료')"""),
    ("md", """## 1. 함께 나가는 모듈 세기

`layout`은 모듈 → 그 모듈을 담은 배포 단위 이름이다. 모듈 `changed`를 고쳐 다시 배포할 때 함께 나가는 모듈(자기 포함)을 정렬한 리스트로 돌려주는 `shipped_with(layout, changed)`를 만든다.

<details><summary>힌트</summary>

`unit = layout[changed]`를 구한 뒤 `layout`에서 배포 단위가 `unit`인 모듈만 고른다. 본문 9-2절의 `shipped`와 같은 계산이다.

</details>"""),
    ("todo", """def shipped_with(layout, changed):
    return ...""", """def shipped_with(layout, changed):
    unit = layout[changed]
    return sorted(m for m, u in layout.items() if u == unit)"""),
    ("run", """MODULES = ["catalog", "cart", "ordering", "payment", "inventory", "notification"]
monolith = {m: "웹 앱" for m in MODULES}
split_search = dict(monolith, catalog="검색 서비스")
assert shipped_with(monolith, "catalog") == sorted(MODULES)
assert shipped_with(split_search, "catalog") == ["catalog"]
assert shipped_with(split_search, "cart") == ["cart", "inventory", "notification", "ordering", "payment"]
print('통과')"""),
    ("sol", """catalog만 검색 서비스로 떼어 내면 catalog를 고칠 때는 하나만 나가지만, 나머지 다섯은 여전히 한 단위로 함께 나간다. 함께 나가는 범위는 배포 단위가 정하고, 다시 시험할 범위는 import 그래프가 정한다."""),
    ("md", """## 2. import 경로가 내부인지 가리기

점으로 이은 경로(`"inventory._store"`, `"inventory._store.available"` 등)를 받아, 첫 부분(모듈 이름) 뒤에 밑줄 이름이 하나라도 있으면 `True`를 돌려주는 `is_internal(dotted)`를 만든다. 앞뒤에 밑줄이 둘씩 붙은 이름은 내부가 아니다. PEP 8처럼 감싸는 이름이 내부이면 그 안도 내부다.

<details><summary>힌트</summary>

`dotted.split(".")[1:]`에 `is_private`를 적용해 `any`로 묶는다.

</details>"""),
    ("todo", """def is_internal(dotted):
    return ...""", """def is_internal(dotted):
    return any(is_private(p) for p in dotted.split(".")[1:])"""),
    ("run", """assert is_internal("inventory._store") is True
assert is_internal("inventory._store.available") is True
assert is_internal("catalog._BOOKS") is True
assert is_internal("inventory.reserve") is False
assert is_internal("catalog.__all__") is False
assert is_internal("catalog") is False
print('통과')"""),
    ("sol", """`inventory._store.available`의 마지막 이름에는 밑줄이 없지만, 그것을 감싼 `_store`가 내부이므로 내부다. 모듈 이름 하나만 있는 경로는 그 모듈의 공개 인터페이스(`__init__.py`)를 뜻한다."""),
    ("md", """## 3. 다른 모듈의 내부 import 찾기

`check_imports(tree)`를 만든다. 소스마다 `ast.Import`와 절대 import인 `ast.ImportFrom`(`level == 0`)을 보고, 다른 책방 모듈을 가져오는 줄에서 다음을 찾는다. 결과는 (경로, 줄 번호, 종류, 대상) 튜플을 정렬한 리스트다.

- 경로가 내부이면(문제 2의 `is_internal`) 종류 `"내부 파일"`, 대상은 그 경로
- 가져오는 이름이 밑줄 이름이면 종류 `"밑줄 이름"`, 대상은 `경로.이름`

자기 모듈 안의 import와 `tree`에 없는 모듈(표준 라이브러리 등)은 건너뛴다.

<details><summary>힌트</summary>

`known = {path.split("/")[0] for path in tree}`로 책방 모듈 이름을 모은다. `ast.Import`는 `[(alias.name, [])]`, `ast.ImportFrom`은 `[(node.module, [alias.name ...])]`처럼 (경로, 가져오는 이름 목록)으로 맞추면 두 경우를 한 반복문으로 처리할 수 있다.

</details>"""),
    ("todo", """def check_imports(tree):
    return ...""", """def check_imports(tree):
    known = {path.split("/")[0] for path in tree}
    found = []
    for path, src in tree.items():
        me = path.split("/")[0]
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Import):
                targets = [(a.name, []) for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                targets = [(node.module, [a.name for a in node.names])]
            else:
                continue
            for module, names in targets:
                top = module.split(".")[0]
                if top not in known or top == me:
                    continue
                if is_internal(module):
                    found.append((path, node.lineno, "내부 파일", module))
                found += [(path, node.lineno, "밑줄 이름", f"{module}.{n}") for n in names if is_private(n)]
    return sorted(found)"""),
    ("run", """TREE = {
    "catalog/__init__.py": "__all__ = ['get_book']\\n_BOOKS = {}\\ndef get_book(book_id):\\n    return _BOOKS[book_id]\\n",
    "inventory/__init__.py": "from inventory._store import available, reserve\\n__all__ = ['available', 'reserve']\\n",
    "inventory/_store.py": "import catalog\\n_STOCK = {}\\n",
    "cart/__init__.py": "from catalog import _BOOKS, get_book\\n",
    "ordering/__init__.py": "from ._service import place_order\\n",
    "ordering/_service.py": "import os\\nimport inventory._store\\nfrom inventory import reserve, available\\nfrom os import _exit\\n",
}
assert check_imports(TREE) == [
    ("cart/__init__.py", 1, "밑줄 이름", "catalog._BOOKS"),
    ("ordering/_service.py", 2, "내부 파일", "inventory._store"),
]
assert check_imports({"a/x.py": "import b._c\\n", "b/__init__.py": ""}) == [("a/x.py", 1, "내부 파일", "b._c")]
assert check_imports({"a/x.py": "from . import _y\\n"}) == []
print('통과')"""),
    ("sol", """inventory가 제 `_store`를 가져오는 줄, `from ._service import ...` 같은 상대 import, 표준 라이브러리 `os._exit`는 나오지 않는다. 남은 두 건을 cart는 `catalog.get_book`으로, ordering은 `inventory.reserve`로 바꾸면 `[]`가 된다."""),
    ("md", """## 4. `__all__`에 없는 이름 가져오기

밑줄이 없어도 공개 인터페이스가 아닌 이름이 있다. 예를 들어 inventory의 `__init__.py`가 `_store`에서 `available`을 가져와 쓰지만 `__all__`에는 적지 않았다면, 바깥에서 `from inventory import available`은 규칙 위반이다.

- `public_names(tree)`: 모듈 → 그 모듈 `__init__.py`의 `__all__`에 적힌 이름 집합. `__init__.py`에 `__all__ = [...]` 대입이 없으면 빈 집합이다.
- `not_in_all(tree)`: 다른 모듈에서 `from 모듈 import 이름`으로 가져오는데 그 이름이 `public_names`에 없는 곳을 (경로, 줄 번호, `"모듈.이름"`) 튜플로 정렬해 돌려준다. `from 모듈.하위 import ...`처럼 점이 있는 경로와 자기 모듈, `tree`에 없는 모듈은 건너뛴다.

<details><summary>힌트</summary>

`__all__` 대입은 `ast.Assign`이고, `node.targets[0]`이 `ast.Name`이며 `id == "__all__"`이다. 값은 `ast.literal_eval(node.value)`로 리스트로 바꿀 수 있다.

</details>"""),
    ("todo", """def public_names(tree):
    return ...

def not_in_all(tree):
    return ...""", """def public_names(tree):
    out = {}
    for path, src in tree.items():
        module = path.split("/")[0]
        out.setdefault(module, set())
        if path != f"{module}/__init__.py":
            continue
        for node in ast.walk(ast.parse(src)):
            if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id == "__all__"):
                out[module] = set(ast.literal_eval(node.value))
    return out

def not_in_all(tree):
    public = public_names(tree)
    found = []
    for path, src in tree.items():
        me = path.split("/")[0]
        for node in ast.walk(ast.parse(src)):
            if not (isinstance(node, ast.ImportFrom) and node.level == 0):
                continue
            module = node.module
            if "." in module or module not in public or module == me:
                continue
            found += [(path, node.lineno, f"{module}.{a.name}") for a in node.names if a.name not in public[module]]
    return sorted(found)"""),
    ("run", """T4 = dict(TREE)
T4["inventory/__init__.py"] = "from inventory._store import available, reserve\\n__all__ = ['reserve']\\n"
assert public_names(T4)["inventory"] == {"reserve"}
assert public_names(T4)["catalog"] == {"get_book"}
assert public_names(T4)["cart"] == set()
assert not_in_all(T4) == [
    ("cart/__init__.py", 1, "catalog._BOOKS"),
    ("ordering/_service.py", 3, "inventory.available"),
]
assert not_in_all(TREE) == [("cart/__init__.py", 1, "catalog._BOOKS")]
print('통과')"""),
    ("sol", """`__all__`은 "이 모듈이 약속하는 이름" 목록이다. 밑줄 규칙만으로는 `available`처럼 구현을 위해 들여온 이름이 새어 나가는 것을 막지 못한다. 두 검사를 함께 돌리면 밑줄 이름과 약속하지 않은 이름을 모두 찾는다."""),
    ("md", """## 5. 남의 표를 건드리는 SQL 찾기

표 이름은 주인 모듈 이름으로 시작한다(`inventory_stock`의 주인은 inventory). 소스의 문자열 상수에서 `FROM`, `JOIN`, `INTO`, `UPDATE` 뒤의 표 이름을 뽑아, 주인이 자기 모듈이 아닌 것을 (경로, 줄 번호, 표 이름) 튜플로 정렬해 돌려주는 `foreign_tables(tree)`를 만든다. 대소문자는 가리지 않는다.

<details><summary>힌트</summary>

`re.compile(r"\\b(?:FROM|JOIN|INTO|UPDATE)\\s+(\\w+)", re.IGNORECASE)`의 `findall`을 `ast.Constant` 가운데 `str` 값에 적용한다. 주인은 `table.split("_")[0]`이다.

</details>"""),
    ("todo", """def foreign_tables(tree):
    return ...""", """TABLE = re.compile(r"\\b(?:FROM|JOIN|INTO|UPDATE)\\s+(\\w+)", re.IGNORECASE)

def foreign_tables(tree):
    found = []
    for path, src in tree.items():
        me = path.split("/")[0]
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                found += [(path, node.lineno, t) for t in TABLE.findall(node.value) if t.split("_")[0] != me]
    return sorted(found)"""),
    ("run", """SQL_TREE = {
    "inventory/_store.py": 'db.execute("SELECT on_hand FROM inventory_stock WHERE book_id = ?", (b,))\\n',
    "ordering/_service.py": (
        'db.execute("select on_hand from inventory_stock")\\n'
        'db.execute("INSERT INTO ordering_orders (user) VALUES (?)", (u,))\\n'
        'db.execute("SELECT o.id FROM ordering_orders o JOIN payment_records p ON o.id = p.order_id")\\n'
        'db.execute("UPDATE cart_items SET done = 1")\\n'
    ),
}
assert foreign_tables(SQL_TREE) == [
    ("ordering/_service.py", 1, "inventory_stock"),
    ("ordering/_service.py", 3, "payment_records"),
    ("ordering/_service.py", 4, "cart_items"),
]
assert foreign_tables({"ordering/x.py": 'sql = "SELECT * FROM " + "inventory_stock"\\n'}) == []
print('통과')"""),
    ("sol", """마지막 점검은 검사기의 한계를 확인한다. 문자열을 이어 붙이면 `FROM` 뒤에 표 이름이 없는 상수와 `FROM`이 없는 상수로 갈라져 잡히지 않는다. 이런 곳은 코드 검토로 보거나, 모듈마다 스키마를 두어 데이터베이스 권한으로 막는 방법을 검토한다."""),
    ("md", """## 6. 불변 값을 돌려주는 공개 함수

`Inventory`의 공개 함수를 고친다.

- `stock_of(book_id)`: `StockView(book_id, on_hand)`를 돌려준다. 없는 책은 `on_hand` 0이다.
- `all_stock()`: 모든 책의 `StockView`를 `book_id` 순으로 담은 튜플을 돌려준다.

받은 쪽이 무엇을 해도 `Inventory`의 `_stock`이 바뀌면 안 된다.

<details><summary>힌트</summary>

`StockView`는 `frozen=True`로 만들어 두었다. 튜플은 항목을 바꾸거나 더할 수 없다. `tuple(self.stock_of(b) for b in sorted(self._stock))`.

</details>"""),
    ("run", """@dataclass(frozen=True)
class StockView:
    book_id: str
    on_hand: int
print('StockView 준비')"""),
    ("todo", """class Inventory:
    def __init__(self, stock):
        self._stock = dict(stock)
    def stock_of(self, book_id):
        return ...
    def all_stock(self):
        return ...""", """class Inventory:
    def __init__(self, stock):
        self._stock = dict(stock)
    def stock_of(self, book_id):
        return StockView(book_id, self._stock.get(book_id, 0))
    def all_stock(self):
        return tuple(self.stock_of(b) for b in sorted(self._stock))"""),
    ("run", """inv = Inventory({"b2": 1, "b1": 3})
assert inv.stock_of("b1") == StockView("b1", 3)
assert inv.stock_of("b9") == StockView("b9", 0)
rows = inv.all_stock()
assert rows == (StockView("b1", 3), StockView("b2", 1))
try:
    rows[0].on_hand = 0
    raise AssertionError("받은 값을 고칠 수 있다")
except FrozenInstanceError:
    pass
assert isinstance(rows, tuple)
assert inv.stock_of("b1").on_hand == 3
assert json.dumps([asdict(r) for r in rows]) == '[{"book_id": "b1", "on_hand": 3}, {"book_id": "b2", "on_hand": 1}]'
print('통과')"""),
    ("sol", """내부 딕셔너리를 그대로 주면 받은 쪽이 밑줄 이름을 한 번도 쓰지 않고 재고를 바꿀 수 있어 검사기를 통과하는 뒷문이 된다. 불변 값의 튜플은 그 뒷문을 닫고, 기본 자료형 필드만 가지므로 JSON으로 바로 바꿀 수 있다. 나중에 inventory를 떼어 내면 이 모양이 그대로 응답이 된다."""),
    ("md", """## 7. 신호 기록으로 나눌지 판정하기

`split_verdict(record, limits)`를 만든다. `limits`의 신호 가운데 `record` 값이 기준값을 **넘는**(`>`) 것의 이름을 `limits` 순서대로 모은 리스트를 `hits`라 한다.

- `hits`가 비었으면 `("그대로 둔다", hits)`
- `hits`가 있고 `record["경계 위반"]`이 0보다 크면 `("경계부터 고친다", hits)`
- 그 밖에는 `("떼어 낼 후보", hits)`

<details><summary>힌트</summary>

본문 9-7절과 같은 두 단계 판정이다. 신호가 넘었는지 먼저 보고, 그다음에 나누기 전의 조건(경계 위반 0)을 본다.

</details>"""),
    ("todo", """def split_verdict(record, limits):
    return ...""", """def split_verdict(record, limits):
    hits = [name for name, limit in limits.items() if record[name] > limit]
    if not hits:
        return "그대로 둔다", hits
    if record["경계 위반"] > 0:
        return "경계부터 고친다", hits
    return "떼어 낼 후보", hits"""),
    ("run", """LIMITS = {"배포 대기": 3, "자원 비중": 0.5, "장애 번짐": 1}
assert split_verdict({"배포 대기": 5, "자원 비중": 0.70, "장애 번짐": 2, "경계 위반": 0}, LIMITS) == ("떼어 낼 후보", ["배포 대기", "자원 비중", "장애 번짐"])
assert split_verdict({"배포 대기": 4, "자원 비중": 0.10, "장애 번짐": 0, "경계 위반": 3}, LIMITS) == ("경계부터 고친다", ["배포 대기"])
assert split_verdict({"배포 대기": 3, "자원 비중": 0.5, "장애 번짐": 1, "경계 위반": 0}, LIMITS) == ("그대로 둔다", [])
assert split_verdict({"배포 대기": 0, "자원 비중": 0.6, "장애 번짐": 0, "경계 위반": 2}, LIMITS) == ("경계부터 고친다", ["자원 비중"])
print('통과')"""),
    ("sol", """셋째 기록은 세 값이 모두 기준값과 같아 넘지 않았으므로 그대로 둔다. "넘는다"와 "이상"의 차이는 작아 보여도 판정을 바꾸므로, 기준을 ADR에 적을 때 어느 쪽인지 함께 적는다. "떼어 낼 후보"도 결론이 아니다. 신호마다 나누지 않고 먼저 해 볼 방법(기능 플래그, 수평 확장, 격벽)과 비교한 뒤 ADR로 결정한다."""),
]
