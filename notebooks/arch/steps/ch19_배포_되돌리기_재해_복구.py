CELLS = [
    ("md", """# 19장 실습 · 배포, 되돌리기, 재해 복구

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 난수는 시드를 준 `random.Random(seed).random()`만 쓰고, 파일은 임시 폴더 안에서만 만든다. 표준 라이브러리만 쓴다."""),
    ("run", """import hashlib
import math
import random
import sqlite3
import tempfile
from pathlib import Path
print('준비 완료')"""),
    ("md", """## 1. 배포 방식의 중단·용량 부족·판 섞임 시간

`measure(phases, n)`을 완성한다. `phases`는 `(초, 요청 받는 옛 판 대수, 새 판 대수)`의 목록이고, `n`은 평소 인스턴스 수다. `(중단 초, 용량 부족 초, 두 판이 함께 받은 초)`를 돌려준다(19-3절).

- 요청 받는 대수가 0이면 중단이다. 이 단계는 용량 부족과 판 섞임에 세지 않는다.
- 요청 받는 대수가 `n`보다 작으면 용량 부족이다.
- 옛 판과 새 판이 모두 1대 이상이면 두 판이 함께 받는다.

<details><summary>힌트</summary>

`serving = old + new`를 먼저 구하고, `serving == 0`이면 `down += sec` 뒤 `continue`.

</details>"""),
    ("todo", """def measure(phases, n):
    return ...""", """def measure(phases, n):
    down = short = mixed = 0
    for sec, old, new in phases:
        serving = old + new
        if serving == 0:
            down += sec
            continue
        if serving < n:
            short += sec
        if old and new:
            mixed += sec
    return down, short, mixed"""),
    ("run", """assert measure([(30, 0, 0)], 2) == (30, 0, 0)
assert measure([(30, 1, 0), (10, 1, 1), (30, 0, 1)], 2) == (0, 60, 10)
assert measure([(30, 2, 0), (10, 1, 1), (30, 1, 1)], 2) == (0, 0, 40)
assert measure([(30, 2, 0), (10, 2, 1), (30, 1, 1), (10, 1, 2), (30, 0, 2)], 3) == (0, 90, 50)
print('통과')"""),
    ("sol", """같은 인스턴스 2대라도 방식마다 잃는 것이 다르다. 한 대를 더 띄우면 용량 부족은 사라지지만 두 판이 함께 도는 시간이 늘어, 표 변경을 19-6절처럼 나눠야 한다."""),
    ("md", """## 2. 카나리 단계 판정과 가장 작은 의미 있는 비율

- `min_pct(min_n, window)`: 단계 동안 전체 요청이 `window`건일 때, 카나리 요청이 `min_n`건 이상 되는 가장 작은 비율(%)을 소수 첫째 자리로 반올림해 돌려준다.
- `judge(cn, ce, tn, te, min_n=300, margin=0.01)`: 카나리 `cn`건 중 오류 `ce`, 대조군 `tn`건 중 오류 `te`로 `"표본 부족"`, `"되돌리기"`, `"다음 단계"` 가운데 하나를 돌려준다(19-4절의 규칙).

<details><summary>힌트</summary>

`round(min_n / window * 100, 1)`. 판정은 `cn < min_n`부터 본다. 그다음 `ce / cn > te / tn + margin`이면 되돌린다.

</details>"""),
    ("todo", """def min_pct(min_n, window):
    return ...

def judge(cn, ce, tn, te, min_n=300, margin=0.01):
    return ...""", """def min_pct(min_n, window):
    return round(min_n / window * 100, 1)

def judge(cn, ce, tn, te, min_n=300, margin=0.01):
    if cn < min_n:
        return "표본 부족"
    if ce / cn > te / tn + margin:
        return "되돌리기"
    return "다음 단계\""""),
    ("run", """assert min_pct(300, 1396) == 21.5
assert min_pct(350, 2800) == 12.5
assert judge(11, 0, 1385, 3) == "표본 부족"
assert judge(341, 8, 1055, 0) == "되돌리기"
assert judge(698, 3, 698, 3) == "다음 단계"
assert judge(400, 6, 1000, 5) == "다음 단계"      # 1.5%는 0.5% + 1%p를 넘지 않는다
assert judge(400, 7, 1000, 5) == "되돌리기"
print('통과')"""),
    ("sol", """1% 단계의 11건에서는 오류가 0건이어도 아무것도 판정하지 못한다. 요청이 적은 서비스는 단계를 길게 잡거나, 판정할 수 있는 비율부터 시작한다."""),
    ("md", """## 3. 사용자 칸으로 비율을 정하는 기능 플래그와 만료 검사

- `bucket(flag, user)`: `hashlib.sha256(f"{flag}:{user}".encode()).hexdigest()`를 16진 정수로 바꿔 100으로 나눈 나머지.
- `is_on(flags, flag, user)`: `flags[flag]`는 `(종류, 비율, 만료일)`이다. 칸이 비율보다 작으면 `True`.
- `expired(flags, today)`: 종류가 `"출시"`이고 만료일이 `today`보다 앞선 플래그 이름 목록(정의된 순서). 날짜는 `"YYYY-MM-DD"` 문자열이라 문자열 비교로 앞뒤를 가릴 수 있다.

<details><summary>힌트</summary>

`int(digest, 16) % 100`. 운영 플래그는 만료일이 `None`이라 비교 전에 종류를 먼저 본다.

</details>"""),
    ("todo", """def bucket(flag, user):
    return ...

def is_on(flags, flag, user):
    return ...

def expired(flags, today):
    return ...""", """def bucket(flag, user):
    return int(hashlib.sha256(f"{flag}:{user}".encode()).hexdigest(), 16) % 100

def is_on(flags, flag, user):
    return bucket(flag, user) < flags[flag][1]

def expired(flags, today):
    return [name for name, (kind, _, until) in flags.items() if kind == "출시" and until < today]"""),
    ("run", """FLAGS = {"new_checkout": ("출시", 10, "2027-01-15"),
         "gift_wrap": ("출시", 100, "2026-12-20"),
         "recommendations": ("운영", 100, None)}
USERS = [f"u{i:02d}" for i in range(1, 21)]
assert [u for u in USERS if is_on(FLAGS, "new_checkout", u)] == ["u04", "u05", "u07"]
wider = dict(FLAGS, new_checkout=("출시", 30, "2027-01-15"))
on10 = {u for u in USERS if is_on(FLAGS, "new_checkout", u)}
on30 = {u for u in USERS if is_on(wider, "new_checkout", u)}
assert on10 <= on30 and len(on30) == 9
assert all(is_on(FLAGS, "recommendations", u) for u in USERS)
assert expired(FLAGS, "2027-01-03") == ["gift_wrap"]
assert expired(FLAGS, "2027-02-01") == ["new_checkout", "gift_wrap"]
print('통과')"""),
    ("sol", """칸이 사용자마다 고정이라 비율을 올려도 켜진 사용자가 꺼지지 않는다. 만료 검사는 시험 모음에 넣어, 치울 날이 지난 출시 플래그가 있으면 시험이 실패하게 한다(시한 폭탄)."""),
    ("md", """## 4. 표 모양으로 돌 수 있는 판 찾기

19-6절의 판 넷을 `VERSIONS`로 준다. `runnable(cols, fresh)`를 완성한다. `cols`는 지금 표에 있는 열 목록, `fresh`는 그 가운데 모든 행이 바른 재고를 담은 열의 집합이다. 어떤 판이 읽고 쓰는 열이 모두 `cols`에 있고, 읽는 열이 `fresh`에 있으면 그 판은 돌 수 있다. 돌 수 있는 판 이름을 `VERSIONS`의 순서로 돌려준다.

<details><summary>힌트</summary>

`read in fresh and all(c in cols for c in (read, *writes))`.

</details>"""),
    ("run", """VERSIONS = {
    "v1": ("qty", ("qty",)),
    "v2": ("qty", ("qty", "on_hand")),
    "v3": ("on_hand", ("qty", "on_hand")),
    "v4": ("on_hand", ("on_hand",)),
}
print('준비 완료')"""),
    ("todo", """def runnable(cols, fresh):
    return ...""", """def runnable(cols, fresh):
    return [v for v, (read, writes) in VERSIONS.items()
            if read in fresh and all(c in cols for c in (read, *writes))]"""),
    ("run", """assert runnable(["qty"], {"qty"}) == ["v1"]
assert runnable(["qty", "on_hand"], {"qty"}) == ["v1", "v2"]                  # 확장 직후, 채워 넣기 전
assert runnable(["qty", "on_hand"], {"qty", "on_hand"}) == ["v1", "v2", "v3", "v4"]
assert runnable(["qty", "on_hand"], {"on_hand"}) == ["v3", "v4"]               # v4가 돈 뒤
assert runnable(["on_hand"], {"on_hand"}) == ["v4"]                             # 축소 뒤
print('통과')"""),
    ("sol", """되돌릴 수 있는 범위는 확장과 채워 넣기로 넓어지고, v4 배포와 옛 열 지우기로 좁아진다. 그래서 축소 단계는 새 판을 충분히 지켜본 뒤에 한다."""),
    ("md", """## 5. 백업 주기로 최악 손실 주문 수 계산

`orders_lost(minutes, per_day=1000, peak_share=0.2)`를 완성한다. 하루 주문 `per_day`건 가운데 `peak_share`가 피크 1시간에, 나머지는 남은 23시간(1,380분)에 고르게 들어온다. 피크 1시간을 포함하는 가장 나쁜 `minutes`분 구간의 주문 수를 올림해 돌려준다(19-7절). 구간이 하루보다 길어도 하루치를 넘지 않는다.

<details><summary>힌트</summary>

60분 이하면 `minutes × 피크 주문 ÷ 60`. 넘으면 피크 주문에 `min(minutes − 60, 1380) × 나머지 ÷ 1380`을 더한다. 마지막에 `math.ceil`.

</details>"""),
    ("todo", """def orders_lost(minutes, per_day=1000, peak_share=0.2):
    return ...""", """def orders_lost(minutes, per_day=1000, peak_share=0.2):
    peak, rest = per_day * peak_share, per_day * (1 - peak_share)
    if minutes <= 60:
        return math.ceil(minutes * peak / 60)
    return math.ceil(peak + min(minutes - 60, 1380) * rest / 1380)"""),
    ("run", """assert orders_lost(60) == 200 and orders_lost(6) == 20 and orders_lost(30) == 100
assert orders_lost(1440) == 1000 and orders_lost(3000) == 1000
assert orders_lost(120) == 235                       # 200 + 60 × 800 / 1380 = 234.78...
assert orders_lost(60, per_day=10_000) == 2000
print('통과')"""),
    ("sol", """하루 주문이 10배가 되면 같은 백업 주기에서 잃는 주문도 10배다. RPO를 시간으로 정해도 잃는 양은 업무 규모에 따라 달라지므로, 19-9절 과제처럼 규모가 바뀌면 다시 계산한다."""),
    ("md", """## 6. 백업, 복원, 점검을 한 번에 하는 복원 시험

`restore_test(live, folder)`를 완성한다. `live`는 연결된 SQLite 데이터베이스이고, `folder`는 임시 폴더의 `Path`다.

1. `live.backup(...)`으로 `folder / "backup.db"`에 백업한다.
2. 그 백업을 `folder / "restored.db"`로 다시 백업해 복원한다.
3. 복원한 파일에서 `PRAGMA integrity_check`의 결과와 `orders` 표의 `order_id` 목록(이름 순)을 구해 `(결과, 목록)`을 돌려준다.

열었던 연결은 모두 닫는다.

<details><summary>힌트</summary>

`dest = sqlite3.connect(path)`, `src.backup(dest)`, `dest.close()`를 두 번 한다. 점검할 때 연 연결도 닫는다.

</details>"""),
    ("todo", """def restore_test(live, folder):
    return ...""", """def restore_test(live, folder):
    backup_path, restored_path = folder / "backup.db", folder / "restored.db"
    dest = sqlite3.connect(backup_path)
    live.backup(dest)
    dest.close()
    src, dest = sqlite3.connect(backup_path), sqlite3.connect(restored_path)
    src.backup(dest)
    src.close()
    check = dest.execute("PRAGMA integrity_check").fetchone()[0]
    ids = [r[0] for r in dest.execute("SELECT order_id FROM orders ORDER BY order_id")]
    dest.close()
    return check, ids"""),
    ("run", """with tempfile.TemporaryDirectory() as tmp:
    live = sqlite3.connect(Path(tmp, "live.db"), autocommit=True)
    live.execute("CREATE TABLE orders (order_id TEXT PRIMARY KEY)")
    live.executemany("INSERT INTO orders VALUES (?)", [("o2",), ("o1",), ("o3",)])
    result = restore_test(live, Path(tmp))
    live.execute("INSERT INTO orders VALUES ('o4')")          # 백업 뒤의 주문
    assert Path(tmp, "backup.db").exists() and Path(tmp, "restored.db").exists()
    live.close()
assert result == ("ok", ["o1", "o2", "o3"]), result
print('통과')"""),
    ("sol", """복원 시험은 백업 파일이 있는지가 아니라 되살린 데이터가 쓸 만한지를 본다. 실제 시험에서는 여기에 걸린 시간(RTO)을 재고, 백업 뒤의 주문과 이미 보낸 메시지를 바깥 기록과 맞춰 본다(19-8절)."""),
]
