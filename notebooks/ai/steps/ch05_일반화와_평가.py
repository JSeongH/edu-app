from hashlib import sha256


def H(v):
    """객관식·예측 답의 지문(문제지에 답이 그대로 보이지 않게)."""
    return sha256(str(v).strip().upper().encode()).hexdigest()[:12]


CELLS = [
("md", """
# 05장 실습. 일반화와 평가

**목표:** 혼동행렬·정밀도·재현율·F1·AUC를 직접 계산하고, 임계값을 목적에 맞게 고른다. 검증 오차로 모델 복잡도를 고르고, 교차검증을 직접 구현하며 데이터 누수를 피한다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 함수 문제는 **입력 배열을 바꾸지 않고** 새 값을 돌려준다.
- 문제 3은 문제 2, 문제 5는 문제 3의 함수를 쓴다. 순서대로 푼다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

권장 시간: 1시간 30분. 내려받기 없이 CPU로 1분 안에 끝난다.
"""),
("run", """
import hashlib
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler, PolynomialFeatures
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score, roc_auc_score

plt.rcParams["font.family"] = "Malgun Gothic"     # Windows 한글 글꼴
plt.rcParams["axes.unicode_minus"] = False

def check(name, value, digest):
    assert value is not None, f"{name}: 답을 적으세요"
    got = hashlib.sha256(str(value).strip().upper().encode()).hexdigest()[:12]
    assert got == digest, f"{name}: 다시 생각해 보세요"
    print(name, "통과")

# 가상의 카드 거래 데이터: 3000건, 특성 6개(단위가 제각각), 사기(1)가 약 10%
Xc, yc = make_classification(n_samples=3000, n_features=6, n_informative=4, n_redundant=0, weights=[0.9],
                             class_sep=1.0, flip_y=0.02, random_state=0)
Xc = Xc * [1, 10, 100, 1000, 0.1, 5] + [0, 50, 300, 5000, 1, 20]
Xc_tmp, Xc_te, yc_tmp, yc_te = train_test_split(Xc, yc, test_size=0.2, stratify=yc, random_state=0)
Xc_tr, Xc_va, yc_tr, yc_va = train_test_split(Xc_tmp, yc_tmp, test_size=0.25, stratify=yc_tmp, random_state=0)
card_model = make_pipeline(StandardScaler(), LogisticRegression()).fit(Xc_tr, yc_tr)
p_va = card_model.predict_proba(Xc_va)[:, 1]                     # 검증 데이터의 사기 확률
pred_va = (p_va >= 0.5).astype(int)

# 다항식 과적합용 데이터(문제 7)
r7 = np.random.default_rng(5)
x7 = r7.uniform(-1, 1, 60)
y7 = np.cos(2.5 * x7) + 0.5 * x7 + r7.normal(0, 0.2, 60)
x7_tr, x7_va, y7_tr, y7_va = x7[:15], x7[15:], y7[:15], y7[15:]

print("카드 훈련", Xc_tr.shape, "검증", Xc_va.shape, "테스트", Xc_te.shape, "/ 사기 비율", round(yc.mean(), 3))
"""),

("md", """
## 문제 1. 분할과 과적합 참/거짓 (개념)

맞으면 `O`, 틀리면 `X`. (a)~(e) 순서대로 이어 쓴 문자열을 `q1`에 적으세요. 예: `"OXXOX"`

(a) 테스트 점수를 보고 하이퍼파라미터를 고친 뒤 다시 잰 테스트 점수는 낙관적으로 나오기 쉽다.
(b) 훈련 오차가 검증 오차보다 훨씬 작으면 과적합을 의심한다.
(c) 모델이 복잡할수록 검증 오차도 늘 줄어든다.
(d) 분류에서 `stratify=y`를 쓰는 목적은 훈련 데이터의 정확도를 높이는 것이다.
(e) 교차검증 평균이 같은 두 모델이라도 조각별 표준편차가 크면 그 평균을 덜 믿는다.
"""),
("todo", """
q1 = None
""", """
q1 = "OOXXO"
"""),
("run", f"""
check("q1", q1, "{H('OOXXO')}")
"""),
("sol", """
(a) 테스트로 고르면 테스트도 고르는 데 쓴 데이터가 되어 점수가 낙관적이 된다. 고르기는 검증에서 끝낸다. (b) 훈련·검증 오차의 벌어짐이 과적합의 신호다. (c) 복잡도를 올리면 훈련 오차는 줄지만 검증 오차는 어느 지점부터 다시 커진다(원고 5-7절). (d) `stratify`는 나눈 데이터마다 범주 비율을 같게 해서 평가가 분할 운에 덜 흔들리게 한다. 점수를 올리는 기능이 아니다. (e) 흔들림이 크면 같은 평균이라도 다른 분할에서 크게 달라질 수 있다.
"""),

("md", """
## 문제 2. 혼동행렬 칸 세기 (코드)

`confusion_counts(y_true, y_pred)`를 쓰세요. 0/1 배열 두 개를 받아 `(tn, fp, fn, tp)`를 파이썬 `int` 네 개의 튜플로 돌려줍니다. sklearn은 쓰지 않습니다.

<details><summary>힌트</summary>

`tp = int(((y_true == 1) & (y_pred == 1)).sum())`. 나머지 세 칸도 같은 모양입니다. FP는 "정답 0인데 예측 1"입니다.
</details>
"""),
("todo", """
def confusion_counts(y_true, y_pred):
    pass   # 작성
""", """
def confusion_counts(y_true, y_pred):
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    return tn, fp, fn, tp
"""),
("run", """
res = confusion_counts(np.array([0, 0, 1, 1, 1]), np.array([0, 1, 0, 1, 1]))
assert res is not None, "결과를 return 하세요"
assert isinstance(res, tuple) and len(res) == 4, f"튜플 4개 값으로 돌려주세요(지금 {type(res).__name__})"
assert tuple(res) == (1, 1, 1, 2), f"작은 예의 결과가 {res}입니다. (tn, fp, fn, tp) 순서를 확인하세요"
assert all(type(v) is int for v in res), "네 값 모두 파이썬 int로 돌려주세요(int(...))"
yv0, pv0 = yc_va.copy(), pred_va.copy()
got = confusion_counts(yc_va, pred_va)
assert np.array_equal(yc_va, yv0) and np.array_equal(pred_va, pv0), "입력 배열이 바뀌었습니다"
ref = tuple(int(v) for v in confusion_matrix(yc_va, pred_va).ravel())
assert tuple(got) == ref, f"{got} ≠ sklearn {ref}"
print("카드 검증 (tn, fp, fn, tp) =", got)
print("통과")
"""),
("sol", """
불리언 배열 두 개를 `&`로 묶어 `sum()`하면 조건을 모두 만족하는 개수가 된다. sklearn `confusion_matrix(y_true, y_pred).ravel()`도 같은 순서(TN, FP, FN, TP)다. 임계값 0.5에서 카드 검증 데이터의 사기를 몇 건이나 놓쳤는지(FN) 보자. 사기가 드물어 모델 확률이 0.5를 넘는 경우가 적다.
"""),

("md", """
## 문제 3. 정밀도·재현율·F1 (코드)

`prf(tn, fp, fn, tp)`를 쓰세요. `(precision, recall, f1)`을 돌려줍니다.

- 분모가 0이면 그 지표는 `0.0`으로 합니다(예: 1이라고 한 것이 하나도 없으면 정밀도 0.0). sklearn의 `zero_division=0`과 같습니다.

<details><summary>힌트</summary>

`precision = tp / (tp + fp) if tp + fp else 0.0`. F1은 `2 * p * r / (p + r)`이고, `p + r`이 0이면 0.0.
</details>
"""),
("todo", """
def prf(tn, fp, fn, tp):
    pass   # 작성
""", """
def prf(tn, fp, fn, tp):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f
"""),
("run", """
res = prf(5, 1, 3, 4)
assert res is not None, "결과를 return 하세요"
assert np.allclose(res, (0.8, 4 / 7, 2 * 0.8 * (4 / 7) / (0.8 + 4 / 7))), f"prf(5, 1, 3, 4) = {res}"
assert tuple(prf(10, 0, 3, 0)) == (0.0, 0.0, 0.0), "1이라고 한 것도, 맞힌 것도 없으면 (0.0, 0.0, 0.0)이어야 합니다"
assert tuple(prf(10, 0, 0, 0)) == (0.0, 0.0, 0.0), "정답 1이 하나도 없으면 재현율 분모도 0입니다"
r_ = np.random.default_rng(3)
for _ in range(20):
    yt, yp = r_.integers(0, 2, 30), r_.integers(0, 2, 30)
    exp = (precision_score(yt, yp, zero_division=0), recall_score(yt, yp, zero_division=0), f1_score(yt, yp, zero_division=0))
    assert np.allclose(prf(*confusion_counts(yt, yp)), exp), "무작위 예에서 sklearn과 다릅니다"
p3, r3, f3 = prf(*confusion_counts(yc_va, pred_va))
print(f"임계값 0.5: 정밀도 {p3:.3f}, 재현율 {r3:.3f}, F1 {f3:.3f}, 정확도 {(pred_va == yc_va).mean():.3f}")
print("통과")
"""),
("sol", """
정확도는 0.9를 넘지만 재현율은 낮다. 사기가 약 10%뿐이라 "모두 정상"이라고만 해도 정확도 0.9 근처가 나온다(원고 5-5절의 정확도 함정). 분모 0은 "모두 0으로 예측"한 모델에서 실제로 생긴다. 오류로 멈추거나 `nan`을 내면 여러 모델을 한 표에 비교할 때 곤란하므로 0.0으로 정해 둔다. sklearn은 이때 경고를 내므로 `zero_division`으로 명시한다.
"""),

("md", """
## 문제 4. 분류·회귀 지표 참/거짓 (개념)

맞으면 `O`, 틀리면 `X`. (a)~(e) 순서대로 이어 쓴 문자열을 `q4`에 적으세요.

(a) 사기 거래가 1%인 데이터에서 정확도 99%면 좋은 사기 탐지 모델이다.
(b) 같은 확률 예측에서 임계값을 낮추면 재현율은 내려가지 않는다.
(c) `roc_auc_score`에는 `predict`가 낸 0/1 예측을 넣어야 한다.
(d) 같은 예측에서 RMSE는 MAE보다 작을 수 없다.
(e) 같은 모델·같은 임계값이면 정밀도는 데이터의 1 비율이 달라져도 그대로다.
"""),
("todo", """
q4 = None
""", """
q4 = "XOXOX"
"""),
("run", f"""
check("q4", q4, "{H('XOXOX')}")
"""),
("sol", """
(a) "모두 정상"도 정확도 99%다. 재현율·정밀도로 확인해야 한다. (b) 임계값을 낮추면 1로 바뀌는 예측만 생기고 1이 0으로 바뀌지 않으므로 TP는 줄지 않는다. (c) AUC는 확률이나 점수의 순서를 본다. 0/1을 넣으면 점 하나짜리 곡선의 넓이가 된다. (d) 제곱평균의 제곱근은 절댓값 평균 이상이다(모든 오차가 같은 크기일 때만 같다). (e) 재현율·거짓양성률은 정답 행 안에서 계산하므로, 1·0 각각의 점수 분포는 같고 1의 비율만 달라진다면 그대로다. 정밀도는 이때도 1이 드물수록 떨어진다(원고 5-5절 수학 상자).
"""),

("md", """
## 문제 5. 목표 재현율을 만족하는 임계값 (코드)

카드사가 "사기의 **90% 이상**을 잡아야 한다"고 정했습니다. `threshold_for_recall(y, p, target)`을 쓰세요.

- 후보는 `p`에 나오는 서로 다른 값들(`np.unique(p)`)입니다. 임계값 `t`에서 예측은 `p >= t`.
- 재현율이 `target` 이상인 후보 중 **가장 큰** 임계값을 돌려줍니다(재현율을 지키면서 잘못 경보를 가장 적게).
- 문제 2·3의 함수를 써도 됩니다.

<details><summary>힌트</summary>

후보를 하나씩 돌며 `prf(*confusion_counts(y, (p >= t).astype(int)))[1] >= target`인 것만 모으고 `max`. 임계값을 낮출수록 재현율은 줄지 않으므로, 큰 쪽부터 내려오다 처음 만족하는 값을 돌려줘도 됩니다.
</details>
"""),
("todo", """
def threshold_for_recall(y, p, target):
    pass   # 작성
""", """
def threshold_for_recall(y, p, target):
    ok = [t for t in np.unique(p) if prf(*confusion_counts(y, (p >= t).astype(int)))[1] >= target]
    return max(ok)
"""),
("run", """
ys, ps = np.array([1, 0, 1, 1, 0, 0, 1]), np.array([0.9, 0.8, 0.7, 0.4, 0.3, 0.2, 0.1])
t_s = threshold_for_recall(ys, ps, 0.75)
assert t_s is not None, "결과를 return 하세요"
assert np.isclose(t_s, 0.4), f"작은 예에서 {t_s}입니다. 재현율 0.75 이상인 가장 큰 임계값은 0.4입니다"
assert np.isclose(threshold_for_recall(ys, ps, 1.0), 0.1), "재현율 1.0이 목표면 0.1이어야 합니다"
pv0 = p_va.copy()
t5 = threshold_for_recall(yc_va, p_va, 0.9)
assert np.array_equal(p_va, pv0), "입력 배열이 바뀌었습니다"
cands = np.unique(p_va)
recs = np.array([recall_score(yc_va, p_va >= t) for t in cands])
t_ref = cands[recs >= 0.9].max()
assert np.isclose(t5, t_ref), f"카드 검증에서 {t5}입니다. 기대 {t_ref:.4f}"
pr5 = (p_va >= t5).astype(int)
print(f"임계값 {t5:.4f}: 재현율 {recall_score(yc_va, pr5):.3f}, 정밀도 {precision_score(yc_va, pr5):.3f}, 경보 {pr5.sum()}건 / 검증 {len(pr5)}건")
fig, ax = plt.subplots(figsize=(5, 3))
ts = np.linspace(0.01, 0.9, 90)
ax.plot(ts, [precision_score(yc_va, p_va >= t, zero_division=0) for t in ts], label="정밀도")
ax.plot(ts, [recall_score(yc_va, p_va >= t) for t in ts], label="재현율")
ax.axvline(t5, color="gray", ls="--"); ax.set_xlabel("임계값"); ax.legend(); ax.set_title("카드 검증 데이터")
plt.show()
print("통과")
"""),
("sol", """
재현율 90%를 지키려면 임계값을 0.5보다 훨씬 낮춰야 하고, 그 대가로 정밀도가 크게 떨어진다. 경보한 거래 중 진짜 사기는 일부뿐이다. 이 숫자를 보고 "경보를 사람이 검토할 여력이 있나"를 업무 쪽과 함께 정한다. 임계값은 이렇게 **검증** 데이터에서 고르고, 테스트에는 고른 값을 그대로 쓴다. 같은 재현율을 더 높은 정밀도로 내려면 임계값이 아니라 모델을 바꿔야 한다. 이때는 AUC 같은 전체 요약만 보지 말고, 후보 모델마다 목표 재현율(0.9)에서의 정밀도를 직접 비교한다. AUC가 같아도 이 구간의 정밀도는 다를 수 있다.
"""),

("md", """
## 문제 6. 쌍 비교로 AUC 계산 (코드)

`auc_pairs(y, score)`를 쓰세요. 정답 1인 표본과 정답 0인 표본의 **모든 쌍**에서 1의 점수가 더 높으면 1점, 같으면 0.5점, 낮으면 0점을 주고 평균을 돌려줍니다. 두 범주 중 하나라도 없으면 비교할 쌍이 없어 AUC가 정의되지 않으므로 ValueError를 냅니다. sklearn은 쓰지 않습니다.

<details><summary>힌트</summary>

`pos = score[y == 1]`, `neg = score[y == 0]`. `pos[:, None] > neg[None, :]`는 `(1의 수, 0의 수)` 모양의 비교표입니다(02장 브로드캐스팅). 같음은 `==`로 따로 세어 0.5를 곱합니다.
</details>
"""),
("todo", """
def auc_pairs(y, score):
    pass   # 작성
""", """
def auc_pairs(y, score):
    pos, neg = score[y == 1], score[y == 0]
    if not len(pos) or not len(neg):
        raise ValueError("AUC에는 양성과 음성이 모두 필요합니다")
    greater = (pos[:, None] > neg[None, :]).mean()
    ties = (pos[:, None] == neg[None, :]).mean()
    return float(greater + 0.5 * ties)
"""),
("run", """
for one_class in (np.zeros(2), np.ones(2)):
    try:
        auc_pairs(one_class, np.array([0.1, 0.9]))
    except ValueError:
        pass
    else:
        raise AssertionError("한 범주만 있는 표본에서는 AUC를 계산할 수 없습니다")
a = auc_pairs(np.array([0, 0, 1, 1]), np.array([0.1, 0.4, 0.35, 0.8]))
assert a is not None, "결과를 return 하세요"
assert np.isclose(a, 0.75), f"작은 예에서 {a}입니다. 쌍 4개 중 3개에서 1이 높습니다"
assert np.isclose(auc_pairs(np.array([0, 1, 0, 1]), np.array([0.5, 0.5, 0.2, 0.9])), 0.875), "동점 쌍은 0.5점입니다"
r6 = np.random.default_rng(6)
yt, st = r6.integers(0, 2, 200), r6.integers(0, 5, 200).astype(float)     # 동점이 많은 점수
assert np.isclose(auc_pairs(yt, st), roc_auc_score(yt, st)), "동점이 많은 예에서 roc_auc_score와 다릅니다"
a6 = auc_pairs(yc_va, p_va)
assert np.isclose(a6, roc_auc_score(yc_va, p_va)), f"카드 검증 AUC {a6} ≠ {roc_auc_score(yc_va, p_va)}"
logit = card_model.decision_function(Xc_va)
assert np.isclose(auc_pairs(yc_va, logit), a6), "확률 대신 점수(decision_function)를 넣어도 AUC는 같아야 합니다"
print("카드 검증 AUC", round(a6, 4), "/ 0/1 예측을 넣으면", round(auc_pairs(yc_va, pred_va.astype(float)), 4))
print("통과")
"""),
("sol", """
AUC는 "무작위로 고른 1 하나가 0 하나보다 높은 점수를 받을 확률"이다. 순서만 보므로 확률 대신 `decision_function` 점수를 넣어도, 순서와 동점을 그대로 두는 변환(엄격한 증가 함수, 예: 로그)을 해도 값이 같다. 부호를 뒤집으면 순서가 뒤집혀 1 − AUC가 된다. 마지막 줄처럼 0/1 예측을 넣으면 순서 정보가 사라져 AUC가 크게 떨어진다. 이 쌍 비교는 1·0 개수의 곱만큼 메모리를 쓰므로 큰 데이터에서는 정렬을 쓰는 `roc_auc_score`를 쓴다.
"""),

("md", """
## 문제 7. 검증 오차로 차수 고르기 (코드)

`degree_table(x_tr, y_tr, x_va, y_va, degrees)`를 쓰세요. 차수마다 `PolynomialFeatures(차수)` + `LinearRegression`을 **훈련 데이터로만** 맞추고, `{차수: (훈련 RMSE, 검증 RMSE)}` 딕셔너리를 돌려줍니다. 그다음 `best_degree(table)`로 검증 RMSE가 가장 작은 차수를 돌려줍니다.

`x`는 1차원 배열이므로 `x[:, None]`으로 `(N, 1)`을 만들어 넣습니다.

<details><summary>힌트</summary>

원고 5-7절 코드. `poly = PolynomialFeatures(d).fit(x_tr[:, None])`, `m = LinearRegression().fit(poly.transform(x_tr[:, None]), y_tr)`. 검증은 `poly.transform(x_va[:, None])`. `best_degree`는 `min(table, key=lambda d: table[d][1])`.
</details>
"""),
("todo", """
def degree_table(x_tr, y_tr, x_va, y_va, degrees):
    pass   # 작성

def best_degree(table):
    pass   # 작성
""", """
def degree_table(x_tr, y_tr, x_va, y_va, degrees):
    out = {}
    for d in degrees:
        poly = PolynomialFeatures(d).fit(x_tr[:, None])
        m = LinearRegression().fit(poly.transform(x_tr[:, None]), y_tr)
        r_tr = np.sqrt(np.mean((m.predict(poly.transform(x_tr[:, None])) - y_tr) ** 2))
        r_va = np.sqrt(np.mean((m.predict(poly.transform(x_va[:, None])) - y_va) ** 2))
        out[d] = (float(r_tr), float(r_va))
    return out

def best_degree(table):
    return min(table, key=lambda d: table[d][1])
"""),
("run", """
degs = [1, 2, 3, 4, 6, 8, 10]
x0 = x7_tr.copy()
tab = degree_table(x7_tr, y7_tr, x7_va, y7_va, degs)
assert tab is not None, "degree_table: 결과를 return 하세요"
assert np.array_equal(x7_tr, x0), "입력 배열이 바뀌었습니다"
assert set(tab) == set(degs), f"키가 {sorted(tab)}입니다. 차수마다 하나씩"
for d in degs:
    poly = PolynomialFeatures(d).fit(x7_tr[:, None])
    m = LinearRegression().fit(poly.transform(x7_tr[:, None]), y7_tr)
    e_tr = np.sqrt(np.mean((m.predict(poly.transform(x7_tr[:, None])) - y7_tr) ** 2))
    e_va = np.sqrt(np.mean((m.predict(poly.transform(x7_va[:, None])) - y7_va) ** 2))
    assert np.allclose(tab[d], (e_tr, e_va)), f"차수 {d}: {np.round(tab[d], 4)} ≠ 기대 ({e_tr:.4f}, {e_va:.4f}). 훈련 데이터로만 맞췄나요? RMSE(제곱근)인가요?"
    print(f"차수 {d:2d}: 훈련 {tab[d][0]:.3f}  검증 {tab[d][1]:.3f}")
assert best_degree({1: (0.5, 0.9), 2: (0.1, 0.3), 3: (0.05, 0.6)}) == 2, "검증 RMSE(두 번째 값)가 가장 작은 차수입니다"
bd = best_degree(tab)
assert bd == min(degs, key=lambda d: tab[d][1]), f"best_degree가 {bd}입니다"
assert tab[max(degs)][0] < tab[bd][0], "가장 높은 차수의 훈련 오차가 더 작아야 합니다"
print("검증으로 고른 차수", bd)
print("통과")
"""),
("sol", """
훈련 오차는 차수를 올릴수록 줄지만 검증 오차는 중간에서 가장 작고 다시 커진다. 그래서 훈련 오차가 가장 작은 차수(가장 높은 차수)가 아니라 검증 오차가 가장 작은 차수를 고른다. `PolynomialFeatures`를 검증 데이터로 다시 `fit`하지 않는 것도 같은 규칙이다(여기서는 결과가 같지만, 스케일러처럼 데이터에서 값을 배우는 전처리면 누수가 된다). 고른 차수의 최종 성능은 검증이 아니라 따로 둔 테스트로 보고해야 한다. 검증은 고르는 데 이미 썼기 때문이다.
"""),

("md", """
## 문제 8. 교차검증 직접 구현 (코드)

`cv_auc(X, y, k, seed)`를 쓰세요. `StratifiedKFold(n_splits=k, shuffle=True, random_state=seed)`의 조각마다:

1. 훈련 조각으로만 `StandardScaler`를 `fit`하고, 훈련·검증 조각을 그 스케일러로 변환합니다.
2. `LogisticRegression(C=0.01)`을 훈련 조각에 학습합니다(`C`는 6장에서 다룹니다. 그대로 쓰세요).
3. 검증 조각의 사기 확률로 `roc_auc_score`를 계산합니다.

조각별 AUC를 `np.array`(길이 k)로 돌려줍니다. 결과는 `cross_val_score(make_pipeline(StandardScaler(), LogisticRegression(C=0.01)), ...)`와 같아야 합니다.

<details><summary>힌트</summary>

`for tr, va in StratifiedKFold(...).split(X, y):` 안에서 `sc = StandardScaler().fit(X[tr])`. 스케일러를 반복문 밖에서 전체 `X`로 맞추면 누수이고, 점검 셀이 알아챕니다.
</details>
"""),
("todo", """
def cv_auc(X, y, k, seed):
    pass   # 작성
""", """
def cv_auc(X, y, k, seed):
    scores = []
    for tr, va in StratifiedKFold(n_splits=k, shuffle=True, random_state=seed).split(X, y):
        sc = StandardScaler().fit(X[tr])
        m = LogisticRegression(C=0.01).fit(sc.transform(X[tr]), y[tr])
        scores.append(roc_auc_score(y[va], m.predict_proba(sc.transform(X[va]))[:, 1]))
    return np.array(scores)
"""),
("run", """
X0 = Xc_tmp.copy()
s8 = cv_auc(Xc_tmp, yc_tmp, 5, 0)
assert s8 is not None, "결과를 return 하세요"
assert np.array_equal(Xc_tmp, X0), "입력 배열이 바뀌었습니다"
assert np.shape(s8) == (5,), f"shape가 {np.shape(s8)}입니다. 조각마다 하나씩"
cv8 = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
ref = cross_val_score(make_pipeline(StandardScaler(), LogisticRegression(C=0.01)), Xc_tmp, yc_tmp, cv=cv8, scoring="roc_auc")
leak = cross_val_score(LogisticRegression(C=0.01), StandardScaler().fit_transform(Xc_tmp), yc_tmp, cv=cv8, scoring="roc_auc")
assert not np.allclose(ref, leak, rtol=0, atol=1e-9), "점검용 누수 계산이 정상 계산과 같습니다(점검 셀 문제)"
assert not np.allclose(s8, leak, rtol=0, atol=1e-9), "스케일러를 전체 데이터로 fit한 것 같습니다. 훈련 조각으로만 fit하세요"
assert np.allclose(s8, ref, rtol=0, atol=1e-9), f"{np.round(s8, 4)} ≠ cross_val_score {np.round(ref, 4)}"
cv3 = StratifiedKFold(n_splits=3, shuffle=True, random_state=7)
ref3 = cross_val_score(make_pipeline(StandardScaler(), LogisticRegression(C=0.01)), Xc_tmp, yc_tmp, cv=cv3, scoring="roc_auc")
s3 = cv_auc(Xc_tmp, yc_tmp, 3, 7)
assert np.shape(s3) == (3,) and np.allclose(s3, ref3, rtol=0, atol=1e-9), "k=3, seed=7로 불렀을 때 결과가 다릅니다. k와 seed를 그대로 쓰세요"
print("조각별 AUC", np.round(s8, 3), "평균", round(s8.mean(), 3), "표준편차", round(s8.std(ddof=1), 3))
print("통과")
"""),
("sol", """
`cross_val_score`에 파이프라인을 넘기면 조각마다 위 1~3을 해 준다. 직접 짜면 스케일러를 반복문 밖에서 한 번만 맞추는 실수가 흔한데, 그러면 검증 조각의 평균·표준편차가 훈련에 섞인다. 스케일러 누수는 이 데이터처럼 점수 차이가 작아 눈치채기 어렵지만, 특성 선택·결측 대체·타깃 인코딩처럼 정답이나 분포를 더 많이 쓰는 전처리일수록 차이가 커진다(원고 5-9절에서 무작위 데이터가 0.85). 그래서 규칙을 습관으로 지킨다. 결과는 평균과 표준편차(`ddof=1`)로 함께 보고한다.
"""),

("md", """
## 문제 9. 너무 좋은 검증 점수 (사례)

병원 팀이 흉부 X선 사진으로 폐렴을 분류했습니다. 환자 1000명에게서 사진 5000장(한 명당 여러 장)을 모아 **사진 단위로 무작위** 80 : 20으로 나눴고, 표준화는 훈련 데이터로만 했습니다. 검증 AUC는 0.99였지만, 새 환자들로 시험 운영하자 AUC가 0.75로 떨어졌습니다. 가장 알맞은 진단과 조치를 `q9`에 적으세요.

- A. 학습률이 너무 크다. 학습률을 줄이고 다시 학습한다.
- B. 같은 환자의 사진이 훈련과 검증에 나뉘어 들어가, 모델이 병이 아니라 환자를 알아보는 것으로도 맞힐 수 있었다. 환자 단위로 나누고(`GroupKFold` 등) 다시 평가한다.
- C. 모델이 너무 단순하다. 더 큰 모델로 바꾼다.
- D. AUC가 맞지 않는 지표다. 정확도로 다시 잰다.
"""),
("todo", """
q9 = None
""", """
q9 = "B"
"""),
("run", f"""
check("q9", q9, "{H('B')}")
"""),
("sol", """
검증은 아주 좋은데 새 데이터에서 무너지는 것은 누수의 전형이다. 한 환자의 사진들은 체형·촬영 기기·표시 문자처럼 병과 무관한 공통점이 많아서, 같은 환자가 훈련과 검증 양쪽에 있으면 "이 환자는 아까 폐렴이었지"로 맞힐 수 있다. 실제로 쓸 때는 처음 보는 환자이므로, 평가도 환자 단위로 나눠야 그 상황을 흉내 낸다. 학습률(A)이나 모델 크기(C)는 검증과 실제의 차이를 설명하지 못하고, 정확도(D)는 같은 누수를 그대로 안는다.
"""),

("md", """
## 문제 10. 상황별 지표 고르기 (사례)

각 상황에서 가장 먼저 볼 지표를 고르세요. 재현율 `R`, 정밀도 `P`, AUC `A`, MAE `M`, RMSE `S`. (a)~(e) 순서대로 이어 쓴 문자열을 `q10`에 적으세요.

(a) 희귀 질환 1차 선별 검사. 양성으로 나오면 정밀 검사를 하므로, 환자를 놓치는 것이 가장 나쁘다.
(b) 메일 자동 스팸 차단. 정상 메일이 스팸함으로 가면 고객이 중요한 메일을 놓친다.
(c) 임계값은 운영팀이 나중에 정한다. 지금은 후보 모델 세 개의 순위 매기는 능력만 비교한다.
(d) 배달 시간 예측. 가끔 사고로 몇 시간 늦은 기록이 섞여 있고, "평균 몇 분 틀린다"로 설명해야 한다.
(e) 다리 설계용 하중 예측. 대부분 잘 맞혀도 한 번 크게 틀리면 위험하다.
"""),
("todo", """
q10 = None
""", """
q10 = "RPAMS"
"""),
("run", f"""
check("q10", q10, "{H('RPAMS')}")
"""),
("sol", """
(a) FN(놓침)이 가장 비싸므로 재현율. 정밀 검사 부담이 너무 커지지 않게 정밀도 하한을 함께 둔다. (b) FP(정상 메일을 스팸으로)가 비싸므로 정밀도. (c) 임계값이 정해지지 않았으면 순서만 보는 AUC로 비교한다. (d) 이상치에 덜 흔들리고 단위가 분인 MAE. (e) 큰 오차를 크게 벌하는 RMSE. 실제로는 하나만 보지 않고 주 지표 하나에 보조 지표를 붙인다(원고 5-10절).
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 5에서 목표 재현율을 0.8, 0.95로 바꿔 정밀도와 경보 건수가 어떻게 변하는지 확인했다.
- [ ] 문제 8에서 스케일러를 반복문 밖에서 전체 데이터로 맞춰 보고, 점수가 얼마나 달라지는지 확인했다.
- [ ] 아직 쓰지 않은 카드 **테스트** 데이터(`Xc_te`, `yc_te`)로 문제 5에서 고른 임계값의 재현율을 한 번만 재 봤다.
- [ ] 원고 5-11절 선택 기준표의 다섯 줄을 내 말로 다시 적어 두었다.

다음 장(06장)에서는 이 장에서 빌려 쓴 로지스틱 회귀가 어떻게 확률을 내는지, 그리고 과적합을 줄이는 정규화(`C`)를 다룬다.
"""),
]
