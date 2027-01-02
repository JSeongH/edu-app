CELLS = [
    ("md", """# 7장 실습 · 파이프-필터와 계층 규칙 검사

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 문제는 책방 서비스의 검색 필터와, 표현·응용·도메인·인프라 네 계층으로 나눈 판을 쓴다. 표준 라이브러리만 쓴다."""),
    ("run", """import ast
from functools import reduce

LAYERS = ["presentation", "application", "domain", "infrastructure"]  # 위에서 아래로

def internal_imports(source, known):   # 5장 5-5절과 같다
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            found.add(node.module.split(".")[0])
    return sorted(found & known)

def build_graph(sources):
    known = set(sources)
    return {name: internal_imports(src, known) for name, src in sources.items()}

print('준비 완료')"""),
    ("md", """## 1. 필터를 차례로 잇기

필터는 책 id 목록을 받아 목록을 돌려주는 함수다. 필터 여러 개를 받아, 목록을 넣으면 필터를 왼쪽부터 차례로 적용한 결과를 돌려주는 함수를 만드는 `pipeline(*filters)`를 작성한다. 필터가 하나도 없으면 받은 목록을 그대로 돌려준다.

<details><summary>힌트</summary>

`lambda ids: reduce(lambda data, f: f(data), filters, ids)`. `reduce`에 시작값 `ids`를 주면 필터가 없을 때 그 값이 그대로 나온다.

</details>"""),
    ("todo", """def pipeline(*filters):
    return ...""", """def pipeline(*filters):
    return lambda ids: reduce(lambda data, f: f(data), filters, ids)"""),
    ("run", """PRICE = {"b1": 18000, "b2": 24000, "b3": 30000, "b4": 12000}
ON_HAND = {"b1": 3, "b2": 0, "b3": 5, "b4": 0}
in_stock = lambda ids: [b for b in ids if ON_HAND[b] > 0]
cheapest_first = lambda ids: sorted(ids, key=lambda b: PRICE[b])
top = lambda n: (lambda ids: ids[:n])
ALL = ["b1", "b2", "b3", "b4"]
assert pipeline(in_stock)(ALL) == ["b1", "b3"]
assert pipeline(cheapest_first, top(2), in_stock)(ALL) == ["b1"]
assert pipeline(cheapest_first, in_stock, top(2))(ALL) == ["b1", "b3"]
assert pipeline()(ALL) == ALL
print('통과')"""),
    ("sol", """필터는 서로를 모르지만 순서는 결과를 바꾼다. "앞의 2권"을 재고 거르기 앞에 두면 품절인 b4가 자리를 차지해 1권만 남는다."""),
    ("md", """## 2. 두 계층 사이 의존이 허용되나

`allowed(src, dst, strict)`를 만든다. `src`가 `dst`를 import해도 되면 `True`다. 엄격한 규칙(`strict=True`)은 바로 아래 계층만, 느슨한 규칙(`strict=False`)은 아래의 어느 계층이든 허용한다. 같은 계층이나 위 계층은 두 규칙 모두 허용하지 않는다.

<details><summary>힌트</summary>

`LAYERS.index`로 두 계층의 위치 `i`, `j`를 구한다. 엄격하면 `j == i + 1`, 느슨하면 `j > i`다.

</details>"""),
    ("todo", """def allowed(src, dst, strict):
    return ...""", """def allowed(src, dst, strict):
    i, j = LAYERS.index(src), LAYERS.index(dst)
    return j == i + 1 if strict else j > i"""),
    ("run", """assert allowed("presentation", "application", True) is True
assert allowed("application", "infrastructure", True) is False
assert allowed("application", "infrastructure", False) is True
assert allowed("domain", "presentation", False) is False
assert allowed("domain", "domain", False) is False
print('통과')"""),
    ("sol", """건너뛰기는 규칙에 따라 갈리고, 위로 가는 의존은 두 규칙 모두 막는다. 검사는 계층 목록의 순서만 본다."""),
    ("md", """## 3. import 그래프에서 위반 간선 찾기

계층 이름 → 소스 문자열 딕셔너리를 받아, 규칙을 어긴 (import하는 계층, import되는 계층) 튜플의 목록을 돌려주는 `violations(sources, strict)`를 만든다. 순서는 `LAYERS` 순서로 계층을 돌고, 각 계층 안에서는 `build_graph`가 돌려준 순서를 따른다.

<details><summary>힌트</summary>

`graph = build_graph(sources)`를 만든 뒤 `[(a, b) for a in LAYERS for b in graph[a] if not allowed(a, b, strict)]`.

</details>"""),
    ("todo", """def violations(sources, strict):
    return ...""", """def violations(sources, strict):
    graph = build_graph(sources)
    return [(a, b) for a in LAYERS for b in graph[a] if not allowed(a, b, strict)]"""),
    ("run", """GOOD = {"presentation": "import application\\n", "application": "import domain\\n",
        "domain": "import infrastructure\\n", "infrastructure": "import json\\n"}
BAD = dict(GOOD, domain="import infrastructure\\nfrom presentation import show\\n",
           application="import domain\\nimport infrastructure\\n")
assert violations(GOOD, True) == [] and violations(GOOD, False) == []
assert violations(BAD, True) == [("application", "infrastructure"), ("domain", "presentation")]
assert violations(BAD, False) == [("domain", "presentation")]
print('통과')"""),
    ("sol", """`json` 같은 표준 라이브러리 import는 `build_graph`가 계층 이름과 겹치는 것만 남기므로 간선이 되지 않는다. `from presentation import show`도 `ImportFrom`으로 잡힌다."""),
    ("md", """## 4. 위반을 "위로"와 "건너뛰기"로 나누기

위반 간선은 두 종류다. 위 계층을 가리키면(같은 계층 포함) `"위로"`, 아래 계층을 가리키지만 바로 아래가 아니면 `"건너뛰기"`다. 간선 목록을 받아 `{"위로": [...], "건너뛰기": [...]}`를 돌려주는 `split_violations(edges)`를 만든다. 두 키는 늘 있어야 하고, 각 목록은 받은 순서를 지킨다.

<details><summary>힌트</summary>

`LAYERS.index(dst) <= LAYERS.index(src)`이면 위로다. 그렇지 않은 위반은 건너뛰기다. 허용된 간선이 섞여 들어오면 어느 쪽에도 넣지 않는다(`allowed(a, b, True)`).

</details>"""),
    ("todo", """def split_violations(edges):
    return ...""", """def split_violations(edges):
    out = {"위로": [], "건너뛰기": []}
    for a, b in edges:
        if allowed(a, b, True):
            continue
        key = "위로" if LAYERS.index(b) <= LAYERS.index(a) else "건너뛰기"
        out[key].append((a, b))
    return out"""),
    ("run", """edges = violations(BAD, True)
assert split_violations(edges) == {"위로": [("domain", "presentation")], "건너뛰기": [("application", "infrastructure")]}
assert split_violations([("presentation", "application")]) == {"위로": [], "건너뛰기": []}
assert split_violations([("infrastructure", "infrastructure"), ("presentation", "infrastructure")]) == {
    "위로": [("infrastructure", "infrastructure")], "건너뛰기": [("presentation", "infrastructure")]}
print('통과')"""),
    ("sol", """"위로"는 느슨한 규칙을 골라도 고쳐야 하는 간선이고, "건너뛰기"는 느슨한 규칙을 고르면 허용되는 간선이다. 나눠 보면 규칙을 바꿀 때 무엇이 남는지 바로 보인다."""),
    ("md", """## 5. 전달만 하는 함수 찾기

소스 문자열을 받아, 최상위 함수 가운데 본문이 호출 한 줄(`return f(...)` 또는 `f(...)`)이고 호출 인자가 받은 인자 이름과 같은 순서로 같은 함수의 이름 목록을 돌려주는 `forwarders(src)`를 만든다. 순서는 소스에 나온 순서다.

<details><summary>힌트</summary>

`ast.parse(src).body`에서 `ast.FunctionDef`만 본다. 본문이 한 문장이고 그 문장이 `ast.Return`이나 `ast.Expr`이며 `.value`가 `ast.Call`인지 확인한다. 인자 비교는 `[ast.unparse(a) for a in call.args] == [a.arg for a in node.args.args]`.

</details>"""),
    ("todo", """def forwarders(src):
    return ...""", """def forwarders(src):
    out = []
    for node in ast.parse(src).body:
        if not isinstance(node, ast.FunctionDef) or len(node.body) != 1:
            continue
        stmt, params = node.body[0], [a.arg for a in node.args.args]
        call = getattr(stmt, "value", None)
        if (isinstance(stmt, (ast.Return, ast.Expr)) and isinstance(call, ast.Call)
                and [ast.unparse(a) for a in call.args] == params):
            out.append(node.name)
    return out"""),
    ("run", """DOMAIN = '''
import infrastructure
def search(q):
    return infrastructure.find_books(q)
def total(items):
    return sum(infrastructure.get_price(b) for b in items)
def pay(user, amount):
    infrastructure.charge(user, amount)
def trimmed(q):
    return infrastructure.find_books(q.strip())
def swapped(user, amount):
    return infrastructure.charge(amount, user)
def record(user, items, amount):
    infrastructure.add_order(user, items, amount)
    infrastructure.set_cart(user, [])
LIMIT = 3
'''
assert forwarders(DOMAIN) == ["search", "pay"]
assert forwarders("x = 1\\n") == []
print('통과')"""),
    ("sol", """인자를 바꿔 넘기거나(`q.strip()`), 순서를 바꾸거나, 두 일을 하는 함수는 전달 함수가 아니다. 전달 함수가 많으면 엄격한 규칙의 비용이 크다는 신호이고, 느슨한 규칙을 쓸지는 결정 기록으로 정한다."""),
    ("md", """## 6. 저장소 이름을 직접 쓰는 함수 세기

파일 이름 → 소스 딕셔너리와 저장소 이름 집합을 받아, 파일마다 `"저장소 이름을 쓰는 함수 수/최상위 함수 수"` 문자열을 돌려주는 `storage_users(files, storage)`를 만든다. 함수 안의 `ast.Name` 가운데 하나라도 `storage`에 있으면 센다.

<details><summary>힌트</summary>

파일마다 `fns = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)]`를 만들고, 함수마다 `{n.id for n in ast.walk(f) if isinstance(n, ast.Name)} & storage`가 비지 않은지 본다.

</details>"""),
    ("todo", """def storage_users(files, storage):
    return ...""", """def storage_users(files, storage):
    out = {}
    for name, src in files.items():
        fns = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)]
        hit = [f for f in fns
               if {n.id for n in ast.walk(f) if isinstance(n, ast.Name)} & storage]
        out[name] = f"{len(hit)}/{len(fns)}"
    return out"""),
    ("run", """STORAGE = {"BOOKS", "STOCK", "CARTS", "ORDERS"}
ONE_FILE = {"bookstore": '''
BOOKS = {}
CARTS = {}
def search_books(q):
    return [b for b in BOOKS if q in b]
def add_to_cart(user, book_id):
    CARTS.setdefault(user, []).append(book_id)
def greet(user):
    return "안녕 " + user
'''}
LAYERED = {
    "domain": "import infrastructure\\ndef total(items):\\n    return sum(infrastructure.get_price(b) for b in items)\\n",
    "infrastructure": "BOOKS = {}\\ndef get_price(b):\\n    return BOOKS[b]\\ndef charge(user, amount):\\n    print(user, amount)\\n",
}
assert storage_users(ONE_FILE, STORAGE) == {"bookstore": "2/3"}
assert storage_users(LAYERED, STORAGE) == {"domain": "0/1", "infrastructure": "1/2"}
print('통과')"""),
    ("sol", """계층으로 나누면 저장소 이름을 쓰는 함수가 인프라 파일에만 모인다. 파일 수라는 잣대는 이 차이를 보지 못하므로, 무엇을 세는지 함께 적는다. 이 검사도 `importlib`나 인자로 받은 함수처럼 이름 없이 닿는 의존은 못 본다."""),
]
