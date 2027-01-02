CELLS = [
    ("md", """# 12장 실습 · 아웃박스, 멱등 소비자, 읽기 모델, 이벤트 소싱

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 모든 문제는 책방 서비스의 ordering과 판매 집계(`catalog.sales`) 소비자, inventory를 쓴다. 저장소는 Python 내장 `sqlite3`의 메모리 데이터베이스다. 표준 라이브러리만 쓴다."""),
    ("run", """import json
import sqlite3

class Crash(Exception):
    \"\"\"프로세스가 그 자리에서 죽는 것을 흉내 낸다.\"\"\"

def new_db():                 # ordering의 저장소: 주문, 항목, 아웃박스
    db = sqlite3.connect(":memory:", autocommit=True)
    db.execute("CREATE TABLE orders (order_id TEXT PRIMARY KEY, user TEXT NOT NULL)")
    db.execute("CREATE TABLE order_lines (order_id TEXT NOT NULL, book_id TEXT NOT NULL, "
               "quantity INTEGER NOT NULL CHECK (quantity > 0))")
    db.execute("CREATE TABLE outbox (msg_id INTEGER PRIMARY KEY, type TEXT NOT NULL, "
               "payload TEXT NOT NULL, sent INTEGER NOT NULL DEFAULT 0)")
    return db

def in_transaction(db, work, *args):   # work 전체를 한 트랜잭션으로 한다(본문 12-3절)
    db.execute("BEGIN")
    try:
        work(db, *args)
    except BaseException:     # 어떤 예외든 되돌리고 다시 던진다
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")

def count(db, table, where="1"):
    return db.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}").fetchone()[0]

print('준비 완료')"""),
    ("md", """## 1. 주문과 아웃박스 메시지를 한 트랜잭션으로

`place_order(db, order_id, user, lines)`를 만든다. `lines`는 (책 id, 수량) 목록이다. `orders`에 한 행, `order_lines`에 항목마다 한 행, `outbox`에 `type`이 `"주문됨"`이고 `payload`가 `json.dumps({"order_id": ..., "user": ...})`인 한 행을 **한 트랜잭션으로** 쓴다. 항목 하나라도 제약에 걸리면 `sqlite3.IntegrityError`가 그대로 나가고, 세 표 모두 아무것도 남지 않아야 한다.

<details><summary>힌트</summary>

세 표에 쓰는 일을 안쪽 함수 `work(db)` 하나에 모으고 `in_transaction(db, work)`로 부른다. 항목은 `executemany`로 넣는다. `msg_id`와 `sent`는 표가 정해 준다.

</details>"""),
    ("todo", """def place_order(db, order_id, user, lines):
    return ...""", """def place_order(db, order_id, user, lines):
    def work(db):
        db.execute("INSERT INTO orders VALUES (?, ?)", (order_id, user))
        db.executemany("INSERT INTO order_lines VALUES (?, ?, ?)",
                       [(order_id, book, qty) for book, qty in lines])
        payload = json.dumps({"order_id": order_id, "user": user})
        db.execute("INSERT INTO outbox (type, payload) VALUES ('주문됨', ?)", (payload,))
    in_transaction(db, work)"""),
    ("run", """db = new_db()
place_order(db, "o1", "u1", [("b1", 2), ("b2", 1)])
try:
    place_order(db, "o2", "u1", [("b1", 1), ("b3", 0)])
    raise AssertionError("수량 0을 막지 못했다")
except sqlite3.IntegrityError:
    pass
assert (count(db, "orders"), count(db, "order_lines"), count(db, "outbox")) == (1, 2, 1)
kind, payload, sent = db.execute("SELECT type, payload, sent FROM outbox").fetchone()
assert kind == "주문됨" and json.loads(payload) == {"order_id": "o1", "user": "u1"} and sent == 0
print('통과')"""),
    ("sol", """실패한 o2는 주문 행과 첫 항목까지 들어갔다가 메시지와 함께 되돌려졌다. 메시지가 주문과 같은 트랜잭션에 있으므로 "커밋된 주문에는 메시지가 있다"와 "실패한 주문에는 메시지가 없다"가 함께 성립한다. 이중 쓰기(12-4절)에서는 둘 가운데 하나가 늘 깨질 수 있었다."""),
    ("md", """## 2. 아웃박스 릴레이

`relay_once(db, broker, crash_after=None)`를 만든다. `sent = 0`인 행을 `msg_id` 순서로 읽어, 행마다 `{"msg_id": ..., "type": ..., **payload}` 딕셔너리를 `broker` 리스트에 넣고 `sent = 1`로 표시한다. 보낸 행 수를 돌려준다. `crash_after`가 어떤 `msg_id`와 같으면, 그 메시지를 브로커에 넣은 **뒤 표시하기 전에** `Crash`를 던진다.

<details><summary>힌트</summary>

먼저 `fetchall()`로 보낼 행을 모두 읽고, 반복하면서 `broker.append` → (죽는 흉내) → `UPDATE outbox SET sent = 1 WHERE msg_id = ?` 순서로 한다. `payload`는 `json.loads`로 되돌린다.

</details>"""),
    ("todo", """def relay_once(db, broker, crash_after=None):
    return ...""", """def relay_once(db, broker, crash_after=None):
    rows = db.execute("SELECT msg_id, type, payload FROM outbox WHERE sent = 0 ORDER BY msg_id").fetchall()
    for msg_id, kind, payload in rows:
        broker.append({"msg_id": msg_id, "type": kind, **json.loads(payload)})
        if msg_id == crash_after:
            raise Crash("보낸 뒤 표시하기 전에 죽었다")
        db.execute("UPDATE outbox SET sent = 1 WHERE msg_id = ?", (msg_id,))
    return len(rows)"""),
    ("run", """db = new_db()
for oid in ["o1", "o2", "o3"]:
    db.execute("INSERT INTO outbox (type, payload) VALUES ('주문됨', ?)",
               (json.dumps({"order_id": oid, "user": "u1"}),))
broker = []
try:
    relay_once(db, broker, crash_after=2)
    raise AssertionError("죽는 흉내를 내지 않았다")
except Crash:
    pass
assert [m["msg_id"] for m in broker] == [1, 2] and count(db, "outbox", "sent = 0") == 2
assert relay_once(db, broker) == 2
assert [m["msg_id"] for m in broker] == [1, 2, 2, 3]
assert broker[-1] == {"msg_id": 3, "type": "주문됨", "order_id": "o3", "user": "u1"}
assert relay_once(db, broker) == 0 and count(db, "outbox", "sent = 0") == 0
print('통과')"""),
    ("sol", """2번은 브로커에 들어갔지만 표시가 남지 않아, 다시 켜진 릴레이가 한 번 더 보냈다. 릴레이는 "보냈는데 표시를 못 했다"와 "아직 안 보냈다"를 구분할 수 없다. 그래서 아웃박스는 잃지 않는 대신 중복을 만들고, 중복은 다음 문제의 멱등 소비자가 맡는다."""),
    ("md", """## 3. 처리한 메시지 번호를 같은 트랜잭션에 기록하는 멱등 소비자

판매 집계 소비자의 저장소에는 `processed(msg_id INTEGER PRIMARY KEY)`와 `sales(order_id TEXT NOT NULL)`가 있다. `consume(db, msg)`를 만든다. 한 트랜잭션 안에서 `processed`에 `msg_id`를 넣고 `sales`에 `order_id`를 넣는다. 성공하면 `"처리"`를 돌려준다. `IntegrityError`가 나면, 그 `msg_id`가 이미 `processed`에 있을 때만 `"중복"`을 돌려주고, 아니면 오류를 그대로 다시 낸다(집계 실패를 중복으로 숨기지 않는다).

<details><summary>힌트</summary>

문제 1처럼 안쪽 함수와 `in_transaction`을 쓴다. 롤백된 뒤에 `count(db, "processed", f"msg_id = {int(msg['msg_id'])}")`로 이미 있었는지 본다.

</details>"""),
    ("todo", """def consume(db, msg):
    return ...""", """def consume(db, msg):
    def work(db):
        db.execute("INSERT INTO processed VALUES (?)", (msg["msg_id"],))
        db.execute("INSERT INTO sales VALUES (?)", (msg["order_id"],))
    try:
        in_transaction(db, work)
    except sqlite3.IntegrityError:
        if count(db, "processed", f"msg_id = {int(msg['msg_id'])}"):
            return "중복"
        raise
    return "처리\""""),
    ("run", """sdb = sqlite3.connect(":memory:", autocommit=True)
sdb.execute("CREATE TABLE processed (msg_id INTEGER PRIMARY KEY)")
sdb.execute("CREATE TABLE sales (order_id TEXT NOT NULL)")
msgs = [{"msg_id": 1, "order_id": "o1"}, {"msg_id": 2, "order_id": "o2"},
        {"msg_id": 2, "order_id": "o2"}, {"msg_id": 3, "order_id": "o3"}]
assert [consume(sdb, m) for m in msgs] == ["처리", "처리", "중복", "처리"]
assert [r[0] for r in sdb.execute("SELECT order_id FROM sales")] == ["o1", "o2", "o3"]
try:
    consume(sdb, {"msg_id": 4, "order_id": None})
    raise AssertionError("집계 실패를 중복으로 숨겼다")
except sqlite3.IntegrityError:
    pass
assert count(sdb, "processed") == 3       # 집계가 실패한 4번은 번호도 남지 않는다
assert consume(sdb, {"msg_id": 4, "order_id": "o4"}) == "처리"
print('통과')"""),
    ("sol", """4번은 집계가 NOT NULL에 걸리자 번호 기록까지 함께 되돌려졌다. 그래서 고친 메시지가 다시 오면 정상으로 처리된다. 번호를 따로 기록했다면 "번호는 있는데 집계는 없다"가 남아, 다시 온 4번을 중복으로 버렸을 것이다. 11장 11-6절이 남긴 "처리 효과와 id 기록은 함께 남거나 함께 사라져야 한다"를 트랜잭션으로 지킨 것이다."""),
    ("md", """## 4. 로그 위치부터 outbox 변경만 꺼내기

로그는 (로그 번호, 표 이름, 행) 튜플의 목록이고 로그 번호는 1부터 1씩 는다. `tail(log, position, table="outbox")`를 만든다. 로그 번호가 `position`보다 큰 변경 가운데 `table`의 행만 순서대로 모은 리스트와, 새 위치를 튜플로 돌려준다. 새 위치는 로그의 마지막 로그 번호이고, 로그가 비었으면 `position` 그대로다.

<details><summary>힌트</summary>

리스트 컴프리헨션 하나로 행을 고른다. 새 위치는 `log[-1][0] if log else position`이다.

</details>"""),
    ("todo", """def tail(log, position, table="outbox"):
    return ...""", """def tail(log, position, table="outbox"):
    rows = [row for lsn, t, row in log if lsn > position and t == table]
    return rows, (log[-1][0] if log else position)"""),
    ("run", """LOG = [(1, "orders", {"order_id": "o1"}), (2, "outbox", {"msg_id": 1}),
       (3, "orders", {"order_id": "o2"}), (4, "outbox", {"msg_id": 2}), (5, "outbox", {"msg_id": 3})]
assert tail(LOG, 0) == ([{"msg_id": 1}, {"msg_id": 2}, {"msg_id": 3}], 5)
assert tail(LOG, 3) == ([{"msg_id": 2}, {"msg_id": 3}], 5)
assert tail(LOG, 5) == ([], 5)
assert tail(LOG, 1, table="orders") == ([{"order_id": "o2"}], 5)
assert tail([], 0) == ([], 0)
print('통과')"""),
    ("sol", """위치 5까지 보냈는데 저장한 위치가 3이면, `tail(LOG, 3)`이 2번과 3번을 다시 꺼낸다. 로그 테일링도 잃는 쪽이 아니라 다시 보내는 쪽으로 틀어진다. 그래서 어느 방법으로 아웃박스를 읽든 문제 3의 멱등 소비자가 필요하다."""),
    ("md", """## 5. 이벤트로 "내 주문" 읽기 모델 갱신하기

이벤트마다 `event_id`가 있다. 같은 이벤트가 다시 올 수 있다. `project(view, seen, event)`를 만든다. `event_id`가 `seen`에 있으면 아무것도 바꾸지 않고 `False`를 돌려준다. 아니면 본문 12-7절처럼 반영하고(`"주문됨"`은 새 줄을 `"접수됨(결제 완료)"`로 만들고, 그 밖의 종류는 `STATUS`로 상태를 바꾼다) `event_id`를 `seen`에 더한 뒤 `True`를 돌려준다.

<details><summary>힌트</summary>

중복 검사를 맨 앞에 둔다. 반영이 끝난 뒤에 `seen.add`를 한다.

</details>"""),
    ("run", """STATUS = {"발송됨": "발송", "도착함": "도착"}

def my_orders(view, user):
    return sorted((oid, v["total"], v["status"]) for oid, v in view.items() if v["user"] == user)

print('읽기 모델 도구 준비')"""),
    ("todo", """def project(view, seen, event):
    return ...""", """def project(view, seen, event):
    if event["event_id"] in seen:
        return False
    oid = event["order_id"]
    if event["type"] == "주문됨":
        view[oid] = {"user": event["user"], "total": event["total"], "status": "접수됨(결제 완료)"}
    else:
        view[oid]["status"] = STATUS[event["type"]]
    seen.add(event["event_id"])
    return True"""),
    ("run", """EVENTS = [
    {"event_id": 1, "type": "주문됨", "order_id": "o1", "user": "u1", "total": 18000},
    {"event_id": 2, "type": "주문됨", "order_id": "o2", "user": "u2", "total": 24000},
    {"event_id": 3, "type": "발송됨", "order_id": "o1"},
    {"event_id": 3, "type": "발송됨", "order_id": "o1"},
    {"event_id": 4, "type": "도착함", "order_id": "o1"},
    {"event_id": 3, "type": "발송됨", "order_id": "o1"},
]
view, seen = {}, set()
assert [project(view, seen, e) for e in EVENTS] == [True, True, True, False, True, False]
assert my_orders(view, "u1") == [("o1", 18000, "도착")]
assert my_orders(view, "u2") == [("o2", 24000, "접수됨(결제 완료)")]
rebuilt, seen2 = {}, set()
for e in EVENTS:
    project(rebuilt, seen2, e)
assert rebuilt == view
print('통과')"""),
    ("sol", """마지막 이벤트는 이미 반영한 3번 "발송됨"이 늦게 다시 온 것이다. 중복을 거르지 않으면 도착한 o1이 "발송"으로 되돌아간다. 읽기 모델의 반영도 소비자이므로 멱등이어야 한다. 이벤트를 처음부터 다시 반영한 `rebuilt`가 같으니, 읽기 모델은 언제든 버리고 다시 만들 수 있다."""),
    ("md", """## 6. 재고 이벤트 재생과 스냅숏

재고 이벤트는 (종류, 책 id, 권수) 튜플이고 상태는 책 id → (창고 권수, 예약 권수)다. `replay(events, start=None)`를 만든다. `start`(스냅숏)가 있으면 그 상태에서, 없으면 빈 상태에서 시작해 `EFFECT`대로 이벤트를 차례로 적용한 새 딕셔너리를 돌려준다. `start`는 바꾸지 않아야 한다.

<details><summary>힌트</summary>

`state = dict(start or {})`로 복사해서 시작한다. 책마다 `state.get(book, (0, 0))`에 `EFFECT[kind]`의 두 값에 권수를 곱해 더한다.

</details>"""),
    ("run", """EFFECT = {"입고": (1, 0), "예약": (0, 1), "예약 취소": (0, -1), "출고": (-1, -1)}
STOCK_EVENTS = [
    ("입고", "b1", 5), ("예약", "b1", 2), ("입고", "b2", 3), ("예약", "b1", 1),
    ("예약 취소", "b1", 1), ("출고", "b1", 2), ("예약", "b2", 3),
]
print('재고 이벤트 준비')"""),
    ("todo", """def replay(events, start=None):
    return ...""", """def replay(events, start=None):
    state = dict(start or {})
    for kind, book, n in events:
        on_hand, reserved = state.get(book, (0, 0))
        d_hand, d_res = EFFECT[kind]
        state[book] = (on_hand + d_hand * n, reserved + d_res * n)
    return state"""),
    ("run", """assert replay(STOCK_EVENTS) == {"b1": (3, 0), "b2": (3, 3)}
assert replay(STOCK_EVENTS[:2]) == {"b1": (5, 2)}
snap = replay(STOCK_EVENTS[:5])
before = dict(snap)
assert replay(STOCK_EVENTS[5:], start=snap) == replay(STOCK_EVENTS)
assert snap == before                     # 스냅숏은 바뀌지 않는다
assert replay([]) == {}
print('통과')"""),
    ("sol", """스냅숏에서 이어 재생한 결과가 처음부터 재생한 결과와 같다. 상태는 이벤트 기록에서 전부 얻어지므로 스냅숏은 재생을 줄이는 캐시일 뿐이고, 잃어도 기록에서 다시 만든다. 스냅숏을 복사하지 않고 고치면 같은 스냅숏에서 두 번째로 재생할 때 결과가 틀어진다."""),
]
