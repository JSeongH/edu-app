CELLS = [
    ("md", """# 47장 · 경보가 울렸을 때 무엇부터 할까
가상의 배송 지연 자료로 입력 신호와 실제 성능을 따로 계산한다. NumPy와 scikit-learn을 쓴다. 서버는 띄우지 않는다."""),
    ("run", """import math
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def week(n, seed, km=4.0, extra=0.0):
    rng = np.random.default_rng(seed)
    X = np.column_stack([rng.gamma(4.0, km / 4.0, n), rng.poisson(6.0, n)])
    logit = -5.0 + 0.6 * X[:, 0] + 0.25 * X[:, 1] + extra
    return X, (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)

X_tr, y_tr = week(5000, 0)
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_tr, y_tr)
weeks = {"평소": week(5000, 1), "ㄱ": week(5000, 2, km=6.0), "ㄴ": week(5000, 3, extra=1.2), "ㄷ": week(5000, 4, km=6.0, extra=1.2)}
print(list(weeks))"""),
    ("md", "## 1. 느린 쪽 5%의 경계\n시간 목록을 작은 값부터 정렬했을 때 `ceil(0.95 × 개수)`번째 값을 반환한다. 순서는 1번부터 센다."),
    ("todo", "def p95(times):\n    return ...", "def p95(times):\n    return sorted(times)[math.ceil(0.95 * len(times)) - 1]"),
    ("run", """assert p95(list(range(1, 21))) == 19 and p95([7]) == 7 and p95([5, 1, 9]) == 9
print("통과")"""),
    ("sol", "파이썬의 번호는 0부터라 1을 뺀다. 3건뿐이면 p95는 그냥 가장 느린 값이다. 표본이 적을 때 p95를 조심해서 읽어야 하는 이유다."),
    ("md", "## 2. 구간 비율로 PSI 구하기\n두 비율 배열 `p`(기준)와 `q`(새 자료)를 받는다. 합이 1이고 0은 없다고 가정한다."),
    ("todo", "def psi_share(p, q):\n    p, q = np.asarray(p, float), np.asarray(q, float)\n    return ...", "def psi_share(p, q):\n    p, q = np.asarray(p, float), np.asarray(q, float)\n    return float(((q - p) * np.log(q / p)).sum())"),
    ("run", """assert psi_share([0.5, 0.5], [0.5, 0.5]) == 0
assert round(psi_share([0.5, 0.5], [0.8, 0.2]), 3) == 0.416
def psi(old, new, bins=10):
    edges = np.quantile(old, np.linspace(0, 1, bins + 1))[1:-1]      # 경계는 기준 자료에서만 정한다
    share = lambda v: np.maximum(np.bincount(np.searchsorted(edges, v), minlength=bins) / len(v), 1e-4)
    return psi_share(share(old), share(new))
for name, (X, _) in weeks.items():
    print(name, round(psi(X_tr[:, 0], X[:, 0]), 3))
print("통과")"""),
    ("md", "## 3. 우리 표본 수에 맞는 기준\n평소에 관찰한 PSI 목록의 `q` 분위수를 경보 기준으로 반환한다."),
    ("todo", "def psi_limit(normal_values, q=0.95):\n    return ...", "def psi_limit(normal_values, q=0.95):\n    return float(np.quantile(normal_values, q))"),
    ("run", """assert psi_limit([0.0, 0.1, 0.2], 0.5) == 0.1
limit = {n: psi_limit([psi(X_tr[:, 0], week(n, 100 + s)[0][:, 0]) for s in range(200)]) for n in (100, 5000)}
assert limit[100] > 0.1 > limit[5000]
print("통과 |", {n: round(v, 3) for n, v in limit.items()})"""),
    ("sol", "하루 100건인 서비스에 관행의 0.1을 쓰면 아무 일이 없는 날에도 자주 울린다. 5,000건이면 기준이 훨씬 낮아진다. 표본이 아주 많으면 실제로는 문제 되지 않는 작은 변화도 넘을 수 있으므로 변화의 크기와 영향을 함께 본다."),
    ("md", "## 4. 확률이 얼마나 어긋났을까\n예측 확률 `p`와 실제 결과 `y`(0 또는 1)를 받아 (실제 비율 − 예측 평균)을 반환한다."),
    ("todo", "def calibration_gap(p, y):\n    return ...", "def calibration_gap(p, y):\n    return float(np.mean(y) - np.mean(p))"),
    ("run", """assert abs(calibration_gap([0.2, 0.4], [1, 0]) - 0.2) < 1e-9
gaps = {name: calibration_gap(model.predict_proba(X)[:, 1], y) for name, (X, y) in weeks.items()}
assert abs(gaps["ㄱ"]) < 0.02 and gaps["ㄴ"] > 0.2
print("통과 |", {k: round(v, 3) for k, v in gaps.items()})"""),
    ("md", "## 5. 결과가 정해진 주문만\n주문은 (주문한 날, 예측, 실제 결과) 튜플이다. 오늘 `today`까지 주문한 지 `wait`일 이상 지난 주문만 남긴다. 이미 결과가 적혀 있어도 그보다 최근 주문은 뺀다."),
    ("todo", "def mature(orders, today, wait=2):\n    return ...", "def mature(orders, today, wait=2):\n    return [o for o in orders if today - o[0] >= wait]"),
    ("run", """orders = [(1, 0.3, 1), (1, 0.2, 0), (2, 0.4, 1), (2, 0.3, 0), (3, 0.3, 0), (3, 0.6, None), (4, 0.2, 0), (4, 0.7, None)]
ready = mature(orders, today=4)
assert ready == orders[:4]
early = [o for o in orders if o[2] is not None]
print("도착한 결과 모두:", round(sum(o[2] for o in early) / len(early), 2), "| 이틀 지난 주문만:", sum(o[2] for o in ready) / len(ready))
print("통과")"""),
    ("sol", "3일과 4일에 먼저 끝난 주문은 제시간에 온 것뿐이다. 이들을 섞으면 지연 비율이 0.33으로 낮아 보인다. 이틀을 기다린 주문만 보면 0.5다."),
    ("md", """## 6. 어느 칸에 있을까
`shift`는 PSI가 기준을 넘었는지, `gap`은 실제 비율 − 예측 평균이다. 라벨이 아직 없으면 `gap`은 None이다. 다음 문자열 중 하나를 반환한다. 차이의 크기가 `limit`보다 크면 어긋난 것으로 본다.

- 라벨 없음: `"라벨 확보"` (입력 신호가 있을 때), `"계속 관찰"` (없을 때)
- 라벨 있음: `"원인 확인"` (어긋났을 때), `"유지"` (아닐 때)"""),
    ("todo", "def decide(shift, gap, limit=0.10):\n    return ...", "def decide(shift, gap, limit=0.10):\n    if gap is None:\n        return \"라벨 확보\" if shift else \"계속 관찰\"\n    return \"원인 확인\" if abs(gap) > limit else \"유지\""),
    ("run", """assert decide(True, None) == "라벨 확보" and decide(False, None) == "계속 관찰"
assert decide(True, 0.01) == "유지" and decide(False, 0.2) == "원인 확인" and decide(False, -0.2) == "원인 확인"
for name, (X, _) in weeks.items():
    shift = psi(X_tr[:, 0], X[:, 0]) > limit[5000]
    print(name, "| 당일", decide(shift, None), "| 라벨 도착 뒤", decide(shift, gaps[name]))
print("통과")"""),
    ("sol", "어느 칸에서도 곧바로 “재학습”이 나오지 않는다. ㄴ은 당일에 “계속 관찰”이다. 매일 뽑는 무작위 표본이 없다면 이 문제를 찾을 길이 없다."),
    ("md", """## 7. 후보를 받아들일까
옛 모델과 후보의 지표 딕셔너리, 최소 기준 딕셔너리를 받는다. 후보가 기준의 모든 지표를 만족하고, 재현율이 옛 모델보다 높을 때만 True를 반환한다."""),
    ("todo", "def accept(old, new, minimum):\n    return ...", "def accept(old, new, minimum):\n    return all(new[k] >= v for k, v in minimum.items()) and new[\"재현율\"] > old[\"재현율\"]"),
    ("run", """minimum = {"재현율": 0.60, "정밀도": 0.65}
assert accept({"재현율": 0.5}, {"재현율": 0.7, "정밀도": 0.5}, minimum) is False
assert accept({"재현율": 0.8}, {"재현율": 0.7, "정밀도": 0.9}, minimum) is False
def measure(m, X, y):
    hat = m.predict(X) == 1
    return {"재현율": float(hat[y == 1].mean()), "정밀도": float(y[hat].mean())}
X, y = weeks["ㄴ"]
candidate = make_pipeline(StandardScaler(), LogisticRegression()).fit(X[:1000], y[:1000])
old, new = measure(model, X[1000:], y[1000:]), measure(candidate, X[1000:], y[1000:])
assert accept(old, new, minimum) is True
print("통과 | 옛 모델", {k: round(v, 3) for k, v in old.items()}, "| 후보", {k: round(v, 3) for k, v in new.items()})"""),
    ("md", """## 8. 계획에서 빠진 칸 찾기
계획은 행(딕셔너리)의 목록이다. 행마다 `신호`, `조건`, `행동`, `담당`, `되돌리기`가 있어야 한다. 비어 있거나 없는 칸을 (신호 이름, 칸 이름) 튜플의 목록으로 반환한다. 신호 이름은 항상 있다고 가정한다."""),
    ("todo", "FIELDS = (\"신호\", \"조건\", \"행동\", \"담당\", \"되돌리기\")\ndef holes(plan):\n    return ...", "FIELDS = (\"신호\", \"조건\", \"행동\", \"담당\", \"되돌리기\")\ndef holes(plan):\n    return [(row[\"신호\"], f) for row in plan for f in FIELDS if not row.get(f)]"),
    ("run", """plan = [
    {"신호": "거리 PSI", "조건": "평소의 95% 지점을 이틀 연속 초과", "행동": "무작위 200건의 결과 확보", "담당": "모델 담당", "되돌리기": "해당 없음"},
    {"신호": "실제 비율 - 예측 평균", "조건": "0.10 초과", "행동": "원인 확인 뒤 후보 비교", "담당": ""},
]
assert holes(plan) == [("실제 비율 - 예측 평균", "담당"), ("실제 비율 - 예측 평균", "되돌리기")]
plan[1].update({"담당": "모델 담당", "되돌리기": "이전 모델·전처리·임계값 묶음"})
assert holes(plan) == []
print("통과")"""),
    ("sol", "“해당 없음”은 검토하고 적은 값이고 빈칸은 아직 정하지 않은 값이다. 46장의 데이터 카드와 같은 구분이다."),
    ("md", "## 9. 내 서비스의 계획 한 줄\n지금까지 만든 모델 하나를 골라 신호, 조건, 행동, 담당, 되돌리기를 한 줄로 쓴다. 조건의 숫자를 어디에서 얻었는지도 적는다."),
]
