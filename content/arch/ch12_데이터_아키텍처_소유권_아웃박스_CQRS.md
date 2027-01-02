---
title: "데이터 아키텍처: 소유권, 아웃박스, CQRS"
description: 맥락마다 저장소를 두고 트랜잭션 경계를 애그리거트 하나로 잡은 뒤, "데이터베이스에 쓰고 메시지를 보내기 전에 죽는" 이중 쓰기 문제를 SQLite로 재현하고 트랜잭셔널 아웃박스로 막는다. 읽기 모델(CQRS)과 이벤트 소싱을 작은 모형으로 만들고, 최종 일관성을 화면에서 어떻게 보여 줄지 정한다.
chapter: 12
order: 12
minutes:
  read: 55
  practice: 55
prerequisites: [11]
objectives:
  - {text: "맥락별 저장소를 공유 데이터베이스와 비교하고, 맥락별 저장소에서 잃는 것을 말한다", check: quiz}
  - {text: "트랜잭션 경계를 애그리거트 하나로 잡고, 두 저장소에 걸친 변경이 한 트랜잭션으로 묶이지 않는 것을 설명한다", check: quiz}
  - {text: "이중 쓰기에서 메시지를 잃거나 없는 주문을 알리는 경우를 재현한다", check: quiz}
  - {text: "트랜잭셔널 아웃박스로 메시지를 잃지 않게 하고, 릴레이가 만든 중복을 멱등 소비자로 막는다", check: quiz}
  - {text: "아웃박스를 읽는 두 방법(폴링 발행자, 트랜잭션 로그 테일링)과 변경 데이터 캡처의 뜻을 비교한다", check: quiz}
  - {text: "이벤트로 읽기 모델을 갱신하고, CQRS를 쓰지 않는 편이 나은 경우를 말한다", check: quiz}
  - {text: "이벤트 기록을 재생해 재고 상태를 만들고, 스냅숏에서 이어 재생한다", check: quiz}
  - {text: "최종 일관성의 불일치 창을 화면에서 어떻게 보여 줄지 정한다", check: quiz}
  - {text: "아웃박스를 쓰기로 한 결정을 ADR로 적는다", check: quiz}
  - {text: "실습 노트북 12를 끝낸다", check: notebook}
---

주문을 데이터베이스에 저장했다. 이제 배송 알림과 판매 집계 쪽에 "주문됨" 메시지를 보낼 차례다. **그 사이에 프로세스가 죽으면 어떻게 될까?** 주문은 있는데 아무도 그 사실을 모른다. 손님은 결제까지 마쳤는데 알림은 오지 않고, 판매량에도 잡히지 않는다. [6장](/arch/ch06/)에서는 데이터마다 주인 맥락을 정하고 애그리거트 경계를 그었다. [11장](/arch/ch11/)에서는 맥락 사이를 메시지로 잇고, 같은 메시지가 두 번 와도 한 번만 처리하는 멱등 소비자를 만들었다. 11장의 ADR-0009는 "주문 저장과 이벤트 발행 사이에 죽으면 이벤트를 잃는다"는 위험을 남겼다. 이 장은 그 위험이 생기는 곳, 곧 "내 저장소에 쓰기"와 "남에게 알리기"를 어떻게 함께 믿을 수 있게 하는지 다룬다. 트랜잭션과 커밋, 롤백, 로그는 [컴퓨터 공학 21장](/cs/ch21/)의 21-6~21-8절을 전제로 한다. 읽기 55분, 실습 55분을 잡는다.

![책방 주문 서비스 경계 안에서 웹 앱의 ordering이 한 트랜잭션 안에서 데이터베이스의 주문 표 둘과 outbox 표에 함께 쓰고, 메시지 릴레이가 outbox를 읽어 메시지 브로커로 보내며, 소비자는 처리한 메시지 번호를 기록해 중복을 버리는 컨테이너도](/figures/arch/ch12_outbox_flow.svg)

**그림 설명.** 이 장의 핵심인 트랜잭셔널 아웃박스 흐름을 [4장](/arch/ch04/)의 컨테이너도 표기로 그렸다(12-5절). 파란 점선이 책방 주문 서비스의 경계다. 왼쪽 위 흰 상자가 웹 앱이고, 그 안의 ordering이 주문을 저장한다. 파란 원통은 책방의 데이터베이스 하나다. 원통 안의 빨간 점선 상자가 트랜잭션 하나이고, 그 안에 ordering의 주문 표 둘(orders, order_lines)과 outbox 표가 있다. ① ordering은 주문과 보낼 메시지를 한 트랜잭션으로 세 표에 쓴다. ② 메시지 릴레이가 outbox에서 아직 보내지 않은 행을 읽는다. ③ 릴레이가 메시지 브로커로 보낸다. ④ 보낸 행에 "보냄" 표시를 한다. ⑤ notification과 `catalog.sales`(판매 집계) 소비자가 메시지를 받는다. 실선은 동기 호출, 점선은 비동기 메시지이고, 점선의 기술 칸 [미정]은 브로커 제품을 아직 고르지 않았다는 뜻이다. 빨간 × 둘은 죽는 지점이다. ①과 ② 사이에서 죽으면 outbox 행이 남아 있어 다시 켜진 릴레이가 보낸다. ③과 ④ 사이에서 죽으면 같은 메시지가 한 번 더 나가고, 소비자의 "처리한 메시지 번호" 기록이 두 번째를 버린다.

## 12-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 맥락별 저장소를 공유 데이터베이스와 비교하고, 맥락별 저장소에서 잃는 것을 말한다 | 열 이름을 바꿀 때 고칠 곳과, 맥락별 저장소에서 할 수 없게 되는 두 가지를 말한다 |
| 트랜잭션 경계를 애그리거트 하나로 잡고, 두 저장소에 걸친 변경이 한 트랜잭션으로 묶이지 않는 것을 설명한다 | 주문을 롤백해도 재고 예약이 남는 이유를 말한다 |
| 이중 쓰기에서 메시지를 잃거나 없는 주문을 알리는 경우를 재현한다 | 쓰는 순서 두 가지에서 각각 무엇이 틀어지는지 적는다 |
| 트랜잭셔널 아웃박스로 메시지를 잃지 않게 하고, 릴레이가 만든 중복을 멱등 소비자로 막는다 | 죽은 지점마다 잃은 메시지와 중복 메시지 수를 센다 |
| 아웃박스를 읽는 두 방법(폴링 발행자, 트랜잭션 로그 테일링)과 변경 데이터 캡처의 뜻을 비교한다 | 읽은 위치를 저장하기 전에 죽으면 무엇이 다시 나가는지 말한다 |
| 이벤트로 읽기 모델을 갱신하고, CQRS를 쓰지 않는 편이 나은 경우를 말한다 | 이벤트 일부만 적용된 읽기 모델이 보여 주는 값을 예측한다 |
| 이벤트 기록을 재생해 재고 상태를 만들고, 스냅숏에서 이어 재생한다 | 이벤트 k개까지의 재고를 손으로 계산한다 |
| 최종 일관성의 불일치 창을 화면에서 어떻게 보여 줄지 정한다 | 방금 낸 주문이 읽기 모델에 없을 때 화면 문구를 정한다 |
| 아웃박스를 쓰기로 한 결정을 ADR로 적는다 | 4장 `check_adr`가 `[]`를 돌려준다 |
| 실습 노트북 12를 끝낸다 | 모든 점검 셀이 `통과`를 출력한다 |

## 12-2. 데이터 소유: 맥락별 저장소

[9장](/arch/ch09/) 9-5절의 공유 데이터베이스에서는 inventory가 자기 표의 열 이름 `qty`를 `on_hand`로 바꾸기만 해도, 그 표를 SQL로 읽던 ordering이 `no such column`으로 깨졌다. 6장 6-8절의 "쓰기는 주인만 한다"를 지켜도, 남의 표를 읽는 코드는 그 표의 모양에 묶인다. 반대쪽 끝은 맥락마다 자기 저장소를 두고, 다른 맥락은 주인이 공개한 함수(나중에는 API)로만 데이터에 닿게 하는 것이다. 이것을 **맥락별 저장소**(database per service)라고 부르자. microservices.io의 원래 이름은 "Database per service"이고, 각 서비스의 데이터를 그 서비스만의 것으로 두고 API로만 접근하게 하라고 적는다. 9-5절에서 본 세 방법(주인만 쓰는 표, 스키마, 데이터베이스 서버)은 모두 이 규칙을 지키는 방법이다. 한 배포 단위인 책방은 그 가운데 가장 가벼운 첫째를 골랐다. 데이터베이스가 하나이므로 두 맥락의 표를 한 트랜잭션에 넣을 수는 있다. 그래도 6장 6-7절 규칙대로 묶지 않는다. 묶으면 두 맥락이 같은 잠금과 같은 배포에 묶이고, 나중에 저장소를 나눌 때(→15장) 그 트랜잭션을 다시 풀어야 한다. 아래 모형은 저장소가 나뉜 뒤를 보이려고 맥락마다 연결을 따로 둔다. 같은 열 이름 변경을 다시 하면 이번에는 어디를 고칠까? 먼저 예측해 보자.

```python
import sqlite3

class Inventory:                          # inventory 맥락: 자기 저장소와 공개 함수
    column = "qty"
    def __init__(self):
        self.db = sqlite3.connect(":memory:", autocommit=True)
        self.db.execute("CREATE TABLE stock (book_id TEXT PRIMARY KEY, qty INTEGER NOT NULL)")
        self.db.executemany("INSERT INTO stock VALUES (?, ?)", [("b1", 3), ("b2", 0)])
    def available(self, book_id):         # 표 모양은 이 함수 안에만 나온다
        sql = f"SELECT {self.column} FROM stock WHERE book_id = ?"
        row = self.db.execute(sql, (book_id,)).fetchone()
        return row[0] if row else 0

inventory = Inventory()
def can_order(book_id, quantity):         # ordering은 공개 함수만 부른다
    return inventory.available(book_id) >= quantity

inventory.db.execute("ALTER TABLE stock RENAME COLUMN qty TO on_hand")
Inventory.column = "on_hand"              # inventory가 자기 표와 자기 함수를 함께 고친다
print(can_order("b1", 2), can_order("b2", 1))
```

```output
True False
```

같은 열 이름 변경이 이번에는 inventory 안에서 끝났다. ordering의 `can_order`는 한 글자도 바뀌지 않았다. 규칙으로 정리한다. 주인의 공개 함수로만 읽으면 표를 바꾸는 일이 주인 안에서 끝난다. 그 대가로 잃는 것이 둘 있다. microservices.io도 이 둘을 단점으로 든다. 여러 맥락의 데이터를 SQL 조인 한 번으로 읽을 수 없고(12-7절), 여러 저장소에 걸친 변경은 트랜잭션 하나로 묶이지 않는다(12-3절). 이 장의 나머지는 이 두 빈자리를 메우는 방법이다.

| 맥락별 저장소 | 내용 |
|---|---|
| 얻는 것 | 표를 바꾸는 일이 주인 맥락 안에서 끝난다. 맥락마다 알맞은 저장소를 고를 수 있다 |
| 포기하는 것 | 여러 맥락의 데이터를 SQL 조인 한 번으로 읽을 수 없다. 여러 저장소에 걸친 변경은 트랜잭션 하나로 묶이지 않는다 |
| 쓰지 않는 편이 나은 경우 | 맥락 경계가 아직 흔들리는 초기. 경계가 자주 바뀌면 저장소를 옮기는 비용이 더 크다. 이때는 공유 데이터베이스에 표 주인만 정해 두고(6-8절) 남의 표에 쓰지 않는 규칙부터 지킨다 |

::quiz{id="ch12-i01"}

## 12-3. 트랜잭션 경계: 애그리거트 하나에 트랜잭션 하나

6장 6-7절은 "애그리거트마다 트랜잭션 하나를 두는 방식"을 이 장으로 미뤘다. 주문 애그리거트(`Order`와 그 안의 `OrderLine`)는 ordering의 저장소에서 `orders`와 `order_lines` 두 표에 나뉘어 저장된다. 항목 둘 가운데 하나만 저장되면 합계가 틀린 주문이 남는다. 그래서 한 애그리거트의 저장은 한 트랜잭션이어야 한다. 두 번째 항목이 `CHECK` 제약에 걸리면 무엇이 남을까? 먼저 예측해 보자.

```python
def new_ordering_db():
    db = sqlite3.connect(":memory:", autocommit=True)
    db.execute("CREATE TABLE orders (order_id TEXT PRIMARY KEY, user TEXT NOT NULL, status TEXT NOT NULL)")
    db.execute("CREATE TABLE order_lines (order_id TEXT NOT NULL, book_id TEXT NOT NULL, "
               "quantity INTEGER NOT NULL CHECK (quantity > 0), unit_price INTEGER NOT NULL)")
    return db

def insert_order(db, order_id, user, lines):
    db.execute("INSERT INTO orders VALUES (?, ?, '확정')", (order_id, user))
    db.executemany("INSERT INTO order_lines VALUES (?, ?, ?, ?)",
                   [(order_id, book, qty, price) for book, qty, price in lines])

def in_transaction(db, work, *args):      # work 전체를 한 트랜잭션으로 한다
    db.execute("BEGIN")
    try:
        work(db, *args)
    except BaseException:                 # 어떤 예외든 되돌리고 다시 던진다
        db.execute("ROLLBACK")
        raise
    db.execute("COMMIT")

def save_order(db, order_id, user, lines):     # 애그리거트 하나 = 트랜잭션 하나
    in_transaction(db, insert_order, order_id, user, lines)

def count(db, table, where="1"):
    return db.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}").fetchone()[0]

ordering_db = new_ordering_db()
save_order(ordering_db, "o1", "u1", [("b1", 2, 18000)])
try:
    save_order(ordering_db, "o2", "u1", [("b1", 1, 18000), ("b2", 0, 24000)])
except sqlite3.IntegrityError as e:
    print(e)
print(count(ordering_db, "orders"), count(ordering_db, "order_lines"))

plain_db = new_ordering_db()              # 비교: 같은 두 주문을 트랜잭션 없이 넣는다
for args in [("o1", "u1", [("b1", 2, 18000)]), ("o2", "u1", [("b1", 1, 18000), ("b2", 0, 24000)])]:
    try:
        insert_order(plain_db, *args)
    except sqlite3.IntegrityError:
        pass
print(count(plain_db, "orders"), count(plain_db, "order_lines"))
```

```output
CHECK constraint failed: quantity > 0
1 1
2 2
```

o2는 주문 행과 첫 항목까지 들어갔다가 함께 되돌려졌다. 남은 것은 o1의 주문 한 행과 항목 한 행이다. 트랜잭션 없이 같은 일을 한 `plain_db`에는 o2의 주문 행과 첫 항목이 남아 2 2다. 항목이 모자란 주문이 생긴 것이다. [컴퓨터 공학 21장](/cs/ch21/) 21-6절의 송금과 같은 원리다. 그러면 주문과 함께 inventory의 재고 예약도 한 트랜잭션에 넣을 수 있을까? 주문 트랜잭션 안에서 inventory의 공개 함수 `reserve`를 부르고, 주문 쪽을 롤백해 보자. 예약도 되돌려질까?

```python
def reserve(book_id, quantity):           # inventory의 공개 함수: 자기 저장소, 자기 트랜잭션
    inventory.db.execute("UPDATE stock SET on_hand = on_hand - ? WHERE book_id = ?", (quantity, book_id))

ordering_db.execute("BEGIN")
ordering_db.execute("INSERT INTO orders VALUES ('o3', 'u2', '확정')")
reserve("b1", 1)
ordering_db.execute("ROLLBACK")            # 주문 쪽에서 무언가 실패했다
print(count(ordering_db, "orders"), inventory.available("b1"))
```

```output
1 2
```

주문 o3은 없어졌는데 재고는 3에서 2로 줄어든 채 남았다. `BEGIN`과 `ROLLBACK`은 그 연결의 저장소 안에서만 통한다. 저장소가 둘이면 트랜잭션도 둘이다. 규칙으로 정리한다. 트랜잭션 하나는 한 맥락의 저장소 안, 애그리거트 하나의 변경만 담는다. 맥락을 넘는 변경은 ADR-0009의 재고 예약처럼 동기로 부르든 메시지로 넘기든 따로 커밋되고, 어긋남은 조금 뒤에 맞춘다. 중간에 실패한 여러 단계를 되돌리는 흐름은 사가(→15장)에서 다룬다. 이 장의 남은 문제는 메시지 쪽, 곧 "메시지로 넘긴다"를 믿을 수 있게 만드는 것이다.

::quiz{id="ch12-i02"}

## 12-4. 이중 쓰기 문제

ordering이 주문을 저장하고 나서 "주문됨" 메시지를 보내는 가장 곧은 코드를 만든다. 이 장의 코드는 읽기 쉽게 메시지 종류를 한글로 적는다. 주문됨은 11장의 `OrderPlaced`, 발송됨은 `OrderShipped`, 도착함은 `OrderDelivered`다. 메시지 브로커는 11장의 큐 대신 리스트 하나로 둔다. 프로세스가 죽는 순간은 예외 `Crash`를 일부러 던져 흉내 낸다. Python 프로그램이 정말 죽으면 그 뒤의 줄이 실행되지 않는다는 점에서 같다. 둘째 주문에서 죽으면 무엇이 어긋날까? 순서를 바꿔 메시지를 먼저 보내고 저장이 실패하면 어떨까? 먼저 예측해 보자.

```python
class Crash(Exception):
    """프로세스가 그 자리에서 죽는 것을 흉내 낸다."""

def place_order_dual(db, broker, order_id, user, lines, crash=False):
    save_order(db, order_id, user, lines)                          # 쓰기 1: 데이터베이스(커밋됨)
    if crash:
        raise Crash("메시지를 보내기 전에 죽었다")
    broker.append({"type": "주문됨", "order_id": order_id})        # 쓰기 2: 메시지 브로커

def place_order_send_first(db, broker, order_id, user, lines):   # 순서를 바꾼 판
    broker.append({"type": "주문됨", "order_id": order_id})
    save_order(db, order_id, user, lines)

db, broker = new_ordering_db(), []
place_order_dual(db, broker, "o4", "u3", [("b1", 1, 18000)])
for place, args in [(place_order_dual, ("o5", "u3", [("b2", 1, 24000)], True)),
                    (place_order_send_first, ("o6", "u3", [("b2", 0, 24000)]))]:
    try:
        place(db, broker, *args)
    except (Crash, sqlite3.IntegrityError) as e:
        print(e)
saved = [r[0] for r in db.execute("SELECT order_id FROM orders ORDER BY order_id")]
sent = [m["order_id"] for m in broker]
print(saved, sent)
print("알려지지 않은 주문:", [o for o in saved if o not in sent], "없는 주문 알림:", [o for o in sent if o not in saved])
```

```output
메시지를 보내기 전에 죽었다
CHECK constraint failed: quantity > 0
['o4', 'o5'] ['o4', 'o6']
알려지지 않은 주문: ['o5'] 없는 주문 알림: ['o6']
```

o5는 커밋되었지만 메시지는 나가지 않았다. 순서를 바꿔 메시지를 먼저 보낸 o6은 저장이 제약 위반으로 실패해, 없는 주문을 알렸다. notification은 있지도 않은 주문의 알림을 보내고, 판매 집계는 팔리지 않은 책을 센다. 서로 다른 두 곳(데이터베이스와 메시지 브로커)에 차례로 쓰면서 둘이 함께 성공하거나 함께 실패하기를 바라는 것을 **이중 쓰기**(dual write)라고 한다. 어느 순서로 써도 두 쓰기 사이에서 죽거나 실패하면 둘이 어긋난다. microservices.io의 트랜잭셔널 아웃박스 페이지는 이 문제를 "데이터베이스를 갱신하고 메시지를 보내는 일을 어떻게 원자적으로 할까"로 적는다. 같은 페이지는 지켜야 할 조건으로 "트랜잭션이 커밋되면 메시지는 반드시 보내야 한다"를 들고, 여러 저장소를 한 번에 커밋하는 2단계 커밋(two-phase commit, 2PC)은 선택지가 아니라고 전제한다. 2PC 같은 분산 트랜잭션(→15장)을 쓰지 않는다면, 두 쓰기를 한 저장소 안의 쓰기 하나로 바꿔야 한다.

::quiz{id="ch12-i03"}

## 12-5. 트랜잭셔널 아웃박스

생각을 바꾼다. 메시지를 브로커에 바로 보내지 않고, 주문과 같은 데이터베이스의 `outbox` 표에 먼저 적는다. 주문 행, 항목 행, 메시지 행을 한 트랜잭션으로 쓰면 12-3절처럼 셋이 함께 남거나 함께 사라진다. 브로커로 보내는 일은 따로 도는 **메시지 릴레이**(message relay)가 맡는다. 릴레이는 `outbox`에서 아직 보내지 않은 행을 읽어 보내고 "보냄"으로 표시한다. 이 방식이 **트랜잭셔널 아웃박스**(transactional outbox)다. microservices.io는 해법을 "메시지를 보내는 서비스가 먼저 메시지를 데이터베이스에 저장하고, 별도 프로세스가 그 메시지를 메시지 브로커로 보낸다"고 적는다. 주문 둘을 커밋한 직후, 릴레이가 한 번도 돌기 전에 죽었다면 메시지는 어떻게 될까? 먼저 예측해 보자.

```python
import json

def new_outbox_db():
    db = new_ordering_db()
    db.execute("CREATE TABLE outbox (msg_id INTEGER PRIMARY KEY, type TEXT NOT NULL, "
               "payload TEXT NOT NULL, sent INTEGER NOT NULL DEFAULT 0)")
    return db

def insert_order_and_message(db, order_id, user, lines):   # 메시지 행을 먼저 넣는다
    payload = json.dumps({"order_id": order_id, "user": user})
    db.execute("INSERT INTO outbox (type, payload) VALUES ('주문됨', ?)", (payload,))
    insert_order(db, order_id, user, lines)   # 여기서 실패하면 메시지 행도 함께 되돌려져야 한다

def place_order_outbox(db, order_id, user, lines):   # 주문과 메시지를 한 트랜잭션으로
    in_transaction(db, insert_order_and_message, order_id, user, lines)

def relay_once(db, broker, crash_after_send=False):
    rows = db.execute("SELECT msg_id, type, payload FROM outbox WHERE sent = 0 ORDER BY msg_id").fetchall()
    for msg_id, kind, payload in rows:
        broker.append({"msg_id": msg_id, "type": kind, **json.loads(payload)})
        if crash_after_send:
            raise Crash("보낸 뒤 표시하기 전에 죽었다")
        db.execute("UPDATE outbox SET sent = 1 WHERE msg_id = ?", (msg_id,))
    return len(rows)

db, broker = new_outbox_db(), []
place_order_outbox(db, "o7", "u4", [("b1", 1, 18000)])
place_order_outbox(db, "o8", "u5", [("b2", 2, 24000)])
try:
    place_order_outbox(db, "o9", "u5", [("b2", 0, 24000)])
except sqlite3.IntegrityError:
    pass
# 여기서 프로세스가 죽었다. 다시 켜진 뒤의 상태를 본다.
print(len(broker), count(db, "orders"), count(db, "outbox", "sent = 0"))
print(relay_once(db, broker), [m["order_id"] for m in broker])
print(relay_once(db, broker))
```

```output
0 2 2
2 ['o7', 'o8']
0
```

죽은 직후 브로커는 비어 있지만, 커밋된 주문 둘의 메시지가 `outbox`에 남아 있다. 실패한 o9는 메시지 행이 먼저 들어간 뒤 항목에서 실패했는데, 주문도 메시지도 없다. 다시 켜진 릴레이가 두 통을 보냈고, 두 번째 실행은 보낼 것이 없다. 아웃박스는 "커밋된 것은 남는다"는 데이터베이스의 지속성에 기댄다. 이 모형은 같은 메모리 데이터베이스(`":memory:"`)를 "다시 켜진 뒤"로 본다. 실제로는 파일 데이터베이스여야 커밋된 행이 프로세스보다 오래 남는다. 그 지속성이 로그와 `fsync`로 지켜진다는 것은 [컴퓨터 공학 21장](/cs/ch21/) 21-8절과 [컴퓨터 공학 14장](/cs/ch14/)의 14-7·14-8절에 있다.

아웃박스는 잃어버림을 막지만 중복까지 막지는 않는다. 릴레이가 메시지를 보낸 뒤 "보냄" 표시를 하기 전에 죽으면 어떻게 될까? 먼저 예측해 보자.

```python
place_order_outbox(db, "o10", "u6", [("b1", 1, 18000)])
try:
    relay_once(db, broker, crash_after_send=True)
except Crash as e:
    print(e)
relay_once(db, broker)                    # 다시 켜진 릴레이
print([m["msg_id"] for m in broker])

sales_db = sqlite3.connect(":memory:", autocommit=True)  # 판매 집계 소비자의 저장소
sales_db.execute("CREATE TABLE processed (msg_id INTEGER PRIMARY KEY)")
sales_db.execute("CREATE TABLE sales (order_id TEXT NOT NULL)")

def record_and_count(db, msg):
    db.execute("INSERT INTO processed VALUES (?)", (msg["msg_id"],))   # 이미 있으면 IntegrityError
    db.execute("INSERT INTO sales VALUES (?)", (msg["order_id"],))

def consume(msg):                         # 멱등 소비자: 번호 기록과 집계를 한 트랜잭션으로
    try:
        in_transaction(sales_db, record_and_count, msg)
    except sqlite3.IntegrityError:
        return "중복, 버림"
    return "처리"

print([consume(m) for m in broker], [r[0] for r in sales_db.execute("SELECT order_id FROM sales")])
```

```output
보낸 뒤 표시하기 전에 죽었다
[1, 2, 3, 3]
['처리', '처리', '처리', '중복, 버림'] ['o7', 'o8', 'o10']
```

3번 메시지가 두 번 나갔다. 표시가 남지 않았으니 릴레이는 보냈는지 알 수 없어 다시 보낸다. microservices.io도 릴레이가 같은 메시지를 두 번 이상 보낼 수 있으므로 소비자가 멱등이어야 한다고 적는다. 두 번째 3번은 `processed` 표의 기본 키에 걸려 트랜잭션째 되돌려졌고, 판매 집계는 주문마다 한 번씩만 남았다. 11장 11-6절의 멱등 소비자는 처리한 id를 메모리 집합에 두었고, 처리와 기록 사이에서 죽으면 또 센다는 빈틈이 있었다. 여기서는 번호 기록과 집계를 소비자 자기 저장소의 한 트랜잭션으로 묶어 그 빈틈을 닫았다. microservices.io의 멱등 소비자 페이지도 트랜잭션을 시작한 뒤 처리한 메시지 번호를 표에 넣고, 넣기가 실패하면 되돌리고 건너뛰는 방법을 든다. 규칙으로 정리한다. 아웃박스는 "커밋되면 언젠가 반드시 보낸다"를 보장하고, "두 번 보낼 수 있다"는 소비자의 멱등이 맡는다. 둘을 합쳐야 주문 하나가 한 번만 집계된다.

다만 빈틈이 닫히는 것은 효과가 소비자 자기 저장소에 쓰는 일일 때다. notification의 효과인 메일 발송은 `processed` 표와 한 트랜잭션에 넣을 수 없다. 번호를 먼저 기록하고 보내면 드물게 알림을 잃고, 보낸 뒤 기록하면 드물게 두 번 보낸다. 책방은 잃지 않는 쪽을 고른다(ADR-0010). 또 이 모형의 `msg_id`는 ordering 아웃박스 안에서만 유일하다. 메시지를 내는 곳이 여럿이면 번호가 겹칠 수 있으므로, 소비자는 (생산자, `msg_id`)를 함께 기록하거나 생산자가 전역에서 유일한 id를 붙인다.

| 트랜잭셔널 아웃박스 | 내용 |
|---|---|
| 얻는 것 | 트랜잭션이 커밋되었을 때만, 그리고 커밋되면 반드시 메시지가 나간다. microservices.io는 애플리케이션이 보낸 순서대로 브로커에 보내진다는 점도 든다 |
| 포기하는 것 | `outbox` 표와 릴레이라는 움직이는 부품이 늘어난다. 메시지가 조금 늦게 나간다. 중복이 생기므로 모든 소비자가 멱등이어야 한다. 보낸 행을 지우거나 옮기는 청소도 필요하다 |
| 쓰지 않는 편이 나은 경우 | 메시지를 잃어도 되는 알림(예: 추천 도서 안내). 또는 한 맥락 안에서 끝나 메시지가 필요 없는 변경. 이때는 곧은 코드가 더 단순하다 |

::quiz{id="ch12-i04"}
::quiz{id="ch12-i05"}

## 12-6. 아웃박스를 읽는 두 방법과 변경 데이터 캡처

12-5절의 릴레이는 `WHERE sent = 0`으로 표를 주기적으로 물었다. 이 방법이 microservices.io가 말하는 **폴링 발행자**(polling publisher)다. 다른 방법은 데이터베이스가 커밋할 때마다 적는 트랜잭션 로그([컴퓨터 공학 21장](/cs/ch21/) 21-8절)를 뒤따라 읽으며, `outbox`에 들어간 행을 메시지로 내보내는 것이다. 이것이 **트랜잭션 로그 테일링**(transaction log tailing)이다. 더 넓게, 데이터베이스의 변경을 지켜보다가 잡아내 다른 곳에 전하는 방식을 **변경 데이터 캡처**(change data capture, CDC)라고 한다. 변경 데이터 캡처 도구 Debezium의 FAQ는 CDC를 데이터의 변경을 지켜보고 잡아내는 시스템을 부르는 오래된 말이라고 적는다. 같은 FAQ는 MySQL에서 쓰려면 서버가 행 단위 binlog(MySQL이 데이터 변경을 이벤트로 적는 이진 로그)를 쓰도록 설정하고 binlog를 읽을 권한이 있는 사용자를 두어야 한다고 적는다. 데이터베이스 자신의 로그를 읽는다는 뜻이다.

로그를 읽는 쪽은 "어디까지 읽었나"라는 위치를 저장해 둔다. 위치를 저장하기 전에 죽으면 어떻게 될까? 먼저 예측해 보자. 로그는 (로그 번호, 표, 행) 목록인 모형으로 둔다.

```python
LOG = []                                  # 데이터베이스가 커밋한 변경을 차례로 적는 로그(모형)

def commit_change(table, row):
    LOG.append((len(LOG) + 1, table, row))

def tail(log, position, table="outbox"):
    """position 뒤에 커밋된 변경 가운데 table의 행만 꺼내고, 새 위치를 돌려준다."""
    rows = [row for lsn, t, row in log if lsn > position and t == table]
    return rows, (log[-1][0] if log else position)

commit_change("orders", {"order_id": "o11"})
commit_change("outbox", {"msg_id": 4, "order_id": "o11"})
commit_change("orders", {"order_id": "o12"})
commit_change("outbox", {"msg_id": 5, "order_id": "o12"})
rows, pos = tail(LOG, 0)
print([r["msg_id"] for r in rows], pos)
commit_change("outbox", {"msg_id": 6, "order_id": "o12"})
rows, new_pos = tail(LOG, pos)
print([r["msg_id"] for r in rows], new_pos)
print("새 위치 5를 저장하기 전에 죽어 4에서 다시 읽으면:", [r["msg_id"] for r in tail(LOG, pos)[0]])
```

```output
[4, 5] 4
[6] 5
새 위치 5를 저장하기 전에 죽어 4에서 다시 읽으면: [6]
```

로그 테일링은 표를 묻지 않고 로그만 따라가므로 `sent` 열이 필요 없다. 그 대신 저장한 위치가 실제로 보낸 곳보다 뒤처지면, 마지막 줄처럼 이미 보낸 6번이 다시 나간다. Debezium의 FAQ도 일이 잘못되면 소비하는 쪽이 이벤트를 최소 한 번 보게 되고, 장애 뒤에는 장애 전에 본 이벤트 일부를 다시 본다고 적는다. 어느 방법이든 소비자 쪽 멱등은 필요하다.

| 방법 | 얻는 것 | 포기하는 것 | 쓰지 않는 편이 나은 경우 |
|---|---|---|---|
| 폴링 발행자 | 어떤 SQL 데이터베이스에서도 된다(microservices.io). 이 장의 모형처럼 코드 몇 줄이다 | 순서대로 내보내기가 까다롭고, 이 방식이 안 되는 관계형이 아닌(NoSQL) 데이터베이스도 있다(microservices.io). 주기마다 표를 묻는 부하가 있고 그만큼 늦다 | 메시지가 아주 많아 묻는 주기를 짧게 해야 할 때 |
| 트랜잭션 로그 테일링 | 2PC가 필요 없고, 정확하다(microservices.io). 표를 주기마다 묻는 부하가 없다 | 데이터베이스마다 다른 방법(MySQL binlog, PostgreSQL의 로그 선행 기록인 WAL 등)이 필요하고, 중복 발행을 피하기 까다롭다(microservices.io). 로그를 읽는 도구를 따로 운영해야 한다 | 팀이 그 도구를 운영할 여력이 없을 때. 개발자 3명인 책방의 첫 판이 여기에 가깝다 |

아웃박스 페이지가 결과로 드는 순서(12-5절 표)는 같은 페이지에서 지켜야 할 조건으로도 나온다. 폴링 발행자 페이지는 그 순서를 지켜 내보내기가 까다롭다고 적는다. 릴레이가 순서를 지키는지는 따로 확인해야 한다는 뜻이다.

::quiz{id="ch12-i06"}

## 12-7. CQRS와 읽기 모델

"내 주문" 화면은 주문 번호, 책 제목, 합계, 지금 상태(접수됨, 발송, 도착)를 한 줄씩 보여 준다. 합계와 상태는 ordering에, 책 제목은 catalog에 있다. 상태 가운데 발송과 도착은 바깥 배송 시스템이 알려 온 것을 ordering 안의 `ordering.shipping`이 받아 둔다. 맥락별 저장소에서는 ordering과 catalog의 데이터를 조인 한 번으로 읽을 수 없다(12-2절). 대신 각 맥락이 내보내는 이벤트를 받아, 이 화면만을 위한 표를 따로 만들어 둘 수 있다. 이렇게 조회만을 위해 만든 데이터 모양을 **읽기 모델**(read model)이라고 한다. 아래 모형은 줄이려고 ordering의 이벤트만 반영하고 책 제목은 뺐다. 이벤트 다섯 가운데 셋만 반영된 순간, 화면에는 무엇이 보일까? 먼저 예측해 보자.

```python
STATUS = {"발송됨": "발송", "도착함": "도착"}

def project(view, event):                 # 이벤트 하나를 읽기 모델에 반영한다
    oid = event["order_id"]
    if event["type"] == "주문됨":
        view[oid] = {"user": event["user"], "total": event["total"], "status": "접수됨(결제 완료)"}
    else:
        view[oid]["status"] = STATUS[event["type"]]

def my_orders(view, user):                # 조회는 읽기 모델만 읽는다. 조인이 없다
    return sorted((oid, v["total"], v["status"]) for oid, v in view.items() if v["user"] == user)

EVENTS = [
    {"type": "주문됨", "order_id": "o20", "user": "u7", "total": 18000},
    {"type": "주문됨", "order_id": "o21", "user": "u7", "total": 48000},
    {"type": "발송됨", "order_id": "o20"},
    {"type": "도착함", "order_id": "o20"},
    {"type": "발송됨", "order_id": "o21"},
]
view = {}
for e in EVENTS[:3]:
    project(view, e)
print(my_orders(view, "u7"))
for e in EVENTS[3:]:
    project(view, e)
print(my_orders(view, "u7"))
rebuilt = {}                              # 읽기 모델을 버리고 처음부터 다시 만든다
for e in EVENTS:
    project(rebuilt, e)
print(rebuilt == view)
```

```output
[('o20', 18000, '발송'), ('o21', 48000, '접수됨(결제 완료)')]
[('o20', 18000, '도착'), ('o21', 48000, '발송')]
True
```

셋까지 반영된 순간 o20은 이미 도착했을 수 있는데 화면은 "발송"이다. 읽기 모델은 이벤트가 도착한 만큼만 최신이다. 마지막 줄은 읽기 모델을 지우고 이벤트를 처음부터 다시 반영해도 같은 표가 나온다는 뜻이다. 읽기 모델은 원본이 아니라 이벤트에서 얻은 값이므로, 잘못 만들었으면 버리고 다시 만들 수 있다.

바꾸는 쪽(명령)과 읽는 쪽(조회)에 서로 다른 모형을 쓰는 것을 **명령 조회 책임 분리**(command query responsibility segregation, CQRS)라고 한다. Martin Fowler는 2011년 글에서 CQRS를 Greg Young에게서 처음 들은 패턴으로 소개하고, 정보를 갱신하는 모형과 읽는 모형을 다르게 쓸 수 있다는 생각으로 요약한다. 이 장의 명령 쪽 모형은 6장의 `Order` 애그리거트이고, 조회 쪽 모형은 `view` 딕셔너리다. microservices.io의 CQRS 페이지는 여러 서비스의 데이터를 읽는 조회를 위해 그 조회만을 위한 읽기 전용 "복제본"인 뷰 데이터베이스를 두라고 적고, 단점으로 복잡도 증가, 코드 중복 가능성, 복제 지연과 최종적으로만 일관된 뷰를 든다. Fowler의 같은 글은 더 강하게 경고한다. 대부분의 시스템에서 CQRS는 위험한 복잡도를 더하고, 시스템의 특정 부분(경계 맥락)에만 써야 한다고 적는다.

| CQRS와 읽기 모델 | 내용 |
|---|---|
| 얻는 것 | 조회마다 알맞은 모양으로 미리 만들어 두므로 조인 없이 빨리 읽는다. 명령 쪽 모형은 불변 조건에만 집중한다 |
| 포기하는 것 | 읽기 모델이 늦게 따라온다(12-9절). 이벤트를 반영하는 코드와 읽기 모델 저장소가 늘어난다. 이벤트가 중복되면 반영도 멱등이어야 한다. 다시 전달되거나 늦게 온 옛 단계가 새 단계를 덮을 수 있고 없는 줄에 상태 변경이 올 수도 있어, 단계 번호로 옛 것을 버리는 규칙이 필요하다(11장 11-7절) |
| 쓰지 않는 편이 나은 경우 | 한 맥락 안의 단순한 조회. 주문 목록을 ordering의 표에서 바로 읽을 수 있다면 같은 표를 읽는 편이 낫다. Fowler의 경고대로 시스템 전체에 쓰지 않는다 |

::quiz{id="ch12-i07"}

## 12-8. 이벤트 소싱: 기록을 재생해 상태 만들기

12-7절의 읽기 모델은 이벤트를 다시 반영해 다시 만들 수 있었다. 그러면 원본 데이터도 이벤트로만 둘 수 있을까? inventory가 재고 표에 "지금 몇 권"만 적는 대신, 재고를 바꾼 일(입고, 예약, 예약 취소, 출고)을 일어난 순서대로 모두 적어 둔다고 하자. 지금 재고는 그 기록을 처음부터 다시 적용해 얻는다. 일곱 이벤트를 모두 적용하면 b1의 (창고에 있는 권수, 예약된 권수)는 얼마일까? 먼저 손으로 예측해 보자.

```python
STOCK_EVENTS = [
    ("입고", "b1", 5), ("예약", "b1", 2), ("입고", "b2", 3), ("예약", "b1", 1),
    ("예약 취소", "b1", 1), ("출고", "b1", 2), ("예약", "b2", 3),
]

EFFECT = {"입고": (1, 0), "예약": (0, 1), "예약 취소": (0, -1), "출고": (-1, -1)}

def apply_stock(state, event):            # 이벤트 하나가 (창고 권수, 예약 권수)를 바꾼다
    kind, book, n = event
    on_hand, reserved = state.get(book, (0, 0))
    d_hand, d_res = EFFECT[kind]
    state[book] = (on_hand + d_hand * n, reserved + d_res * n)

def replay(events, start=None):
    state = dict(start or {})
    for event in events:
        apply_stock(state, event)
    return state

print(replay(STOCK_EVENTS))
print("넷째 이벤트까지:", replay(STOCK_EVENTS[:4]))
snapshot = replay(STOCK_EVENTS[:5])       # 다섯째까지의 상태를 저장해 둔 스냅숏
print(snapshot, replay(STOCK_EVENTS[5:], start=snapshot) == replay(STOCK_EVENTS))
```

```output
{'b1': (3, 0), 'b2': (3, 3)}
넷째 이벤트까지: {'b1': (5, 3), 'b2': (3, 0)}
{'b1': (5, 2), 'b2': (3, 0)} True
```

b1은 5권이 들어와 3권이 예약되었다가 1권이 취소되고, 예약된 2권이 나가 (3, 0)이 된다. b2는 3권이 모두 예약되어 팔 수 있는 책이 0권이다. 상태의 모든 변경을 이벤트로 차례대로 저장하고, 지금 상태는 이벤트를 재생해 얻는 방식을 **이벤트 소싱**(event sourcing)이라고 한다. Martin Fowler의 2005년 글은 이벤트 소싱이 애플리케이션 상태의 모든 변경을 이벤트의 연속으로 저장하게 한다고 적는다. 같은 글은 빈 애플리케이션에서 이벤트 기록을 다시 돌려 상태를 다시 만들 수 있고, 어느 시점의 상태든 알아낼 수 있다고 설명한다. 둘째 줄이 그 시점 조회다. 재고 표가 통째로 사라져도 이벤트 기록만 있으면 첫 줄처럼 되살린다. 이벤트를 저장하는 데이터베이스를 microservices.io는 **이벤트 저장소**(event store)라고 부른다.

이벤트가 수만 개로 늘면 매번 처음부터 재생하기 느리다. 그래서 어느 시점의 상태를 저장해 둔 **스냅숏**(snapshot)에서 시작해 그 뒤 이벤트만 재생한다. 셋째 줄의 `True`는 스냅숏에서 이어 재생한 결과가 처음부터 재생한 결과와 같다는 뜻이다. Fowler는 상태가 이벤트 기록에서 전부 얻어지므로 어디에든 캐시해 둘 수 있다고 적는다. 재생할 때 조심할 점도 있다. 재생 중에 알림 메일을 다시 보내면 안 된다. Fowler는 다시 만들기와 시점 조회 동안에는 바깥 시스템으로 가는 출구(게이트웨이)를 꺼 두는 것으로 대개 충분하다고 적는다. 11장의 멱등 소비자와 같은 생각이다. 같은 이벤트를 다시 적용해도 바깥 세상이 두 번 바뀌지 않아야 한다.

| 이벤트 소싱 | 내용 |
|---|---|
| 얻는 것 | 모든 변경 기록이 남는다(microservices.io는 믿을 만한 감사 기록을 든다). 어느 시점의 상태든 다시 만든다. 상태 변경이 곧 이벤트라서 데이터와 메시지를 따로 쓰는 이중 쓰기가 없다(microservices.io). 이벤트 저장소의 이벤트를 읽어 내보내는 일은 여전히 필요하다 |
| 포기하는 것 | 익숙하지 않은 프로그래밍 방식이고, 이벤트 저장소는 조회하기 어려워 조회에 CQRS(12-7절)를 써야 한다(microservices.io). 이벤트 모양을 바꾸면 옛 이벤트도 읽을 수 있어야 한다 |
| 쓰지 않는 편이 나은 경우 | 변경 이력이 업무에 쓸모없고 지금 값만 중요한 데이터(예: 장바구니). 책방의 첫 판에서는 재고처럼 이력이 중요한 곳에서도 먼저 변경 기록 표 하나로 시작해 볼 수 있다 |

::quiz{id="ch12-i08"}

## 12-9. 최종 일관성의 사용자 경험

아웃박스, 읽기 모델, 이벤트 소싱 모두 "조금 뒤에 맞춰진다"를 받아들인다. Werner Vogels의 2008년 글은 이런 성질을 **최종 일관성**(eventual consistency)이라 부르고, 새 갱신이 없으면 결국 모든 접근이 마지막으로 갱신된 값을 돌려준다고 정의한다. 갱신한 때부터 누구든 늘 갱신된 값을 보게 되는 때까지를 **불일치 창**(inconsistency window)이라고 부른다. 복제본 사이에서 같은 일이 생기는 까닭은 [컴퓨터 공학 23장](/cs/ch23/) 23-6·23-7절(다수결 읽기·쓰기, 네트워크 분할과 CAP)에 있다.

불일치 창은 사용자 화면에 나타난다. 손님이 주문 버튼을 누르고 "내 주문" 화면으로 넘어갔는데, 릴레이와 읽기 모델이 아직 따라오지 않았다. 읽기 모델만 읽는 화면은 무엇을 보여 줄까? 손님은 그 화면을 보고 무엇을 할까? 먼저 예측해 보자.

```python
def order_page(view, oid, placed_by_me=()):    # placed_by_me가 비면 읽기 모델만 보는 화면
    if oid in view:
        return f"{oid}: {view[oid]['status']}"
    if oid in placed_by_me:               # 방금 이 손님이 낸 주문: 명령 쪽의 응답으로 이미 안다
        return f"{oid}: 접수됨(처리 중, 잠시 뒤 새로 고침)"
    return f"{oid}: 주문을 찾을 수 없습니다"

view = {}
placed_by_me = {"o30"}                    # 주문 명령이 성공해 받은 주문 번호
print(order_page(view, "o30"))
print(order_page(view, "o30", placed_by_me))
project(view, {"type": "주문됨", "order_id": "o30", "user": "u8", "total": 18000})
print(order_page(view, "o30", placed_by_me))
```

```output
o30: 주문을 찾을 수 없습니다
o30: 접수됨(처리 중, 잠시 뒤 새로 고침)
o30: 접수됨(결제 완료)
```

첫 화면을 본 손님은 주문이 실패한 줄 알고 다시 누를 것이다. 그러면 같은 책을 두 번 사게 된다. 둘째 화면은 명령이 성공했다는 사실을 손님 쪽이 기억해 두었다가 읽기 모델이 따라오기 전까지 "처리 중"으로 보여 준다. Vogels의 글은 한 프로세스가 값을 갱신한 뒤에는 늘 갱신된 값을 보고 옛 값은 보지 않는 성질을 **자기 쓰기 읽기 일관성**(read-your-writes consistency)이라고 부른다. 위 `order_page`는 적어도 그 손님에게만은 자기 주문이 사라져 보이지 않게 한다. 규칙으로 정리한다. 최종 일관성을 고르면 화면 설계도 함께 정한다. "없음"과 "아직 반영 안 됨"을 구분해 보여 주고, 같은 요청이 두 번 와도 주문이 두 번 생기지 않게 하는 멱등 키(→16장)를 둔다. 불일치 창을 얼마까지 견딜지는 품질 목표로 적는다([2장](/arch/ch02/)). 예를 들어 "주문 후 p95 2초 안에 '내 주문'에 보인다"처럼 적을 수 있다. 이 수치는 이 장이 세운 가정이다.

| 최종 일관성을 받아들이기 | 내용 |
|---|---|
| 얻는 것 | 맥락마다 따로 커밋하므로 한 맥락이 느리거나 멈춰도 주문 접수는 된다. 트랜잭션이 한 저장소 안에서 짧게 끝난다 |
| 포기하는 것 | 불일치 창 동안 화면이 옛 값을 보여 준다. 화면 문구, 새로 고침, 멱등 키 같은 일이 늘어난다 |
| 쓰지 않는 편이 나은 경우 | 잠깐이라도 틀리면 안 되는 규칙. 예를 들어 한 주문의 합계와 항목은 한 애그리거트 안에서 트랜잭션으로 맞춘다(12-3절) |

::quiz{id="ch12-i09"}

## 12-10. 결정 기록 실습

이 장의 결정은 ordering이 주문을 저장할 때 보낼 메시지를 같은 트랜잭션의 `outbox`에 적고, 릴레이가 보내게 한 것이다. [4장](/arch/ch04/)의 양식으로 적고, 4장의 `check_adr`로 검사한다. 4장 4-6절의 `parse_adr`와 `check_adr`를 한 함수로 줄여 옮겼다. 판정 규칙은 같다. 제목을 `과제용: …`으로 바꾼 판도 함께 넣어 본다.

```python
ADR_0010 = """
# ADR-0010: 주문 이벤트는 트랜잭셔널 아웃박스로 보낸다
## 상태
채택
## 맥락
ordering은 주문을 저장한 뒤 notification과 `catalog.sales`에 "주문됨"(`OrderPlaced`)을 알린다(ADR-0009). 데이터베이스는 하나지만 표마다 주인 맥락을 두고(ADR-0001, 9장 9-5절) 애그리거트 하나에 트랜잭션 하나만 쓴다(12-3절). 메시지 브로커는 데이터베이스와 다른 저장소라 주문과 한 트랜잭션에 묶이지 않는다.
저장 뒤 보내기 전에 죽으면 알려지지 않은 주문이 남고, 먼저 보내면 없는 주문을 알린다(12-4절). 목표는 커밋된 주문의 알림·집계 누락 0건이다(이 장의 가정). 개발자 3명(가정).
## 결정
ordering은 주문 애그리거트와 보낼 메시지를 한 트랜잭션으로 orders, order_lines, outbox 표에 쓴다.
릴레이는 outbox를 msg_id 순서로 폴링해 보내고 sent 표시를 한다. 소비자는 (생산자, msg_id)를 기록하는 멱등 소비자로 만든다.
효과가 자기 저장소에 쓰는 일이면 기록과 같은 트랜잭션에 둔다. 메일을 보내는 notification은 보낸 뒤 기록한다.
## 검토한 대안
(가) 저장 뒤 바로 보내기: 12-4절처럼 메시지를 잃는다. 기각.
(나) 트랜잭션 로그 테일링: sent 열과 폴링 부하가 없지만 도구를 따로 운영해야 한다. 메시지가 늘면 다시 검토.
(다) 재고를 이벤트 소싱으로: 이력은 남지만 조회에 CQRS가 필요해 지금은 과하다. 보류.
## 결과
좋아지는 것: 커밋된 주문의 메시지는 잃지 않는다. 실패한 주문은 메시지도 없다.
나빠지는 것: 릴레이와 outbox 청소가 늘고, 메시지가 폴링 주기만큼 늦다. 소비자가 멱등이 아니면 중복 집계가 생긴다. 알림은 보낸 뒤 기록하기 전에 죽으면 드물게 두 번 간다.
다시 볼 신호: 보내지 않은 outbox 행이 계속 쌓이거나, 폴링 부하가 데이터베이스 지연을 늘리면 로그 테일링을 다시 본다.
"""

REQUIRED = ["상태", "맥락", "결정", "검토한 대안", "결과"]
STATUSES = ("제안", "채택", "폐기", "대체")

def check_adr(text):                      # 4장 4-6절의 parse_adr와 check_adr를 한 함수로 합쳤다
    title, sec, current = "", {}, None
    for line in text.strip().splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            current = line[3:].strip()
            sec[current] = ""
        elif current is not None:
            sec[current] += line.strip()
    problems = [] if title.startswith("ADR-") else ["제목에 번호가 없다"]
    problems += [f"빈 항목: {name}" for name in REQUIRED if not sec.get(name)]
    status = sec.get("상태", "")
    word = (status.replace(":", " ").split() or [""])[0]
    if status and word not in STATUSES:
        problems.append(f"알 수 없는 상태: {status}")
    if word == "대체" and "ADR-" not in status:
        problems.append("대체한 기록의 번호가 없다")
    return problems

print(check_adr(ADR_0010), check_adr(ADR_0010.replace("ADR-0010: ", "과제용: ")))
```

```output
[] ['제목에 번호가 없다']
```

검토한 대안에 기각과 보류, "다시 검토"를 나눠 적었다. 로그 테일링은 버린 것이 아니라 메시지가 늘었을 때 다시 볼 대안이다. 결과의 "나빠지는 것"에 소비자의 멱등을 적은 것은, 이 결정이 11장의 결정(멱등 소비자)에 기대고 있음을 기록에 남기기 위해서다.

**과제.** "내 주문" 화면을 ordering의 표에서 바로 읽을지, 12-7절처럼 이벤트로 만든 읽기 모델에서 읽을지 정하는 ADR을 적는다. 모음에 넣지 않는 과제용이라 번호 없이 제목을 `과제용: …`으로 둔다. 맥락에는 화면에 필요한 데이터가 어느 맥락에 있는지와 Fowler의 경고를, 결과에는 불일치 창과 화면 문구(12-9절)를 적는다. 4장 `check_adr`로 확인하면 "제목에 번호가 없다" 하나만 나와야 한다.

::quiz{id="ch12-i10"}

## 12-11. 실습과 문제

[문제 노트북](/notebooks/arch/문제/ch12_데이터_아키텍처_소유권_아웃박스_CQRS.ipynb)을 열고 위에서부터 푼다. 다 푼 뒤에 [해설 노트북](/notebooks/arch/해설/ch12_데이터_아키텍처_소유권_아웃박스_CQRS.ipynb)과 비교한다.

| 번호 | 내용 | 관련 절 |
|---|---|---|
| 1 | 주문과 아웃박스 메시지를 한 트랜잭션으로 쓰기 | 12-3, 12-5 |
| 2 | 아웃박스 릴레이: 보내지 않은 행을 순서대로 보내고 표시하기 | 12-5 |
| 3 | 처리한 메시지 번호를 집계와 같은 트랜잭션에 기록하는 멱등 소비자 | 12-5 |
| 4 | 로그 위치부터 outbox 변경만 꺼내기 | 12-6 |
| 5 | 이벤트로 "내 주문" 읽기 모델 갱신하기(중복 이벤트 포함) | 12-7 |
| 6 | 재고 이벤트 재생과 스냅숏 | 12-8 |

## 12-12. 자주 나는 문제

| 증상 | 원인 | 해결 |
|---|---|---|
| 주문은 저장됐는데 배송 알림이 오지 않았다 | 저장과 메시지 보내기를 따로 했고(이중 쓰기) 그 사이에 죽었다 | 메시지를 같은 트랜잭션의 `outbox`에 적고 릴레이가 보낸다(12-4, 12-5절) |
| 아웃박스를 쓰는데 같은 주문이 판매량에 두 번 잡혔다 | 릴레이가 보낸 뒤 표시하기 전에 죽어 다시 보냈고, 소비자가 멱등이 아니다 | 소비자가 처리한 메시지 번호를 자기 작업과 같은 트랜잭션으로 기록한다(12-5절) |
| 주문을 롤백했는데 재고 예약이 남았다 | 두 저장소의 변경을 한 트랜잭션으로 묶을 수 있다고 믿었다 | 트랜잭션은 한 저장소 안에서만 통한다. 맥락을 넘는 변경은 메시지로 보내고, 되돌리기는 사가(→15장)로 다룬다(12-3절) |
| 다른 맥락이 열 이름을 바꿨더니 우리 조회가 깨졌다 | 남의 표를 SQL로 직접 읽었다 | 주인의 공개 함수로 읽거나, 이벤트로 만든 읽기 모델을 둔다(12-2, 12-7절) |
| 주문 직후 "내 주문"에 주문이 없다고 나와 손님이 다시 주문했다 | 읽기 모델의 불일치 창을 화면이 "없음"으로 보여 줬다 | 명령 쪽 응답을 기억해 "처리 중"으로 보여 주고, 멱등 키(→16장)를 둔다(12-9절) |
| 이벤트를 재생했더니 알림 메일이 또 나갔다 | 재생 중에도 바깥 시스템으로 가는 출구가 켜져 있었다 | 재생하는 동안 게이트웨이를 끈다(12-8절) |

## 12-13. 공식 문서와 참고 자료

- microservices.io, Pattern: Transactional outbox(문제, 조건, 해법, 중복 메시지와 멱등 소비자): <https://microservices.io/patterns/data/transactional-outbox.html>
- microservices.io, Pattern: Polling publisher: <https://microservices.io/patterns/data/polling-publisher.html>
- microservices.io, Pattern: Transaction log tailing: <https://microservices.io/patterns/data/transaction-log-tailing.html>
- microservices.io, Pattern: Database per service(세 가지 방법, 장단점): <https://microservices.io/patterns/data/database-per-service.html>
- microservices.io, Pattern: Shared database: <https://microservices.io/patterns/data/shared-database.html>
- microservices.io, Pattern: Idempotent Consumer: <https://microservices.io/patterns/communication-style/idempotent-consumer.html>
- microservices.io, Pattern: Command Query Responsibility Segregation (CQRS): <https://microservices.io/patterns/data/cqrs.html>
- microservices.io, Pattern: Event sourcing(이벤트 저장소, 장단점): <https://microservices.io/patterns/data/event-sourcing.html>
- Martin Fowler, "CQRS"(2011): <https://martinfowler.com/bliki/CQRS.html>
- Martin Fowler, "Event Sourcing"(2005, 다시 만들기, 시점 조회, 게이트웨이): <https://martinfowler.com/eaaDev/EventSourcing.html>
- Werner Vogels, "Eventually Consistent - Revisited"(2008, 최종 일관성, 불일치 창, 자기 쓰기 읽기 일관성): <https://www.allthingsdistributed.com/2008/12/eventually_consistent.html>
- Debezium FAQ(변경 데이터 캡처의 뜻, 최소 한 번 전달): <https://debezium.io/documentation/faq/>
- Python 3.12, `sqlite3`(`connect`의 `autocommit`, `":memory:"`, `IntegrityError`, `executemany`): <https://docs.python.org/3.12/library/sqlite3.html>
