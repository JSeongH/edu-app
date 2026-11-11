from hashlib import sha256


def H(v):
    """객관식·예측 답의 지문(문제지에 답이 그대로 보이지 않게)."""
    return sha256(str(v).strip().upper().encode()).hexdigest()[:12]


Q1 = [70, 95, [95, 85, 80], [85], 3, 4]

CELLS = [
("md", """
# 03장 실습. 표 데이터 다루기: pandas

**목표:** 이름표와 위치를 구분하고, 결측·범주를 처리하고, 표를 묶고 합쳐서 모델에 넣을 숫자 표를 만든다. 그 과정에서 오류 없이 틀리는 함정을 점검으로 확인한다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 함수 문제는 **입력 표를 바꾸지 않고** 새 표를 돌려준다. 점검 셀이 입력이 바뀌었는지도 본다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

권장 시간: 1시간 30분. 내려받기 없이 CPU로 1분 안에 끝난다.
"""),
("run", f"""
import hashlib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "Malgun Gothic"     # Windows 한글 글꼴
plt.rcParams["axes.unicode_minus"] = False

def check(name, value, digest):
    assert value is not None, f"{{name}}: 답을 적으세요"
    got = hashlib.sha256(str(value).strip().upper().encode()).hexdigest()[:12]
    assert got == digest, f"{{name}}: 다시 생각해 보세요"
    print(name, "통과")

# 가상의 쇼핑몰 데이터: 고객 300명, 주문 2000건
rng = np.random.default_rng(0)
n = 300
customers = pd.DataFrame({{
    "고객ID": np.arange(1001, 1001 + n),
    "도시": rng.choice(["서울", "부산", "대구", "인천", "광주"], size=n, p=[0.4, 0.2, 0.15, 0.15, 0.1]),
    "등급": rng.choice(["브론즈", "실버", "골드"], size=n, p=[0.5, 0.35, 0.15]),
    "나이": rng.integers(20, 70, size=n).astype(float),
    "방문수": rng.poisson(12, size=n),
}})
customers.loc[rng.random(n) < 0.12, "나이"] = np.nan

# 고객 표 원본: 주소를 바꾼 고객 8명이 새 줄로 한 번 더 들어 있다(아래쪽 줄이 최신)
moved = customers.sample(8, random_state=1).copy()
moved["도시"] = np.where(moved["도시"] == "서울", "부산", "서울")
customers_raw = pd.concat([customers, moved], ignore_index=True)

m = 2000
orders = pd.DataFrame({{
    "주문ID": np.arange(1, m + 1),
    "고객ID": rng.choice(np.r_[customers["고객ID"].to_numpy(), [9001, 9002, 9003]], size=m),
    "금액": (rng.lognormal(mean=9.8, sigma=0.5, size=m) // 100 * 100).astype(int),
}})
orders.loc[[17, 640, 1500], "금액"] = [2_500_000, 1_800_000, 3_000_000]   # 큰 주문 몇 건

print("customers", customers.shape, "/ customers_raw", customers_raw.shape, "/ orders", orders.shape)
print(customers.head())
"""),

("md", """
## 문제 1. 이름표와 위치 (개념)

```python
t = pd.DataFrame({"점수": [70, 95, 80, 60, 85]})      # index 0~4
top = t.sort_values("점수", ascending=False)
```

아래 결과를 **실행하지 말고** 예측해 (a)~(f) 순서대로 리스트 `q1`에 적으세요. 리스트 결과는 리스트로 적습니다.

(a) `top.loc[0, "점수"]`
(b) `top["점수"].iloc[0]`
(c) `top.loc[1:2, "점수"].tolist()`
(d) `top["점수"].iloc[1:2].tolist()`
(e) `top["점수"].idxmin()`
(f) `top["점수"].argmin()`

예: `q1 = [1, 2, [3, 4], [5], 6, 7]`

<details><summary>힌트</summary>

먼저 `top`의 행 순서와 각 행의 이름표를 종이에 적으세요. `loc` 슬라이스는 **지금 순서에서** 이름표 1이 있는 곳부터 이름표 2가 있는 곳까지(끝 포함)입니다. `idx…`는 이름표, `arg…`는 위치를 줍니다.
</details>
"""),
("todo", """
q1 = None
""", f"""
q1 = {Q1}
"""),
("run", f"""
check("q1", q1, "{H(Q1)}")
t = pd.DataFrame({{"점수": [70, 95, 80, 60, 85]}})
top = t.sort_values("점수", ascending=False)
print(top)
"""),
("sol", """
정렬 뒤 행 순서는 이름표 1(95), 4(85), 2(80), 0(70), 3(60)이다. (a) 이름표 0 → 70. (b) 맨 위 → 95. (c) 지금 순서에서 이름표 1부터 2까지 끝 포함 → 1, 4, 2행 → `[95, 85, 80]`. 이름표 4가 사이에 끼는 것이 함정이다. (d) 위치 1 하나(끝 제외) → `[85]`. (e) 최솟값 60의 이름표 → 3. (f) 같은 값의 위치 → 4. "1등"·"꼴찌"는 위치(`iloc`)로, 원래 행을 찾을 때는 이름표(`loc`)로 읽는다.
"""),

("md", """
## 문제 2. 조건 필터와 대입 (코드)

두 함수를 쓰세요. 둘 다 **입력 표를 바꾸지 않습니다.**

1. `select_targets(df)`: 도시가 서울 또는 부산이고 방문수가 10 이상 20 이하인 고객의 `["고객ID", "도시", "방문수"]` 열. 방문수가 많은 순, 같으면 고객ID가 작은 순으로 정렬하고 index는 0부터 다시 매깁니다.
2. `give_coupon(df)`: `df`의 복사본에 `쿠폰` 열을 더해 돌려줍니다. 기본 0, 등급이 골드**이거나** 방문수가 25 이상이면 3000.

<details><summary>힌트</summary>

조건마다 괄호, `isin`, `between`. 정렬은 `sort_values(["방문수", "고객ID"], ascending=[False, True])`, 다시 매기기는 `reset_index(drop=True)`. 대입은 `out.loc[조건, "쿠폰"] = 3000` 한 번으로 씁니다. `out[조건]["쿠폰"] = 3000`은 원본을 바꾸지 않습니다.
</details>
"""),
("todo", """
def select_targets(df):
    pass   # 작성

def give_coupon(df):
    pass   # 작성
""", """
def select_targets(df):
    mask = df["도시"].isin(["서울", "부산"]) & df["방문수"].between(10, 20)
    out = df.loc[mask, ["고객ID", "도시", "방문수"]]
    return out.sort_values(["방문수", "고객ID"], ascending=[False, True]).reset_index(drop=True)

def give_coupon(df):
    out = df.copy()
    out["쿠폰"] = 0
    out.loc[(out["등급"] == "골드") | (out["방문수"] >= 25), "쿠폰"] = 3000
    return out
"""),
("run", """
before = customers.copy()
shuffled = customers.sample(frac=1, random_state=2)                # 섞은 표를 넣어 본다
shuffled_before = shuffled.copy()
sel = select_targets(shuffled)
assert sel is not None, "select_targets: 결과를 return 하세요"
assert shuffled.equals(shuffled_before), "입력 표가 바뀌었습니다(inplace=True 등을 쓰지 마세요)"
assert list(sel.columns) == ["고객ID", "도시", "방문수"], f"열이 {list(sel.columns)}입니다"
assert set(sel["도시"]) <= {"서울", "부산"}, "서울·부산 외 도시가 있습니다"
assert sel["방문수"].between(10, 20).all(), "방문수 10~20 밖의 행이 있습니다(between은 양 끝 포함)"
ref = customers[customers["도시"].isin(["서울", "부산"]) & customers["방문수"].between(10, 20)]
assert len(sel) == len(ref), f"행 수가 {len(sel)}입니다. {len(ref)}여야 합니다"
assert list(sel.index) == list(range(len(sel))), "index를 0부터 다시 매기세요"
key = list(zip(-sel["방문수"], sel["고객ID"]))
assert key == sorted(key), "정렬이 다릅니다. 방문수 내림차순, 같으면 고객ID 오름차순"

cp = give_coupon(customers)
assert cp is not None, "give_coupon: 결과를 return 하세요"
assert customers.equals(before), "입력 표가 바뀌었습니다. 복사본에 열을 더하세요"
assert "쿠폰" in cp.columns, "쿠폰 열이 없습니다"
want = np.where((customers["등급"] == "골드") | (customers["방문수"] >= 25), 3000, 0)
assert (cp["쿠폰"].to_numpy() == want).all(), "쿠폰 값이 다릅니다. 연쇄 대입(out[조건][\\"쿠폰\\"] = ...)은 값을 바꾸지 않습니다"
print(sel.head(), "\\n쿠폰 대상", int((cp["쿠폰"] > 0).sum()), "명")
print("통과")
"""),
("sol", """
`&`·`isin`·`between`으로 마스크를 만들고 `loc[마스크, 열목록]`으로 행과 열을 함께 고른다. 정렬 기준이 여러 개면 리스트로 주고 방향도 리스트로 준다. 정렬·필터 뒤 index는 원래 이름표가 남아 있으므로 `reset_index(drop=True)`로 다시 매긴다. 쿠폰은 `copy()`한 표에 `loc` 한 번으로 대입한다. `out[조건]["쿠폰"] = 3000`은 `out[조건]`이 만든 새 표를 고치고 버리므로 모두 0으로 남는다(pandas 3 Copy-on-Write).
"""),

("md", """
## 문제 3. 결측 채우기는 훈련 기준으로 (코드)

`fill_age(train, test)`를 쓰세요. `(train_결과, test_결과)` 두 표를 돌려줍니다.

- 두 표 모두 `나이_결측` 열(결측이면 1, 아니면 0, 정수)을 더합니다.
- 두 표 모두 `나이`의 결측을 **train의 나이 중앙값**으로 채웁니다.
- 입력 표는 바꾸지 않습니다.

<details><summary>힌트</summary>

결측 표시를 **먼저** 만들고 나서 채워야 합니다. 채운 뒤에는 결측이 없으니까요. 중앙값은 `train["나이"].median()` 한 번만 구합니다.
</details>
"""),
("todo", """
def fill_age(train, test):
    pass   # 작성
""", """
def fill_age(train, test):
    med = train["나이"].median()
    out = []
    for part in (train, test):
        part = part.copy()
        part["나이_결측"] = part["나이"].isna().astype(int)
        part["나이"] = part["나이"].fillna(med)
        out.append(part)
    return out[0], out[1]
"""),
("run", """
tr = pd.DataFrame({"나이": [20, np.nan, 30, 70]})
te = pd.DataFrame({"나이": [np.nan, 70, 80]})            # 훈련 중앙값 30, 훈련 평균 40, 테스트 중앙값 75
tr0, te0 = tr.copy(), te.copy()
res = fill_age(tr, te)
assert res is not None, "결과를 return 하세요"
a, b = res
assert tr.equals(tr0) and te.equals(te0), "입력 표가 바뀌었습니다"
assert "나이_결측" in a.columns and "나이_결측" in b.columns, "나이_결측 열이 없습니다"
assert a["나이_결측"].tolist() == [0, 1, 0, 0] and b["나이_결측"].tolist() == [1, 0, 0], "결측 표시가 다릅니다. 채우기 전에 만들었나요?"
assert pd.api.types.is_integer_dtype(b["나이_결측"]), "나이_결측은 정수(astype(int))로 만드세요"
assert b["나이"].tolist()[0] == 30, f"테스트 결측을 {b['나이'].tolist()[0]}로 채웠습니다. 훈련 중앙값(30)이어야 합니다"
assert a["나이"].tolist() == [20, 30, 30, 70], "훈련 결측도 훈련 중앙값으로 채우세요"
c_tr, c_te = customers.iloc[:200], customers.iloc[200:]
A, B = fill_age(c_tr, c_te)
assert A["나이"].isna().sum() == 0 and B["나이"].isna().sum() == 0, "결측이 남았습니다"
assert B["나이_결측"].sum() == c_te["나이"].isna().sum(), "결측 표시 개수가 다릅니다"
print("훈련 중앙값", c_tr["나이"].median(), "/ 테스트 결측", int(B["나이_결측"].sum()), "개 채움")
print("통과")
"""),
("sol", """
중앙값은 훈련 표에서 한 번만 구하고 두 표에 같은 값을 쓴다. 테스트 중앙값으로 채우면 테스트 정보를 쓰는 셈이고, 실제 서비스에서는 예측할 데이터가 한 건씩 들어오므로 "테스트 중앙값"이 존재하지도 않는다. 결측 표시 열은 채우기 전에 만들어야 한다. sklearn에서는 `SimpleImputer(strategy="median", add_indicator=True)`를 훈련에 `fit`, 둘 다에 `transform`하면 같다(5·9장).
"""),

("md", """
## 문제 4. 기술 통계 참/거짓 (개념)

`x = pd.Series([3, 5, 5, 6, 8, 9, 100])`일 때 맞으면 `O`, 틀리면 `X`. (a)~(e) 순서대로 이어 쓴 문자열을 `q4`에 적으세요. 예: `"OXXOX"`

(a) 100을 1000으로 바꿔도 `x.median()`은 그대로다.
(b) `x.std()`와 `np.std(x.to_numpy())`는 같은 값이다.
(c) `x.quantile(0.5)`와 `x.median()`은 같은 값이다.
(d) 평균이 중앙값보다 훨씬 크면 큰 값 쪽으로 꼬리가 길거나 큰 이상치가 있을 수 있다.
(e) 결측(`NaN`)이 하나라도 있는 열의 `mean()`은 `NaN`이 된다.
"""),
("todo", """
q4 = None
""", """
q4 = "OXOOX"
"""),
("run", f"""
check("q4", q4, "{H('OXOOX')}")
x = pd.Series([3, 5, 5, 6, 8, 9, 100])
print("(a)", x.median(), x.replace(100, 1000).median())
print("(b)", round(x.std(), 3), round(np.std(x.to_numpy()), 3))
print("(c)", x.quantile(0.5), x.median())
print("(d) 평균", round(x.mean(), 2), "중앙값", x.median())
print("(e)", pd.Series([1, np.nan, 3]).mean())
"""),
("sol", """
(a) 중앙값은 가운데 순서의 값이라 가장 큰 값이 더 커져도 그대로다. (b) pandas `std()`는 N − 1, NumPy `np.std`는 N으로 나눠 다르다(`ddof`). (c) 중앙값은 0.5 분위수다. (d) 평균은 큰 값에 끌려가므로 평균 ≫ 중앙값은 오른쪽 꼬리·이상치의 신호다. (e) pandas 집계는 기본으로 결측을 건너뛴다(`skipna=True`). 그래서 결측 비율은 `isna().sum()`으로 따로 확인해야 한다.
"""),

("md", """
## 문제 5. 훈련 범주 기준 원-핫 (코드)

`one_hot(train_col, test_col)`을 쓰세요. 두 Series를 받아 `(train_결과, test_결과)` 두 DataFrame을 돌려줍니다.

- 열 이름은 **train에 나온 범주**를 가나다순으로 정렬한 것(접두어 없음). 두 결과의 열이 같아야 합니다.
- 값은 정수 0/1. train에 없던 범주는 모든 열이 0입니다.
- 각 결과의 index는 입력 Series의 index와 같습니다.

`pd.get_dummies` + `reindex`나 sklearn `OneHotEncoder(handle_unknown="ignore")` 중 편한 것을 쓰세요.

<details><summary>힌트</summary>

`cols = pd.get_dummies(train_col, dtype=int).columns`로 열 목록을 정하고, test는 `pd.get_dummies(test_col, dtype=int).reindex(columns=cols, fill_value=0)`. `get_dummies`는 열을 정렬해서 만듭니다.
</details>
"""),
("todo", """
def one_hot(train_col, test_col):
    pass   # 작성
""", """
def one_hot(train_col, test_col):
    tr = pd.get_dummies(train_col, dtype=int)
    te = pd.get_dummies(test_col, dtype=int).reindex(columns=tr.columns, fill_value=0)
    return tr, te
"""),
("run", """
s_tr = pd.Series(["서울", "부산", "서울", "대구"], index=[10, 11, 12, 13])
s_te = pd.Series(["광주", "부산", "제주"], index=[20, 21, 22])
res = one_hot(s_tr, s_te)
assert res is not None, "결과를 return 하세요"
a, b = res
assert list(a.columns) == ["대구", "부산", "서울"], f"훈련 열이 {list(a.columns)}입니다"
assert list(a.index) == [10, 11, 12, 13], "훈련 index가 입력과 다릅니다"
assert a.to_numpy().tolist() == [[0, 0, 1], [0, 1, 0], [0, 0, 1], [1, 0, 0]], "훈련 결과 값이 다릅니다"
assert list(b.columns) == list(a.columns), f"테스트 열 {list(b.columns)}이 훈련 열과 다릅니다. 열 목록은 훈련에서 정하세요"
assert list(b.index) == [20, 21, 22], "테스트 index가 입력과 다릅니다"
assert b.loc[20].sum() == 0 and b.loc[22].sum() == 0, "처음 보는 범주(광주·제주)는 모든 열이 0이어야 합니다"
assert b.loc[21, "부산"] == 1, "부산 행은 부산 열이 1이어야 합니다"
assert all(pd.api.types.is_integer_dtype(t) for t in list(a.dtypes) + list(b.dtypes)), "값을 정수 0/1로 만드세요(dtype=int)"
from sklearn.preprocessing import OneHotEncoder
c_tr, c_te = customers["도시"].iloc[:200], customers["도시"].iloc[200:]
A, B = one_hot(c_tr, c_te)
enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(c_tr.to_frame())
assert np.array_equal(A.to_numpy(), enc.transform(c_tr.to_frame())), "훈련 결과가 OneHotEncoder 결과와 다릅니다"
assert np.array_equal(B.to_numpy(), enc.transform(c_te.to_frame())), "테스트 결과가 OneHotEncoder 결과와 다릅니다"
assert A.index.equals(c_tr.index) and B.index.equals(c_te.index), "결과 index가 입력과 다릅니다"
print(b)
print("통과")
"""),
("sol", """
범주 목록(열)은 훈련 데이터에서 한 번 정하고, 테스트는 그 열에 맞춘다. `reindex(columns=..., fill_value=0)`은 훈련에 없던 열(광주·제주)을 버리고 테스트에 없던 열(대구·서울)을 0으로 만든다. 처음 보는 범주가 모두 0인 행은 "아는 범주 어디에도 속하지 않음"이라는 뜻이고, 행을 빼지 않으므로 제출 행 수도 그대로다. `OneHotEncoder(handle_unknown="ignore")`가 같은 일을 하며, 9장에서 `ColumnTransformer`에 넣어 쓴다.
"""),

("md", """
## 문제 6. 그룹 집계와 transform (코드)

1. `city_summary(df)`: 도시별 `고객수`(행 수), `평균나이`(결측 제외 평균), `방문수합`을 열로 갖는 DataFrame. index는 도시(가나다순), 열 순서는 `["고객수", "평균나이", "방문수합"]`.
2. `visit_gap(df)`: 고객마다 `방문수 − 같은 도시 고객의 평균 방문수`인 Series. index는 `df`와 같습니다.

<details><summary>힌트</summary>

`df.groupby("도시").agg(고객수=("고객ID", "size"), 평균나이=("나이", "mean"), 방문수합=("방문수", "sum"))`. 행마다 그룹 평균을 붙이려면 `groupby(...)["방문수"].transform("mean")`.
</details>
"""),
("todo", """
def city_summary(df):
    pass   # 작성

def visit_gap(df):
    pass   # 작성
""", """
def city_summary(df):
    return df.groupby("도시").agg(고객수=("고객ID", "size"), 평균나이=("나이", "mean"),
                                  방문수합=("방문수", "sum"))

def visit_gap(df):
    return df["방문수"] - df.groupby("도시")["방문수"].transform("mean")
"""),
("run", """
summ = city_summary(customers)
assert summ is not None, "city_summary: 결과를 return 하세요"
assert list(summ.columns) == ["고객수", "평균나이", "방문수합"], f"열이 {list(summ.columns)}입니다"
assert list(summ.index) == sorted(customers["도시"].unique()), "index가 도시 가나다순이 아닙니다"
seoul = customers[customers["도시"] == "서울"]
assert summ.loc["서울", "고객수"] == len(seoul), "고객수는 결측을 포함한 행 수(size)입니다"
assert np.isclose(summ.loc["서울", "평균나이"], seoul["나이"].dropna().mean()), "평균나이가 다릅니다(결측 제외 평균)"
assert summ.loc["서울", "방문수합"] == seoul["방문수"].sum(), "방문수합이 다릅니다"
assert summ["고객수"].sum() == len(customers), "고객수 합이 전체 고객 수와 다릅니다"
shuffled = customers.sample(frac=1, random_state=3)
gap = visit_gap(shuffled)
assert gap is not None, "visit_gap: 결과를 return 하세요"
assert gap.index.equals(shuffled.index), "visit_gap 결과의 index가 입력과 다릅니다"
ref = shuffled["방문수"] - shuffled["도시"].map(shuffled.groupby("도시")["방문수"].mean())
assert np.allclose(gap, ref), "값이 다릅니다. 같은 도시 평균을 뺐나요?"
assert np.allclose(gap.groupby(shuffled["도시"]).mean(), 0), "도시마다 gap 평균이 0이어야 합니다"
print(summ.round(1))
print("통과")
"""),
("sol", """
`agg`의 이름 붙인 집계로 열 이름과 순서를 한 번에 정한다. `size`는 결측 포함 행 수, `mean`은 결측을 건너뛴다. `transform("mean")`은 그룹 평균을 원래 행마다 붙여 입력과 같은 index의 Series를 돌려주므로 바로 뺄 수 있다. 섞은 표로 점검한 것은 위치로 맞추는 실수(예: 결과를 `.to_numpy()`로 바꿔 순서가 꼬이는 것)를 잡기 위해서다. 그룹마다 gap 평균이 0인지 확인하는 것처럼 결과의 성질로 검산한다.
"""),

("md", """
## 문제 7. 중복 키 정리 후 병합 (코드)

`customers_raw`에는 주소를 바꾼 고객이 새 줄로 한 번 더 들어 있습니다(아래쪽 줄이 최신). `orders`의 고객ID 중 몇 개는 고객 표에 없습니다.

1. `attach_customer(orders, customers_raw)`: 고객ID마다 **마지막 줄만** 남긴 고객 표의 `도시`·`등급`을 주문에 붙입니다. 주문은 하나도 빠지거나 늘면 안 되고(고객 표에 없는 주문은 도시·등급이 결측), 결과의 index는 0부터, 행 순서는 `orders`와 같습니다. `validate`로 키 중복을 확인하세요.
2. `sales_by_city(merged)`: 도시별 금액 합계 Series. 도시가 결측인 주문은 `"미확인"`으로 묶습니다.

<details><summary>힌트</summary>

`drop_duplicates("고객ID", keep="last")` → `orders.merge(..., on="고객ID", how="left", validate="many_to_one")`. 결측 도시는 `fillna("미확인")` 후 `groupby`하거나 `groupby(..., dropna=False)`를 씁니다.
</details>
"""),
("todo", """
def attach_customer(orders, customers_raw):
    pass   # 작성

def sales_by_city(merged):
    pass   # 작성
""", """
def attach_customer(orders, customers_raw):
    latest = customers_raw.drop_duplicates("고객ID", keep="last")[["고객ID", "도시", "등급"]]
    return orders.merge(latest, on="고객ID", how="left", validate="many_to_one")

def sales_by_city(merged):
    return merged.assign(도시=merged["도시"].fillna("미확인")).groupby("도시")["금액"].sum()
"""),
("run", """
print("고객 표 중복 고객ID:", int(customers_raw["고객ID"].duplicated().sum()), "개")
mg = attach_customer(orders, customers_raw)
assert mg is not None, "attach_customer: 결과를 return 하세요"
assert len(mg) == len(orders), f"행 수가 {len(orders)} → {len(mg)}입니다. 중복 키 때문에 늘었거나 inner로 빠졌습니다"
assert mg["금액"].sum() == orders["금액"].sum(), "금액 합계가 원래 주문과 다릅니다"
assert (mg["주문ID"].to_numpy() == orders["주문ID"].to_numpy()).all(), "행 순서가 orders와 다릅니다"
assert list(mg.index) == list(range(len(mg))), "index는 0부터여야 합니다"
assert {"도시", "등급"} <= set(mg.columns), "도시·등급 열이 없습니다"
latest = customers_raw.groupby("고객ID").tail(1).set_index("고객ID")
known = mg["고객ID"].isin(latest.index)
moved_ids = customers_raw.loc[customers_raw["고객ID"].duplicated(), "고객ID"]
sub = mg[mg["고객ID"].isin(moved_ids)]
assert (sub["도시"].to_numpy() == latest.loc[sub["고객ID"], "도시"].to_numpy()).all(), "주소를 바꾼 고객은 마지막 줄(최신) 도시여야 합니다"
for col in ("도시", "등급"):
    assert (mg.loc[known, col].to_numpy() == latest.loc[mg.loc[known, "고객ID"], col].to_numpy()).all(), f"{col} 값이 고객 표(최신 줄)와 다른 주문이 있습니다"
assert (~known).sum() > 0 and mg.loc[~known, ["도시", "등급"]].isna().all().all(), "고객 표에 없는 주문은 도시·등급이 결측이어야 합니다"
sales = sales_by_city(mg)
assert sales is not None, "sales_by_city: 결과를 return 하세요"
assert "미확인" in sales.index, "도시 결측 주문이 '미확인'으로 묶이지 않았습니다(groupby는 기본으로 결측을 버립니다)"
ref_city = orders["고객ID"].map(latest["도시"]).fillna("미확인")
ref_sales = orders.groupby(ref_city)["금액"].sum()
assert sorted(sales.index) == sorted(ref_sales.index), f"도시 목록이 {sorted(sales.index)}입니다"
assert (sales.reindex(ref_sales.index) == ref_sales).all(), "도시별 매출이 다릅니다"
print(sales.sort_values(ascending=False))
print("통과")
"""),
("sol", """
중복 고객을 그대로 두고 병합하면 그 고객의 주문이 줄 수만큼 복제되어 행 수와 매출이 오류 없이 늘어난다. 어느 줄을 남길지(여기서는 최신인 마지막 줄)를 정해 `drop_duplicates`로 정리하고, `validate="many_to_one"`을 걸어 두면 정리를 빠뜨렸을 때 `MergeError`가 난다. `how="left"`로 주문을 모두 남기고, 병합 뒤 행 수·합계·행 순서를 확인한다. `groupby`는 기본으로 결측 키를 버리므로 결측 도시를 이름 붙여 묶지 않으면 합계가 전체 매출보다 작아진다.
"""),

("md", """
## 문제 8. IQR 규칙으로 이상치 후보 찾기 (코드)

`iqr_outliers(s)`를 쓰세요. 숫자 Series를 받아, Q1 − 1.5×IQR보다 작거나 Q3 + 1.5×IQR보다 큰 값이면 `True`인 불리언 Series를 돌려줍니다(index는 입력과 같음). Q1·Q3는 pandas `quantile` 기본값을 씁니다.

점검 셀은 주문 금액에 적용한 뒤 히스토그램과 상자 그림을 그립니다.

<details><summary>힌트</summary>

`q1, q3 = s.quantile(0.25), s.quantile(0.75)`, `iqr = q3 - q1`. 두 조건을 `|`로 묶고 각각 괄호를 칩니다.
</details>
"""),
("todo", """
def iqr_outliers(s):
    pass   # 작성
""", """
def iqr_outliers(s):
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    return (s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)
"""),
("run", """
small = pd.Series([-50, 3, 5, 5, 6, 8, 9, 120], index=list("abcdefgh"))
o = iqr_outliers(small)
assert o is not None, "결과를 return 하세요"
assert isinstance(o, pd.Series), "Series로 돌려주세요(.to_numpy() 등으로 바꾸지 않기)"
assert o.index.equals(small.index), "index가 입력과 다릅니다"
assert o.dtype == bool, f"dtype이 {o.dtype}입니다. 불리언 Series를 돌려주세요"
assert o.tolist() == [True, False, False, False, False, False, False, True], "작은 쪽과 큰 쪽 이상치를 모두 찾아야 합니다"
amt = orders["금액"]
out = iqr_outliers(amt)
q1, q3 = amt.quantile([0.25, 0.75])
assert out.equals((amt < q1 - 1.5 * (q3 - q1)) | (amt > q3 + 1.5 * (q3 - q1))), "주문 금액에서 결과가 다릅니다"
print("주문 금액 이상치 후보", int(out.sum()), "건 / 평균", round(amt.mean()), "중앙값", amt.median())
fig, axes = plt.subplots(1, 2, figsize=(10, 3))
amt.plot.hist(bins=50, ax=axes[0], title="주문 금액 (전체)")
amt[~out].plot.box(ax=axes[1], title="이상치 후보를 뺀 주문 금액")
plt.show()
print("통과")
"""),
("sol", """
IQR은 가운데 50%의 폭이라 큰 값 몇 개에 흔들리지 않으므로, 평균·표준편차 기준(평균 ± 3σ)보다 이상치에 강하다. 주문 금액처럼 오른쪽 꼬리가 긴 분포에서는 정상적인 큰 주문도 후보로 많이 잡힌다. 그래서 "후보"이고, 지우기 전에 입력 오류인지(180만~300만 원 주문 3건) 실제 큰 고객인지 확인한다. 히스토그램에서 큰 주문 몇 건 때문에 대부분의 주문이 왼쪽 막대 하나로 뭉개지는 것도 보인다. 이런 열은 로그 변환(`np.log1p`)을 하면 분포가 펴진다(9장).
"""),

("md", """
## 문제 9. 병합 뒤 매출이 부풀었다 (사례)

동료가 주문 1000건 표를 고객 표와 `merge(on="고객ID", how="left")`로 합쳐 도시별 매출을 냈습니다. 합친 표는 1092행이고 매출 합계가 원래보다 9% 많습니다. 오류는 없었습니다. 가장 알맞은 진단과 조치를 `q9`에 적으세요.

- A. 고객 표에 같은 고객ID가 여러 줄 있어 그 고객의 주문이 복제됐다. `customers["고객ID"].duplicated().sum()`으로 확인하고, 남길 줄을 정해 중복을 정리한 뒤 `validate="many_to_one"`을 걸고 행 수·합계를 다시 확인한다.
- B. `how="left"`는 고객 표에 없는 주문을 두 번 넣는다. `how="inner"`로 바꾸면 된다.
- C. 금액 열에 결측이 있어서 합계가 커졌다. `fillna(0)`을 하면 된다.
- D. `merge`는 행 수를 바꾸지 않으므로 그룹 집계 쪽 버그다. `groupby` 대신 피벗 표를 쓴다.
"""),
("todo", """
q9 = None
""", """
q9 = "A"
"""),
("run", f"""
check("q9", q9, "{H('A')}")
"""),
("sol", """
`how="left"`는 왼쪽 행을 모두 남길 뿐 늘리지 않는다. 행이 늘어나는 것은 오른쪽 키가 중복될 때뿐이다(B 오답). `inner`는 짝 없는 주문을 지워 오히려 매출이 줄어든다. 결측은 합계를 키우지 않는다(`sum`은 결측을 건너뜀, C 오답). `merge`는 키 중복이면 행 수를 바꾼다(D 오답). 병합 뒤 "행 수와 합계가 그대로인가"를 한 줄로 확인하는 습관이 이 오류를 바로 잡는다.
"""),

("md", """
## 문제 10. 열마다 인코딩 고르기 (사례)

선형 회귀(4장)로 주문 금액을 예측하려고 합니다. 각 열을 어떻게 할지 고르세요. 원-핫이면 `O`, 순서를 정한 정수 매핑이면 `N`, 특성에서 빼면 `X`. (a)~(d) 순서대로 이어 쓴 문자열을 `q10`에 적으세요.

(a) 지역: 서울·부산·대구·광주
(b) 옷 사이즈: S·M·L·XL. 지난 자료를 보면 사이즈가 한 단계 커질 때마다 주문 금액이 거의 같은 폭으로 늘었다.
(c) 회원번호: 고객마다 다른 정수(1000001, 1000002, …)
(d) 결제 수단: 카드·현금·간편결제. 앞으로 훈련 데이터에 없던 "포인트 결제"가 들어올 수 있다.
"""),
("todo", """
q10 = None
""", """
q10 = "ONXO"
"""),
("run", f"""
check("q10", q10, "{H('ONXO')}")
"""),
("sol", """
(a) 순서 없는 범주라 정수로 바꾸면 없는 순서·간격이 생긴다 → 원-핫. (b) S < M < L < XL 순서가 있고 단계마다 효과가 거의 같으므로 `{"S": 0, "M": 1, "L": 2, "XL": 3}`처럼 직접 정한 정수. 선형 모델은 정수 한 칸마다 같은 크기의 효과를 주므로(등간격 가정) 이 조건이 맞을 때 열 하나로 충분하다. 단계마다 효과가 크게 달랐다면(예: XL만 훨씬 비쌈) 순서형이라도 원-핫이 더 맞다. 가나다(알파벳)순 자동 매기기는 L < M < S < XL로 순서가 틀린다. (c) 숫자로 적혀 있지만 이름표다. 크기에 뜻이 없고, 새 고객에게는 처음 보는 값이므로 특성에서 뺀다. 원-핫하면 고객 수만큼 열이 생긴다. (d) 순서 없는 범주 → 원-핫. 처음 보는 범주는 `handle_unknown="ignore"`로 모두 0을 만들어 예측 행이 빠지지 않게 한다.
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 2의 `give_coupon`을 연쇄 대입으로 바꿔 보고 어떤 점검이 실패하는지 확인했다.
- [ ] 문제 7에서 `drop_duplicates`를 빼면 행 수가 몇으로 늘고 `validate`가 어떤 오류를 내는지 확인했다.
- [ ] 원고 3-11절 선택 기준표의 다섯 줄을 내 말로 다시 적어 두었다.

다음 장(04장)에서는 이렇게 만든 숫자 표 `X`와 정답 `y`로 선형 회귀를 직접 학습시킨다.
"""),
]
