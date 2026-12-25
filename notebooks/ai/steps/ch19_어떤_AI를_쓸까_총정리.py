from hashlib import sha256


def H(v):
    """Digest of a choice answer so the problem notebook does not show it."""
    return sha256(str(v).strip().upper().encode()).hexdigest()[:12]


# Fixed result table: chapter 19-5/19-6/19-7 outputs (validation accuracy for seeds 0/1/2, largest stored size MB,
# largest one-image latency ms over seeds). Copied from the manuscript; the check cells use only these fixed values.
FIXED = {
    100: {
        '로지스틱': {'acc': [0.789, 0.8005, 0.789], 'mb': 0.032165, 'ms': 0.152, 'explain': '픽셀 가중치'},
        'HGB': {'acc': [0.7945, 0.788, 0.791], 'mb': 2.471233, 'ms': 4.007, 'explain': None},
        'MLP': {'acc': [0.7875, 0.796, 0.7915], 'mb': 0.409309, 'ms': 0.07, 'explain': None},
        'CNN': {'acc': [0.7915, 0.796, 0.805], 'mb': 0.039189, 'ms': 0.288, 'explain': None},
    },
    1000: {
        '로지스틱': {'acc': [0.8355, 0.8325, 0.845], 'mb': 0.032165, 'ms': 0.181, 'explain': '픽셀 가중치'},
        'HGB': {'acc': [0.8605, 0.858, 0.8625], 'mb': 2.82797, 'ms': 5.031, 'explain': None},
        'MLP': {'acc': [0.857, 0.8465, 0.862], 'mb': 0.409309, 'ms': 0.051, 'explain': None},
        'CNN': {'acc': [0.8805, 0.88, 0.884], 'mb': 0.039189, 'ms': 0.245, 'explain': None},
    },
}

CELLS = [
("md", """
# 19장 실습. 어떤 AI를 쓸까 총정리

**목표:** 카드 문장을 숫자 합격 기준으로 바꾸고, 최빈값 기준선(동률 규칙)과 후보 네 개(로지스틱·HGB·MLP·CNN)를 원고와 같은 평가 계약으로 학습한 뒤, 매개변수 × 바이트와 실제 저장 크기, 1장 지연(측정값 목록과 중앙값)을 잰다. 정확도 표준오차와 판정 함수를 직접 만들고, **원고의 고정 결과 표**로 예산 거르기와 카드 A·B·C 선택을 한 뒤, 제출 틀을 채워 점검한다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 점검 셀은 **키·단위·shape·계산값·함수 동작(고정 입력)** 만 본다. 내가 잰 정확도·지연·학습 시간은 PC와 시드에 따라 달라지므로 점검하지 않는다. 판정과 카드 선택은 원고의 고정 결과 표로 점검한다.
- 함수 문제는 **입력을 바꾸지 않는다.**
- 뒤 문제가 앞 문제의 함수를 쓴다. 순서대로 푼다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

**데이터:** 12장에서 내려받은 Fashion-MNIST를 그대로 쓴다. 새로 내려받을 것은 없다. 이 노트북은 환경 변수 `EDU_DATA_DIR`에 폴더가 있으면 그 폴더를, 없으면 `~/.cache/edu-app/data`를 읽는다. 아직 받지 않았다면 터미널에서:

```bash
python -c "import os; from pathlib import Path; from torchvision.datasets import FashionMNIST; FashionMNIST(os.environ.get('EDU_DATA_DIR', str(Path.home() / '.cache' / 'edu-app' / 'data')), download=True)"
```

**노트북 전용 설정:** 분할·표준화·학습 조건(예산 안 20% 조기 종료, Adam 1e-3, 배치 64, 인내 5)은 원고 19-5절과 같다. 원고는 n = 100·1,000과 시드 3개를 모두 학습했지만(약 8분), 노트북은 **n = 100, 시드 하나(`SEED = 1`)** 만 학습한다(약 30초). 공식 테스트 세트는 쓰지 않는다.

권장 시간: 1시간 10분. 해설 노트북 전체 실행은 CPU에서 1분 안팎이다(HGB 학습과 지연 측정이 대부분).
"""),
("run", """
import copy, hashlib, io, math, os, pickle, time, warnings
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torchvision.datasets import FashionMNIST
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits

def check(name, value, digest):
    assert value is not None, f"{name}: 답을 적으세요"
    got = hashlib.sha256(str(value).strip().upper().encode()).hexdigest()[:12]
    assert got == digest, f"{name}: 다시 생각해 보세요"
    print(name, "통과")

SEED, N = 1, 100                                     # the manuscript uses seeds 0-2 and n = 100, 1,000
torch.set_num_threads(4)
DATA = os.environ.get("EDU_DATA_DIR") or str(Path.home() / ".cache" / "edu-app" / "data")
train_full = FashionMNIST(DATA, train=True, download=False)
KO = ["티셔츠/상의", "바지", "풀오버", "드레스", "코트", "샌들", "셔츠", "운동화", "가방", "앵클부츠"]
SHIRT = 6
labels = train_full.targets.numpy()
idx_pool, idx_va = train_test_split(np.arange(len(labels)), test_size=2_000, stratify=labels, random_state=0)
X01 = train_full.data.float() / 255
MEAN, STD = X01[idx_pool].mean().item(), X01[idx_pool].std().item()
XS = ((X01 - MEAN) / STD).unsqueeze(1)
X_va, y_va = XS[idx_va], labels[idx_va]
del X01

def budget(n, seed):
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.permutation(idx_pool[labels[idx_pool] == k])[:n] for k in range(10)])

AXES = {"데이터 종류", "라벨 양", "라벨 유무", "설명 필요성", "지연", "비용", "정확도"}
# 원고의 고정 결과 표(19-5 정확도, 19-6 크기·지연). 문제 7~9가 쓴다
""" + f"FIXED = {FIXED!r}\n" + """METHODS_FIXED = list(FIXED[1000])
print("준비 완료", len(idx_pool), len(idx_va), XS.shape)
"""),

("md", """
## 문제 1. 카드 문장을 합격 기준으로 (코드)

다음 카드를 원고 19-4절의 키로 된 딕셔너리 `crit_D`로 바꾸세요. **단위는 키 이름이 정한다**(`_mb`는 MB = 10⁶바이트, `_ms`는 밀리초). 조건이 없으면 `None`, 보고할 지표는 목록으로.

> 카드 D. 매장 키오스크. 클래스마다 라벨 300장까지 붙일 수 있다. 모델 파일은 500KB 이하여야 하고, 사진 한 장에 3ms 안에 답해야 한다. 근거 그림은 필요 없다. 셔츠 재현율을 함께 보고한다.

키: `labels_per_class`(장), `max_size_mb`, `max_latency_ms`, `explain`(필요한 설명 형태 또는 `None`), `report`(보고할 지표 목록).

<details><summary>힌트</summary>

500KB는 0.5MB다(1KB = 10³바이트로 센다).
</details>
"""),
("todo", """
crit_D = {
    "labels_per_class": None,
    "max_size_mb": None,
    "max_latency_ms": None,
    "explain": None,
    "report": None,
}
""", """
crit_D = {
    "labels_per_class": 300,
    "max_size_mb": 0.5,                              # 500KB = 0.5MB
    "max_latency_ms": 3.0,
    "explain": None,                                 # no explanation figure needed
    "report": ["셔츠 재현율"],
}
"""),
("run", """
assert set(crit_D) == {"labels_per_class", "max_size_mb", "max_latency_ms", "explain", "report"}, "키를 바꾸지 마세요"
assert crit_D["labels_per_class"] == 300, "클래스당 라벨 수(장)"
assert crit_D["max_size_mb"] is not None, "크기 한도를 적으세요"
assert crit_D["max_size_mb"] != 500, "키 이름이 _mb입니다. KB를 MB로 바꾸세요"
assert math.isclose(crit_D["max_size_mb"], 0.5), "500KB는 몇 MB인가요"
assert crit_D["max_latency_ms"] is not None and math.isclose(crit_D["max_latency_ms"], 3.0), "지연 한도(ms)"
assert crit_D["explain"] is None, "근거 그림은 필요 없다고 했습니다"
assert crit_D["report"] == ["셔츠 재현율"], "보고할 지표는 목록으로"
print("통과")
"""),
("sol", """
"작게", "빠르게" 같은 말은 비교할 수 없다. 숫자와 단위가 있어야 후보마다 통과·탈락을 정할 수 있다. 단위를 키 이름에 박아 두면(`_mb`, `_ms`) 500KB를 500으로 적는 실수를 점검 셀이 잡는다. 크기 한도 0.5MB는 원고의 HGB(2MB 이상)를 떨어뜨리고, 로지스틱(32KB)·CNN(39KB)·MLP(409KB)는 통과시킨다.
"""),

("md", """
## 문제 2. 최빈값 기준선과 동률 규칙 (코드)

`majority(y)`를 쓰세요. 정수 라벨 배열 `y`에서 가장 많은 클래스 번호를 돌려줍니다. **개수가 같으면 가장 작은 번호**를 고릅니다(원고 19-5절). 그다음 `y_maj`에 내 예산(`budget(N, SEED)`)의 최빈값을, `acc_maj`에 그 값만 답할 때의 검증 정확도를 넣으세요.

<details><summary>힌트</summary>

`np.bincount(y).argmax()`는 최댓값이 여럿이면 앞(작은 번호)을 돌려준다.
</details>
"""),
("todo", """
def majority(y):
    pass   # 작성

y_maj = None
acc_maj = None
""", """
def majority(y):
    return int(np.bincount(y).argmax())              # argmax returns the first (smallest) index on ties

y_maj = majority(labels[budget(N, SEED)])
acc_maj = float((y_va == y_maj).mean())
"""),
("run", """
probe = np.array([3, 3, 1, 1, 2])
before = probe.copy()
assert majority(np.array([2, 2, 5])) == 2
assert majority(probe) == 1, "동률이면 가장 작은 번호"
assert np.array_equal(probe, before), "입력을 바꾸지 마세요"
assert y_maj == 0, "예산은 클래스마다 같은 수라 모두 동률입니다"
assert acc_maj is not None and math.isclose(acc_maj, 0.1), "검증 2,000장은 클래스마다 200장"
print("최빈값", y_maj, KO[y_maj], "검증 정확도", acc_maj)
print("통과")
"""),
("sol", """
예산이 클래스마다 같은 수라 최빈값이 열 개 모두 동률이고, 규칙대로 0(티셔츠/상의)을 고른다. 검증도 클래스마다 같은 수라 정확도는 0.1이다. 이 기준선은 "아무것도 배우지 않으면 0.1"이라는 바닥을 알려 준다. 어떤 후보든 이보다 높아야 의미가 있다.
"""),

("md", """
## 학습 (실행만)

원고 19-5절의 네 후보를 n = 100, `SEED = 1`로 학습한다(약 20~40초). 신경망은 예산의 20%로 조기 종료하고, HGB는 `validation_fraction=0.2`로 스스로 20%를 뗀다. 로지스틱은 예산 전체로 학습한다. 정확도는 출력만 하고 점검하지 않는다.
"""),
("run", """
def make_mlp():
    return nn.Sequential(nn.Flatten(), nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))

def make_cnn():
    return nn.Sequential(nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                         nn.Conv2d(8, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                         nn.Flatten(), nn.Linear(784, 10))

def fit_net(make, idx, seed, max_epochs=200, patience=5):
    idx_fit, idx_es = train_test_split(idx, test_size=0.2, stratify=labels[idx], random_state=seed)
    X, y = XS[idx_fit], torch.from_numpy(labels[idx_fit])
    X_es, y_es = XS[idx_es], torch.from_numpy(labels[idx_es])
    torch.manual_seed(1000 + seed)
    model, loss_fn = make(), nn.CrossEntropyLoss()
    gen = torch.Generator().manual_seed(1000 + seed)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    best, best_loss, bad = None, float("inf"), 0
    for epoch in range(max_epochs):
        model.train()
        perm = torch.randperm(len(X), generator=gen)
        for i in range(0, len(X), 64):
            b = perm[i:i + 64]
            opt.zero_grad()
            loss_fn(model(X[b]), y[b]).backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            es_loss = loss_fn(model(X_es), y_es).item()
        if es_loss < best_loss - 1e-4:
            best, best_loss, bad = copy.deepcopy(model.state_dict()), es_loss, 0
        else:
            bad += 1
            if bad >= patience:
                break
    model.load_state_dict(best)
    return model.eval()

def predict(model, X):
    if isinstance(model, nn.Module):
        with torch.no_grad():
            return model(X).argmax(1).numpy()
    return model.predict(X.reshape(len(X), -1).numpy())

idx = budget(N, SEED)
X_flat = XS[idx].reshape(len(idx), -1).numpy()
MODELS, MY = {}, {}
t0 = time.perf_counter()
with warnings.catch_warnings():
    warnings.simplefilter("ignore", ConvergenceWarning)
    MODELS["로지스틱"] = LogisticRegression(C=0.1, max_iter=100).fit(X_flat, labels[idx])
MY["로지스틱"] = {"train_s": time.perf_counter() - t0}
t0 = time.perf_counter()
MODELS["HGB"] = HistGradientBoostingClassifier(early_stopping=True, validation_fraction=0.2, random_state=SEED).fit(X_flat, labels[idx])
MY["HGB"] = {"train_s": time.perf_counter() - t0}
for name, make in [("MLP", make_mlp), ("CNN", make_cnn)]:
    t0 = time.perf_counter()
    MODELS[name] = fit_net(make, idx, SEED)
    MY[name] = {"train_s": time.perf_counter() - t0}
for name, model in MODELS.items():
    pred = predict(model, X_va)
    MY[name].update(acc=float((pred == y_va).mean()), shirt=float((pred[y_va == SHIRT] == SHIRT).mean()))
    print(f"{name:>4}: 검증 정확도 {MY[name]['acc']:.4f}, 셔츠 재현율 {MY[name]['shirt']:.3f}, 학습 {MY[name]['train_s']:.1f}초")
"""),

("md", """
## 문제 3. 매개변수 수와 바이트 (코드)

`n_params(model)`을 쓰세요. 신경망(`nn.Module`)은 모든 매개변수 원소 수의 합, 로지스틱 회귀는 `coef_`와 `intercept_`의 원소 수 합입니다. 그리고 `param_bytes(model)`은 float32(원소 하나 4바이트)로 저장할 때의 바이트 수입니다(18장).

<details><summary>힌트</summary>

`sum(p.numel() for p in model.parameters())`, `model.coef_.size + model.intercept_.size`.
</details>
"""),
("todo", """
def n_params(model):
    pass   # 작성

def param_bytes(model):
    pass   # 작성
""", """
def n_params(model):
    if isinstance(model, nn.Module):
        return sum(p.numel() for p in model.parameters())
    return int(model.coef_.size + model.intercept_.size)

def param_bytes(model):
    return n_params(model) * 4                       # float32
"""),
("run", """
got = {m: n_params(MODELS[m]) for m in ["로지스틱", "MLP", "CNN"]}
assert None not in got.values(), "값을 return 하세요"
assert got == {"로지스틱": 7_850, "MLP": 101_770, "CNN": 9_098}, f"매개변수 수가 다릅니다: {got}"
assert param_bytes(MODELS["CNN"]) == 36_392 and param_bytes(nn.Linear(3, 2)) == 32
print({m: f"{v:,}개 = {param_bytes(MODELS[m]):,}바이트" for m, v in got.items()})
print("통과")
"""),
("sol", """
로지스틱은 784 × 10 + 10 = 7,850개, MLP는 784 × 128 + 128 + 128 × 10 + 10 = 101,770개, CNN은 80 + 1,168 + 7,850 = 9,098개다. CNN이 MLP의 약 1/11이다. 그런데 문제 5에서 보듯 1장 지연은 CNN이 MLP보다 길다. 매개변수 수는 저장 크기를 정하지만 계산량을 정하지는 않는다(합성곱은 같은 가중치를 위치마다 다시 곱한다).
"""),

("md", """
## 문제 4. 실제 저장 크기 (코드)

`stored_bytes(model)`을 쓰세요. 신경망은 `torch.save(model.state_dict(), buf)`로 `io.BytesIO()`에 쓴 바이트 수, sklearn 모델은 `len(pickle.dumps(model))`입니다. 그다음 `reload_same`에 CNN을 저장했다가 새 CNN에 다시 불러온 모델이 검증 이미지 앞 100장에 원래와 같은 예측을 내는지(`True`/`False`)를 계산해 넣으세요.

<details><summary>힌트</summary>

`buf.getbuffer().nbytes`. 다시 불러오기: `buf.seek(0)`, `m2 = make_cnn(); m2.load_state_dict(torch.load(buf, weights_only=True)); m2.eval()`.
</details>
"""),
("todo", """
def stored_bytes(model):
    pass   # 작성

reload_same = None
""", """
def stored_bytes(model):
    if isinstance(model, nn.Module):
        buf = io.BytesIO()
        torch.save(model.state_dict(), buf)
        return buf.getbuffer().nbytes
    return len(pickle.dumps(model))

buf = io.BytesIO()
torch.save(MODELS["CNN"].state_dict(), buf)
buf.seek(0)
m2 = make_cnn()
m2.load_state_dict(torch.load(buf, weights_only=True))
m2.eval()
reload_same = bool(np.array_equal(predict(m2, X_va[:100]), predict(MODELS["CNN"], X_va[:100])))
"""),
("run", """
sizes = {m: stored_bytes(MODELS[m]) for m in MODELS}
assert None not in sizes.values(), "값을 return 하세요"
for m in ["로지스틱", "MLP", "CNN"]:
    assert param_bytes(MODELS[m]) <= sizes[m] <= param_bytes(MODELS[m]) + 5_000, f"{m}: 매개변수 바이트 + 약간의 머리말이어야 합니다"
assert sizes["HGB"] > 1_000_000, "HGB는 pickle로 잽니다(트리 노드가 많다)"
assert reload_same is True, "다시 불러온 CNN의 예측이 같아야 합니다"
print({m: f"{v / 1e3:,.1f}KB" for m, v in sizes.items()})
print("통과")
"""),
("sol", """
신경망과 로지스틱의 저장 크기는 매개변수 × 4바이트에 1KB 안팎~수 KB의 머리말(키 이름, 형식 정보)이 붙은 값이다(원고: 로지스틱 765바이트, CNN 2,797바이트). HGB는 매개변수가 아니라 트리 노드를 저장하므로, 원고에서는 n = 100에서도 2MB가 넘었다. 크기는 같은 모델이면 PC가 바뀌어도 같으므로(결정적), 카드 A의 1MB 한도는 흔들리지 않는다. pickle 파일은 열 때 임의 코드를 실행할 수 있으므로 믿을 수 있는 곳에서 받은 것만 연다(09장).
"""),

("md", """
## 문제 5. 지연 측정 함수 (코드)

`measure(fn, reps=300, warmup=20)`을 쓰세요. `fn()`을 먼저 `warmup`번 부르고(재지 않는다), 그다음 `reps`번 부르면서 한 번마다 걸린 시간(초)을 `time.perf_counter()`로 재어 **길이 `reps`의 리스트**로 돌려줍니다. 중앙값은 함수 밖에서 `np.median`으로 따로 계산합니다(원고 19-6절).

<details><summary>힌트</summary>

`t0 = time.perf_counter(); fn(); times.append(time.perf_counter() - t0)`.
</details>
"""),
("todo", """
def measure(fn, reps=300, warmup=20):
    pass   # 작성
""", """
def measure(fn, reps=300, warmup=20):
    for _ in range(warmup):
        fn()
    times = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return times
"""),
("run", """
calls = []
out = measure(lambda: calls.append(1), reps=7, warmup=3)
assert isinstance(out, list), "리스트를 돌려주세요(중앙값은 밖에서)"
assert len(out) == 7 and len(calls) == 10, "warmup번 + reps번 부르고, 잰 것은 reps개"
assert all(isinstance(t, float) and t >= 0 for t in out), "초 단위 실수"
x1 = X_va[:1]
f1 = x1.reshape(1, -1).numpy()
torch.set_num_threads(1)                             # 원고 19-6절처럼 스레드 1개
with threadpool_limits(limits=1), torch.no_grad():
    for m in ["MLP", "CNN"]:
        MY[m]["lat1_ms"] = float(np.median(measure(lambda: MODELS[m](x1))) * 1e3)
    for m in ["로지스틱", "HGB"]:
        MY[m]["lat1_ms"] = float(np.median(measure(lambda: MODELS[m].predict(f1))) * 1e3)
torch.set_num_threads(4)
print({m: f"{MY[m]['lat1_ms']:.3f}ms" for m in MODELS}, "(이 PC, 중앙값. 점검하지 않음)")
print("통과")
"""),
("sol", """
측정값을 리스트로 돌려주면 중앙값·최솟값·분포를 나중에 마음대로 볼 수 있다. 중앙값을 쓰는 이유는 다른 프로그램이 끼어든 몇 번의 긴 측정에 덜 흔들리고 "보통 걸리는 시간"을 나타내기 때문이다(원고 19-10절). 워밍업은 처음 몇 번의 준비 비용(메모리 할당, 캐시)을 빼기 위해서다. 원고처럼 PyTorch는 `torch.set_num_threads(1)`, NumPy·sklearn은 `threadpool_limits(limits=1)`로 스레드를 1개로 묶었다. 숫자는 PC와 다른 프로그램에 따라 달라지므로 점검하지 않는다.
"""),

("md", """
## 문제 6. 정확도의 표준오차와 판정 기준 (코드)

`acc_se(p, n)`은 정확도 `p`를 `n`장으로 쟀을 때의 표준오차 √(p(1−p)/n)이고(13장), `threshold(p, n)`은 이 장의 기준 T = 2·√2·SE입니다(원고 19-7절).
"""),
("todo", """
def acc_se(p, n):
    pass   # 작성

def threshold(p, n):
    pass   # 작성
""", """
def acc_se(p, n):
    return math.sqrt(p * (1 - p) / n)

def threshold(p, n):
    return 2 * math.sqrt(2) * acc_se(p, n)
"""),
("run", """
assert acc_se(0.8, 2000) is not None, "값을 return 하세요"
assert math.isclose(acc_se(0.8, 2000), 0.0089443, rel_tol=1e-4)
assert math.isclose(acc_se(0.5, 100), 0.05)
assert math.isclose(threshold(0.8, 2000), 0.0252982, rel_tol=1e-4)
assert math.isclose(threshold(0.87, 2000) / threshold(0.79, 2000), math.sqrt(0.87 * 0.13 / (0.79 * 0.21)))
print(f"p = 0.79: SE {acc_se(0.79, 2000) * 100:.2f}%p, T {threshold(0.79, 2000) * 100:.2f}%p / "
      f"p = 0.87: SE {acc_se(0.87, 2000) * 100:.2f}%p, T {threshold(0.87, 2000) * 100:.2f}%p")
print("통과")
"""),
("sol", """
검증 2,000장에서 정확도 0.79의 표준오차는 약 0.91%p, 기준 T는 약 2.6%p다. 정확도가 0.87로 높아지면 p(1−p)가 작아져 T가 약 2.1%p로 줄어든다. √2는 두 정확도의 차이를 볼 때 두 잡음이 더해지는 것을 어림한 값이고, 같은 검증 세트를 쓰므로 실제 차이의 잡음은 이보다 작을 수 있다(보수적인 기준).
"""),

("md", """
## 문제 7. 예산을 넘는 후보 거르기 (코드)

`within(table, max_size_mb, max_latency_ms)`를 쓰세요. `table`은 `FIXED[1000]`처럼 `{방법: {"acc": [...], "mb": 최대 저장 크기, "ms": 최대 1장 지연}}`입니다. 한도가 `None`이면 그 조건은 보지 않습니다. 두 한도를 모두 지키는 방법 이름을 `table`의 순서대로 리스트로 돌려줍니다.
"""),
("todo", """
def within(table, max_size_mb, max_latency_ms):
    pass   # 작성
""", """
def within(table, max_size_mb, max_latency_ms):
    return [m for m, t in table.items()
            if (max_size_mb is None or t["mb"] <= max_size_mb)
            and (max_latency_ms is None or t["ms"] <= max_latency_ms)]
"""),
("run", """
assert within(FIXED[1000], 1.0, 2.0) is not None, "리스트를 return 하세요"
assert within(FIXED[1000], 1.0, 2.0) == ["로지스틱", "MLP", "CNN"], "카드 A의 한도(1MB, 2ms)"
assert within(FIXED[1000], None, None) == list(FIXED[1000]), "한도가 없으면 모두"
assert within(FIXED[1000], 0.1, None) == ["로지스틱", "CNN"], "0.1MB 이하"
assert within(FIXED[100], None, 0.1) == ["MLP"], "1장 0.1ms 이하"
print("통과")
"""),
("sol", """
크기 한도 1MB는 HGB(2MB 이상)를 떨어뜨린다. 크기는 결정적인 값이라 PC가 바뀌어도 결과가 같다. HGB는 크기(결정적인 값)로 걸러진다. 고정 표에서는 지연 한도 2ms도 HGB를 떨어뜨리지만, 원고에서 다시 잴 때 HGB의 지연은 한도의 약 1.7~2.5배로 움직였다. 이 정도 여유는 PC와 함께 도는 프로그램에 따라 뒤집힐 수 있다.
"""),

("md", """
## 문제 8. 판정 함수 (코드)

`judge(acc_a, acc_b, n_val=2000)`를 쓰세요. 두 모델의 시드별 정확도 목록(같은 시드끼리 짝)을 받아 원고 19-7절의 규칙대로 `"차이 있음"`, `"경계"`, `"차이 없음"` 중 하나를 돌려줍니다.

- 두 목록이 비었거나 길이가 다르면 ValueError를 냅니다. 두 목록이 완전히 같으면 분모를 계산하기 전에 "차이 없음"을 반환합니다. 모두 0 또는 모두 1이면 T도 0이기 때문입니다.
- 시드별 차이 dₛ = a − b, 평균 d̄. p = (a의 평균 + b의 평균) / 2, T = 2·√2·√(p(1−p)/n_val), r = |d̄| / T.
- 모든 dₛ의 부호가 같고(0은 어느 쪽도 아니다) r ≥ 1.1 → 차이 있음, 부호가 같고 0.9 ≤ r < 1.1 → 경계, 그 밖 → 차이 없음.
- 인자 순서를 바꿔도 같은 판정이 나와야 합니다.

<details><summary>힌트</summary>

`d = np.array(acc_a) - np.array(acc_b)`, `same = np.all(d > 0) or np.all(d < 0)`.
</details>
"""),
("todo", """
def judge(acc_a, acc_b, n_val=2000):
    pass   # 작성
""", """
def judge(acc_a, acc_b, n_val=2000):
    if not len(acc_a) or len(acc_a) != len(acc_b):
        raise ValueError("같은 시드별 정확도가 필요합니다")
    d = np.array(acc_a) - np.array(acc_b)
    if np.all(d == 0):
        return "차이 없음"
    p = (np.mean(acc_a) + np.mean(acc_b)) / 2        # symmetric: same p in either order
    r = abs(d.mean()) / (2 * math.sqrt(2) * math.sqrt(p * (1 - p) / n_val))
    same = bool(np.all(d > 0) or np.all(d < 0))
    if same and r >= 1.1:
        return "차이 있음"
    if same and r >= 0.9:
        return "경계"
    return "차이 없음"
"""),
("run", """
with np.errstate(invalid="raise", divide="raise"):
    for value in (0.0, 1.0):
        assert judge([value]*3, [value]*3) == "차이 없음"
for left, right in [([], []), ([0.8], [0.6, 0.7])]:
    try:
        judge(left, right)
    except ValueError:
        pass
    else:
        raise AssertionError("비교할 시드의 수를 확인하세요")
A1000, A100 = FIXED[1000], FIXED[100]
assert judge(A1000["CNN"]["acc"], A1000["로지스틱"]["acc"]) == "차이 있음"
assert judge(A1000["CNN"]["acc"], A1000["HGB"]["acc"]) == "경계", "원고의 CNN - HGB(1,000장)"
assert judge([0.80, 0.81, 0.79], [0.79, 0.80, 0.80]) == "차이 없음", "부호가 섞이면 차이 없음"
assert judge([0.80, 0.80, 0.80], [0.80, 0.79, 0.79]) == "차이 없음", "차이가 0인 시드가 있으면 부호가 같지 않다"
assert judge([0.8250, 0.8250, 0.8250], [0.8, 0.8, 0.8]) == "경계", "r이 0.9~1.1"
for a in METHODS_FIXED:
    for b in METHODS_FIXED:
        for t in (A100, A1000):
            assert judge(t[a]["acc"], t[b]["acc"]) == judge(t[b]["acc"], t[a]["acc"]), f"{a}, {b}: 순서를 바꾸면 판정이 달라집니다(p를 두 평균의 평균으로)"
assert all(judge(A100[a]["acc"], A100[b]["acc"]) == "차이 없음" for a in A100 for b in A100), "원고의 100장 표"
print("통과")
"""),
("sol", """
p를 "a의 평균"으로 잡으면 경계 근처에서 인자 순서에 따라 판정이 뒤집힌다(원고 설계 검수에서 실제로 일어났다). 두 평균의 평균을 쓰면 순서와 무관하다. 경계(0.9 ≤ r < 1.1)는 이 규칙의 정밀도보다 작은 차이라는 뜻이므로 단정하지 않고 다른 축으로 결정한다. 이 규칙은 이 장의 약속이지 통계 검정이 아니다.
"""),

("md", """
## 문제 9. 카드별 선택 (코드)

`choose(crit, table)`을 쓰세요. 원고 19-7절의 순서대로 고릅니다.

1. 필수 조건: 크기·지연 한도(문제 7의 `within`)와 설명 조건(`crit["explain"]`이 `None`이 아니면 `table[m]["explain"]`이 같아야 한다)을 지키는 후보만 남긴다.
2. 후보가 없으면 None을 반환한다. 후보가 있으면 평균 정확도가 가장 높은 것 `best`.
3. `best`와 `judge`로 "차이 있음"이 아닌 후보(자기 자신 포함) 중 **저장 크기가 가장 작은 것**을 돌려준다.
"""),
("todo", """
def choose(crit, table):
    pass   # 작성
""", """
def choose(crit, table):
    ok = [m for m in within(table, crit["max_size_mb"], crit["max_latency_ms"])
          if crit["explain"] is None or table[m]["explain"] == crit["explain"]]
    if not ok:
        return None
    best = max(ok, key=lambda m: np.mean(table[m]["acc"]))
    tied = [m for m in ok if m == best or judge(table[best]["acc"], table[m]["acc"]) != "차이 있음"]
    return min(tied, key=lambda m: table[m]["mb"])
"""),
("run", """
CARDS = {
    "A": {"labels_per_class": 1000, "max_size_mb": 1.0, "max_latency_ms": 2.0, "explain": None},
    "B": {"labels_per_class": 1000, "max_size_mb": None, "max_latency_ms": None, "explain": "픽셀 가중치"},
    "C": {"labels_per_class": 100, "max_size_mb": None, "max_latency_ms": None, "explain": None},
}
picks = {c: choose(crit, FIXED[crit["labels_per_class"]]) for c, crit in CARDS.items()}
assert choose(dict(CARDS["A"], max_size_mb=0), FIXED[1000]) is None
assert None not in picks.values(), "방법 이름을 return 하세요"
assert picks == {"A": "CNN", "B": "로지스틱", "C": "로지스틱"}, f"원고의 고정 표에서 고른 답과 다릅니다: {picks}"
assert choose(dict(CARDS["A"], max_size_mb=None, max_latency_ms=None), FIXED[1000]) == "CNN"
print(picks)
print("통과")
"""),
("sol", """
같은 후보·같은 함수인데 카드마다 답이 다르다. 카드 A는 정확도(CNN이 로지스틱·MLP와 차이 있음)와 크기 한도(HGB 탈락)가, 카드 B는 설명 조건이 후보를 로지스틱 하나로 좁혔고, 카드 C는 라벨이 클래스당 100장이라 네 후보 사이에 차이가 없어져 저장 크기가 가장 작은 로지스틱이 남았다. 카드 C에서 로지스틱(32KB)과 CNN(39KB)의 크기 차이는 작다. 실제로는 어느 쪽이든 괜찮고, 규칙이 그렇게 정했을 뿐이다.
"""),

("md", """
## 문제 10. 제출 틀 채우기 (코드)

내 결과로 원고 19-8절의 제출 틀 일부를 채우세요. `my_choice`는 카드마다 `{"model": 방법 이름, "deciding_axis": [결정을 가른 축, …]}`이고, 축은 `AXES`(여섯 축 + "정확도")에서 고릅니다. `my_limits`에는 이 실습 결과의 한계(표본·시드·PC)를 한 문장 이상 쓰세요.
"""),
("todo", """
my_choice = {
    "A": {"model": None, "deciding_axis": []},
    "B": {"model": None, "deciding_axis": []},
    "C": {"model": None, "deciding_axis": []},
}
my_limits = ""
""", """
my_choice = {
    "A": {"model": "CNN", "deciding_axis": ["정확도", "비용"]},
    "B": {"model": "로지스틱", "deciding_axis": ["설명 필요성"]},
    "C": {"model": "로지스틱", "deciding_axis": ["라벨 양", "비용"]},
}
my_limits = "Fashion-MNIST 하나, n = 100·시드 1개(노트북), 선택 검증 2,000장. 지연은 이 PC의 중앙값이라 다른 PC에서는 다르다."
"""),
("run", """
submission = {
    "criteria": dict(CARDS, D=crit_D),
    "results": [dict(method=m, n=N, seed=SEED, **MY[m]) for m in MY],
    "choice": my_choice,
    "limits": my_limits,
    "repro": {"seeds": [SEED], "versions": {"torch": torch.__version__, "numpy": np.__version__},
              "split": "pool 58,000 / validation 2,000 (stratified, random_state=0)"},
}
assert set(submission["choice"]) == {"A", "B", "C"}, "카드 A·B·C"
for card, c in submission["choice"].items():
    assert set(c) == {"model", "deciding_axis"}, f"카드 {card}: 키는 model, deciding_axis"
    assert c["model"] in MODELS, f"카드 {card}: model은 {list(MODELS)} 중 하나"
    axes = c["deciding_axis"]
    assert isinstance(axes, list) and axes, f"카드 {card}: deciding_axis는 비어 있지 않은 목록"
    assert set(axes) <= AXES, f"카드 {card}: 축은 {sorted(AXES)}에서 고릅니다"
assert isinstance(submission["limits"], str) and len(submission["limits"].strip()) >= 10, "한계를 한 문장 이상"
assert all(r["acc"] is not None for r in submission["results"])
check("카드 답", ",".join(submission["choice"][c]["model"] for c in "ABC"), "17379b20bb2b")
print("통과")
"""),
("sol", """
`deciding_axis`는 "가장 높은 정확도"가 아니라 그 카드에서 답을 정한 축이다. 카드 A는 `["정확도", "비용"]`(정확도로 로지스틱·MLP와 갈리고, 저장 크기가 HGB를 떨어뜨렸다), 카드 B는 `["설명 필요성"]`, 카드 C는 `["라벨 양", "비용"]`이다. 원고 19-8절의 채점표로 내 제출물을 점검해 본다. 특히 ★ 항목(합격 기준 수치화, 같은 계약, 판정 근거, 카드별 선택)이 0점이 아닌지 본다.
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 학습 셀의 내 정확도(n = 100, 시드 1)를 원고 19-5절 표의 시드 1 값과 비교했다. 같은 PC·같은 버전이면 같고, 다르면 PC·버전 차이를 적었다.
- [ ] 문제 5의 지연을 다른 프로그램을 끄고 한 번 더 재서 중앙값이 얼마나 움직이는지 보았다.
- [ ] 원고 19-8절 채점표로 문제 10의 제출물을 스스로 채점했다.
- [ ] 원고 19-9절 선택 기준표의 마지막 줄을 내 말로 다시 적어 두었다.

이것으로 이 교재의 마지막 장을 마친다.
"""),
]
