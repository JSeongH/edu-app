CELLS = [
    ("md", """# 49장 · 계약에서 운영 판정까지
본문과 분할·계약이 다른 숫자 인식기로 선택표 한 줄을 완성한다. NumPy와 scikit-learn을 쓴다. 그림은 scikit-learn에 들어 있어 내려받지 않는다."""),
    ("run", """import pickle
from math import comb
import numpy as np
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier

digits = load_digits()
X, y = digits.data / 16.0, digits.target
X_tmp, X_te, y_tmp, y_te = train_test_split(X, y, test_size=397, stratify=y, random_state=7)
X_tr, X_va, y_tr, y_va = train_test_split(X_tmp, y_tmp, test_size=400, stratify=y_tmp, random_state=7)
models = {"얕은 트리": DecisionTreeClassifier(max_depth=4, random_state=0), "로지스틱": LogisticRegression(max_iter=1000), "5-NN": KNeighborsClassifier(5)}
rows = []
for name, m in models.items():
    m.fit(X_tr, y_tr)
    rows.append({"이름": name, "KB": len(pickle.dumps(m)) / 1000, "검증 정확도": float(m.score(X_va, y_va))})
    print(rows[-1])"""),
    ("md", "## 1. 필수 조건으로 먼저 거르기\n후보 행의 목록에서 `KB`가 한도 이하인 것만 남기고, 그중 검증 정확도가 가장 높은 행을 반환한다. 남는 후보가 없으면 None을 반환한다."),
    ("todo", "def choose(rows, max_kb):\n    return ...", "def choose(rows, max_kb):\n    ok = [r for r in rows if r[\"KB\"] <= max_kb]\n    return max(ok, key=lambda r: r[\"검증 정확도\"]) if ok else None"),
    ("run", """assert choose([{"이름": "가", "KB": 5, "검증 정확도": 0.8}, {"이름": "나", "KB": 50, "검증 정확도": 0.9}], 10)["이름"] == "가"
assert choose(rows, 0.001) is None
assert choose(rows, 100)["이름"] == "로지스틱"
print("한도 100KB:", choose(rows, 100)["이름"], "| 한도 1,000KB:", choose(rows, 1000)["이름"])
print("통과")"""),
    ("sol", "한도가 바뀌면 선택도 바뀐다. 그래서 “저장 한도 변경”이 재평가 조건에 들어간다."),
    ("md", "## 2. 확신이 낮으면 넘기기\n확률표 `p`(행마다 그림 한 장), 정답 `y`, 기준 `cut`을 받아 (보류율, 자동 처리 오류율)을 반환한다. 가장 큰 확률이 `cut` 이상이면 자동으로 처리한다. 자동 처리한 것이 없으면 오류율은 None이다."),
    ("todo", "def handle(p, y, cut):\n    return ...", """def handle(p, y, cut):
    auto = p.max(axis=1) >= cut
    if not auto.any():
        return 1.0, None
    wrong = p.argmax(axis=1) != y
    return float((~auto).mean()), float(wrong[auto].mean())"""),
    ("run", """toy = np.array([[0.9, 0.1], [0.6, 0.4], [0.2, 0.8]])
assert handle(toy, np.array([0, 0, 0]), 0.7) == (1 / 3, 0.5)
assert handle(toy, np.array([0, 0, 0]), 0.95) == (1.0, None)
model = models["로지스틱"]
p_va = model.predict_proba(X_va)
table = [(cut, *handle(p_va, y_va, cut)) for cut in (0.0, 0.5, 0.6, 0.7, 0.8, 0.9)]
for cut, hold, err in table:
    print(cut, "| 보류율", round(hold, 3), "| 자동 오류율", round(err, 4))
print("통과")"""),
    ("md", "## 3. 규칙대로 기준 고르기\n(기준, 보류율, 자동 오류율) 목록에서 두 한도를 만족하는 것만 남긴다. 오류율이 가장 낮은 기준을 고르고, 같으면 보류율이 낮은 쪽을 고른다. 기준값 하나를 반환하고 없으면 None을 반환한다. 오류율이 None인 행은 뺀다."),
    ("todo", "def pick_cut(table, max_hold, max_err):\n    return ...", """def pick_cut(table, max_hold, max_err):
    ok = [(err, hold, cut) for cut, hold, err in table if err is not None and hold <= max_hold and err <= max_err]
    return min(ok)[2] if ok else None"""),
    ("run", """assert pick_cut([(0.5, 0.1, 0.02), (0.7, 0.2, 0.0), (0.8, 0.25, 0.0), (0.9, 0.4, 0.0)], 0.3, 0.01) == 0.7
assert pick_cut([(0.5, 0.1, 0.02), (0.9, 1.0, None)], 1.0, 0.01) is None
CUT = pick_cut(table, 0.25, 0.01)
assert CUT is not None
hold, err = handle(model.predict_proba(X_te), y_te, CUT)
print("고른 기준", CUT, "| 테스트 보류율", round(hold, 3), "| 자동 오류율", round(err, 4))
print("통과")"""),
    ("sol", "테스트는 기준을 고른 뒤에 한 번만 열었다. 테스트에서 계약을 어겼더라도 기준을 테스트에 맞춰 고치지 않고 그 사실을 보고한다."),
    ("md", "## 4. 고장을 내 보기\n그림이 위로 `px`칸 밀린 자료를 만든다. 아래쪽 빈 줄은 0으로 채운다. 입력과 출력의 모양은 모두 (장수, 64)다."),
    ("todo", "def move_up(X, px):\n    img = X.reshape(-1, 8, 8)\n    return ...", "def move_up(X, px):\n    img = X.reshape(-1, 8, 8)\n    return np.pad(img, ((0, 0), (0, px), (0, 0)))[:, px:, :].reshape(len(X), 64)"),
    ("run", """one = np.arange(64.0).reshape(1, 64)
moved = move_up(one, 1)
assert moved.shape == (1, 64) and moved[0, :8].tolist() == list(range(8, 16)) and moved[0, 56:].sum() == 0
assert np.array_equal(move_up(one, 0), one)
for px in (0, 1, 2):
    hold, err = handle(model.predict_proba(move_up(X_te, px)), y_te, CUT)
    print(px, "칸 | 보류율", round(hold, 3), "| 자동 오류율", round(err, 3))
print("통과")"""),
    ("sol", "보류율이 뛰는 것은 좋은 경보다. 다만 두 칸 밀렸을 때의 보류율이 한 칸 때보다 오히려 낮으므로, 보류율의 크기로 고장의 크기를 짐작하지는 않는다. 하지만 자동으로 처리한 것의 오류율도 함께 뛴다. 한 장씩 넘기는 대안으로는 모자라고, 보류율이 뛰면 모두 사람에게 넘겨야 한다."),
    ("md", "## 5. 표본에서 몇 건이면 행동할까\n오류율이 `p`일 때 `n`건에서 `k`건 이상 틀릴 확률이 `alarm` 이하가 되는 가장 작은 `k`를 반환한다. `at_least`를 쓴다."),
    ("run", """def at_least(k, n, p):
    return sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))"""),
    ("todo", "def alarm_count(n, p, alarm=0.05):\n    return ...", "def alarm_count(n, p, alarm=0.05):\n    return next(k for k in range(n + 2) if at_least(k, n, p) <= alarm)"),
    ("run", """assert alarm_count(100, 0.005) == 3 and alarm_count(1, 0.5) == 2
K = alarm_count(100, 0.01)
print("계약 1%, 표본 100건이면", K, "건부터 | 오류율이 5%로 나빠졌을 때 걸릴 확률", round(at_least(K, 100, 0.05), 2))
print("통과")"""),
    ("sol", "`alarm_count(1, 0.5)`가 2라는 것은 표본 1건으로는 어떤 결과가 나와도 이 기준을 넘을 수 없다는 뜻이다. 표본이 너무 적으면 규칙이 있어도 경보가 울리지 않는다."),
    ("md", """## 6. 한 주를 판정하기
본문과 같은 순서로 판정한다.

1. 보류율이 0.40보다 크면 `"전체 넘김"`
2. 표본이 100건보다 적으면 `"표본 채우기"`
3. 표본 오류가 `k`건 이상이면 `"원인 확인"`
4. 나머지는 `"유지"`"""),
    ("todo", "def decide(week, k):\n    return ...", """def decide(week, k):
    if week["보류율"] > 0.40:
        return "전체 넘김"
    if week["표본"] < 100:
        return "표본 채우기"
    return "원인 확인" if week["표본 오류"] >= k else "유지\""""),
    ("run", """log = [{"보류율": 0.2, "표본": 100, "표본 오류": 0}, {"보류율": 0.6, "표본": 0, "표본 오류": 0}, {"보류율": 0.2, "표본": 30, "표본 오류": 0}, {"보류율": 0.2, "표본": 100, "표본 오류": 7}]
assert [decide(w, 4) for w in log] == ["유지", "전체 넘김", "표본 채우기", "원인 확인"]
assert decide({"보류율": 0.2, "표본": 100, "표본 오류": 4}, 4) == "원인 확인"
print("통과")"""),
    ("md", """## 7. 선택표의 빈칸과 모호한 말
`FIELDS`의 칸이 없거나 비어 있으면 (칸, "빈칸"), `재평가 조건`에 숫자가 하나도 없으면 (칸, "숫자 없음")을 목록에 넣어 반환한다. 순서는 `FIELDS`를 따른다. 숫자인지는 `str.isdigit()`으로 글자마다 확인한다."""),
    ("todo", "FIELDS = (\"선택\", \"운영 지표\", \"실패 시 대안\", \"재평가 조건\")\ndef review(card):\n    return ...", """FIELDS = ("선택", "운영 지표", "실패 시 대안", "재평가 조건")
def review(card):
    out = []
    for f in FIELDS:
        text = card.get(f, "")
        if not text:
            out.append((f, "빈칸"))
        elif f == "재평가 조건" and not any(c.isdigit() for c in text):
            out.append((f, "숫자 없음"))
    return out"""),
    ("run", """assert review({"선택": "로지스틱", "운영 지표": "보류율", "재평가 조건": "문제가 생기면"}) == [("실패 시 대안", "빈칸"), ("재평가 조건", "숫자 없음")]
card = {"선택": f"로지스틱 + 확신 {CUT}", "운영 지표": "하루 보류율, 매주 무작위 100건의 오류", "실패 시 대안": "낮은 확신은 한 장만, 보류율 급증이나 정지는 모두 직접 입력", "재평가 조건": f"보류율 40% 초과, 표본 오류 {K}건 이상, 저장 한도 변경"}
assert review(card) == []
print("통과")"""),
    ("sol", "숫자가 없어도 “저장 한도 변경”처럼 분명한 사건이면 쓸 만한 조건이다. 이 점검은 모호한 말을 찾는 단순한 도구일 뿐이다. 거꾸로 숫자가 있다고 좋은 조건이 되지도 않는다. 48장의 낱말 채점기와 같은 한계다."),
    ("md", "## 8. 채점하기\n점수 딕셔너리와 ★ 항목 이름의 모음을 받아, 합이 70 이상이고 ★ 항목이 모두 0보다 크면 True를 반환한다. ★ 항목이 점수표에 없으면 0점으로 본다."),
    ("todo", "def passed(scores, star):\n    return ...", "def passed(scores, star):\n    return sum(scores.values()) >= 70 and all(scores.get(s, 0) > 0 for s in star)"),
    ("run", """STAR = ("문제와 계약", "기준선 비교", "운영 지표", "실패 시 대안")
good = {"문제와 계약": 15, "기준선 비교": 15, "테스트 사용": 10, "운영 지표": 10, "실패 시 대안": 10, "재평가 조건": 5, "실패 사례와 한계": 10}
assert passed(good, STAR) is True
assert passed({**good, "실패 시 대안": 0, "실패 사례와 한계": 15, "재평가 조건": 10}, STAR) is False
assert passed({k: 5 for k in good}, STAR) is False
print("통과")"""),
    ("md", """## 9. 내 프로젝트
아래 틀을 복사해 채운다. 처음에는 짧아도 된다. 결과를 보기 전에 앞의 세 줄을 먼저 쓴다.

- 문제 한 문장(누가, 어떤 판단을, 지금은 어떻게 하는가):
- 필수 조건과 고르는 순서(숫자와 단위):
- 기준선:
- 후보와 한 번에 바꾼 조건:
- 검증 결과와 고른 까닭, 탈락한 후보:
- 테스트 한 번의 결과:
- 일부러 낸 고장과 대안이 막은 것 / 막지 못한 것:
- 운영 지표(언제, 어떤 표본, 누가):
- 재평가 조건:
- 실패 사례 세 개와 말할 수 없는 것:"""),
]
