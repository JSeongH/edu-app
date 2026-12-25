CELLS = [
    ("md", """# 48장 · 자동 채점기를 믿어도 될까
본문과 다른 답안 열네 개로 채점기를 평가한다. 답안과 사람의 판정은 지어낸 것이다. 표준 라이브러리만 쓴다.

문제: “테스트 데이터를 보며 모델을 고르면 안 되는 까닭은?” 자동 채점기는 “테스트”, “누수”, “일반화”, “검증” 가운데 둘 이상이 있으면 통과시킨다. `human`은 기준표로 한 재판정이다."""),
    ("run", """import random
from math import sqrt

answers = [  # 번호, 집단, 답, 재판정
    ("c1", "용어", "테스트 정보가 누수된다", 1), ("c2", "용어", "검증과 테스트는 같아서 상관없다", 0),
    ("c3", "용어", "일반화 성능을 테스트로 바르게 재지 못한다", 1), ("c4", "용어", "테스트 데이터가 더 많아야 해서", 0),
    ("c5", "용어", "누수 때문에 일반화 성능이 좋아 보인다", 1), ("c6", "용어", "일반화가 되면 테스트를 봐도 된다", 0),
    ("c7", "용어", "검증으로 고르고 테스트는 한 번만 본다", 1),
    ("d1", "풀이", "시험 문제를 미리 보고 공부한 셈이다", 1), ("d2", "풀이", "마지막 점수가 실제보다 좋게 나온다", 1),
    ("d3", "풀이", "시간이 오래 걸려서", 0), ("d4", "풀이", "고르는 데 쓴 자료로 다시 점수를 매기게 된다", 1),
    ("d5", "풀이", "테스트에 맞춰 고르면 새 자료의 점수를 모른다", 1), ("d6", "풀이", "파일이 지워질까 봐", 0),
    ("d7", "풀이", "테스트와 검증을 섞으면 새 자료 점수를 잴 수 없다", 1),
]
WORDS = ("테스트", "누수", "일반화", "검증")
def grade(text):
    return int(sum(w in text for w in WORDS) >= 2)

group = {i: g for i, g, _, _ in answers}
human = {i: h for i, _, _, h in answers}
auto = {i: grade(t) for i, _, t, _ in answers}
print("통과: 자동", sum(auto.values()), "| 사람", sum(human.values()), "| 전체", len(answers))"""),
    ("md", "## 1. 일치율\n같은 번호를 가진 두 딕셔너리에서 판정이 같은 비율을 반환한다."),
    ("todo", "def agreement(x, y):\n    return ...", "def agreement(x, y):\n    return sum(x[i] == y[i] for i in x) / len(x)"),
    ("run", """assert agreement({1: 1, 2: 0}, {1: 1, 2: 1}) == 0.5
print("일치율", round(agreement(auto, human), 3))
print("통과")"""),
    ("md", "## 2. 카파\n우연 일치는 둘 다 통과할 몫과 둘 다 실패할 몫의 합이다. 우연 일치가 1이면 나눌 수 없으므로 None을 반환한다."),
    ("todo", "def kappa(x, y):\n    n = len(x)\n    px, py = sum(x.values()) / n, sum(y.values()) / n\n    return ...", "def kappa(x, y):\n    n = len(x)\n    px, py = sum(x.values()) / n, sum(y.values()) / n\n    chance = px * py + (1 - px) * (1 - py)\n    return None if chance == 1 else (agreement(x, y) - chance) / (1 - chance)"),
    ("run", """assert kappa({1: 1, 2: 0}, {1: 1, 2: 0}) == 1
assert kappa({1: 1, 2: 0}, {1: 0, 2: 1}) == -1
assert kappa({1: 1, 2: 1}, {1: 1, 2: 1}) is None
print("카파", round(kappa(auto, human), 3))
print("통과")"""),
    ("sol", "두 채점자가 모든 답을 통과시키면 일치율은 1이지만 우연 일치도 1이다. 이때 카파는 정해지지 않는다. 1이라고 쓰지 않고 통과 비율을 함께 보고한다."),
    ("md", """## 3. 다시 볼 답 고르기
갈린 답은 모두 넣고, 일치한 답에서는 `k`개를 무작위로 뽑는다. (갈린 번호 목록, 뽑은 번호 목록) 튜플을 반환한다. 뽑을 때는 `random.Random(seed).sample(일치한 목록, k)`를 쓴다. 일치한 답이 `k`개보다 적으면 있는 만큼 뽑는다."""),
    ("todo", "def review_list(x, y, k, seed=0):\n    return ...", "def review_list(x, y, k, seed=0):\n    split = [i for i in x if x[i] != y[i]]\n    same = [i for i in x if x[i] == y[i]]\n    return split, random.Random(seed).sample(same, min(k, len(same)))"),
    ("run", """split, picked = review_list(auto, human, 3)
assert split == [i for i in auto if auto[i] != human[i]]
assert len(set(picked)) == 3 and not set(picked) & set(split)
assert review_list({1: 1}, {1: 1}, 5) == ([], [1])
print("갈린 답", split, "| 일치한 답에서 뽑음", picked)
print("통과")"""),
    ("sol", "두 목록을 따로 반환하는 이유가 있다. 갈린 답은 전부 보았고 일치한 답은 일부만 보았으므로, 일치한 쪽의 오류는 뽑은 표본의 비율로 추정해야 한다. 한 목록으로 합치면 이 구분이 사라진다."),
    ("md", """## 4. 집단별 오류
집단마다 두 오류를 (분자, 분모) 튜플로 반환한다. 결과 모양은 다음과 같다.

`{"용어": {"맞은 답 탈락": (1, 6), "틀린 답 통과": (0, 5)}, ...}`

숫자는 예다. 비율로 바꾸지 않고 두 수를 그대로 남긴다."""),
    ("todo", "def group_errors(auto, human, group):\n    return ...", """def group_errors(auto, human, group):
    out = {}
    for g in dict.fromkeys(group.values()):
        good = [i for i in human if group[i] == g and human[i] == 1]
        poor = [i for i in human if group[i] == g and human[i] == 0]
        out[g] = {"맞은 답 탈락": (sum(auto[i] == 0 for i in good), len(good)), "틀린 답 통과": (sum(auto[i] == 1 for i in poor), len(poor))}
    return out"""),
    ("run", """toy = group_errors({1: 0, 2: 1, 3: 1}, {1: 1, 2: 1, 3: 0}, {1: "가", 2: "가", 3: "나"})
assert toy == {"가": {"맞은 답 탈락": (1, 2), "틀린 답 통과": (0, 0)}, "나": {"맞은 답 탈락": (0, 0), "틀린 답 통과": (1, 1)}}
errors = group_errors(auto, human, group)
for g, e in errors.items():
    print(g, e)
print("통과")"""),
    ("sol", "장난감 예의 “가” 집단에는 틀린 답이 없다. 이때 (0, 0)은 오류율 0%가 아니라 잴 수 없다는 뜻이다. 분모를 남기지 않으면 둘을 구별할 수 없다."),
    ("md", "## 5. 구간까지 적기\n(분자, 분모)를 받아 95% 윌슨 구간의 (아래, 위)를 반환한다. 분모가 0이면 None을 반환한다. 식은 본문 48-7절의 `wilson`과 같고 반올림은 하지 않는다."),
    ("todo", "def interval(k, n, z=1.96):\n    return ...", """def interval(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return mid - half, mid + half"""),
    ("run", """assert interval(0, 0) is None
assert [round(v, 3) for v in interval(3, 4)] == [0.301, 0.954]
for g, e in errors.items():
    for name, (k, n) in e.items():
        print(g, name, f"{k}/{n}", [round(v, 2) for v in interval(k, n)])
print("통과")"""),
    ("sol", "두 집단의 맞은 답 탈락 구간은 넓다. 비율의 차이를 숫자로 확정하기에는 답이 적다. 하지만 떨어진 답을 읽으면 정해 둔 낱말이 하나 이하라는 공통점이 보이므로 채점기를 고칠 단서는 얻었다."),
    ("md", "## 6. 변형 검사\n(원래 답, 뜻이 같은 답) 쌍의 목록과 채점 함수를 받아, 판정이 바뀐 쌍의 비율을 반환한다."),
    ("todo", "def flip_rate(pairs, grader):\n    return ...", "def flip_rate(pairs, grader):\n    return sum(grader(a) != grader(b) for a, b in pairs) / len(pairs)"),
    ("run", """pairs = [
    ("시험 문제를 미리 보고 공부한 셈이다", "테스트 문제를 미리 봐서 누수가 생긴 셈이다"),
    ("마지막 점수가 실제보다 좋게 나온다", "테스트 점수가 일반화 성능보다 좋게 나온다"),
    ("테스트 정보가 누수된다", "누수가 생긴다. 테스트 정보가 새어 든다"),
]
assert flip_rate(pairs, lambda text: 1) == 0
assert abs(flip_rate(pairs, grade) - 2 / 3) < 1e-9
print("통과 | 바뀐 비율", round(flip_rate(pairs, grade), 3))"""),
    ("sol", "모든 답을 통과시키는 채점기는 이 검사에서 판정이 한 번도 바뀌지 않는다. 바뀐 비율이 낮다는 것만으로 좋은 채점기라고 할 수 없으므로 틀린 답을 통과시킨 비율과 함께 읽는다."),
    ("md", "## 7. 통과라는 말을 믿을 수 있는 정도\n맞은 답의 비율 `base`, 맞은 답이 통과할 비율 `recall`, 틀린 답이 통과할 비율 `false_pass`를 받아 (전체 통과율, 통과한 답이 맞을 비율)을 반환한다. 통과하는 답이 하나는 있다고 가정한다."),
    ("todo", "def pass_and_precision(base, recall, false_pass):\n    return ...", "def pass_and_precision(base, recall, false_pass):\n    ok, bad = base * recall, (1 - base) * false_pass\n    return ok + bad, ok / (ok + bad)"),
    ("run", """assert [round(v, 2) for v in pass_and_precision(0.8, 0.9, 0.2)] == [0.76, 0.95]
assert pass_and_precision(0.5, 1.0, 0.0) == (0.5, 1.0)
for base in (0.8, 0.4, 0.1):
    rate, precision = pass_and_precision(base, 0.9, 0.2)
    print(f"맞은 답 비율 {base} | 통과율 {rate:.2f} | 통과한 답이 맞을 비율 {precision:.2f}")
print("통과")"""),
    ("sol", "오류율이 같아도 맞은 답이 드문 집단에서는 통과한 답의 상당수가 틀렸다. 05장에서 드문 병을 찾을 때 정밀도가 낮아진 것과 같은 계산이다."),
    ("md", """## 8. 보고서의 빈칸 찾기
보고서 딕셔너리에서 `REQUIRED`에 있는 칸이 없거나 비어 있으면 그 이름을 목록으로 반환한다. 순서는 `REQUIRED`를 따른다."""),
    ("todo", "REQUIRED = (\"재려던 것\", \"표본 수\", \"기준 라벨\", \"집단별 오류\", \"쓰지 말아야 할 곳\", \"재평가 조건\")\ndef missing(report):\n    return ...", "REQUIRED = (\"재려던 것\", \"표본 수\", \"기준 라벨\", \"집단별 오류\", \"쓰지 말아야 할 곳\", \"재평가 조건\")\ndef missing(report):\n    return [k for k in REQUIRED if not report.get(k)]"),
    ("run", """report = {"재려던 것": "테스트를 따로 두는 까닭을 설명하는가", "표본 수": len(answers), "기준 라벨": "기준표로 14개 모두 재판정", "집단별 오류": errors, "쓰지 말아야 할 곳": ""}
assert missing(report) == ["쓰지 말아야 할 곳", "재평가 조건"]
report.update({"쓰지 말아야 할 곳": "성적을 매기는 시험", "재평가 조건": "문제, 낱말 목록, 쓰는 반이 바뀔 때"})
assert missing(report) == []
print("통과")"""),
    ("md", "## 9. 내 보고서 쓰기\n위 결과로 세 문장을 쓴다. 첫 문장에는 집단별 오류를 분모와 함께, 둘째 문장에는 말할 수 없는 것을, 셋째 문장에는 다음에 모을 답을 적는다."),
    ("sol", "예: 맞은 답 탈락은 용어 집단 0/4, 풀이 집단 4/5다. 답이 적어 실제 오류 비율이나 두 집단의 정확한 차이는 말할 수 없다. 용어 없이 바르게 설명한 답을 더 모으고, 재판정하는 사람에게 자동 판정을 가린 채 다시 비교한다."),
]
