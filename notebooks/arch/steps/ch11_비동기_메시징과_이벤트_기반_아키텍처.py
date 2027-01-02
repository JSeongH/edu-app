CELLS = [
    ("md", """# 11장 실습 · 발행-구독, 전달 보장, 멱등 소비자, 파티션, 죽은 편지 큐

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 브로커는 실제 제품이 아니라 `deque`로 만든 메모리 모형이다. 메시지는 책방 서비스의 주문 확정 이벤트 `OrderPlaced`를 쓴다. 표준 라이브러리만 쓴다."""),
    ("run", """import hashlib
from collections import deque

def raises(fn, exc):
    try:
        fn()
    except exc:
        return True
    return False

print('준비 완료')"""),
    ("md", """## 1. 구독마다 사본을 넣는 브로커

`Broker`를 완성한다.

- `subscribe(topic, name)`: 토픽에 구독 이름을 더하고, 그 구독의 빈 큐(`deque`)를 `self.queues[name]`에 만든다.
- `publish(topic, message)`: 그 토픽의 구독마다 큐에 메시지의 사본(`dict(message)`)을 하나씩 넣고, 넣은 구독 수를 돌려준다. 구독이 없는 토픽이면 0이다.

<details><summary>힌트</summary>

`self.subscriptions.setdefault(topic, []).append(name)`으로 구독을 적는다. 사본을 넣어야 한 구독이 메시지를 고쳐도 다른 구독의 메시지가 바뀌지 않는다.

</details>"""),
    ("todo", """class Broker:
    def __init__(self):
        self.subscriptions = {}   # 토픽 -> [구독 이름]
        self.queues = {}          # 구독 이름 -> deque

    def subscribe(self, topic, name):
        ...

    def publish(self, topic, message):
        return ...""", """class Broker:
    def __init__(self):
        self.subscriptions = {}   # 토픽 -> [구독 이름]
        self.queues = {}          # 구독 이름 -> deque

    def subscribe(self, topic, name):
        self.subscriptions.setdefault(topic, []).append(name)
        self.queues[name] = deque()

    def publish(self, topic, message):
        names = self.subscriptions.get(topic, [])
        for name in names:
            self.queues[name].append(dict(message))
        return len(names)"""),
    ("run", """b = Broker()
assert b.publish("OrderPlaced", {"order_id": "o0"}) == 0
b.subscribe("OrderPlaced", "notification")
assert b.publish("OrderPlaced", {"order_id": "o1"}) == 1
b.subscribe("OrderPlaced", "catalog.sales")
assert b.publish("OrderPlaced", {"order_id": "o2"}) == 2
assert [m["order_id"] for m in b.queues["notification"]] == ["o1", "o2"]
assert [m["order_id"] for m in b.queues["catalog.sales"]] == ["o2"]
b.queues["catalog.sales"][0]["order_id"] = "고침"
assert b.queues["notification"][1]["order_id"] == "o2"
print('통과')"""),
    ("sol", """판매 집계를 구독으로 더해도 발행하는 쪽 코드는 그대로다. 구독하기 전에 나간 o1은 catalog.sales가 받지 못한다. 사본을 넣었기 때문에 catalog.sales 쪽에서 메시지를 고쳐도 notification의 메시지는 바뀌지 않는다."""),
    ("md", """## 2. 받는 쪽이 하나가 아닌 명령 찾기

`kind`는 메시지 이름 → `"명령"` 또는 `"이벤트"`, `handlers`는 메시지 이름 → 받는 쪽 목록이다. 명령인데 받는 쪽이 정확히 하나가 아닌 메시지마다 `(이름, 받는 쪽 수)`를 `kind`의 순서대로 돌려주는 `bad_commands(kind, handlers)`를 만든다. `handlers`에 없는 이름은 받는 쪽 0곳으로 본다.

<details><summary>힌트</summary>

`n = len(handlers.get(name, []))`로 센다. 이벤트는 받는 쪽이 몇 곳이든 문제가 아니다.

</details>"""),
    ("todo", """def bad_commands(kind, handlers):
    return ...""", """def bad_commands(kind, handlers):
    out = []
    for name, k in kind.items():
        n = len(handlers.get(name, []))
        if k == "명령" and n != 1:
            out.append((name, n))
    return out"""),
    ("run", """KIND = {"ChargePayment": "명령", "ReserveStock": "명령", "ShipOrder": "명령",
        "OrderPlaced": "이벤트", "RefundPayment": "명령"}
HANDLERS = {"ChargePayment": ["payment"], "ReserveStock": [], "ShipOrder": ["ordering.shipping", "notification"],
            "OrderPlaced": ["notification", "catalog.sales"]}
assert bad_commands(KIND, HANDLERS) == [("ReserveStock", 0), ("ShipOrder", 2), ("RefundPayment", 0)]
assert bad_commands(KIND, dict(HANDLERS, OrderPlaced=[])) == bad_commands(KIND, HANDLERS)
assert bad_commands({"OrderPlaced": "이벤트"}, {}) == []
print('통과')"""),
    ("sol", """`RefundPayment`처럼 받는 쪽 목록에 아예 없는 명령도 0곳으로 잡아야 한다. 이벤트는 구독자를 모두 지워도 문제가 늘지 않는다. 아무도 듣지 않아도 되는 메시지이기 때문이다."""),
    ("md", """## 3. 확인 응답 시점에 따른 잃음과 중복

메시지 `1`부터 `n`까지를 차례로 처리한다. 처리 단계마다 번호(0부터)를 붙이고, 번호가 `crashes`에 들어 있는 단계에서 소비자가 두 일 사이에 죽는다. 죽은 소비자는 곧 살아나 큐의 맨 앞부터 이어 간다.

- `ack_first=True`: 먼저 큐에서 지우고(확인 응답) 나서 처리한다. 사이에서 죽으면 그 메시지는 처리되지 않는다.
- `ack_first=False`: 먼저 처리하고 나서 큐에서 지운다. 사이에서 죽으면 메시지가 큐에 남아 다시 처리된다.

처리한 메시지 목록(효과 기록)을 돌려주는 `consume(n, ack_first, crashes)`와, 그 기록에서 `(잃은 수, 중복 처리 수)`를 돌려주는 `lost_and_dup(n, effects)`를 만든다.

<details><summary>힌트</summary>

`while queue:` 안에서 `crash = step in crashes`를 먼저 정하고 `step += 1`. 잃은 수는 `n - len(set(effects))`, 중복 수는 `len(effects) - len(set(effects))`다.

</details>"""),
    ("todo", """def consume(n, ack_first, crashes):
    return ...

def lost_and_dup(n, effects):
    return ...""", """def consume(n, ack_first, crashes):
    queue, effects, step = deque(range(1, n + 1)), [], 0
    while queue:
        crash = step in crashes
        step += 1
        if ack_first:
            msg = queue.popleft()
            if not crash:
                effects.append(msg)
        else:
            effects.append(queue[0])
            if not crash:
                queue.popleft()
    return effects

def lost_and_dup(n, effects):
    return n - len(set(effects)), len(effects) - len(set(effects))"""),
    ("run", """assert consume(3, True, {1}) == [1, 3]
assert consume(3, False, {1}) == [1, 2, 2, 3]
assert consume(4, True, set()) == consume(4, False, set()) == [1, 2, 3, 4]
assert lost_and_dup(5, consume(5, True, {0, 2})) == (2, 0)
assert lost_and_dup(5, consume(5, False, {0, 2})) == (0, 2)
assert consume(2, False, {0, 1}) == [1, 1, 1, 2]
print('통과')"""),
    ("sol", """확인 응답을 먼저 보내면(최대 한 번) 죽은 만큼 잃고 중복은 없다. 처리를 먼저 하면(최소 한 번) 잃지 않는 대신 죽은 만큼 다시 처리된다. 같은 메시지에서 두 번 잇달아 죽으면 세 번 처리될 수도 있다(마지막 점검)."""),
    ("md", """## 4. 메시지 id를 기록하는 멱등 소비자

`IdempotentConsumer(handle)`을 완성한다. 호출되면 메시지의 `"id"`가 처음 보는 것일 때만 `handle(msg)`를 부르고, 그 뒤에 id를 `self.seen`에 적는다. 이미 본 id면 `handle`을 부르지 않고 `self.skipped`를 1 늘린다.

<details><summary>힌트</summary>

`if msg["id"] in self.seen:`으로 먼저 거른다. 11-6절처럼 `handle` 뒤에 `seen.add`를 하면, `handle`이 예외를 낸 메시지는 id가 남지 않아 다음 전달 때 다시 처리된다.

</details>"""),
    ("todo", """class IdempotentConsumer:
    def __init__(self, handle):
        self.handle = handle
        self.seen = set()
        self.skipped = 0

    def __call__(self, msg):
        ...""", """class IdempotentConsumer:
    def __init__(self, handle):
        self.handle = handle
        self.seen = set()
        self.skipped = 0

    def __call__(self, msg):
        if msg["id"] in self.seen:
            self.skipped += 1
            return
        self.handle(msg)
        self.seen.add(msg["id"])"""),
    ("run", """sold = {"b1": 0, "b2": 0}
def count_sale(msg):
    sold[msg["book"]] += msg["qty"]

c = IdempotentConsumer(count_sale)
deliveries = [{"id": "m1", "book": "b1", "qty": 2}, {"id": "m1", "book": "b1", "qty": 2},
              {"id": "m2", "book": "b2", "qty": 1}, {"id": "m1", "book": "b1", "qty": 2}]
for m in deliveries:
    c(m)
assert sold == {"b1": 2, "b2": 1} and c.skipped == 2 and c.seen == {"m1", "m2"}

def flaky(msg):
    raise RuntimeError("메일 서비스 멈춤")
f = IdempotentConsumer(flaky)
assert raises(lambda: f({"id": "m9"}), RuntimeError) and "m9" not in f.seen
print('통과')"""),
    ("sol", """중복 전달이 둘 있었지만 판매량은 한 번씩만 더해졌다. 처리에 실패한 메시지는 id를 남기지 않아야 재전달 때 다시 처리할 수 있다. 거꾸로 처리한 뒤 id를 적기 전에 죽으면 또 센다. 효과가 자기 저장소에 쓰는 일이면 처리 효과와 id 기록을 한 트랜잭션으로 묶을 수 있고, 그 코드는 12장에서 본다. 메일 발송처럼 바깥으로 나가는 효과는 이 빈틈이 드물게 남는다."""),
    ("md", """## 5. 주문 id로 파티션 고르기

- `partition_of(key, n)`: `hashlib.sha256(key.encode()).digest()[0] % n`을 돌려준다. 실행마다 값이 달라질 수 있는 `hash()`는 쓰지 않는다.
- `split(events, n)`: `(주문 id, 단계)` 목록을 도착 순서대로 보며, 주문 id의 파티션 번호 → 그 파티션에 들어간 `(주문 id, 단계)` 목록 딕셔너리를 돌려준다. 파티션 번호 0부터 `n - 1`까지 키가 모두 있어야 한다(빈 목록 포함).

<details><summary>힌트</summary>

`{p: [] for p in range(n)}`에서 시작해 메시지마다 `partition_of(oid, n)` 칸에 붙인다.

</details>"""),
    ("todo", """def partition_of(key, n):
    return ...

def split(events, n):
    return ...""", """def partition_of(key, n):
    return hashlib.sha256(key.encode()).digest()[0] % n

def split(events, n):
    parts = {p: [] for p in range(n)}
    for oid, step in events:
        parts[partition_of(oid, n)].append((oid, step))
    return parts"""),
    ("run", """assert [partition_of(o, 2) for o in ("o1", "o2", "o3")] == [1, 0, 0]
STEPS = ["OrderPlaced", "OrderShipped", "OrderDelivered"]
EVENTS = [(oid, step) for step in STEPS for oid in ("o1", "o2", "o3")]
parts = split(EVENTS, 2)
assert sorted(parts) == [0, 1] and sum(len(v) for v in parts.values()) == 9
for p, msgs in parts.items():
    for oid in {o for o, _ in msgs}:
        assert [s for o, s in msgs if o == oid] == STEPS
assert all(partition_of(o, 4) == partition_of(o, 4) for o in ("o1", "o2"))
assert sorted(split([], 3)) == [0, 1, 2]
print('통과')"""),
    ("sol", """한 주문의 메시지는 모두 한 파티션에 들어가고, 그 안에서는 도착 순서가 그대로다. 그래서 파티션 하나를 작업자 하나가 차례로 처리하면 한 주문의 순서가 지켜진다. 주문 셋 가운데 둘이 파티션 0에 몰린 것도 보인다. 키의 값이 몇 개에 몰리면 일이 고르게 나뉘지 않는다."""),
    ("md", """## 6. 길이 제한이 있는 큐와 거절

`offer(queue, msg, limit)`는 큐 길이가 `limit` 이상이면 메시지를 넣지 않고 `False`를, 아니면 넣고 `True`를 돌려준다. 메시지 목록을 차례로 `offer`하고 `(큐에 들어간 목록, 거절된 목록)`을 돌려주는 `send_all(messages, limit)`도 만든다.

<details><summary>힌트</summary>

`deque(maxlen=…)`를 쓰면 안 된다. 가득 차면 오래된 메시지를 말없이 버리기 때문이다. 길이를 직접 비교한다.

</details>"""),
    ("todo", """def offer(queue, msg, limit):
    return ...

def send_all(messages, limit):
    return ...""", """def offer(queue, msg, limit):
    if len(queue) >= limit:
        return False
    queue.append(msg)
    return True

def send_all(messages, limit):
    q, rejected = deque(), []
    for m in messages:
        if not offer(q, m, limit):
            rejected.append(m)
    return list(q), rejected"""),
    ("run", """q = deque(["a"])
assert offer(q, "b", 2) is True and offer(q, "c", 2) is False and list(q) == ["a", "b"]
assert send_all([f"m{i}" for i in range(1, 6)], 3) == (["m1", "m2", "m3"], ["m4", "m5"])
assert send_all(["m1"], 0) == ([], ["m1"])
silent = deque(maxlen=3)
for i in range(1, 6):
    silent.append(f"m{i}")
assert list(silent) == ["m3", "m4", "m5"]
print('통과')"""),
    ("sol", """`offer`는 넘친 메시지를 보내는 쪽이 알게 한다. 같은 다섯 건을 `maxlen=3`인 `deque`에 넣으면 m1과 m2가 아무 신호 없이 사라진다. 거절된 메시지는 보내는 쪽이 늦추거나 죽은 편지 큐로 보내는 식으로 다뤄야 한다."""),
    ("md", """## 7. 시도 한도와 죽은 편지 큐

`consume_with_dlq(messages, handle, max_attempts)`를 만든다. 큐에서 `(메시지, 시도 번호)`를 꺼내 `handle(msg)`를 부른다.

- 성공하면 기록에 `"{id} 성공"`을 적는다.
- 예외가 나고 시도 번호가 `max_attempts` 이상이면 `(id, 예외 이름, 시도 번호)`를 죽은 편지 목록에 넣고 `"{id} 격리"`를 적는다.
- 그렇지 않으면 같은 메시지를 시도 번호 + 1로 큐 맨 앞에 다시 넣고 `"{id} 실패"`를 적는다.

`(기록, 죽은 편지 목록)`을 돌려준다.

<details><summary>힌트</summary>

처음 큐는 `deque((m, 1) for m in messages)`다. 예외 이름은 `type(e).__name__`으로 얻는다. 맨 앞에 다시 넣는 것은 `appendleft`다.

</details>"""),
    ("todo", """def consume_with_dlq(messages, handle, max_attempts):
    return ...""", """def consume_with_dlq(messages, handle, max_attempts):
    queue = deque((m, 1) for m in messages)
    dead, log = [], []
    while queue:
        msg, attempt = queue.popleft()
        try:
            handle(msg)
            log.append(f"{msg['id']} 성공")
        except Exception as e:
            if attempt >= max_attempts:
                dead.append((msg["id"], type(e).__name__, attempt))
                log.append(f"{msg['id']} 격리")
            else:
                queue.appendleft((msg, attempt + 1))
                log.append(f"{msg['id']} 실패")
    return log, dead"""),
    ("run", """def send_notice(msg):
    return f"{msg['user']}님, 주문이 접수되었습니다"

msgs = [{"id": "m1", "user": "kim"}, {"id": "m2"}, {"id": "m3", "user": "lee"}]
log, dead = consume_with_dlq(msgs, send_notice, 3)
assert log == ["m1 성공", "m2 실패", "m2 실패", "m2 격리", "m3 성공"]
assert dead == [("m2", "KeyError", 3)]
log1, dead1 = consume_with_dlq(msgs, send_notice, 1)
assert log1 == ["m1 성공", "m2 격리", "m3 성공"] and dead1 == [("m2", "KeyError", 1)]
assert consume_with_dlq([], send_notice, 3) == ([], [])
print('통과')"""),
    ("sol", """한도가 있으면 독 메시지 m2가 뒤의 m3을 영원히 막지 못한다. 죽은 편지 큐는 아무도 처리하지 않으므로 사람에게 알리고, 원인을 고친 뒤 다시 넣는다. 한도를 1로 두면 잠깐의 실패도 바로 격리되니, 한도는 실패의 종류를 보고 정한다."""),
]
