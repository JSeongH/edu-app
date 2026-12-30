CELLS = [
    ("md", """# 21장 실습 · 인덱스, 트랜잭션, 로그 기반 복구

B-트리 탐색과 높이 계산으로 시작해 송금 트랜잭션을 만들고, 마지막에 로그로 복구하는 작은 키-값 저장소를 완성한다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. Python 3.12 표준 라이브러리만 쓴다."""),
    ("run", """import sqlite3
from bisect import bisect_left

def leaf(*keys):
    return (list(keys), [])

tree = ([9, 18], [
    ([3, 6], [leaf(1, 2), leaf(4, 5), leaf(7, 8)]),
    ([12, 15], [leaf(10, 11), leaf(13, 14), leaf(16, 17)]),
    ([21, 24, 27], [leaf(19, 20), leaf(22, 23), leaf(25, 26), leaf(28, 29, 30)]),
])
print(sqlite3.sqlite_version)"""),
    ("md", """## 1. B-트리에서 찾기

노드는 `(키 목록, 자식 목록)`이고 잎은 자식 목록이 비어 있다. `search(node, key)`는 `(찾았는지, 읽은 노드 수)`를 돌려준다.

<details><summary>힌트</summary>

`i = bisect_left(keys, key)`로 위치를 구한다. `keys[i] == key`이면 찾은 것이고, 아니면 `children[i]`로 내려간다. 잎이면 거기서 멈춘다.

</details>"""),
    ("todo", """def search(node, key):
    ...""", """def search(node, key):
    keys, children = node
    i = bisect_left(keys, key)
    if i < len(keys) and keys[i] == key:
        return True, 1
    if not children:
        return False, 1
    found, n = search(children[i], key)
    return found, n + 1"""),
    ("run", """assert search(tree, 14) == (True, 3)
assert search(tree, 18) == (True, 1)
assert search(tree, 31) == (False, 3) and search(tree, 0) == (False, 3)
assert all(search(tree, k)[0] for k in range(1, 31))
print('통과')"""),
    ("sol", """뿌리에서 잎까지 한 길만 따라가므로 읽는 노드 수는 높이 3을 넘지 않는다. 뿌리에 있는 18은 1개로 끝난다."""),
    ("md", """## 2. 필요한 높이

자식이 최대 `fanout`개인 B-트리에서 높이 h의 트리는 키를 최대 `fanout**h - 1`개 담는다. 키 `n`개를 담는 최소 높이를 돌려준다. `n`이 0이면 0이다.

<details><summary>힌트</summary>

h를 1씩 늘리며 담을 수 있는 키 수가 n 이상이 될 때까지 반복한다.

</details>"""),
    ("todo", """def min_height(n, fanout):
    ...""", """def min_height(n, fanout):
    h = 0
    while fanout ** h - 1 < n:
        h += 1
    return h"""),
    ("run", """assert min_height(0, 4) == 0 and min_height(30, 4) == 3 and min_height(1_000_000, 2) == 20
assert min_height(999_999, 100) == 3 and min_height(1_000_000, 100) == 4
print('통과')"""),
    ("sol", """`100**3 - 1`이 999,999라서 키 100만 개는 높이 4가 필요하다. 경계값을 꼭 확인한다."""),
    ("md", """## 3. SCAN을 SEARCH로 바꾸기

아래 질의는 지금 전체 테이블 스캔이다. 이 질의가 인덱스로 찾게 하는 `CREATE INDEX` 문장을 `INDEX_SQL`에 쓴다. 인덱스 이름은 `idx_score`로 한다.

<details><summary>힌트</summary>

`WHERE`에 쓰인 열에 인덱스를 만든다. 계획에는 `SEARCH`와 `USING INDEX`가 보여야 한다(커버링 인덱스면 `USING COVERING INDEX`).

</details>"""),
    ("run", """db = sqlite3.connect(":memory:", autocommit=True)
db.execute("CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT, score INTEGER)")
db.executemany("INSERT INTO students VALUES (?, ?, ?)", [(i, f"학생{i}", i % 101) for i in range(1, 5001)])
QUERY = "SELECT name FROM students WHERE score = 77"
def plan_text(sql):
    return " / ".join(row[-1] for row in db.execute("EXPLAIN QUERY PLAN " + sql))
print(plan_text(QUERY))"""),
    ("todo", """INDEX_SQL = ...""", """INDEX_SQL = "CREATE INDEX idx_score ON students(score)\""""),
    ("run", """db.execute(INDEX_SQL)
p = plan_text(QUERY)
print(p)
assert p.startswith("SEARCH") and "idx_score" in p
assert db.execute(QUERY + " ORDER BY name").fetchall()[:2] == [('학생1087',), ('학생1188',)]
print('통과')"""),
    ("sol", """`score`에 인덱스를 만들면 계획이 `SEARCH students USING INDEX idx_score (score=?)`처럼 바뀐다. 계획 문장의 모양은 SQLite 판마다 다를 수 있지만 SCAN과 SEARCH의 구별은 같다."""),
    ("md", """## 4. 송금 트랜잭션

`send(con, src, dst, amount)`를 완성한다. `BEGIN`으로 시작해 dst에 더하고 src에서 뺀다. 도중에 `sqlite3.Error`가 나면 `ROLLBACK`하고 예외를 다시 던진다. 성공하면 `COMMIT`한다.

<details><summary>힌트</summary>

제약 위반은 그 문장만 취소하고 트랜잭션을 열어 둔다. 그래서 `except`에서 직접 `ROLLBACK`해야 한다.

</details>"""),
    ("run", """def make_bank():
    con = sqlite3.connect(":memory:", autocommit=True)
    con.execute("CREATE TABLE accounts (name TEXT PRIMARY KEY, balance INTEGER NOT NULL CHECK (balance >= 0))")
    con.executemany("INSERT INTO accounts VALUES (?, ?)", [("A", 20), ("B", 50)])
    return con

def balances(con):
    return con.execute("SELECT name, balance FROM accounts ORDER BY name").fetchall()"""),
    ("todo", """def send(con, src, dst, amount):
    ...""", """def send(con, src, dst, amount):
    con.execute("BEGIN")
    try:
        con.execute("UPDATE accounts SET balance = balance + ? WHERE name = ?", (amount, dst))
        con.execute("UPDATE accounts SET balance = balance - ? WHERE name = ?", (amount, src))
    except sqlite3.Error:
        con.execute("ROLLBACK")
        raise
    con.execute("COMMIT")"""),
    ("run", """bank = make_bank()
try:
    send(bank, "A", "B", 30)
    raise AssertionError("잔액이 모자란 송금이 성공했다")
except sqlite3.IntegrityError:
    pass
assert balances(bank) == [('A', 20), ('B', 50)] and not bank.in_transaction
send(bank, "A", "B", 15)
assert balances(bank) == [('A', 5), ('B', 65)]
print('통과')"""),
    ("sol", """실패한 송금은 B에 더한 30까지 되돌아가고 트랜잭션도 닫힌다. 예외를 다시 던졌으므로 호출한 쪽이 실패를 안다."""),
    ("md", """## 5. 잃어버린 갱신

`run(schedule, add, start)`는 `(트랜잭션 이름, "read" 또는 "write")`의 순서대로 실행한다. read는 공유 값을 그 트랜잭션의 지역 변수로 읽고, write는 지역 변수에 `add[이름]`을 더해 공유 값에 쓴다. 최종 공유 값을 돌려준다.

<details><summary>힌트</summary>

지역 변수는 트랜잭션 이름을 키로 하는 딕셔너리에 둔다.

</details>"""),
    ("todo", """def run(schedule, add, start):
    ...""", """def run(schedule, add, start):
    value, local = start, {}
    for t, op in schedule:
        if op == "read":
            local[t] = value
        else:
            value = local[t] + add[t]
    return value"""),
    ("run", """add = {"T1": 10, "T2": 20}
serial = [("T1", "read"), ("T1", "write"), ("T2", "read"), ("T2", "write")]
mixed = [("T2", "read"), ("T1", "read"), ("T2", "write"), ("T1", "write")]
assert run(serial, add, 100) == 130 and run(mixed, add, 100) == 110
assert run([("T1", "read"), ("T2", "read"), ("T1", "write"), ("T2", "write")], add, 0) == 20
print('통과')"""),
    ("sol", """둘이 같은 값을 읽고 나중에 쓴 쪽이 앞의 쓰기를 덮는다. 결과가 어느 직렬 순서(130)와도 같지 않으므로 직렬 가능하지 않다."""),
    ("md", """## 6. 로그로 복구하기

로그는 `("BEGIN", t)`, `("SET", t, 키, 값)`, `("COMMIT", t)` 레코드의 리스트다. `recover(log, start)`는 `start` 딕셔너리를 복사하고, 커밋 레코드가 있는 트랜잭션의 SET만 로그 순서대로 적용한 새 딕셔너리를 돌려준다. `start`는 바꾸지 않는다.

<details><summary>힌트</summary>

먼저 커밋된 트랜잭션 번호의 집합을 만들고, 둘째 훑기에서 적용한다.

</details>"""),
    ("todo", """def recover(log, start):
    ...""", """def recover(log, start):
    committed = {rec[1] for rec in log if rec[0] == "COMMIT"}
    state = dict(start)
    for rec in log:
        if rec[0] == "SET" and rec[1] in committed:
            state[rec[2]] = rec[3]
    return state"""),
    ("run", """LOG = [("BEGIN", 1), ("SET", 1, "A", 70), ("SET", 1, "B", 80), ("COMMIT", 1),
       ("BEGIN", 2), ("SET", 2, "A", 40), ("SET", 2, "C", 30)]
START = {"A": 100, "B": 50}
results = [recover(LOG[:k], START) for k in range(len(LOG) + 1)]
assert results[3] == START and results[4] == {"A": 70, "B": 80} and results[7] == {"A": 70, "B": 80}
assert START == {"A": 100, "B": 50}
assert all(r in (START, {"A": 70, "B": 80}) for r in results)
print('통과')"""),
    ("sol", """어느 지점에서 끊겨도 결과는 T1 전 또는 T1 후 둘 중 하나다. 커밋 레코드가 없는 T2는 반영되지 않는다."""),
    ("md", """## 7. 로그 기반 키-값 저장소

`Store`는 `log`(디스크에 쓴 로그라고 가정)와 `data`(메모리 상태)를 가진다. `begin()`은 새 트랜잭션 번호를 돌려주고 BEGIN 레코드를 쓴다. `set(t, key, value)`는 SET 레코드만 쓴다. `commit(t)`는 COMMIT 레코드를 쓴 **뒤에** 그 트랜잭션의 변경을 `data`에 반영한다. `crash(k)`는 로그의 앞 k개만 남기고 `data`를 `recover`로 다시 만든다.

<details><summary>힌트</summary>

트랜잭션 번호는 1부터 센다. 커밋할 때는 로그에서 그 번호의 SET만 골라 적용한다. `crash`에서는 시작 상태 `self.start`에서 복구한다.

</details>"""),
    ("todo", """class Store:
    def __init__(self, start):
        self.start, self.log, self.data, self.next = dict(start), [], dict(start), 1

    def begin(self):
        ...

    def set(self, t, key, value):
        ...

    def commit(self, t):
        ...

    def crash(self, k):
        ...""", """class Store:
    def __init__(self, start):
        self.start, self.log, self.data, self.next = dict(start), [], dict(start), 1

    def begin(self):
        t, self.next = self.next, self.next + 1
        self.log.append(("BEGIN", t))
        return t

    def set(self, t, key, value):
        self.log.append(("SET", t, key, value))

    def commit(self, t):
        self.log.append(("COMMIT", t))
        for rec in self.log:
            if rec[0] == "SET" and rec[1] == t:
                self.data[rec[2]] = rec[3]

    def crash(self, k):
        self.log = self.log[:k]
        self.data = recover(self.log, self.start)"""),
    ("run", """s = Store({"A": 100, "B": 50})
t1 = s.begin(); s.set(t1, "A", 70); s.set(t1, "B", 80)
assert s.data == {"A": 100, "B": 50}
s.commit(t1)
t2 = s.begin(); s.set(t2, "A", 40)
assert (t1, t2) == (1, 2) and s.data == {"A": 70, "B": 80} and len(s.log) == 6
s.crash(6)
assert s.data == {"A": 70, "B": 80}
s.crash(3)
assert s.data == {"A": 100, "B": 50} and s.log == [("BEGIN", 1), ("SET", 1, "A", 70), ("SET", 1, "B", 80)]
print('통과')"""),
    ("sol", """커밋 전에는 `data`가 바뀌지 않고, 커밋 레코드를 로그에 쓴 뒤에야 반영된다. 이 순서가 로그 선행 기록이다. 커밋 레코드가 잘려 나간 `crash(3)`에서는 T1이 없던 일이 된다."""),
]
