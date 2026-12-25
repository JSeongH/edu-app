CELLS = [
    ("md", """# 44장 · 어느 센서를 먼저 보러 갈까
가상의 냉장 창고 기록으로 두 가지 이상 점수를 만든다. NumPy만 사용한다. `fit`에서 평소 값을, `val`에서 기준을 정하고 `test`에서는 채점만 한다."""),
    ("run", """import numpy as np
names = ["A1", "A2", "A3", "B1", "B2", "B3"]
room = np.array([0, 0, 0, 1, 1, 1])
base = np.array([3.0, 3.4, 3.8, 2.5, 2.9, 3.2])
noise = np.array([0.10, 0.15, 0.30, 0.10, 0.15, 0.20])

def record(hours, seed):
    rng = np.random.default_rng(seed)
    door = rng.random((hours, 2)) < [0.10, 0.03]
    lift = door * rng.uniform(0.6, 1.2, (hours, 2))
    return base + lift[:, room] + rng.normal(0, noise, (hours, 6))

fit, val, test = record(24 * 14, 1), record(24 * 14, 2), record(24 * 28, 3)
truth = np.zeros(test.shape, bool)
test[200:212, 0] += 0.8
truth[200:212, 0] = True
test[400:424, 3:6] += 1.0
truth[400:424, 3:6] = True
print(test.shape, "고장으로 표시한 칸", truth.sum())"""),
    ("md", "## 1. 평소와의 차이\n`x`는 (시간, 센서) 배열이다. 센서별 평소 값 `center`에서 떨어진 거리(절댓값)를 같은 모양으로 반환한다."),
    ("todo", "def gap(x, center):\n    return ...", "def gap(x, center):\n    return abs(x - center)"),
    ("run", """assert np.allclose(gap(np.array([[3.0, 5.0], [1.0, 4.0]]), np.array([2.0, 4.5])), [[1.0, 0.5], [1.0, 0.5]])
center = np.median(fit, axis=0)
print("통과", center.round(2))"""),
    ("md", "## 2. 센서마다 기준 하나\n정상 기록의 점수 `score`에서 센서(열)마다 `q` 분위수를 구해 길이 6인 배열로 반환한다. 여섯 센서를 한데 모으면 안 된다."),
    ("todo", "def limits(score, q=0.99):\n    return ...", "def limits(score, q=0.99):\n    return np.quantile(score, q, axis=0)"),
    ("run", """toy = np.array([[0.0, 10.0], [1.0, 20.0], [2.0, 30.0]])
assert np.allclose(limits(toy, 0.5), [1.0, 20.0])
own = gap(test, center) > limits(gap(val, center))
assert own.shape == test.shape
print("통과 | 센서별 기준값", limits(gap(val, center)).round(2))"""),
    ("sol", "`axis=0`은 시간 방향으로 모아 센서마다 값을 하나씩 남긴다. `val`에서 기준을 정했으므로 `test`의 고장을 미리 보지 않았다."),
    ("md", "## 3. 센서별 오경보율\n정상인 칸만 분모에 넣는다. `alarm`과 `truth`는 같은 모양의 참·거짓 배열이다. 센서별 비율(0~1)을 반환한다."),
    ("todo", "def false_alarm_rate(alarm, truth):\n    return ...", "def false_alarm_rate(alarm, truth):\n    normal = ~truth\n    return (alarm & normal).sum(axis=0) / normal.sum(axis=0)"),
    ("run", """a = np.array([[1, 1], [1, 0], [0, 0], [0, 0]], bool)
t = np.array([[1, 0], [0, 0], [0, 0], [0, 0]], bool)
assert np.allclose(false_alarm_rate(a, t), [1 / 3, 1 / 4])      # 첫 열은 정상이 3칸뿐이다
assert np.allclose(100 * false_alarm_rate(own, truth), [1.2, 0.4, 1.5, 0.6, 0.9, 0.5], atol=0.06)
print("통과")"""),
    ("sol", "첫 열의 첫 칸은 고장을 맞힌 경보다. 분자에서도 분모에서도 뺀다. 전체 시간 4로 나누면 1/4이 되어 고장 시간이 많은 센서일수록 오경보율이 낮게 나온다."),
    ("md", "## 4. 누구와 비교할까\n방 번호 목록을 받아 같은 방의 다른 센서에 같은 비중을 주는 행렬을 만든다. 자기 자신은 0이고 각 행의 합은 1이다. 모든 방에 센서가 두 개 이상 있다고 가정한다."),
    ("todo", "def neighbor_matrix(room):\n    room = np.asarray(room)\n    return ...", "def neighbor_matrix(room):\n    room = np.asarray(room)\n    same = (room[:, None] == room) & ~np.eye(len(room), dtype=bool)\n    return same / same.sum(axis=1, keepdims=True)"),
    ("run", """A = neighbor_matrix(room)
assert np.allclose(A.sum(axis=1), 1) and np.allclose(np.diag(A), 0)
assert np.allclose(A[0], [0, 0.5, 0.5, 0, 0, 0])
assert np.allclose(neighbor_matrix([0, 1, 0, 1]), [[0, 0, 1, 0], [0, 0, 0, 1], [1, 0, 0, 0], [0, 1, 0, 0]])
print("통과")"""),
    ("md", "## 5. 이웃과의 차이\n평소와의 차이(부호 포함)에서 이웃 차이의 가중평균을 빼고 절댓값을 취한다. 여러 시간의 배열을 한 번에 계산한다."),
    ("todo", "def relation_gap(x, center, A):\n    return ...", "def relation_gap(x, center, A):\n    d = x - center\n    return abs(d - d @ A.T)"),
    ("run", """one = neighbor_matrix([0, 0, 0])
rows = np.array([[3.9, 4.3, 4.7], [3.9, 3.4, 3.8], [4.0, 4.4, 4.8]])
assert np.allclose(relation_gap(rows, np.array([3.0, 3.4, 3.8]), one)[:, 0], [0, 0.9, 0])
relation = relation_gap(test, center, A) > limits(relation_gap(val, center, A))
assert relation[200:212, 0].sum() == 12 and relation[400:424, 3:6].sum() == 0
print("통과")"""),
    ("sol", "본문 44-3절의 가·나·다를 그대로 검산했다. 먼저 절댓값을 취한 뒤 이웃을 빼면 방향이 반대인 변화가 상쇄되어 버린다. 부호가 있는 차이를 빼고 마지막에 절댓값을 취한다."),
    ("md", "## 6. 합친 규칙의 성적표\n울린 칸 수, 헛경보 수, 정밀도, 재현율을 순서대로 튜플로 반환한다. 울린 칸이 없으면 정밀도는 None이다."),
    ("todo", "def report(alarm, truth):\n    return ...", "def report(alarm, truth):\n    hit = int((alarm & truth).sum())\n    rang = int(alarm.sum())\n    return rang, rang - hit, hit / rang if rang else None, hit / int(truth.sum())"),
    ("run", """assert report(np.zeros((2, 2), bool), np.array([[1, 0], [0, 0]], bool)) == (0, 0, None, 0.0)
rang, false, precision, recall = report(own | relation, truth)
assert (rang, false) == (127, 81) and round(precision, 2) == 0.36 and round(recall, 2) == 0.55
for name, alarm in [("센서별", own), ("관계", relation), ("둘 중 하나", own | relation)]:
    print(name, report(alarm, truth))
print("통과")"""),
    ("md", "## 7. 두 시간 연속일 때만\n지금 시각과 바로 앞 시각이 모두 참일 때만 참이 되게 바꾼다. 첫 시각은 앞 기록이 없으므로 거짓이다. 다음 시각을 미리 보면 안 된다."),
    ("todo", "def twice(alarm):\n    return ...", "def twice(alarm):\n    out = np.zeros_like(alarm)\n    out[1:] = alarm[1:] & alarm[:-1]\n    return out"),
    ("run", """x = np.array([[1], [1], [0], [1], [1], [1]], bool)
assert twice(x)[:, 0].tolist() == [False, True, False, False, True, True]
slow = twice(own)
def first_hour(alarm):
    when = np.flatnonzero(alarm[400:424, 3:6].any(axis=1))
    return int(when[0]) if len(when) else None
for name, alarm in [("한 번", own), ("두 시간 연속", slow)]:
    print(name, "| 헛경보", report(alarm, truth)[1], "| 고장 2의 첫 경보까지", first_hour(alarm), "시간 | 고장 1", int(alarm[200:212, 0].sum()))
print("통과")"""),
    ("sol", "문 열림은 한 시간짜리라서 연속 규칙에서 헛경보가 34건에서 1건으로 줄었다. 고장 2의 첫 경보는 1시간 늦어졌고, 원래 한 번만 울렸던 고장 1은 아예 사라졌다. 헛경보만 보고 규칙을 바꾸면 이 손실을 지나친다."),
    ("md", "## 8. 연결을 바꾸면\n행렬 `A`를 받아 `val`에서 기준을 정한 뒤 `test`의 관계 경보를 반환한다. 앞에서 만든 함수를 쓴다."),
    ("todo", "def relation_alarm(A):\n    return ...", "def relation_alarm(A):\n    return relation_gap(test, center, A) > limits(relation_gap(val, center, A))"),
    ("run", """wrong = np.zeros((6, 6))
for i, j in enumerate([3, 4, 5, 0, 1, 2]):
    wrong[i, j] = 1
assert np.array_equal(relation_alarm(A), relation)
for name, M in [("같은 방", A), ("다른 방", wrong)]:
    alarm = relation_alarm(M)
    print(name, "| 헛경보", report(alarm, truth)[1], "| 고장 1", int(alarm[200:212, 0].sum()), "/ 12")
assert relation_alarm(wrong)[200:212, 0].sum() == 1
print("통과")"""),
    ("md", """## 9. 말로 정리하기
코드를 더 쓰지 않는다. 아래 세 문장을 자기 말로 완성한다.

1. 센서별 기준으로 바꿨을 때 줄어든 것과 늘어난 것은 …
2. 이웃과 비교해 새로 찾은 고장과 놓친 고장은 …
3. 우리 창고에서 하루에 확인할 수 있는 경보가 두 건이라면 …"""),
    ("sol", """1. A3에 몰렸던 부담은 줄었지만 전체 헛경보는 30건에서 34건으로 늘었다.
2. A1 혼자의 고장을 12시간 모두 찾았고, B실 전체의 고장은 한 번도 알리지 못했다.
3. 둘을 단순히 합친 규칙은 하루 약 2.9건이라 한도를 넘는다. 방 전체 점수에는 연속 조건을 걸고 관계 점수는 그대로 두는 식으로 규칙별 비용을 나눠 조정해 볼 수 있다. 조정은 새 검증 기록에서 하고, 이 `test`를 다시 보며 고르지 않는다."""),
]
