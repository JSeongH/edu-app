CELLS = [
    ("md", """# 45장 · 기록에 없는 칸에서 무엇을 할까
가상의 5×8 창고에서 행동 복제, 복구 시범, 기록 안에서만 고르는 Q를 차례로 만든다. NumPy와 표준 라이브러리만 쓴다."""),
    ("run", """import numpy as np
from collections import Counter, defaultdict

ROWS, COLS, START, GOAL, LIMIT = 5, 8, (2, 0), (2, 7), 20
MOVES = {"→": (0, 1), "↑": (-1, 0), "↓": (1, 0), "←": (0, -1)}

def move(s, a):
    r, c = s[0] + MOVES[a][0], s[1] + MOVES[a][1]
    return (r, c) if 0 <= r < ROWS and 0 <= c < COLS else s

def expert(s):
    return "↓" if s[0] < 2 else "↑" if s[0] > 2 else "→"

def drive(policy, slip, rng):
    s, seen = START, []
    for _ in range(LIMIT):
        a = policy(s)
        seen.append((s, a))
        s = move(s, a)
        if s != GOAL and rng.random() < slip:
            s = move(s, rng.choice(["↑", "↓"]))
        if s == GOAL:
            return True, seen
    return False, seen

calm = [pair for _ in range(10) for pair in drive(expert, 0.0, np.random.default_rng(0))[1]]
print(len(calm), calm[:3])"""),
    ("md", "## 1. 칸마다 가장 흔한 행동\n(상태, 행동) 목록을 받아 상태별로 가장 많이 나온 행동을 담은 딕셔너리를 반환한다. 횟수가 같으면 먼저 나온 행동을 쓴다."),
    ("todo", "def fit_table(records):\n    votes = defaultdict(Counter)\n    for s, a in records:\n        votes[s][a] += 1\n    return ...", "def fit_table(records):\n    votes = defaultdict(Counter)\n    for s, a in records:\n        votes[s][a] += 1\n    return {s: c.most_common(1)[0][0] for s, c in votes.items()}"),
    ("run", """assert fit_table([("가", "→"), ("가", "↑"), ("가", "↑"), ("나", "↓")]) == {"가": "↑", "나": "↓"}
table = fit_table(calm)
assert len(table) == 7
print("통과")"""),
    ("sol", "`Counter.most_common`은 횟수가 같으면 먼저 나온 항목을 앞에 둔다. 70쌍에서 칸은 7개뿐이라는 사실도 함께 기억한다."),
    ("md", "## 2. 처음 보는 칸\n표와 기본 행동을 받아 정책 함수를 반환한다. 정책은 상태를 받아 표에 있으면 그 행동을, 없으면 기본 행동을 돌려준다."),
    ("todo", "def make_policy(table, default):\n    return ...", "def make_policy(table, default):\n    return lambda s: table.get(s, default)"),
    ("run", """policy = make_policy(table, "→")
assert policy((2, 3)) == "→" and policy((4, 7)) == "→"
assert make_policy({(0, 0): "↓"}, "←")((0, 0)) == "↓"
print("통과 | 목적지 아래 칸 (3, 7)에서의 행동", policy((3, 7)))"""),
    ("md", "## 3. 시범 밖을 밟았는가\n에피소드의 (상태, 행동) 목록 `seen`과 아는 칸 모음 `known`을 받는다. 모르는 칸을 한 번이라도 밟았으면 True다."),
    ("todo", "def left_demo(seen, known):\n    return ...", "def left_demo(seen, known):\n    return any(s not in known for s, _ in seen)"),
    ("run", """assert left_demo([((2, 0), "→"), ((1, 1), "→")], table) is True
assert left_demo([((2, 0), "→"), ((2, 1), "→")], table) is False
print("통과")"""),
    ("md", "## 4. 복구율\n(도착 여부, 시범 밖을 밟았는지) 튜플 목록을 받는다. 시범 밖을 밟은 에피소드 중 도착한 비율을 반환한다. 그런 에피소드가 없으면 None이다."),
    ("todo", "def recovery_rate(results):\n    return ...", "def recovery_rate(results):\n    outside = [ok for ok, left in results if left]\n    return sum(outside) / len(outside) if outside else None"),
    ("run", """assert recovery_rate([(True, False), (False, True), (True, True), (True, False)]) == 0.5
assert recovery_rate([(True, False)]) is None
def trial(policy, known, slip=0.1, episodes=2000):
    rng, results = np.random.default_rng(1), []
    for _ in range(episodes):
        ok, seen = drive(policy, slip, rng)
        results.append((ok, left_demo(seen, known)))
    return sum(ok for ok, _ in results) / episodes, recovery_rate(results)
total, back = trial(policy, table)
assert round(total, 3) == 0.737 and round(back, 3) == round(427 / 954, 3)
print("통과 | 전체", round(total, 3), "복구율", round(back, 3))"""),
    ("sol", "None을 0으로 바꾸면 “한 번도 밖으로 나가지 않았다”와 “나갔다가 모두 실패했다”를 구별할 수 없다. 마른 바닥에서는 분모가 0이다."),
    ("md", "## 5. 로봇이 간 곳에서 전문가에게 묻기\n`seen`에는 로봇이 한 행동이 적혀 있다. 상태는 그대로 두고 정답은 `expert`가 말한 행동으로 바꾼 목록을 반환한다."),
    ("todo", "def relabel(seen, expert):\n    return ...", "def relabel(seen, expert):\n    return [(s, expert(s)) for s, _ in seen]"),
    ("run", """assert relabel([((3, 7), "→"), ((2, 1), "→")], expert) == [((3, 7), "↑"), ((2, 1), "→")]
rng, labels, robot = np.random.default_rng(7), [], policy
while len(labels) < 42:
    _, seen = drive(robot, 0.1, rng)
    labels += relabel(seen, expert)[:42 - len(labels)]
    table2 = fit_table(calm + labels)
    robot = make_policy(table2, "→")
total2, back2 = trial(robot, table)                 # 처음 시범의 7칸을 기준으로 나눈다
assert len(labels) == 42 and len(table2) == 21 and total2 > total
print("통과 | 수집 시드 하나의 결과 | 아는 칸", len(table2), "| 전체", round(total2, 3), "복구율", round(back2, 3))"""),
    ("sol", "로봇의 행동을 정답으로 적으면 벽을 미는 실수까지 다시 배운다. 상태는 로봇에게서, 정답은 전문가에게서 가져온다."),
    ("md", "## 6. 한 전이의 목표값\n보상 `r`, 종료 여부 `end`, 다음 칸에서 비교할 행동들의 Q 목록 `next_q`를 받는다. 할인율은 1이다. 종료면 보상만, 아니면 보상에 가장 큰 Q를 더한다."),
    ("todo", "def target(r, end, next_q):\n    return ...", "def target(r, end, next_q):\n    return r if end else r + max(next_q)"),
    ("run", """assert target(-1, True, []) == -1
assert target(-1, False, [-3, -5]) == -4
assert target(-1, False, [-3, -5, 0]) == -1          # 기록에 없는 행동의 0이 섞이면
print("통과")"""),
    ("sol", "마지막 줄이 45-8절의 함정이다. 실제로는 3번 더 가야 하는데, 해 본 적 없는 행동의 초깃값 0이 최댓값이 되어 한 번이면 끝나는 것처럼 계산된다."),
    ("md", "## 7. 비교할 행동 고르기\n`known`은 칸별로 기록에 나온 행동의 집합이다. `only_seen`이 참이면 그 칸에서 기록에 나온 행동만, 거짓이면 네 행동 모두를 `MOVES`의 순서대로 리스트로 반환한다."),
    ("todo", "def candidates(s, known, only_seen):\n    return ...", "def candidates(s, known, only_seen):\n    return [a for a in MOVES if not only_seen or a in known[s]]"),
    ("run", """k = defaultdict(set, {(0, 0): {"↓", "→"}})
assert candidates((0, 0), k, True) == ["→", "↓"] and candidates((0, 0), k, False) == list(MOVES)
assert candidates((4, 4), k, True) == []

def follow(start, actions):
    s, rows = start, []
    for a in actions:
        nxt = move(s, a)
        rows.append((s, a, -1, nxt, nxt == GOAL))
        s = nxt
    return rows
up, middle, late = follow(START, "↑↑→→→→→→→↓↓"), follow(START, "→→→→↑↑→→→↓↓"), follow((4, 4), "↑↑→→→")

def learn(log, only_seen, sweeps=100):
    Q, known = defaultdict(float), defaultdict(set)
    for s, a, *_ in log:
        known[s].add(a)
    for _ in range(sweeps):
        for s, a, r, nxt, end in log:
            Q[s, a] = target(r, end, [] if end else [Q[nxt, b] for b in candidates(nxt, known, only_seen)])
    return Q, lambda s: max(candidates(s, known, only_seen) or list(MOVES), key=lambda a: Q[s, a])

log = 6 * up + 3 * middle + late
Q, careful = learn(log, True)
_, free = learn(log, False)
assert Q[START, "→"] == -7 and Q[START, "↑"] == -11
for name, p in [("기록 안에서만", careful), ("네 행동 모두", free)]:
    ok, path = drive(p, 0.0, np.random.default_rng(0))
    print(name, ok, "".join(a for _, a in path))
print("통과")"""),
    ("md", """## 8. 기록 하나를 지우면
셋째 기록 `late`는 1번뿐이다. 이 기록을 빼면 출발 칸의 두 Q는 각각 얼마가 될까? 먼저 숫자를 적고, 기록 목록을 받아 (Q(출발, →), Q(출발, ↑))를 반환하는 함수를 완성한다. 기록 안의 행동만 비교한다."""),
    ("todo", "def start_values(log):\n    return ...", "def start_values(log):\n    Q, _ = learn(log, True)\n    return Q[START, \"→\"], Q[START, \"↑\"]"),
    ("run", """assert start_values(6 * up + 3 * middle + late) == (-7, -11)
without = start_values(6 * up + 3 * middle)
assert without == (-11, -11)
print("통과 | late가 없을 때", without)"""),
    ("sol", "가운데 줄 뒤쪽을 달린 기록이 사라져 이어 붙일 토막이 없다. 두 길이 모두 11번으로 같아진다. 전체 104줄 가운데 5줄이 결과를 바꿨다. 기록을 줄이거나 정리할 때 드문 길이라고 먼저 지우면 이런 정보를 잃을 수 있다."),
    ("md", """## 9. 말로 정리하기
1. 성공률 0.737만 보고했다면 무엇을 알 수 없는가?
2. 복구 시범을 실제 창고에서 모을 때 어떤 안전 조건을 둘까?
3. 기록에 없는 행동이 정말로 더 좋은 행동일 수도 있을까?"""),
    ("sol", """1. 시범 안에서는 모두 성공했고 실패가 시범 밖에 몰려 있다는 사실을 알 수 없다. 전문가 기준선이 1.000이라는 정보도 필요하다.
2. 예를 들어 속도를 낮추고, 사람이 바로 멈출 수 있게 하고, 비어 있는 구역에서 시작한다. 시뮬레이터에서 먼저 모으는 방법도 비교한다.
3. 그럴 수 있다. 다만 기록만으로는 좋은지 나쁜지 알 수 없다. 기록 안에서 고르는 규칙은 모르는 행동을 나쁘다고 증명한 것이 아니라 확인할 때까지 미룬 것이다."""),
]
