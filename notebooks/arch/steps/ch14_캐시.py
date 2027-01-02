CELLS = [
    ("md", """# 14장 실습 · 캐시

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 시각은 모두 정수 초로 된 가짜 시계 `now`를 인자로 받는다. 실제 시계와 스레드는 쓰지 않으므로 같은 코드는 늘 같은 결과를 낸다. 표준 라이브러리만 쓴다."""),
    ("run", """import random
from bisect import bisect_right
from itertools import accumulate

class Origin:                      # catalog의 DB 모형. 읽은 횟수를 센다
    def __init__(self, books):
        self.books, self.reads = dict(books), 0
    def read(self, book_id):
        self.reads += 1
        return self.books[book_id]

BOOKS = {"b1": {"title": "파이썬 입문", "price": 18000},
         "b2": {"title": "설계의 기초", "price": 24000}}
print('준비 완료')"""),
    ("md", """## 1. 평균 지연과 필요한 적중률

- `avg_latency(h, cache_ms, origin_ms)`: 적중률 `h`에서의 평균 지연(14-3절의 식).
- `min_hit_rate(target_ms, cache_ms, origin_ms)`: 평균 지연을 `target_ms` 이하로 만드는 가장 작은 적중률. 원본만으로도 목표를 지키면 `0.0`, 캐시 지연보다 작은 목표처럼 어떤 적중률로도 안 되면 `None`을 돌려준다.

<details><summary>힌트</summary>

평균 지연 식을 h에 대해 풀면 h = (원본 − 목표) / (원본 − 캐시)다. 먼저 목표가 원본 지연 이상인 경우와 캐시 지연 미만인 경우를 걸러 낸다.

</details>"""),
    ("todo", """def avg_latency(h, cache_ms, origin_ms):
    return ...

def min_hit_rate(target_ms, cache_ms, origin_ms):
    return ...""", """def avg_latency(h, cache_ms, origin_ms):
    return h * cache_ms + (1 - h) * origin_ms

def min_hit_rate(target_ms, cache_ms, origin_ms):
    if target_ms >= origin_ms:
        return 0.0
    if target_ms < cache_ms:
        return None
    return (origin_ms - target_ms) / (origin_ms - cache_ms)"""),
    ("run", """assert abs(avg_latency(0.9, 1, 40) - 4.9) < 1e-9
assert avg_latency(0, 1, 40) == 40 and avg_latency(1, 1, 40) == 1
assert abs(min_hit_rate(10, 1, 40) - 30 / 39) < 1e-9
assert abs(avg_latency(min_hit_rate(10, 1, 40), 1, 40) - 10) < 1e-9
assert min_hit_rate(50, 1, 40) == 0.0
assert min_hit_rate(0.5, 1, 40) is None
print('통과')"""),
    ("sol", """평균 10ms를 지키려면 적중률이 약 77%면 된다. 그러나 평균이 목표 안에 들어와도 p95는 실패율이 5% 이하로 내려갈 때에야 움직인다(14-3절). 평균 목표와 백분위 목표는 따로 계산한다."""),
    ("md", """## 2. 가짜 시계로 만료되는 TTL 캐시

`TTLCache(ttl)`를 완성한다. `put(key, value, now)`는 `now + ttl`까지 유효한 항목을 넣는다. `get(key, now)`는 `now`가 만료 시각보다 작을 때만 값을 돌려주고, 없거나 만료됐으면 `None`을 돌려준다. `delete(key)`는 항목을 지운다(없어도 오류를 내지 않는다).

<details><summary>힌트</summary>

`self.items[key] = (value, now + self.ttl)`로 값과 만료 시각을 함께 둔다. 만료 시각과 같은 순간은 이미 만료된 것으로 본다.

</details>"""),
    ("todo", """class TTLCache:
    def __init__(self, ttl):
        self.ttl, self.items = ttl, {}
    def get(self, key, now):
        ...
    def put(self, key, value, now):
        ...
    def delete(self, key):
        ...""", """class TTLCache:
    def __init__(self, ttl):
        self.ttl, self.items = ttl, {}
    def get(self, key, now):
        value, expires = self.items.get(key, (None, 0))
        return value if now < expires else None
    def put(self, key, value, now):
        self.items[key] = (value, now + self.ttl)
    def delete(self, key):
        self.items.pop(key, None)"""),
    ("run", """c = TTLCache(ttl=60)
assert c.get("b1", 0) is None
c.put("b1", "A", 0)
assert c.get("b1", 0) == "A" and c.get("b1", 59) == "A"
assert c.get("b1", 60) is None
c.put("b1", "B", 100)
assert c.get("b1", 159) == "B" and c.get("b1", 160) is None
c.delete("b1")
assert c.get("b1", 101) is None
c.delete("없는 키")
print('통과')"""),
    ("sol", """시각을 인자로 받으면 60초를 실제로 기다리지 않고 만료를 시험할 수 있다. 같은 생각은 11장의 메시지 재전달, 13장의 대기열 시뮬레이터에서도 썼다."""),
    ("md", """## 3. 캐시 어사이드 읽기와 쓰면 지우기

- `get_book(cache, db, book_id, now)`: 캐시에서 찾고, 없으면 `db.read`로 읽어 캐시에 넣은 뒤 돌려준다.
- `update_price(cache, db, book_id, price)`: 원본(`db.books`)의 그 책 가격을 먼저 고치고, 그다음 캐시의 그 항목을 지운다. 원본의 책 딕셔너리는 새 딕셔너리로 바꿔 넣는다(캐시에 든 옛 딕셔너리를 고치지 않는다).

<details><summary>힌트</summary>

`db.books[book_id] = {**db.books[book_id], "price": price}` 다음 줄에 `cache.delete(book_id)`. 순서를 바꾸면 14-4절의 끼어들기에서 옛 값이 더 자주 남는다.

</details>"""),
    ("todo", """def get_book(cache, db, book_id, now):
    return ...

def update_price(cache, db, book_id, price):
    ...""", """def get_book(cache, db, book_id, now):
    book = cache.get(book_id, now)
    if book is None:
        book = db.read(book_id)
        cache.put(book_id, book, now)
    return book

def update_price(cache, db, book_id, price):
    db.books[book_id] = {**db.books[book_id], "price": price}
    cache.delete(book_id)"""),
    ("run", """cache, db = TTLCache(ttl=60), Origin(BOOKS)
for now in (0, 10, 59, 60):
    assert get_book(cache, db, "b1", now)["price"] == 18000
assert db.reads == 2
get_book(cache, db, "b2", 61)
assert db.reads == 3
update_price(cache, db, "b1", 20000)
assert BOOKS["b1"]["price"] == 18000          # 원본 딕셔너리의 옛 항목을 고치지 않았다
assert get_book(cache, db, "b1", 70)["price"] == 20000 and db.reads == 4
assert get_book(cache, db, "b2", 70)["price"] == 24000 and db.reads == 4   # b2는 그대로 적중
print('통과')"""),
    ("sol", """가격을 바꾼 뒤 첫 읽기는 실패해 원본을 한 번 더 읽는다. 이것이 쓰면 지우기가 포기하는 것이다(14-5절 표). 다른 책의 항목은 지우지 않았으므로 계속 적중한다."""),
    ("md", """## 4. 나중 쓰기 캐시와 옮겨 쓰기

`WriteBackCache`를 완성한다.

- `write(key, value)`: 캐시에만 쓰고 그 키를 더티로 표시한다.
- `read(key, db)`: 캐시에 있으면 그 값, 없으면 `db.get(key, 0)`.
- `flush(db)`: 더티 키를 이름 순서로 `db`에 옮겨 쓰고, 옮겨 쓴 횟수를 돌려준다. 옮긴 뒤 더티 표시를 비운다.

<details><summary>힌트</summary>

더티 키는 `set`에 모은다. `for key in sorted(self.dirty): db[key] = self.data[key]`. 집합은 순서가 없으니 정렬한다.

</details>"""),
    ("todo", """class WriteBackCache:
    def __init__(self):
        self.data, self.dirty = {}, set()
    def write(self, key, value):
        ...
    def read(self, key, db):
        ...
    def flush(self, db):
        ...""", """class WriteBackCache:
    def __init__(self):
        self.data, self.dirty = {}, set()
    def write(self, key, value):
        self.data[key] = value
        self.dirty.add(key)
    def read(self, key, db):
        return self.data.get(key, db.get(key, 0))
    def flush(self, db):
        for key in sorted(self.dirty):
            db[key] = self.data[key]
        n = len(self.dirty)
        self.dirty.clear()
        return n"""),
    ("run", """db, wb = {}, WriteBackCache()
for book in ["b1"] * 60 + ["b2"] * 30 + ["b3"] * 10:
    wb.write(book, wb.read(book, db) + 1)
assert db == {}                                # 옮기기 전 원본은 비어 있다
assert wb.flush(db) == 3 and db == {"b1": 60, "b2": 30, "b3": 10}
assert wb.flush(db) == 0                       # 더티가 없으면 쓰지 않는다
wb.write("b2", 31)
assert wb.flush(db) == 1 and db["b2"] == 31
print('통과')"""),
    ("sol", """조회 100번이 원본 쓰기 3번이 됐다. 대신 `flush` 전에 캐시가 죽으면 그동안의 쓰기를 모두 잃는다. 그래서 조회수 같은 데이터에만 쓰고, 주문·결제·재고는 원본에 바로 쓴다."""),
    ("md", """## 5. 요청열에서 TTL별 적중률과 오래된 값 비율

`make_requests`는 14-6절과 같은 요청열을 만든다. 사건은 `(t, book, changed)`이고, `changed`는 그 초에 가격이 바뀐 책 번호 또는 `None`이다. `ttl_stats(events, ttl)`를 만들어 `(적중률, 오래된 값 비율)`을 돌려준다. 두 비율 모두 분모는 전체 요청 수다.

규칙: 그 초의 가격 변경을 먼저 반영한다. 캐시에 항목이 있고 `t < 만료 시각`이면 적중이고, 그 항목의 판(version)이 원본과 다르면 오래된 값이다. 적중이 아니면 지금 원본 판으로 `t + ttl`까지 유효한 항목을 넣는다. 지우기는 하지 않는다.

<details><summary>힌트</summary>

책마다 판 번호 목록 `version = [0] * N_BOOKS`를 두고 가격이 바뀔 때 1 더한다. 캐시는 `book → (판, 만료 시각)` 딕셔너리다.

</details>"""),
    ("run", """N_BOOKS = 50
CUM = list(accumulate(1 / k for k in range(1, N_BOOKS + 1)))

def make_requests(seed, seconds=3600, change_p=0.01):
    rng = random.Random(seed)
    events = []
    for t in range(seconds):
        book = bisect_right(CUM, rng.random() * CUM[-1])
        changed = int(rng.random() * N_BOOKS) if rng.random() < change_p else None
        events.append((t, book, changed))
    return events

EVENTS = make_requests(seed=14)
print(len(EVENTS), '개 요청')"""),
    ("todo", """def ttl_stats(events, ttl):
    return ...""", """def ttl_stats(events, ttl):
    version, cache = [0] * N_BOOKS, {}
    hits = stale = 0
    for t, book, changed in events:
        if changed is not None:
            version[changed] += 1
        entry = cache.get(book)
        if entry is not None and t < entry[1]:
            hits += 1
            if entry[0] != version[book]:
                stale += 1
        else:
            cache[book] = (version[book], t + ttl)
    return hits / len(events), stale / len(events)"""),
    ("run", """h60, s60 = ttl_stats(EVENTS, 60)
assert round(h60, 3) == 0.648 and round(s60, 4) == 0.0042
h0, s0 = ttl_stats(EVENTS, 0)
assert h0 == 0 and s0 == 0
h3600, s3600 = ttl_stats(EVENTS, 3600)
assert round(h3600, 3) == 0.986 and round(s3600, 3) == 0.245
small = [(0, 0, None), (1, 0, 0), (2, 0, None), (3, 0, None)]   # 1초에 책 0의 가격이 바뀐다
assert ttl_stats(small, 3) == (0.5, 0.5)
assert ttl_stats(small, 2) == (0.5, 0.25)              # 2초에 새 판을 다시 읽는다
print('통과')"""),
    ("sol", """본문 표와 같은 숫자가 나온다. TTL 60초에서 적중률 64.8%, 오래된 값 0.42%다. 허용 범위(예: 60초)를 정하면 TTL의 상한이 정해지고, 그 안에서 적중률을 더 올리려면 지우기가 모든 인스턴스에 닿게 하는 다른 손잡이가 필요하다."""),
    ("md", """## 6. 한 요청만 갱신하는 캐시 쇄도 대책

`SingleFlightCache(ttl, load_ticks, loader)`를 완성한다. `get(key, now)`는 `"hit"`, `"wait"`, `"load"` 가운데 하나를 돌려준다.

1. 먼저 끝난 갱신을 반영한다. 진행 중인 갱신 가운데 끝나는 시각이 `now` 이하인 것은 `loader(key)`의 값을 캐시에 넣는다. 그 항목은 갱신이 끝난 시각부터 `ttl`초 동안 유효하다.
2. 유효한 항목이 있으면 `"hit"`.
3. 그 키의 갱신이 진행 중이면 원본에 가지 않고 `"wait"`.
4. 아니면 `origin_reads`를 1 늘리고 `now + load_ticks`에 끝나는 갱신을 시작해 `"load"`.

<details><summary>힌트</summary>

진행 중인 갱신은 `self.inflight = {key: 끝나는 시각}`에 둔다. 1단계는 `for k, done in list(self.inflight.items()):`로 돌며 끝난 것을 꺼낸다. 항목은 `self.items[k] = (값, done + self.ttl)`.

</details>"""),
    ("todo", """class SingleFlightCache:
    def __init__(self, ttl, load_ticks, loader):
        self.ttl, self.load_ticks, self.loader = ttl, load_ticks, loader
        self.items, self.inflight, self.origin_reads = {}, {}, 0
    def get(self, key, now):
        return ...""", """class SingleFlightCache:
    def __init__(self, ttl, load_ticks, loader):
        self.ttl, self.load_ticks, self.loader = ttl, load_ticks, loader
        self.items, self.inflight, self.origin_reads = {}, {}, 0
    def get(self, key, now):
        for k, done in list(self.inflight.items()):
            if done <= now:
                self.items[k] = (self.loader(k), done + self.ttl)
                del self.inflight[k]
        entry = self.items.get(key)
        if entry is not None and now < entry[1]:
            return "hit"
        if key in self.inflight:
            return "wait"
        self.origin_reads += 1
        self.inflight[key] = now + self.load_ticks
        return "load\""""),
    ("run", """sf = SingleFlightCache(ttl=10, load_ticks=3, loader=lambda k: k.upper())
log = [sf.get("q", t) for t in range(4) for _ in range(5)]   # 초당 5건, 0~3초
assert log[:5] == ["load", "wait", "wait", "wait", "wait"]
assert log.count("wait") == 14 and log[15:] == ["hit"] * 5
assert sf.origin_reads == 1 and sf.items["q"] == ("Q", 13)
assert sf.get("q", 12) == "hit" and sf.get("q", 13) == "load" and sf.origin_reads == 2
assert sf.get("r", 13) == "load" and sf.get("r", 14) == "wait"    # 키마다 따로 갱신한다
assert sf.origin_reads == 3
print('통과')"""),
    ("sol", """대책이 없으면 0~2초의 15건이 모두 원본에 갔을 것이다(초당 요청 수 × 갱신 시간). 한 요청만 갱신하면 원본 읽기는 1번이지만, 기다린 14건의 지연은 갱신 시간만큼 그대로다. 인스턴스가 여러 대면 `inflight` 표시를 한곳에서 나눠 써야 같은 효과가 난다(14-7절)."""),
]
