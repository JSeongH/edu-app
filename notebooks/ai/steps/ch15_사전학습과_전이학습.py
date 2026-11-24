from hashlib import sha256


def H(v):
    """Digest of a choice answer so the problem notebook does not show it."""
    return sha256(str(v).strip().upper().encode()).hexdigest()[:12]


Q10_ANSWER = "ABAA"

CELLS = [
("md", """
# 15장 실습. 사전학습과 전이학습

**목표:** 대상 두 클래스(풀오버·코트)를 뺀 8클래스로 12장 CNN을 직접 사전학습하고, 체크포인트에서 특징 추출기만 불러와 동결한 뒤, 클래스마다 20장·100장으로 특징 추출·미세조정과 대조군(처음부터, 무작위 고정)을 같은 조건으로 학습한다. 고정 특징을 한 번 뽑아 로지스틱 회귀를 얹고, 원고의 시드 5개 표를 읽는다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 점검 셀은 **방식 사이의 정확도 순위나 이득의 크기를 보지 않는다.** 시드 하나에서는 순위가 뒤집힐 수 있다(원고 15-8절). 동결한 값이 그대로인지, 매개변수 수, `missing_keys`·`unexpected_keys`, 출력 shape, 값이 유한한지, 다시 불러온 모델이 같은 예측을 내는지, 사전학습 8클래스 정확도가 0.9 이상인지, 같은 특징 위 두 선형 머리(토치 머리·로지스틱 회귀)의 정확도 차가 0.02 이내인지만 본다. 결과 읽기는 문제 10에서 한다.
- 함수 문제는 **입력 텐서를 바꾸지 않는다.**
- 뒤 문제가 앞 문제의 함수를 쓴다. 순서대로 푼다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

**데이터:** 12장에서 내려받은 Fashion-MNIST를 그대로 쓴다. 새로 내려받을 것은 없다. 이 노트북은 환경 변수 `EDU_DATA_DIR`에 폴더가 있으면 그 폴더를, 없으면 `~/.cache/edu-app/data`를 읽는다. 아직 받지 않았다면 터미널에서:

```bash
python -c "import os; from pathlib import Path; from torchvision.datasets import FashionMNIST; FashionMNIST(os.environ.get('EDU_DATA_DIR', str(Path.home() / '.cache' / 'edu-app' / 'data')), download=True)"
```

**노트북 전용 설정:** 분할·표준화·학습 조건(60에폭, 배치 64, 마지막 에폭 모델)은 원고와 같다. 원고는 시드 5개(0~4)와 n = 20·100·500을 모두 학습했지만, 독자 PC(CPU)에서 노트북 전체가 1분 안팎에 끝나도록 **시드 하나(`SEED = 1`)와 n = 20·100**만 학습한다. 그래서 정확도와 방식 사이의 순서는 원고 표와 다를 수 있다.

권장 시간: 1시간 20분. 해설 노트북 전체 실행은 CPU에서 약 1분 걸린다(사전학습이 대부분).
"""),
("run", """
import copy, hashlib, math, os, tempfile, time
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torchvision.datasets import FashionMNIST
from sklearn.linear_model import LogisticRegression

def check(name, value, digest):
    assert value is not None, f"{name}: 답을 적으세요"
    got = hashlib.sha256(str(value).strip().upper().encode()).hexdigest()[:12]
    assert got == digest, f"{name}: 다시 생각해 보세요"
    print(name, "통과")

SEED = 1             # 원고는 시드 0~4. 노트북은 하나만
NS = [20, 100]       # 원고는 20·100·500

DATA = os.environ.get("EDU_DATA_DIR") or str(Path.home() / ".cache" / "edu-app" / "data")
train_full = FashionMNIST(DATA, train=True, download=False)
test_full = FashionMNIST(DATA, train=False, download=False)
KO = ["티셔츠/상의", "바지", "풀오버", "드레스", "코트", "샌들", "셔츠", "운동화", "가방", "앵클부츠"]
TARGET = [2, 4]                                      # 새 과제: 풀오버 → 0, 코트 → 1
SOURCE = [c for c in range(10) if c not in TARGET]   # 사전학습: 나머지 8클래스

X01, Y = train_full.data.float() / 255, train_full.targets
X01_te, Y_te = test_full.data.float() / 255, test_full.targets
is_src = torch.isin(Y, torch.tensor(SOURCE))
MEAN, STD = X01[is_src].mean().item(), X01[is_src].std().item()      # 사전학습 데이터로만(원고 15-2절)
XS = ((X01 - MEAN) / STD).unsqueeze(1)                               # (60000, 1, 28, 28)
XS_te = ((X01_te - MEAN) / STD).unsqueeze(1)

# 대상 과제: 원고 15-2절 make_task와 같은 분할(클래스마다 검증 1,000장, 순열 시드 7)
t_keep = torch.isin(Y, torch.tensor(TARGET))
Xt, yt = XS[t_keep], (Y[t_keep] == TARGET[1]).long()                 # 풀오버 0, 코트 1
gen = torch.Generator().manual_seed(7)
pools, val = [], []
for k in range(2):
    idx = torch.nonzero(yt == k).flatten()
    idx = idx[torch.randperm(len(idx), generator=gen)]
    val.append(idx[:1000])
    pools.append(idx[1000:])
val = torch.cat(val)
te_keep = torch.isin(Y_te, torch.tensor(TARGET))
task = {"X": Xt, "y": yt, "pools": pools, "X_va": Xt[val], "y_va": yt[val],
        "X_te": XS_te[te_keep], "y_te": (Y_te[te_keep] == TARGET[1]).long()}

def sample(task, n, seed):
    # 검증에 쓰지 않은 이미지에서 클래스마다 n장
    g = torch.Generator().manual_seed(seed)
    idx = torch.cat([p[torch.randperm(len(p), generator=g)[:n]] for p in task["pools"]])
    return task["X"][idx], task["y"][idx]

def make_cnn(n_out):                                 # 12장 CNN. 마지막 Linear의 출력 수만 바꾼다
    return nn.Sequential(
        nn.Conv2d(1, 8, 3, padding=1),               # 0
        nn.ReLU(),                                   # 1
        nn.MaxPool2d(2),                             # 2
        nn.Conv2d(8, 16, 3, padding=1),              # 3
        nn.ReLU(),                                   # 4
        nn.MaxPool2d(2),                             # 5
        nn.Flatten(),                                # 6
        nn.Linear(784, n_out),                       # 7
    )

loss_fn = nn.CrossEntropyLoss()

def train(model, X, y, epochs, lr, seed):
    # 배치 64, Adam. 학습 대상(requires_grad=True)만 옵티마이저에 넘기고 마지막 에폭 모델을 돌려준다
    gen = torch.Generator().manual_seed(seed)
    opt = torch.optim.Adam([p for p in model.parameters() if p.requires_grad], lr=lr)
    model.train()
    for _ in range(epochs):
        perm = torch.randperm(len(X), generator=gen)
        for i in range(0, len(X), 64):
            b = perm[i:i + 64]
            opt.zero_grad()
            loss_fn(model(X[b]), y[b]).backward()
            opt.step()
    return model

def accuracy(model, X, y):
    model.eval()
    with torch.no_grad():
        correct = sum((model(X[i:i + 1000]).argmax(dim=1) == y[i:i + 1000]).sum().item()
                      for i in range(0, len(X), 1000))
    return correct / len(X)

print("사전학습 이미지", int(is_src.sum()), "/ 표준화 통계", round(MEAN, 4), round(STD, 4))
print("대상: 저장소", [len(p) for p in pools], "/ 검증", len(task["X_va"]), "/ 테스트", len(task["X_te"]))
"""),

("md", """
## 문제 1. 8클래스 데이터와 라벨 다시 매기기 (코드)

`pick(X, y, classes)`를 쓰세요. 원래 라벨 `y`(0~9)가 `classes`에 든 표본만 남기고, 라벨을 **`classes` 순서대로** 0, 1, 2, …로 다시 매겨 `(X 일부, 새 라벨)`을 돌려줍니다. 예를 들어 `classes = [0, 1, 3, 5, 6, 7, 8, 9]`이면 원래 3(드레스)이 새 번호 2, 원래 9가 새 번호 7입니다. 입력은 바꾸지 않습니다.

그다음 `X_src, y_src = pick(XS, Y, SOURCE)`로 사전학습 데이터를, `X_src_te, y_src_te = pick(XS_te, Y_te, SOURCE)`로 8클래스 테스트 데이터를 만드세요.

<details><summary>힌트</summary>

`keep = torch.isin(y, torch.tensor(classes))`로 남길 표본을 고르고, 길이 10인 대응표 `remap = torch.full((10,), -1)`에 `remap[torch.tensor(classes)] = torch.arange(len(classes))`를 넣은 뒤 `remap[y[keep]]`로 바꿉니다(원고 15-2절).
</details>
"""),
("todo", """
def pick(X, y, classes):
    pass   # 작성

X_src, y_src = None, None          # 작성
X_src_te, y_src_te = None, None    # 작성
""", """
def pick(X, y, classes):
    keep = torch.isin(y, torch.tensor(classes))
    remap = torch.full((10,), -1)
    remap[torch.tensor(classes)] = torch.arange(len(classes))        # 원래 번호 → 새 번호
    return X[keep], remap[y[keep]]

X_src, y_src = pick(XS, Y, SOURCE)
X_src_te, y_src_te = pick(XS_te, Y_te, SOURCE)
"""),
("run", """
ys = torch.tensor([9, 2, 3, 0, 4, 3])
xs = torch.arange(6.0)
xs_before, ys_before = xs.clone(), ys.clone()
out = pick(xs, ys, [0, 1, 3, 5, 6, 7, 8, 9])
assert out is not None, "결과를 return 하세요"
xo, yo = out
assert torch.equal(xs, xs_before) and torch.equal(ys, ys_before), "입력 텐서가 바뀌었습니다"
assert xo.tolist() == [0.0, 2.0, 3.0, 5.0], f"남긴 표본이 {xo.tolist()}입니다. 원래 라벨 2·4인 표본만 빠져야 합니다"
assert yo.tolist() == [7, 2, 0, 2], f"새 라벨이 {yo.tolist()}입니다. classes 순서대로 0부터: 9 → 7, 3 → 2, 0 → 0"
assert X_src is not None and X_src_te is not None, "X_src, y_src, X_src_te, y_src_te를 만드세요"
assert tuple(X_src.shape) == (48000, 1, 28, 28) and len(X_src_te) == 8000, f"사전학습 {tuple(X_src.shape)}, 테스트 {len(X_src_te)}. 48,000장·8,000장이어야 합니다"
assert np.bincount(y_src.numpy()).tolist() == [6000] * 8, "새 라벨 0~7이 6,000장씩이어야 합니다"
assert not torch.isin(Y[is_src], torch.tensor(TARGET)).any(), "사전학습 데이터에 대상 클래스가 섞였습니다"
print("새 라벨별 개수:", np.bincount(y_src.numpy()).tolist())
print("통과")
"""),
("sol", """
대상 두 클래스는 사전학습에서 **아예 뺀다**. 사전학습 데이터에 대상 클래스가 있으면 특징 추출기가 이미 그 둘을 구분하도록 배워, 적은 라벨로도 잘 된다는 결과가 부풀려진다(원고 15-8절의 누수 측정). 라벨을 0~7로 다시 매기는 것은 `CrossEntropyLoss`가 정답으로 0부터 클래스 수 − 1까지의 번호를 받기 때문이다. 대응표(`classes`의 i번째 = 새 번호 i)는 체크포인트에 함께 저장한다(문제 2).
"""),

("md", """
## 문제 2. 사전학습과 체크포인트 저장 (코드)

1. `pre`: 시드 `SEED`로 초기화한 `make_cnn(8)`을 `X_src, y_src`로 **5에폭, 학습률 0.001**, 섞기 시드 `SEED`로 학습한 모델. `torch.manual_seed(SEED)`를 먼저 부르고 `train`을 씁니다.
2. `CKPT` 경로에 딕셔너리 `{"model": state_dict, "mean": MEAN, "std": STD, "classes": SOURCE}`를 `torch.save`로 저장하세요.

학습은 CPU에서 30초 안팎 걸립니다.

<details><summary>힌트</summary>

`torch.manual_seed(SEED)`, `pre = train(make_cnn(8), X_src, y_src, epochs=5, lr=1e-3, seed=SEED)`, `torch.save({"model": pre.state_dict(), "mean": MEAN, "std": STD, "classes": SOURCE}, CKPT)`. 원고 15-3·15-4절.
</details>
"""),
("todo", """
CKPT = os.path.join(tempfile.mkdtemp(), "fashion8_pretrained.pt")
pre = None   # 작성
# 작성: torch.save(...)
""", """
CKPT = os.path.join(tempfile.mkdtemp(), "fashion8_pretrained.pt")
torch.manual_seed(SEED)                              # 초기 가중치
pre = train(make_cnn(8), X_src, y_src, epochs=5, lr=1e-3, seed=SEED)
torch.save({"model": pre.state_dict(), "mean": MEAN, "std": STD, "classes": SOURCE}, CKPT)
"""),
("run", """
assert pre is not None, "pre를 학습하세요"
assert os.path.exists(CKPT), "CKPT 경로에 저장하세요"
ck = torch.load(CKPT, weights_only=True)
assert {"model", "mean", "std", "classes"} <= set(ck), f"저장한 키가 {sorted(ck)}입니다. model·mean·std·classes를 넣으세요"
assert ck["mean"] == MEAN and ck["std"] == STD, "표준화 통계는 사전학습 데이터의 MEAN, STD 그대로"
assert list(ck["classes"]) == SOURCE, "classes에는 SOURCE(새 번호 → 원래 번호)를 넣습니다"
assert tuple(ck["model"]["7.weight"].shape) == (8, 784), "머리는 8클래스 Linear(784, 8)입니다"
acc8 = accuracy(pre, X_src_te, y_src_te)
restored = make_cnn(8)
restored.load_state_dict(ck["model"])
with torch.no_grad():
    same = torch.equal(restored.eval()(X_src_te[:2000]).argmax(1), pre.eval()(X_src_te[:2000]).argmax(1))
print(f"8클래스 테스트 정확도 {acc8:.3f}, 다시 불러온 모델의 예측 일치 {same}")
assert same, "다시 불러온 모델의 예측이 다릅니다"
assert acc8 >= 0.9, f"8클래스 정확도 {acc8:.3f}. 5에폭·학습률 0.001이면 0.9 이상이어야 합니다"
print("통과")
"""),
("sol", """
체크포인트에는 가중치만이 아니라 **표준화 통계와 클래스 대응**을 함께 넣는다. 받는 쪽이 같은 전처리로 입력을 만들고 출력 번호의 원래 클래스를 알아야 하기 때문이다(12장 12-9절과 같은 이유). 전이할 때도 대상 데이터의 통계가 아니라 이 사전학습 통계로 표준화한다. 특징 추출기가 배운 입력 분포가 그것이기 때문이다. 원고 실행 PC에서 시드 0~4의 8클래스 테스트 정확도는 모두 0.92 안팎이었다.
"""),

("md", """
## 문제 3. 머리 키를 빼고 불러오기 (코드)

`load_body(model, state)`를 쓰세요. `state`(8클래스 `state_dict`)에서 이름이 `"7."`로 시작하는 키(머리)를 뺀 딕셔너리를 `model.load_state_dict(…, strict=False)`로 불러오고, **그 반환값**을 그대로 돌려줍니다. `state`는 바꾸지 않습니다.

<details><summary>힌트</summary>

`body = {k: v for k, v in state.items() if not k.startswith("7.")}`, `return model.load_state_dict(body, strict=False)`. 원고 15-4절.
</details>
"""),
("todo", """
def load_body(model, state):
    pass   # 작성
""", """
def load_body(model, state):
    body = {k: v for k, v in state.items() if not k.startswith("7.")}   # 머리 키를 뺀다
    return model.load_state_dict(body, strict=False)
"""),
("run", """
torch.manual_seed(1000 + SEED)
new = make_cnn(2)
head0 = new[7].weight.clone()
assert not torch.equal(new[0].weight, pre[0].weight), "불러오기 전에는 0번 층이 사전학습 값과 달라야 합니다"
keys_before = list(ck["model"])
r3 = load_body(new, ck["model"])
assert r3 is not None, "load_state_dict의 반환값을 return 하세요"
print(r3)
assert list(ck["model"]) == keys_before, "state를 바꾸지 마세요(새 딕셔너리를 만듭니다)"
assert r3.missing_keys == ["7.weight", "7.bias"], f"missing_keys가 {r3.missing_keys}입니다. 머리 두 개만 빠져야 합니다"
assert r3.unexpected_keys == [], f"unexpected_keys가 {r3.unexpected_keys}입니다"
assert all(torch.equal(new[i].weight, pre[i].weight) and torch.equal(new[i].bias, pre[i].bias) for i in (0, 3)), "0·3번 층이 사전학습 값과 같아야 합니다"
assert torch.equal(new[7].weight, head0), "머리는 새로 초기화한 값 그대로여야 합니다"
broken = make_cnn(2)
try:
    broken.load_state_dict(ck["model"])
    raise AssertionError("머리 크기가 다른데 오류가 나지 않았습니다")
except RuntimeError as e:
    print("그대로 불러오면:", str(e).splitlines()[1].strip()[:60], "…")
print("오류가 났는데도 0번 층은 덮어써졌나:", torch.equal(broken[0].weight, pre[0].weight))
print("통과")
"""),
("sol", """
`strict=False`는 이름이 맞는 것만 불러오고, 빠지거나 남는 이름을 오류 대신 **반환값**(`missing_keys`, `unexpected_keys`)으로 알려 준다. 반환값을 확인하지 않으면 이름이 모두 어긋나도(예: 키 앞에 `features.`가 붙은 체크포인트) 아무것도 불러오지 않은 채 조용히 넘어간다. 머리 키를 빼지 않고 `strict=False`만 주면 `7.weight`의 shape 차이로 여전히 오류가 난다(원고 15-10절). 점검 셀 출력처럼 오류가 나도 이름·shape이 맞는 0번 층은 이미 덮어써질 수 있으므로, 불러오기에 실패한 모델은 버리고 새 모델에 다시 불러온다.
"""),

("md", """
## 문제 4. 동결과 학습 가능 매개변수 수 (코드)

`freeze_features(model)`를 쓰세요. `model`의 특징 추출기(`model[:7]`)를 동결하고, **학습할 매개변수 목록**(옵티마이저에 넘길 것, `requires_grad`가 True인 것)을 리스트로 돌려줍니다.

<details><summary>힌트</summary>

`model[:7].requires_grad_(False)`, `return [p for p in model.parameters() if p.requires_grad]`. 원고 15-5절.
</details>
"""),
("todo", """
def freeze_features(model):
    pass   # 작성
""", """
def freeze_features(model):
    model[:7].requires_grad_(False)                  # 특징 추출기 동결
    return [p for p in model.parameters() if p.requires_grad]
"""),
("run", """
torch.manual_seed(1000 + SEED)
m4 = make_cnn(2)
load_body(m4, ck["model"])
params4 = freeze_features(m4)
assert params4 is not None, "학습할 매개변수 목록을 return 하세요"
n_train = sum(p.numel() for p in params4)
n_frozen = sum(p.numel() for p in m4.parameters() if not p.requires_grad)
print("학습", n_train, "/ 동결", n_frozen, "/ 텐서", len(params4))
assert n_train == 1570 and len(params4) == 2, f"학습할 매개변수 {n_train}개({len(params4)}텐서). 머리 Linear(784, 2) = 784 × 2 + 2 = 1,570개"
assert n_frozen == 1248, f"동결 {n_frozen}개. 특징 추출기 80 + 1,168 = 1,248개"
assert all(p.requires_grad for p in m4[7].parameters()), "머리는 학습해야 합니다"
print("통과")
"""),
("sol", """
이 작은 CNN에서 특징 추출기는 1,248개, 새 머리는 1,570개다. 동결하면 학습할 매개변수가 2,818개에서 1,570개로 준다. 학습 대상만 옵티마이저에 넘기면 옵티마이저가 동결한 매개변수를 아예 모르므로, 학습 도중에 동결하면서 생기는 실수(남은 기울기·Adam 이동 평균으로 값이 바뀜, 원고 15-5절 (나))도 일어나지 않는다.
"""),

("md", """
## 문제 5. 학습 뒤 동결 확인 (코드)

두 함수를 쓰세요.

1. `snapshot(module)`: `module.state_dict()`의 **복사본**을 돌려줍니다. 나중에 모듈 값이 바뀌어도 복사본은 그대로여야 합니다.
2. `same_state(a, b)`: 두 `state_dict`의 이름 목록이 같고 모든 텐서가 `torch.equal`로 같으면 `True`.

점검 셀이 문제 4의 동결 모델(`m4`)을 학습하기 전후로 특징 추출기를 비교하고, 동결하지 않은 모델과도 비교합니다.

<details><summary>힌트</summary>

`state_dict()`는 값을 복사하지 않고 가리키기만 합니다(11장 11-8절). `copy.deepcopy(module.state_dict())`. 비교는 `a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)`.
</details>
"""),
("todo", """
def snapshot(module):
    pass   # 작성

def same_state(a, b):
    pass   # 작성
""", """
def snapshot(module):
    return copy.deepcopy(module.state_dict())        # state_dict()는 가리키기만 하므로 복사한다

def same_state(a, b):
    return list(a) == list(b) and all(torch.equal(a[k], b[k]) for k in a)
"""),
("run", """
lin = nn.Linear(3, 2)
snap = snapshot(lin)
assert snap is not None, "snapshot에서 return 하세요"
with torch.no_grad():
    lin.weight += 1.0
assert not torch.equal(snap["weight"], lin.weight), "모듈 값을 바꾸자 복사본도 바뀌었습니다. copy.deepcopy로 복사하세요"
assert same_state(snap, snap) is True and same_state(snap, lin.state_dict()) is False, "same_state가 이상합니다"
assert same_state({"a": torch.zeros(2)}, {"b": torch.zeros(2)}) is False, "이름 목록이 다르면 False"
X100, y100 = sample(task, 100, seed=100 + SEED)
before = snapshot(m4[:7])
train(m4, X100, y100, epochs=5, lr=1e-2, seed=1000 + SEED)
frozen_same = same_state(before, m4[:7].state_dict())
torch.manual_seed(1000 + SEED)
loose = make_cnn(2)
load_body(loose, ck["model"])                       # 동결하지 않음
before_loose = snapshot(loose[:7])
train(loose, X100, y100, epochs=5, lr=1e-2, seed=1000 + SEED)
loose_same = same_state(before_loose, loose[:7].state_dict())
print("동결한 특징 추출기 그대로:", frozen_same, "/ 동결하지 않으면 그대로:", loose_same, "/ 동결 층의 기울기:", m4[0].weight.grad)
assert frozen_same, "동결한 특징 추출기가 바뀌었습니다"
assert not loose_same, "동결하지 않은 특징 추출기는 바뀌어야 합니다"
print("통과")
"""),
("sol", """
동결했다고 믿지 말고 학습 전후 값을 비교해 확인한다. `state_dict()`는 매개변수를 가리키기만 하므로, 복사하지 않고 저장해 두면 학습이 이어지는 동안 같이 바뀌어 비교가 늘 "같다"로 나온다. 동결한 층은 기울기가 `None`으로 남고, 동결을 빠뜨리면 오류 없이 특징 추출기까지 학습된다(원고 15-5절 (가)).
"""),

("md", """
## 문제 6. 방식을 만드는 함수 (코드)

원고 15-6절의 표대로 `build(method, state, seed)`를 쓰세요. `torch.manual_seed(seed)` 뒤 `make_cnn(2)`를 만들고, 방식에 따라 사전학습 특징 추출기를 불러오고(문제 3의 `load_body`) 층을 동결한 뒤 `(model, 학습률)`을 돌려줍니다.

| 방식 | 사전학습 가중치 | 동결 | 학습률 |
|---|---|---|---|
| `"처음부터"` | 안 씀 | 없음 | 0.001 |
| `"무작위 고정"` | 안 씀 | 0~6번 층(`model[:7]`) | 0.01 |
| `"사전학습 고정"` | 씀 | 0~6번 층 | 0.01 |
| `"일부 해제"` | 씀 | 0번 층만 | 0.001 |
| `"전체 1e-3"` | 씀 | 없음 | 0.001 |
| `"전체 1e-4"` | 씀 | 없음 | 0.0001 |

<details><summary>힌트</summary>

원고 15-6절 `METHODS`와 `build`. 표를 딕셔너리 `METHODS = {"처음부터": (False, "없음", 1e-3), …}`로 두고, `use_pre`면 `load_body`, 동결은 `model[:7].requires_grad_(False)` 또는 `model[0].requires_grad_(False)`.
</details>
"""),
("todo", """
def build(method, state, seed):
    pass   # 작성
""", """
METHODS = {
    "처음부터": (False, "없음", 1e-3),
    "무작위 고정": (False, "0~6", 1e-2),
    "사전학습 고정": (True, "0~6", 1e-2),
    "일부 해제": (True, "0", 1e-3),
    "전체 1e-3": (True, "없음", 1e-3),
    "전체 1e-4": (True, "없음", 1e-4),
}

def build(method, state, seed):
    use_pre, freeze, lr = METHODS[method]
    torch.manual_seed(seed)                          # 새 머리(와 무작위 특징 추출기)의 초기값
    model = make_cnn(2)
    if use_pre:
        load_body(model, state)
    if freeze == "0~6":
        model[:7].requires_grad_(False)
    elif freeze == "0":
        model[0].requires_grad_(False)
    return model, lr
"""),
("run", """
want = {"처음부터": (2818, 1e-3, False), "무작위 고정": (1570, 1e-2, False), "사전학습 고정": (1570, 1e-2, True),
        "일부 해제": (2738, 1e-3, True), "전체 1e-3": (2818, 1e-3, True), "전체 1e-4": (2818, 1e-4, True)}
built = {}
for m, (n_want, lr_want, use_pre) in want.items():
    out = build(m, ck["model"], 1000 + SEED)
    assert out is not None, "(model, 학습률)을 return 하세요"
    model, lr = out
    built[m] = model
    n_tr = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"{m}: 학습 {n_tr}개, 학습률 {lr}")
    assert n_tr == n_want, f"{m}: 학습할 매개변수 {n_tr}개. {n_want}개여야 합니다"
    assert lr == lr_want, f"{m}: 학습률 {lr}. {lr_want}이어야 합니다"
    assert torch.equal(model[3].weight, pre[3].weight) == use_pre, f"{m}: 사전학습 가중치를 {'불러와야' if use_pre else '쓰지 않아야'} 합니다"
    z = model(X100[:8])
    assert tuple(z.shape) == (8, 2) and torch.isfinite(z).all(), f"{m}: 출력 {tuple(z.shape)}. (B, 2)이고 유한해야 합니다"
a_, b_ = built["처음부터"], built["무작위 고정"]
assert all(torch.equal(p, q) for p, q in zip(a_.parameters(), b_.parameters())), "같은 seed면 처음부터와 무작위 고정의 시작 값이 같아야 합니다"
assert torch.equal(built["사전학습 고정"][7].weight, a_[7].weight), "같은 seed면 새 머리의 초기값이 방식과 관계없이 같아야 합니다"
print("통과")
"""),
("sol", """
같은 `seed`에서 여섯 방식은 **같은 새 머리 초기값**으로 시작하고, 처음부터와 무작위 고정은 특징 추출기의 무작위 초기값까지 같다. 그래서 두 방식의 차이는 "무엇을 불러오고 무엇을 고정했나"뿐이다. 이렇게 처리 하나만 다르게 둔 비교 조건이 대조군이다. 일부 해제는 3번 합성곱(1,168개)과 머리(1,570개)를 학습해 2,738개다.
"""),

("md", """
## 문제 7. 특징 추출과 대조군 (코드)

`run(method, n)`을 쓰세요. 대상 과제에서 클래스마다 `n`장을 **표본 시드 `100 + SEED`**로 뽑고(`sample`), `build(method, ck["model"], 1000 + SEED)`로 만든 모델을 **60에폭**, 섞기 시드 `1000 + SEED`로 학습한 뒤 `(테스트 정확도, 학습한 모델)`을 돌려줍니다.

점검 셀이 처음부터·무작위 고정·사전학습 고정을 n = 20·100에서 학습해 표를 출력합니다. 어느 방식이 이기는지는 점검하지 않습니다.

<details><summary>힌트</summary>

`Xn, yn = sample(task, n, seed=100 + SEED)`, `model, lr = build(method, ck["model"], 1000 + SEED)`, `train(model, Xn, yn, epochs=60, lr=lr, seed=1000 + SEED)`, `accuracy(model, task["X_te"], task["y_te"])`.
</details>
"""),
("todo", """
def run(method, n):
    pass   # 작성
""", """
def run(method, n):
    Xn, yn = sample(task, n, seed=100 + SEED)        # 표본 시드
    model, lr = build(method, ck["model"], 1000 + SEED)
    train(model, Xn, yn, epochs=60, lr=lr, seed=1000 + SEED)   # 초기화·섞기 시드
    return accuracy(model, task["X_te"], task["y_te"]), model
"""),
("run", """
results = {}
t0 = time.perf_counter()
for m in ["처음부터", "무작위 고정", "사전학습 고정"]:
    for n in NS:
        out = run(m, n)
        assert out is not None, "(정확도, 모델)을 return 하세요"
        acc, model = out
        results[m, n] = acc
        assert isinstance(acc, float) and 0.0 <= acc <= 1.0, f"{m} n={n}: 정확도 {acc}"
        if m != "처음부터":
            fresh, _ = build(m, ck["model"], 1000 + SEED)
            assert same_state(fresh[:7].state_dict(), model[:7].state_dict()), f"{m}: 고정한 특징 추출기가 학습 뒤 바뀌었습니다"
for n in NS:
    print(f"n = {n}: " + ", ".join(f"{m} {results[m, n]:.3f}" for m in ["처음부터", "무작위 고정", "사전학습 고정"]))
print(f"{time.perf_counter() - t0:.0f}초")
print("통과")
"""),
("sol", """
두 대조군은 다른 질문에 답한다. **처음부터**와 비교하면 "전이할 가치가 있나", **무작위 고정**과 비교하면 "학습된 특징이 도움이 되나"를 본다. 원고의 시드 5개 표에서 사전학습 고정은 n = 20·100에서 두 대조군보다 대체로 조금 높았지만, 시드 하나의 결과는 순서가 뒤집힐 수 있다. 그래서 이 점검 셀은 순위를 보지 않는다. 문제 10에서 원고의 짝 차이 표를 읽는다.
"""),

("md", """
## 문제 8. 전체 미세조정과 학습률·스텝 (코드)

1. 문제 7의 `run`으로 `"전체 1e-3"`과 `"전체 1e-4"`를 n = 20·100에서 학습해 `results[방식, n]`에 정확도를 넣으세요.
2. `steps(n)`을 쓰세요. 클래스마다 `n`장(학습 `2n`장)을 배치 64로 **60에폭** 학습할 때의 옵티마이저 스텝 수(정수)입니다. 마지막 배치가 64장보다 작아도 한 스텝입니다.

<details><summary>힌트</summary>

1. `for m in ["전체 1e-3", "전체 1e-4"]: for n in NS: results[m, n] = run(m, n)[0]`
2. 에폭마다 `math.ceil(2 * n / 64)` 스텝. 원고 15-8절: n = 20이면 학습 40장이 배치 하나라 1에폭 = 1스텝.
</details>
"""),
("todo", """
# 작성: results["전체 1e-3", n], results["전체 1e-4", n]

def steps(n):
    pass   # 작성
""", """
for m in ["전체 1e-3", "전체 1e-4"]:
    for n in NS:
        results[m, n] = run(m, n)[0]

def steps(n):
    return 60 * math.ceil(2 * n / 64)                # 에폭마다 ceil(학습 장수 / 64) 스텝
"""),
("run", """
for m in ["전체 1e-3", "전체 1e-4"]:
    for n in NS:
        assert (m, n) in results, f"results[{m!r}, {n}]이 없습니다"
        assert isinstance(results[m, n], float) and 0.0 <= results[m, n] <= 1.0, f"{m} n={n}: 정확도 {results[m, n]}"
assert steps(20) is not None, "스텝 수를 return 하세요"
assert (steps(20), steps(100), steps(500)) == (60, 240, 960), f"스텝 수 {steps(20)}, {steps(100)}, {steps(500)}. 에폭마다 ceil(2n / 64)"
for n in NS:
    print(f"n = {n} ({steps(n)}스텝): 전체 1e-3 {results['전체 1e-3', n]:.3f}, 전체 1e-4 {results['전체 1e-4', n]:.3f}, 처음부터 {results['처음부터', n]:.3f}")
print("통과")
"""),
("sol", """
60에폭은 n = 20에서 60스텝, n = 100에서 240스텝, n = 500에서 960스텝이다. 같은 에폭이라도 표본이 적으면 스텝이 적다. 학습률 0.0001은 한 스텝에 조금만 움직이므로, 적은 스텝에서는 사전학습 값에서 충분히 멀어지지 못한다. 원고 15-8절에서 n = 20을 1,200스텝까지 늘리자 0.0001도 0.001과 비슷한 검증 정확도에 닿았다. "작은 학습률이 나쁘다"가 아니라 "같은 스텝 수에서는 덜 학습된다"로 읽어야 한다.
"""),

("md", """
## 문제 9. 특징을 저장하고 로지스틱 회귀 (코드)

1. `extract(features, X)`를 쓰세요. 고정한 특징 추출기 `features`(`model[:7]`)를 평가 모드로, 기울기 없이 `X`에 한 번 통과시켜 **NumPy 배열** `(N, 784)`를 돌려줍니다.
2. `clf`: 사전학습 특징 추출기(`build("사전학습 고정", …)`의 `[:7]`, 아래에 `feat`로 준비)로 n = 100 표본의 특징을 뽑아 `LogisticRegression(max_iter=1000)`으로 학습한 모델.

점검 셀이 테스트 정확도를 문제 7의 토치 머리(사전학습 고정, n = 100)와 비교합니다.

<details><summary>힌트</summary>

1. `features.eval()`, `with torch.no_grad(): return features(X).numpy()`.
2. `X100`, `y100`은 문제 5에서 만든 n = 100 표본(시드 `100 + SEED`)입니다. `clf = LogisticRegression(max_iter=1000).fit(extract(feat, X100), y100.numpy())`. 원고 15-7절.
</details>
"""),
("run", """
feat = build("사전학습 고정", ck["model"], 1000 + SEED)[0][:7]
"""),
("todo", """
def extract(features, X):
    pass   # 작성

clf = None   # 작성
""", """
def extract(features, X):
    features.eval()
    with torch.no_grad():
        return features(X).numpy()                   # (N, 784)

clf = LogisticRegression(max_iter=1000).fit(extract(feat, X100), y100.numpy())
"""),
("run", """
F_te = extract(feat, task["X_te"])
assert F_te is not None, "특징 배열을 return 하세요"
assert isinstance(F_te, np.ndarray) and F_te.shape == (2000, 784), f"특징 {type(F_te).__name__} {getattr(F_te, 'shape', None)}. NumPy (2000, 784)"
assert np.isfinite(F_te).all() and (F_te >= 0).all(), "특징은 ReLU·풀링 뒤라 0 이상의 유한한 값입니다"
assert clf is not None and clf.coef_.shape == (1, 784), "clf를 n = 100 표본의 특징(784개)으로 학습하세요"
acc_lr = clf.score(F_te, task["y_te"].numpy())
acc_torch = results["사전학습 고정", 100]
print(f"로지스틱 {acc_lr:.3f}, 토치 머리 {acc_torch:.3f}, 차이 {acc_lr - acc_torch:+.3f}, 로지스틱 매개변수 {clf.coef_.size + clf.intercept_.size}개")
assert abs(acc_lr - acc_torch) <= 0.02, f"두 머리의 차이 {acc_lr - acc_torch:+.3f}. 같은 특징 위의 선형 분류기라 0.02 안쪽이어야 합니다. 표본(X100)과 특징 추출기를 확인하세요"
print("통과")
"""),
("sol", """
특징 추출기를 고정하면 같은 이미지는 늘 같은 특성 784개가 되므로, 한 번 뽑아 표로 저장해 두고 06장의 로지스틱 회귀를 얹을 수 있다. 원고 15-7절에서 이 방식은 매 스텝 특징 추출기를 통과시키는 것보다 훨씬 빨랐고 정확도는 토치 머리와 비슷했다. 이진 로지스틱 회귀의 매개변수는 계수 784개 + 절편 1개 = 785개로, 점수를 두 개 내는 `Linear(784, 2)`(1,570개)의 절반이다. 두 점수의 차이만 확률을 정하기 때문이다. 17장은 같은 생각을 문장 임베딩에 쓴다.
"""),

("md", """
## 문제 10. 결과 표 해석 (사례)

아래는 원고 15-6·15-8절의 결과(실행 PC, 테스트 2,000장, 시드 5개)다. 노트북의 시드 하나 결과가 아니라 **이 표의 이 조건에서** 맞는 문장을 고르세요. (a)~(d)의 답을 이어 쓴 문자열(예: `"ABAB"`)을 `q10`에 적으세요.

| n | 처음부터 | 무작위 고정 | 사전학습 고정 | 전체 1e-3 | 전체 1e-4 | 고정 − 처음부터 (승수) | 고정 − 무작위 고정 (승수) |
|---|---|---|---|---|---|---|---|
| 20 | 0.759 ± 0.036 | 0.756 ± 0.035 | 0.787 ± 0.047 | 0.790 ± 0.044 | 0.719 ± 0.021 | +0.027 (4/5) | +0.030 (4/5) |
| 100 | 0.826 ± 0.016 | 0.821 ± 0.014 | 0.849 ± 0.020 | 0.847 ± 0.017 | 0.802 ± 0.014 | +0.023 (5/5) | +0.028 (4/5) |
| 500 | 0.881 ± 0.012 | 0.862 ± 0.013 | 0.870 ± 0.008 | 0.887 ± 0.012 | 0.880 ± 0.007 | −0.011 (0/5) | +0.008 (3/5) |

전체 미세조정(n = 20) 검증 정확도: 학습률 0.001은 60스텝 0.800, 0.0001은 60스텝 0.737 → 300스텝 0.799. 누수(10클래스 사전학습) 고정 − 처음부터: n = 20 +0.035, n = 100 +0.041(누수 없음 +0.027, +0.023).

(a) n = 20·100에서 사전학습 고정과 처음부터를 비교하면
- `A`: 사전학습 고정이 대체로 조금 높았지만, 차이는 시드 표준편차와 같은 자릿수다
- `B`: 사전학습 고정이 모든 시드에서 0.05 이상 높아, 사전학습이 늘 크게 낫다고 말할 수 있다

(b) n = 500에서 사전학습 고정과 처음부터를 비교하면
- `A`: 라벨이 많아질수록 사전학습 이득이 커진다
- `B`: 이 조건에서는 고정 특징이 처음부터보다 낮았다

(c) 전체 미세조정 1e-4가 n = 20에서 가장 낮았던 이유로 이 장의 측정이 뒷받침하는 것은
- `A`: 같은 60에폭(n = 20이면 60스텝)에서 작은 학습률이 덜 학습되었다. 스텝을 늘리면 따라잡았다
- `B`: 학습률 0.0001은 미세조정에 맞지 않으므로 어떤 스텝 수에서도 0.001보다 낮다

(d) 사전학습 데이터에 대상 두 클래스까지 넣고(10클래스) 같은 실험을 하면
- `A`: 누수가 없을 때보다 이득(고정 − 처음부터)이 커져, 사전학습의 효과가 부풀려 보인다
- `B`: 이득이 달라지지 않으므로 사전학습 데이터에 무엇이 들었는지는 확인할 필요가 없다

<details><summary>힌트</summary>

원고 15-8절 "이 결과로 말할 수 있는 것과 없는 것". 짝 차이·승수, n에 따른 변화, 같은 스텝 수, 누수 측정을 다시 본다.
</details>
"""),
("todo", """
q10 = None
""", f"""
q10 = "{Q10_ANSWER}"
"""),
("run", f"""
check("q10", q10, "{H(Q10_ANSWER)}")
"""),
("sol", """
(a) `A`. n = 20·100에서 짝 차이는 +0.02~0.03이고 같은 시드끼리 4~5번 이겼지만, 같은 방식 안의 시드 표준편차(0.02~0.05)와 같은 자릿수다. "늘 크게 낫다"는 이 표로 말할 수 없다. (b) `B`. n = 500에서 고정 − 처음부터는 −0.011이고 다섯 시드 모두 졌다. 이득은 n이 커지면 사라지거나 뒤집혔다. (c) `A`. n = 20의 60에폭은 60스텝뿐이고, 스텝을 늘리자 0.0001도 0.001과 비슷해졌다. 학습률과 스텝 수가 섞인 결과다. (d) `A`. 사전학습 데이터에 대상 클래스가 있으면 이득이 커 보인다. 이 표의 결과는 효과가 보인 쌍을 고른 것(선택 편향)이고, 같은 데이터셋 안의 가까운 도메인이라는 점도 함께 기억한다.
"""),

("md", """
### 선택: 누수 실험

`RUN_OPTIONAL`을 `True`로 바꾸면 대상 두 클래스까지 넣은 10클래스로 사전학습(30초 안팎)한 뒤, 같은 표본·시드로 "사전학습 고정 + 머리"를 학습해 누수 없는 결과(문제 7)와 비교한다. 원고 15-8절은 시드 5개로 잰다.
"""),
("run", """
RUN_OPTIONAL = False
if RUN_OPTIONAL:
    torch.manual_seed(SEED)
    pre10 = train(make_cnn(10), XS, Y, epochs=5, lr=1e-3, seed=SEED)       # 대상 클래스까지 10클래스 전부
    for n in NS:
        Xn, yn = sample(task, n, seed=100 + SEED)
        model, lr = build("사전학습 고정", pre10.state_dict(), 1000 + SEED)
        train(model, Xn, yn, epochs=60, lr=lr, seed=1000 + SEED)
        acc_leak = accuracy(model, task["X_te"], task["y_te"])
        print(f"n = {n}: 누수 있는 고정 {acc_leak:.3f}, 누수 없는 고정 {results['사전학습 고정', n]:.3f}, 처음부터 {results['처음부터', n]:.3f}")
else:
    print("건너뜀(RUN_OPTIONAL = False)")
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 3에서 머리 키를 빼지 않고 `strict=False`만 주면 어떤 오류가 나는지 확인했다.
- [ ] 문제 5에서 `copy.deepcopy`를 빼고 점검 셀이 실패하는 것을 확인했다.
- [ ] 문제 7·8의 내 결과(시드 1)를 원고 15-6절 출력의 시드별 값(시드 1)과 비교해 같은 점과 다른 점을 적었다.
- [ ] 원고 15-9절 선택 기준표의 세 줄을 내 말로 다시 적어 두었다.

다음 장(16장)에서는 큰 글 데이터로 사전학습한 언어 모델을 불러와 쓴다.
"""),
]
