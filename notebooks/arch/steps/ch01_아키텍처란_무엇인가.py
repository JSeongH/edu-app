CELLS = [
    ("md", """# 1장 실습 · 구조를 읽고 변경을 재고 결정을 나누기

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 준비 셀은 원고 1-2절의 책방 v1 소스 `V1`과, 1-3절의 기능 추가 함수 셋을 그대로 준다. 표준 라이브러리 `ast`와 `difflib`만 쓴다."""),
    ("run", """import ast, difflib

V1 = '''\\
BOOKS = {
    "b1": {"title": "파이썬 입문", "author": "김가온", "price": 18000},
    "b2": {"title": "설계의 기초", "author": "이나래", "price": 24000},
    "b3": {"title": "파이썬 설계", "author": "박다솜", "price": 30000},
}
STOCK = {"b1": 3, "b2": 1, "b3": 5}
CARTS = {}
ORDERS = []


def search_books(q):
    return [bid for bid, b in BOOKS.items() if q in b["title"]]


def add_to_cart(user, book_id):
    if book_id not in BOOKS:
        raise KeyError(book_id)
    CARTS.setdefault(user, []).append(book_id)


def place_order(user):
    items = CARTS.get(user, [])
    if not items:
        raise ValueError("장바구니가 비었다")
    for bid in items:
        if STOCK[bid] < items.count(bid):
            raise ValueError("재고 부족: " + bid)
    total = sum(BOOKS[bid]["price"] for bid in items)
    print("[결제] 카드", user, total)
    for bid in items:
        STOCK[bid] -= 1
    print("[배송 알림]", user, "주문 접수")
    ORDERS.append({"user": user, "items": items, "total": total})
    CARTS[user] = []
    return total
'''

GLOBALS = {"BOOKS", "STOCK", "CARTS", "ORDERS"}

def edit(src, old, new):
    assert src.count(old) == 1, old
    return src.replace(old, new)

def add_coupon(src):
    src = edit(src, 'ORDERS = []\\n', 'ORDERS = []\\nCOUPONS = {"WELCOME10": 10}\\n')
    src = edit(src, 'def place_order(user', 'def place_order(user, coupon=None')
    line = '    total = sum(BOOKS[bid]["price"] for bid in items)\\n'
    return edit(src, line, line + '    if coupon is not None:\\n'
                '        total = total * (100 - COUPONS[coupon]) // 100\\n')

def add_payment(src):
    src = edit(src, 'def place_order(user', 'def place_order(user, method="카드"')
    return edit(src, '    print("[결제] 카드", user, total)\\n',
                '    if method == "카드":\\n'
                '        print("[결제] 카드", user, total)\\n'
                '    elif method == "계좌이체":\\n'
                '        print("[결제] 계좌이체", user, total)\\n'
                '    else:\\n'
                '        raise ValueError("모르는 결제 수단: " + method)\\n')

def add_low_stock(src):
    line = '        STOCK[bid] -= 1\\n'
    return edit(src, line, line + '        if STOCK[bid] <= 1:\\n'
                '            print("[재고 알림]", bid, "남은 수량", STOCK[bid])\\n')

V3 = add_low_stock(add_payment(add_coupon(V1)))
print('준비 완료')"""),
    ("md", """## 1. 함수마다 쓰는 전역 이름

`uses(src, names)`는 소스의 최상위 함수마다, 그 함수 안에서 쓰인 이름 가운데 `names`에 든 것을 정렬한 리스트로 담은 딕셔너리를 돌려준다. 딕셔너리의 키 순서는 소스에 함수가 나오는 순서다.

<details><summary>힌트</summary>

`ast.parse(src).body`를 차례로 돌며 `ast.FunctionDef`만 고른다. 함수 안의 이름은 `ast.walk(node)`에서 `ast.Name`의 `id`다. `ast.walk`의 순서는 정해져 있지 않으므로 집합으로 모아 `sorted`한다.

</details>"""),
    ("todo", """def uses(src, names):
    return ...""", """def uses(src, names):
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            found = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
            out[node.name] = sorted(found & set(names))
    return out"""),
    ("run", """u = uses(V1, GLOBALS)
assert list(u) == ["search_books", "add_to_cart", "place_order"]
assert u == {"search_books": ["BOOKS"], "add_to_cart": ["BOOKS", "CARTS"],
             "place_order": ["BOOKS", "CARTS", "ORDERS", "STOCK"]}
assert uses("def f():\\n    return 1\\n", {"X"}) == {"f": []}
print('통과')"""),
    ("sol", """`place_order` 하나가 전역 넷을 모두 만진다. 누가 정하지 않았어도 이것이 v1의 구조이고, 기능을 더할 때 어디를 고칠지를 정한다."""),
    ("md", """## 2. 두 판의 차이 재기

`measure(old, new)`는 `(고친 정의 이름의 정렬 리스트, 더한 줄 수, 지운 줄 수)`를 돌려준다. 원고 1-3절과 같은 규칙이다.

- 줄 단위로 `difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()`를 쓴다.
- `equal`이 아닌 단계에서, 앞 판의 줄 `a[i1:i2]`는 지운 줄, 뒤 판의 줄 `b[j1:j2]`는 더한 줄로 센다. 빈 줄(공백뿐인 줄)은 세지 않는다.
- 지운 줄은 앞 판에서, 더한 줄은 뒤 판에서 그 줄을 품은 최상위 정의(함수 또는 대입문)를 찾는다. 대입문의 이름은 첫 대상의 `id`다. 어느 정의에도 속하지 않는 줄은 이름에 넣지 않는다.

<details><summary>힌트</summary>

정의의 범위는 `node.lineno`부터 `node.end_lineno`까지다(1부터 센다). 리스트 인덱스 `i`의 줄 번호는 `i + 1`이다.

</details>"""),
    ("todo", """def measure(old, new):
    return ...""", """def spans(src):
    out = []
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            out.append((node.name, node.lineno, node.end_lineno))
        elif isinstance(node, ast.Assign):
            out.append((node.targets[0].id, node.lineno, node.end_lineno))
    return out

def owner(sp, line):
    return next((name for name, first, last in sp if first <= line <= last), None)

def measure(old, new):
    a, b = old.splitlines(), new.splitlines()
    sa, sb = spans(old), spans(new)
    touched, added, removed = set(), 0, 0
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        for i in range(i1, i2):
            if a[i].strip():
                removed += 1
                touched.add(owner(sa, i + 1))
        for j in range(j1, j2):
            if b[j].strip():
                added += 1
                touched.add(owner(sb, j + 1))
    return sorted(n for n in touched if n), added, removed"""),
    ("run", """assert measure(V1, add_coupon(V1)) == (["COUPONS", "place_order"], 4, 1)
assert measure(V1, add_payment(V1)) == (["place_order"], 7, 2)
assert measure(V1, add_low_stock(V1)) == (["place_order"], 2, 0)
assert measure(V1, V1) == ([], 0, 0)
assert measure("X = 1\\n\\n\\ndef f():\\n    return X\\n", "X = 2\\n\\n\\ndef f():\\n    return X\\n") == (["X"], 1, 1)
print('통과')"""),
    ("sol", """세 기능이 모두 `place_order`에 몰린다. 줄 수는 작지만, 바꾸는 이유가 다른 기능이 한 함수를 고친다는 것이 이 측정의 요점이다."""),
    ("md", """## 3. 두 기능이 함께 고쳐 쓰는 줄

`overlap(base, new1, new2)`는 `base`에서 `new1`로, `base`에서 `new2`로 바꿀 때 둘 다 고쳐 쓰는(`replace` 또는 `delete`) `base`의 줄 번호(1부터)를 정렬한 리스트로 돌려준다. 끼워 넣기(`insert`)만 한 줄은 고쳐 쓴 줄이 아니다.

<details><summary>힌트</summary>

한 판에 대해 `tag in ("replace", "delete")`인 단계의 `range(i1, i2)`를 모아 집합을 만드는 작은 함수를 먼저 만든다. 두 집합의 교집합을 정렬한다.

</details>"""),
    ("todo", """def overlap(base, new1, new2):
    return ...""", """def rewritten(old, new):
    sm = difflib.SequenceMatcher(None, old.splitlines(), new.splitlines(), autojunk=False)
    return {i + 1
            for tag, i1, i2, _, _ in sm.get_opcodes() if tag in ("replace", "delete")
            for i in range(i1, i2)}

def overlap(base, new1, new2):
    return sorted(rewritten(base, new1) & rewritten(base, new2))"""),
    ("run", """assert overlap(V1, add_coupon(V1), add_payment(V1)) == [21]
assert overlap(V1, add_coupon(V1), add_low_stock(V1)) == []
assert overlap(V1, add_payment(V1), add_low_stock(V1)) == []
assert overlap("a\\nb\\nc\\n", "a\\nB\\nc\\n", "a\\nB2\\nC\\n") == [2]
print('통과')"""),
    ("sol", """쿠폰과 새 결제 수단은 `place_order`의 머리 줄(21번째 줄)을 함께 고쳐 쓴다. 따로 만든 두 변경을 합치는 사람이 그 줄을 손으로 합쳐야 한다."""),
    ("md", """## 4. 이름별 참조 수

`ref_counts(src, names)`는 `names`의 이름마다 소스 전체에서 `ast.Name`으로 나타난 횟수를 담은 딕셔너리를 돌려준다. 키는 이름의 정렬 순서이고, 한 번도 나오지 않은 이름은 0이다. 정의하는 대입문의 이름도 센다.

<details><summary>힌트</summary>

`dict.fromkeys(sorted(names), 0)`으로 시작해 `ast.walk(ast.parse(src))`의 `ast.Name`마다 하나씩 더한다.

</details>"""),
    ("todo", """def ref_counts(src, names):
    return ...""", """def ref_counts(src, names):
    counts = dict.fromkeys(sorted(names), 0)
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Name) and n.id in counts:
            counts[n.id] += 1
    return counts"""),
    ("run", """assert ref_counts(V1, GLOBALS) == {"BOOKS": 4, "CARTS": 4, "ORDERS": 2, "STOCK": 3}
assert ref_counts(V3, GLOBALS) == {"BOOKS": 4, "CARTS": 4, "ORDERS": 2, "STOCK": 5}
assert list(ref_counts(V1, {"STOCK", "BOOKS"})) == ["BOOKS", "STOCK"]
assert ref_counts("x = 1\\n", {"y"}) == {"y": 0}
print('통과')"""),
    ("sol", """기능 셋을 더하자 `STOCK`에 기대는 코드가 3곳에서 5곳으로 늘었다. 재고 형식을 바꾸는 결정은 기능이 늘수록 비싸진다. `ORDERS`는 참조가 그대로지만, 쌓이는 기록 때문에 비싸진다(다음 문제)."""),
    ("md", """## 5. 결정을 되돌리기 쉬움/어려움으로 나누기

결정 하나는 딕셔너리 `{"text": 설명, "refs": 그 결정에 기대는 코드 수, "records": 그 형식으로 쌓인 데이터 건수, "external": 바깥 약속인가}`로 적는다. `reversibility(d)`는 `(분류, 이유 리스트)`를 돌려준다. 이유는 아래 순서로 검사해, 걸린 것만 담는다.

1. `d["external"]`이 참이면 `"바깥 약속"`
2. `d["records"]`가 1 이상이면 `"쌓인 데이터"`
3. `d["refs"]`가 3 이상이면 `"기대는 코드"`

이유가 하나라도 있으면 분류는 `"어려움"`, 없으면 `"쉬움"`이다. 기준값 3은 이 실습의 가정이다.

<details><summary>힌트</summary>

빈 리스트에서 시작해 조건마다 `append`한다. 분류는 `"어려움" if reasons else "쉬움"`이다.

</details>"""),
    ("todo", """def reversibility(d):
    return ...""", """def reversibility(d):
    reasons = []
    if d["external"]:
        reasons.append("바깥 약속")
    if d["records"] >= 1:
        reasons.append("쌓인 데이터")
    if d["refs"] >= 3:
        reasons.append("기대는 코드")
    return ("어려움" if reasons else "쉬움"), reasons"""),
    ("run", """DECISIONS = [
    {"text": "배송 알림 문구", "refs": 1, "records": 0, "external": False},
    {"text": "재고를 {책 id: 수량}으로 둔다", "refs": ref_counts(V3, GLOBALS)["STOCK"], "records": 0, "external": False},
    {"text": "주문 기록 형식(180일 뒤)", "refs": 2, "records": 1000 * 180, "external": False},
    {"text": "결제 회사 요청 형식", "refs": 1, "records": 0, "external": True},
    {"text": "검색 결과 변수 이름", "refs": 2, "records": 0, "external": False},
]
got = [reversibility(d) for d in DECISIONS]
assert got == [("쉬움", []), ("어려움", ["기대는 코드"]), ("어려움", ["쌓인 데이터"]),
               ("어려움", ["바깥 약속"]), ("쉬움", [])]
assert reversibility({"text": "", "refs": 5, "records": 3, "external": True}) == ("어려움", ["바깥 약속", "쌓인 데이터", "기대는 코드"])
assert reversibility({"text": "", "refs": 2, "records": 0, "external": False}) == ("쉬움", [])
print('통과')"""),
    ("sol", """규칙은 점검표다. `refs`, `records`, `external`에 어떤 값을 넣을지는 사람이 판단한다. 그래도 이유를 함께 돌려주면, 분류가 사람마다 갈릴 때 어느 원천에서 갈렸는지 바로 보인다."""),
    ("md", """## 6. 가중치로 선택지 순위 매기기

`rank(scores, weights)`는 선택지마다 `weights`의 기준별 `가중치 × 점수`를 더한 값을 구해, `(선택지, 합)` 리스트를 합이 큰 순으로 돌려준다. 합이 같으면 선택지 이름의 사전 순이다. `weights`에 없는 기준은 계산에 넣지 않는다.

<details><summary>힌트</summary>

`sorted(..., key=lambda kv: (-kv[1], kv[0]))`로 큰 순과 이름 순을 함께 정한다.

</details>"""),
    ("todo", """def rank(scores, weights):
    return ...""", """def rank(scores, weights):
    total = {opt: sum(w * s[k] for k, w in weights.items()) for opt, s in scores.items()}
    return sorted(total.items(), key=lambda kv: (-kv[1], kv[0]))"""),
    ("run", """SCORES = {
    "A": {"단순함": 3, "결제 수단 추가": 1, "따로 배포": 1},
    "B": {"단순함": 2, "결제 수단 추가": 3, "따로 배포": 1},
    "C": {"단순함": 1, "결제 수단 추가": 3, "따로 배포": 3},
}
assert rank(SCORES, {"단순함": 3, "결제 수단 추가": 2, "따로 배포": 0}) == [("B", 12), ("A", 11), ("C", 9)]
assert rank(SCORES, {"단순함": 1, "결제 수단 추가": 2, "따로 배포": 3}) == [("C", 16), ("B", 11), ("A", 8)]
assert rank(SCORES, {"따로 배포": 1}) == [("C", 3), ("A", 1), ("B", 1)]
assert rank(SCORES, {"단순함": 0}) == [("A", 0), ("B", 0), ("C", 0)]
print('통과')"""),
    ("sol", """점수가 같아도 가중치가 바뀌면 1등이 바뀐다. 가중합은 고른 이유를 드러내는 도구이지 정답을 정하는 도구가 아니다. 점수와 가중치가 가정이라는 것을 결정과 함께 적어 둔다(4장)."""),
]
