CELLS = [
    ("md", """# 0장 실습 · 과목 지도와 Python 읽기

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 점검 셀은 고치지 않는다. 모두 풀면 커널을 다시 시작하고 위에서부터 모두 실행한다. 표준 라이브러리만 쓴다."""),
    ("run", """import sys
print(sys.version_info[:2])

STAGES = {
    "① 요구 정리": [2],
    "② 제약 확인": [3],
    "③ 경계 나누기": [5, 6],
    "④ 구조 고르기": list(range(7, 21)),
    "⑤ 그림과 기록": [4, 21],
    "⑥ 검증": [21, 22],
}
PREREQS = {
    10: ["netsec 4-5·4-6"],
    11: ["cs 23-2"],
    12: ["cs 21-6~21-8"],
    16: ["cs 23-2"],
    20: ["netsec 5-3"],
    22: ["docker 6장"],
}
FEATURES = {
    "책 검색": "직접", "장바구니": "직접", "주문": "직접",
    "결제": "가짜", "재고": "직접", "배송 알림": "가짜",
}
ORDER_FLOW = ["장바구니", "주문", "결제", "재고", "배송 알림"]
print('준비 완료')"""),
    ("md", """## 1. 장 번호로 설계 단계 찾기

장 번호를 받아, 그 장이 들어 있는 단계 이름을 `STAGES`에 적힌 순서대로 리스트로 돌려준다. 어느 단계에도 없으면 빈 리스트다.

<details><summary>힌트</summary>

`STAGES.items()`를 돌면서 장 번호가 그 단계의 장 목록에 있는지(`in`) 본다.

</details>"""),
    ("todo", """def stages_of(chapter):
    return ...""", """def stages_of(chapter):
    return [name for name, chs in STAGES.items() if chapter in chs]"""),
    ("run", """assert stages_of(2) == ["① 요구 정리"]
assert stages_of(21) == ["⑤ 그림과 기록", "⑥ 검증"]
assert stages_of(0) == [] and stages_of(1) == []
assert stages_of(13) == ["④ 구조 고르기"] and stages_of(20) == ["④ 구조 고르기"]
print('통과')"""),
    ("sol", """리스트 내포는 딕셔너리에 넣은 순서대로 돈다. 21장처럼 두 단계에 걸친 장은 두 이름이 모두 나온다. `range(7, 21)`은 20까지다."""),
    ("md", """## 2. 먼저 읽을 절 찾기

장 번호 목록을 받아, 그 장들을 읽기 전에 먼저 읽을 절을 중복 없이 처음 나온 순서대로 리스트로 돌려준다. 예를 들어 `[11, 16]`이면 두 장 모두 `cs 23-2`가 전제이므로 `["cs 23-2"]`다.

<details><summary>힌트</summary>

`PREREQS.get(ch, [])`로 장마다 목록을 꺼낸다. 이미 결과에 있는 절은 다시 넣지 않는다.

</details>"""),
    ("todo", """def must_read(chapters):
    return ...""", """def must_read(chapters):
    result = []
    for ch in chapters:
        for sec in PREREQS.get(ch, []):
            if sec not in result:
                result.append(sec)
    return result"""),
    ("run", """assert must_read([11, 16]) == ["cs 23-2"]
assert must_read([13, 14]) == []
assert must_read([10, 11, 12]) == ["netsec 4-5·4-6", "cs 23-2", "cs 21-6~21-8"]
assert must_read(range(0, 26)) == ["netsec 4-5·4-6", "cs 23-2", "cs 21-6~21-8", "netsec 5-3", "docker 6장"]
print('통과')"""),
    ("sol", """집합을 쓰면 중복은 없앨 수 있지만 순서를 잃는다. 순서를 지키려면 리스트에 넣기 전에 이미 있는지 확인한다. `get`의 기본값 `[]` 덕분에 전제가 없는 장도 오류 없이 지나간다."""),
    ("md", """## 3. 책방 기능 목록 읽기

두 함수를 만든다. `fake_features()`는 `FEATURES`에서 값이 `"가짜"`인 기능 이름을 `FEATURES`의 순서대로 돌려준다. `untouched_by_order()`는 여섯 기능 중 `ORDER_FLOW`에 없는 기능 이름을 `FEATURES`의 순서대로 돌려준다.

<details><summary>힌트</summary>

둘 다 `FEATURES`를 도는 리스트 내포 하나로 된다.

</details>"""),
    ("todo", """def fake_features():
    return ...

def untouched_by_order():
    return ...""", """def fake_features():
    return [name for name, kind in FEATURES.items() if kind == "가짜"]

def untouched_by_order():
    return [name for name in FEATURES if name not in ORDER_FLOW]"""),
    ("run", """assert fake_features() == ["결제", "배송 알림"]
assert untouched_by_order() == ["책 검색"]
assert len(ORDER_FLOW) + len(untouched_by_order()) == len(FEATURES)
print('통과')"""),
    ("sol", """주문 한 건은 여섯 기능 중 책 검색을 뺀 다섯을 지난다. 딕셔너리를 그냥 돌면 키가 나온다."""),
    ("md", """## 4. 제목으로 책 찾기

`books`(책 id → `{"title", "price"}`)와 검색어 `q`를 받아, 제목에 `q`가 들어 있는 책 id를 `books`의 순서대로 돌려준다. 영문은 대소문자를 가리지 않는다(`lower()`로 맞춘다).

<details><summary>힌트</summary>

0-8절 예제 1처럼 `books.items()`를 돈다. 제목과 검색어를 모두 `lower()`로 바꾼 뒤 `in`으로 비교한다.

</details>"""),
    ("todo", """def search(books, q):
    return ...""", """def search(books, q):
    q = q.lower()
    return [bid for bid, b in books.items() if q in b["title"].lower()]"""),
    ("run", """BOOKS = {
    "b1": {"title": "파이썬 입문", "price": 18000},
    "b2": {"title": "Clean Design", "price": 22000},
    "b3": {"title": "파이썬 설계 연습", "price": 25000},
}
assert search(BOOKS, "파이썬") == ["b1", "b3"]
assert search(BOOKS, "design") == ["b2"] and search(BOOKS, "DESIGN") == ["b2"]
assert search(BOOKS, "자바") == []
print('통과')"""),
    ("sol", """대소문자를 가리지 않으려면 비교하는 두 쪽을 같은 규칙으로 바꾼다. 한글에는 대소문자가 없으므로 `lower()`를 해도 그대로다."""),
    ("md", """## 5. 재고 빼기와 예외

`take(stock, book_id, qty=1)`은 `stock`에서 `book_id`의 수량을 `qty`만큼 빼고 남은 수량을 돌려준다. 수량이 모자라거나 `qty`가 1보다 작으면 `ValueError`를 내고 `stock`은 바꾸지 않는다. 없는 책은 수량 0으로 본다.

<details><summary>힌트</summary>

0-8절 예제 2에 `qty < 1` 검사를 더한다. 검사는 수량을 바꾸기 전에 한다.

</details>"""),
    ("todo", """def take(stock, book_id, qty=1):
    return ...""", """def take(stock, book_id, qty=1):
    if qty < 1:
        raise ValueError("qty는 1 이상이어야 한다")
    left = stock.get(book_id, 0)
    if left < qty:
        raise ValueError(f"재고 부족: {book_id} {left}권")
    stock[book_id] = left - qty
    return stock[book_id]"""),
    ("run", """s = {"b1": 3}
assert take(s, "b1") == 2 and take(s, "b1", qty=2) == 0
for args in (("b1", 1), ("b9", 1), ("b1", 0)):
    try:
        take(s, *args)
    except ValueError:
        pass
    else:
        raise AssertionError(f"{args}에서 ValueError가 나야 한다")
assert s == {"b1": 0}
print('통과')"""),
    ("sol", """예외를 수량을 바꾸기 전에 내면 실패한 호출이 재고를 건드리지 않는다. 없는 책은 `get(book_id, 0)`으로 0권이 되어 모자람으로 처리되고, `stock`에 새 키도 생기지 않는다."""),
    ("md", """## 6. 장바구니에서 빼기

0-8절 예제 3의 `Cart`에 `remove(book_id)`를 더한다. 담긴 책 가운데 처음 나오는 `book_id` 하나만 빼고 남은 개수를 돌려준다. 담기지 않은 책이면 아무것도 바꾸지 않고 현재 개수를 돌려준다.

<details><summary>힌트</summary>

리스트의 `remove`는 처음 나오는 값 하나를 지우고, 없으면 `ValueError`를 낸다. `in`으로 먼저 확인한다.

</details>"""),
    ("todo", """class Cart:
    def __init__(self):
        self.items = []

    def add(self, book_id):
        self.items.append(book_id)
        return len(self.items)

    def total(self, prices):
        return sum(prices[b] for b in self.items)

    def remove(self, book_id):
        return ...""", """class Cart:
    def __init__(self):
        self.items = []

    def add(self, book_id):
        self.items.append(book_id)
        return len(self.items)

    def total(self, prices):
        return sum(prices[b] for b in self.items)

    def remove(self, book_id):
        if book_id in self.items:
            self.items.remove(book_id)
        return len(self.items)"""),
    ("run", """c = Cart()
for b in ("b1", "b3", "b1"):
    c.add(b)
assert c.remove("b1") == 2 and c.items == ["b3", "b1"]
assert c.remove("b9") == 2
assert c.total({"b1": 18000, "b3": 25000}) == 43000
other = Cart()
assert other.items == [] and other.remove("b1") == 0
print('통과')"""),
    ("sol", """객체마다 `items`를 따로 가지므로 `other`는 비어 있다. 없는 책을 빼려 할 때 오류를 낼지 조용히 넘어갈지는 설계 결정이다. 여기서는 장바구니 화면에서 같은 버튼을 두 번 눌러도 문제가 없도록 조용히 넘어가게 정했다."""),
]
