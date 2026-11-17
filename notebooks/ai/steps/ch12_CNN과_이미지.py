from hashlib import sha256


def H(v):
    """객관식·예측 답의 지문(문제지에 답이 그대로 보이지 않게)."""
    return sha256(str(v).strip().upper().encode()).hexdigest()[:12]


CELLS = [
("md", """
# 12장 실습. CNN과 이미지

**목표:** 합성곱·출력 크기·풀링을 작은 배열로 직접 계산하고, 다중 분류 손실을 손으로 맞춘 뒤, Fashion-MNIST로 작은 CNN을 조립·학습한다. 같은 조건의 MLP, 증강한 CNN과 비교하고 혼동행렬을 읽는다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 점검 셀은 **승패를 보지 않는다.** shape, 손실이 유한한지, 배치 평가 규칙, 저장 후 다시 불러와 같은 예측을 내는지 같은 조건만 본다. 정확도는 찍기 수준(0.1)보다 충분히 높은지만 본다.
- 함수 문제는 **입력 배열을 바꾸지 않는다.**
- 문제 2는 문제 1을, 문제 7~10은 문제 6·7의 함수를 쓴다. 순서대로 푼다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

**데이터:** Fashion-MNIST(약 31MB)를 먼저 한 번 내려받아 둔다(원고 12-6절). 이 노트북은 환경 변수 `EDU_DATA_DIR`에 폴더가 있으면 그 폴더를, 없으면 `~/.cache/edu-app/data`를 읽는다. 아래 명령도 같은 규칙으로 폴더를 고른다. 터미널에서:

```bash
python -c "import os; from pathlib import Path; from torchvision.datasets import FashionMNIST; FashionMNIST(os.environ.get('EDU_DATA_DIR', str(Path.home() / '.cache' / 'edu-app' / 'data')), download=True)"
```

**노트북 전용 설정:** 분할(층화 10,000장 → 훈련 8,000 / 검증 2,000, 테스트 10,000 고정)과 표준화는 원고와 같다. 학습은 원고의 최대 15에폭 대신 **최대 5에폭**(`NB_EPOCHS`)으로 줄였다. 원고는 작성 PC에서 MLP·CNN·증강 CNN을 시드 3개씩 15에폭 학습했지만, 독자 PC(CPU)에서 노트북 전체가 몇 분 안에 끝나게 하려고 시드 1개(0)·5에폭으로 줄였다. 그래서 정확도는 원고보다 조금 낮고, 모델 사이의 차이나 순서도 원고와 다를 수 있다. 시드 3개 반복은 끝의 선택 셀에서 켤 수 있다.

권장 시간: 1시간 30분. 해설 노트북 전체 실행은 CPU에서 몇 분 걸린다.
"""),
("run", """
import copy, hashlib, math, os, tempfile, time
from pathlib import Path
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from torchvision.datasets import FashionMNIST
from torchvision.transforms import v2
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "Malgun Gothic"     # Windows 한글 글꼴
plt.rcParams["axes.unicode_minus"] = False

def check(name, value, digest):
    assert value is not None, f"{name}: 답을 적으세요"
    got = hashlib.sha256(str(value).strip().upper().encode()).hexdigest()[:12]
    assert got == digest, f"{name}: 다시 생각해 보세요"
    print(name, "통과")

NB_EPOCHS = 5        # 원고는 최대 15에폭. 노트북은 독자 CPU 시간을 줄이려고 5에폭(인내 3은 원고와 같다)
PATIENCE = 3

# 원고 12-3절의 작은 배열
x = np.array([[1, 2, 0, 1, 3],
              [0, 1, 2, 3, 1],
              [1, 0, 1, 2, 2],
              [2, 1, 0, 1, 0],
              [0, 2, 1, 0, 1]])
kernel = np.array([[1, 0, -1],
                   [1, 0, -1],
                   [1, 0, -1]])
x2 = np.array([[0, 1, 1, 0, 2],
               [1, 0, 0, 1, 1],
               [2, 1, 0, 0, 1],
               [0, 0, 1, 2, 1],
               [1, 1, 0, 1, 0]])
kernel2 = np.array([[0, 1, 0],
                    [1, -4, 1],
                    [0, 1, 0]])

# Fashion-MNIST: 원고 12-6절과 같은 분할·표준화
DATA = os.environ.get("EDU_DATA_DIR") or str(Path.home() / ".cache" / "edu-app" / "data")
train_full = FashionMNIST(DATA, train=True, download=False)
test_full = FashionMNIST(DATA, train=False, download=False)
KO = ["티셔츠/상의", "바지", "풀오버", "드레스", "코트", "샌들", "셔츠", "운동화", "가방", "앵클부츠"]
labels = train_full.targets.numpy()
idx_10k, _ = train_test_split(np.arange(len(labels)), train_size=10_000, stratify=labels, random_state=0)
idx_tr, idx_va = train_test_split(idx_10k, test_size=2_000, stratify=labels[idx_10k], random_state=0)
X_tr, y_tr = train_full.data[idx_tr], train_full.targets[idx_tr]      # (8000, 28, 28) uint8, (8000,) int64
X_va, y_va = train_full.data[idx_va], train_full.targets[idx_va]
X_te, y_te = test_full.data, test_full.targets
x01 = X_tr.float() / 255
MEAN, STD = x01.mean().item(), x01.std().item()                      # 훈련 데이터로만

eval_tf = v2.Compose([
    v2.ToImage(),                                    # (1, 28, 28) uint8 이미지 텐서로
    v2.ToDtype(torch.float32, scale=True),           # 0~255 → 0~1 float32
    v2.Normalize([MEAN], [STD]),                     # (값 − 평균) / 표준편차
])

class ImageDataset(Dataset):
    def __init__(self, images, labels, transform):
        self.images, self.labels, self.transform = images, labels, transform

    def __len__(self):
        return len(self.images)

    def __getitem__(self, i):
        x = self.transform(self.images[i].reshape(1, 28, 28))   # uint8 (1, 28, 28) → float32 (1, 28, 28)
        return x, int(self.labels[i])                            # 정답은 스칼라 정수

ds_tr = ImageDataset(X_tr, y_tr, eval_tf)
ds_va = ImageDataset(X_va, y_va, eval_tf)
ds_te = ImageDataset(X_te, y_te, eval_tf)
va_loader = DataLoader(ds_va, batch_size=256)        # 검증·테스트는 섞지 않는다
te_loader = DataLoader(ds_te, batch_size=256)
loss_fn = nn.CrossEntropyLoss()

def train_one_epoch(model, loader, optimizer):       # 11장과 같다
    model.train()
    total, n = 0.0, 0
    for xb, yb in loader:
        optimizer.zero_grad()
        loss = loss_fn(model(xb), yb)
        loss.backward()
        optimizer.step()
        total += loss.item() * len(xb)
        n += len(xb)
    return total / n

def fit(make_model, train_ds, seed=0, max_epochs=NB_EPOCHS, patience=PATIENCE):
    # 원고 12-6절 fit. evaluate는 문제 7에서 작성한다
    torch.manual_seed(seed)                          # 초기 가중치(와 증강 난수)
    model = make_model()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
    loader = DataLoader(train_ds, batch_size=64, shuffle=True, num_workers=0,
                        generator=torch.Generator().manual_seed(seed))   # 섞는 순서
    history, best, wait, t0 = [], {"loss": math.inf}, 0, time.perf_counter()
    for epoch in range(1, max_epochs + 1):
        tr_loss = train_one_epoch(model, loader, optimizer)
        va_loss, va_acc = evaluate(model, va_loader)
        history.append((tr_loss, va_loss, va_acc))
        if va_loss < best["loss"]:
            best, wait = {"loss": va_loss, "epoch": epoch, "state": copy.deepcopy(model.state_dict())}, 0
        else:
            wait += 1
            if wait >= patience:
                break
    model.load_state_dict(best["state"])             # 가장 좋았던 에폭으로
    return {"model": model, "history": history, "best": best["epoch"], "seconds": time.perf_counter() - t0}

def best_acc(r):
    return r["history"][r["best"] - 1][2]

def shift(images, dy, dx):
    # uint8 이미지 (..., H, W)를 아래로 dy, 오른쪽으로 dx만큼 옮기고 빈자리는 0(원고 12-8절)
    out = torch.zeros_like(images)
    H, W = images.shape[-2:]
    out[..., max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = images[..., max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
    return out

print("훈련", len(idx_tr), "/ 검증", len(idx_va), "/ 테스트", len(X_te), "/ 겹치는 인덱스", len(set(idx_tr) & set(idx_va)))
print("훈련 범주별:", np.bincount(labels[idx_tr]))
print("표준화 통계(훈련만):", round(MEAN, 4), round(STD, 4))
xb0, yb0 = next(iter(DataLoader(ds_tr, batch_size=64)))
print("배치", tuple(xb0.shape), xb0.dtype, tuple(yb0.shape), yb0.dtype)
"""),

("md", """
## 문제 1. 합성곱 한 칸 (코드)

`conv_at(x, k, i, j)`를 쓰세요. 2차원 입력 `x`(H, W)와 커널 `k`(kh, kw)로, 출력의 `(i, j)` 칸 값(스트라이드 1, 패딩 0, 절편 없음)을 **정수**로 돌려줍니다.

- 커널이 덮는 구역은 `x`의 `i`행·`j`열부터 `kh`행·`kw`열입니다.
- 겹친 칸끼리 곱해 모두 더합니다(원고 12-3절 ①).
- 커널이 정사각형이 아니어도 됩니다.

<details><summary>힌트</summary>

`kh, kw = k.shape`, `patch = x[i:i + kh, j:j + kw]`, `int((patch * k).sum())`.
</details>
"""),
("todo", """
def conv_at(x, k, i, j):
    pass   # 작성
""", """
def conv_at(x, k, i, j):
    kh, kw = k.shape
    patch = x[i:i + kh, j:j + kw]                    # 커널이 덮는 구역
    return int((patch * k).sum())                    # 겹친 칸끼리 곱해 더한다
"""),
("run", """
def torch_conv(a, k):
    out = F.conv2d(torch.tensor(a, dtype=torch.float32)[None, None], torch.tensor(k, dtype=torch.float32)[None, None])
    return out[0, 0].numpy().round().astype(int)

x_before = x.copy()
r1 = conv_at(x, kernel, 0, 0)
assert r1 is not None, "결과를 return 하세요"
assert isinstance(r1, (int, np.integer)), f"정수를 돌려주세요(지금 {type(r1).__name__})"
assert np.array_equal(x, x_before), "입력 배열이 바뀌었습니다"
ref1 = torch_conv(x, kernel)
mine1 = np.array([[conv_at(x, kernel, i, j) for j in range(3)] for i in range(3)])
assert np.array_equal(mine1, ref1), f"출력 칸 값이 F.conv2d와 다릅니다. 내 결과:{mine1.tolist()}. 구역은 x[i:i+kh, j:j+kw]입니다"
rng = np.random.default_rng(0)
a1, k1 = rng.integers(-3, 4, (6, 7)), rng.integers(-2, 3, (2, 3))          # 정사각형이 아닌 커널
ref_r = torch_conv(a1, k1)
mine_r = np.array([[conv_at(a1, k1, i, j) for j in range(ref_r.shape[1])] for i in range(ref_r.shape[0])])
assert np.array_equal(mine_r, ref_r), "직사각형 커널(2×3)에서 값이 다릅니다. kh, kw를 따로 쓰세요"
print("왼쪽 위 칸:", r1, "/ 출력 3×3:", mine1.tolist())
print("통과")
"""),
("sol", """
출력 한 칸은 커널이 덮은 구역과 커널의 원소별 곱의 합이다. 9칸 모두 **같은 커널 값**으로 계산되므로, 위치를 옮겨도 가중치는 새로 생기지 않는다. 이것이 합성곱 층의 매개변수 수가 입력의 높이·너비와 무관한 이유다(이 장의 CNN 전체는 `Flatten` 뒤 `Linear`의 입력 수가 입력 크기에 따라 달라진다). `F.conv2d`도 커널을 뒤집지 않고 그대로 겹친다(상호상관, 원고 12-3절 수학 상자).
"""),

("md", """
## 문제 2. 입력 채널이 둘 이상이면 (코드)

`conv_multi(xs, ks)`를 쓰세요. 입력 `xs`(C, H, W)와 커널 `ks`(C, kh, kw)를 받아, **채널마다 곱의 합을 구해 모두 더한** 출력 `(H − kh + 1, W − kw + 1)` 정수 배열을 돌려줍니다. 문제 1의 `conv_at`를 써도 됩니다.

<details><summary>힌트</summary>

`C, H, W = xs.shape`, `kh, kw = ks.shape[1:]`. 출력 칸마다 `sum(conv_at(xs[c], ks[c], i, j) for c in range(C))`.
</details>
"""),
("todo", """
def conv_multi(xs, ks):
    pass   # 작성
""", """
def conv_multi(xs, ks):
    C, H, W = xs.shape
    kh, kw = ks.shape[1:]
    out = np.zeros((H - kh + 1, W - kw + 1), dtype=int)
    for i in range(out.shape[0]):
        for j in range(out.shape[1]):
            out[i, j] = sum(conv_at(xs[c], ks[c], i, j) for c in range(C))   # 채널마다 구해 더한다
    return out
"""),
("run", """
def torch_conv_multi(xs, ks):
    out = F.conv2d(torch.tensor(xs, dtype=torch.float32)[None], torch.tensor(ks, dtype=torch.float32)[None])
    return out[0, 0].numpy().round().astype(int)

xs2, ks2 = np.stack([x, x2]), np.stack([kernel, kernel2])
xs_before = xs2.copy()
r2 = conv_multi(xs2, ks2)
assert r2 is not None, "결과를 return 하세요"
r2 = np.asarray(r2)
assert np.array_equal(xs2, xs_before), "입력 배열이 바뀌었습니다"
assert r2.shape == (3, 3), f"출력 모양이 {r2.shape}입니다. 5×5 입력, 3×3 커널이면 (3, 3)"
assert np.array_equal(r2, torch_conv_multi(xs2, ks2)), "F.conv2d(입력 채널 2개)와 값이 다릅니다. 채널마다 구한 곱의 합을 더하세요(평균이 아님)"
assert r2[0, 0] == conv_at(x, kernel, 0, 0) + conv_at(x2, kernel2, 0, 0), "출력 한 칸 = 채널 0의 곱의 합 + 채널 1의 곱의 합"
rng = np.random.default_rng(1)
a2, k2 = rng.integers(-3, 4, (3, 6, 5)), rng.integers(-2, 3, (3, 3, 2))     # 채널 3개, 직사각형 커널
assert np.array_equal(np.asarray(conv_multi(a2, k2)), torch_conv_multi(a2, k2)), "채널 3개·직사각형 커널에서 값이 다릅니다"
print("채널 0:", conv_at(x, kernel, 0, 0), "/ 채널 1:", conv_at(x2, kernel2, 0, 0), "/ 출력 한 칸:", r2[0, 0])
print("통과")
"""),
("sol", """
입력 채널이 여러 개여도 커널 한 묶음 `(C_in, k, k)`는 출력 **한 장**을 만든다. 채널마다 따로 곱의 합을 구한 뒤 더하기 때문이다(원고 12-3절 ⑤). 출력 채널을 여러 장 만들려면 이런 묶음을 `C_out`개 둔다. 그래서 `Conv2d`의 가중치 shape이 `(C_out, C_in, k, k)`다.
"""),

("md", """
## 문제 3. 출력 크기와 매개변수 수 (코드)

두 함수를 쓰세요.

1. `out_size(n, k, stride=1, padding=0)`: 한 변이 `n`인 입력, 커널 `k`, 양쪽 패딩 `padding`, 스트라이드 `stride`일 때 출력 한 변의 크기(정수).
2. `conv_params(c_in, c_out, k)`: `nn.Conv2d(c_in, c_out, k)`(절편 있음)의 매개변수 수(정수).

<details><summary>힌트</summary>

출력 크기는 $\\lfloor (n + 2p - k) / s \\rfloor + 1$, 파이썬으로 `(n + 2 * padding - k) // stride + 1`. 매개변수 수는 가중치 `c_out × c_in × k × k`에 절편 `c_out`을 더합니다(원고 12-11절).
</details>
"""),
("todo", """
def out_size(n, k, stride=1, padding=0):
    pass   # 작성

def conv_params(c_in, c_out, k):
    pass   # 작성
""", """
def out_size(n, k, stride=1, padding=0):
    return (n + 2 * padding - k) // stride + 1

def conv_params(c_in, c_out, k):
    return c_out * c_in * k * k + c_out              # 가중치 + 절편(출력 채널마다 하나)
"""),
("run", """
assert out_size(5, 3) is not None and conv_params(1, 8, 3) is not None, "결과를 return 하세요"
bad = []
for n in [5, 7, 28, 32]:
    for k in [1, 2, 3, 5]:
        for s in [1, 2, 3]:
            for p in [0, 1, 2]:
                if n + 2 * p < k:
                    continue
                want = F.conv2d(torch.zeros(1, 1, n, n), torch.zeros(1, 1, k, k), stride=s, padding=p).shape[-1]
                if out_size(n, k, s, p) != want:
                    bad.append((n, k, s, p, out_size(n, k, s, p), want))
assert not bad, f"출력 크기가 다른 경우 {len(bad)}개. 예: (n, k, s, p, 내 값, 실제) = {bad[0]}. 패딩은 양쪽에 붙고, 나눗셈은 내림입니다"
assert out_size(28, 2, 2) == nn.MaxPool2d(2)(torch.zeros(1, 1, 28, 28)).shape[-1], "같은 식이 최대 풀링(k = s = 2)에도 쓰입니다"
for c_in, c_out, k in [(1, 8, 3), (8, 16, 3), (3, 16, 5), (2, 1, 1)]:
    want = sum(p.numel() for p in nn.Conv2d(c_in, c_out, k).parameters())
    assert conv_params(c_in, c_out, k) == want, f"Conv2d({c_in}, {c_out}, {k})의 매개변수 수가 다릅니다(내 값 {conv_params(c_in, c_out, k)}). 절편도 셉니다"
print("28×28, k=3: 패딩 1·스트라이드 1 →", out_size(28, 3, 1, 1), "/ 패딩 1·스트라이드 2 →", out_size(28, 3, 2, 1))
print("conv1·conv2 매개변수:", conv_params(1, 8, 3), conv_params(8, 16, 3))
print("통과")
"""),
("sol", """
합성곱 층의 매개변수 수 공식에는 입력의 높이·너비가 들어가지 않는다. 같은 커널을 모든 위치에 쓰기 때문이다. 반면 출력 **크기**는 입력 크기·패딩·스트라이드로 정해진다. 커널이 홀수 $k$이고 스트라이드 1이면 패딩 $(k - 1)/2$가 크기를 유지한다. 식의 내림 때문에 스트라이드 2에서 마지막에 창이 다 들어가지 않는 자리는 버려진다.
"""),

("md", """
## 문제 4. 최대 풀링과 shape 추적 (코드 + 예측)

1. `maxpool2(a)`를 쓰세요. 높이·너비가 짝수인 2차원 배열 `a`(H, W)를 2×2 창으로 겹치지 않게 나눠 창마다 최댓값을 고른 `(H/2, W/2)` 배열을 돌려줍니다. `nn.MaxPool2d(2)`와 같은 계산입니다.
2. 다음 모델에 `(B, 1, 32, 32)`를 넣을 때 `Flatten` 뒤 길이(= 마지막 `Linear`의 입력 수)를 정수로 `q4`에 적으세요.

```python
nn.Sequential(nn.Conv2d(1, 6, 5), nn.ReLU(), nn.MaxPool2d(2),
              nn.Conv2d(6, 16, 5), nn.ReLU(), nn.MaxPool2d(2),
              nn.Flatten(), nn.Linear(???, 10))
```

<details><summary>힌트</summary>

1. `H, W = a.shape`, `a.reshape(H // 2, 2, W // 2, 2).max(axis=(1, 3))`. 반복문으로 `a[2*i:2*i+2, 2*j:2*j+2].max()`를 써도 됩니다.
2. 패딩이 없으므로 합성곱마다 크기가 `k − 1`만큼 줄고, 풀링마다 절반이 됩니다. 마지막 채널 수 × 높이 × 너비.
</details>
"""),
("todo", """
def maxpool2(a):
    pass   # 작성

q4 = None
""", """
def maxpool2(a):
    H, W = a.shape
    return a.reshape(H // 2, 2, W // 2, 2).max(axis=(1, 3))   # 2×2 창마다 최댓값

q4 = 400                                             # 32 → 28 → 14 → 10 → 5, 16 × 5 × 5
"""),
("run", """
a4 = np.array([[1, 3, 2, 0],
               [4, 2, 1, 1],
               [0, 1, 5, 6],
               [2, 2, 7, 0]])
a4_before = a4.copy()
r4 = maxpool2(a4)
assert r4 is not None, "결과를 return 하세요"
assert np.array_equal(a4, a4_before), "입력 배열이 바뀌었습니다"
r4 = np.asarray(r4)
assert r4.shape == (2, 2), f"모양이 {r4.shape}입니다. 4×4 → (2, 2)"
def torch_pool(a):
    return nn.MaxPool2d(2)(torch.tensor(a, dtype=torch.float32)[None, None])[0, 0].numpy()
assert np.array_equal(r4, torch_pool(a4)), f"값이 nn.MaxPool2d(2)와 다릅니다: {r4.tolist()}. 2×2 창은 겹치지 않습니다"
rng = np.random.default_rng(2)
a4r = rng.integers(0, 50, (6, 8))
assert np.array_equal(np.asarray(maxpool2(a4r)), torch_pool(a4r)), "6×8 배열에서 nn.MaxPool2d(2)와 다릅니다(높이·너비가 달라도 됩니다)"
for col in [0, 1, 2]:
    dot = np.zeros((4, 4), dtype=int); dot[0, col] = 9
    print(f"점이 {col}열:", np.asarray(maxpool2(dot)).tolist())
""" + f"""check("q4", q4, "{H(400)}")
"""),
("sol", """
1. 풀링에는 학습 매개변수가 없고, 채널·배치 축은 그대로 둔 채 높이·너비만 절반이 된다. 점이 1열 → 2열로 1픽셀 움직이면 창 경계를 넘어 출력의 9가 옆 칸으로 간다(원고 12-4절 반례).
2. 32 −(5 − 1)→ 28 → 풀링 14 −(5 − 1)→ 10 → 풀링 5. 채널 16이므로 16 × 5 × 5 = **400**. 직접 텐서를 넣어 `print(h.shape)`로 확인하면 확실하다(문제 6).
"""),

("md", """
## 문제 5. 다중 분류 손실과 `argmax` 평가 (코드)

**먼저 읽을 것: 로그 확률을 직접 계산하는 방법.** 손실은 정답 범주 확률의 −log 평균이다(06장 6-6절). 그런데 소프트맥스로 확률을 먼저 만들고 log를 하면, 점수 차이가 클 때(예: 점수 `[1000, 0]`, 정답 1) 정답 확률이 float32에서 0으로 반올림되어 `−log 0 = inf`가 된다. 그래서 확률을 거치지 않고 **로그 확률**을 바로 만든다. 한 표본의 점수가 $z_1, \\dots, z_K$일 때 소프트맥스 확률은 $p_k = e^{z_k} / \\sum_j e^{z_j}$이므로, 양변에 log를 하면

$$\\log p_k = z_k - \\log \\sum_j e^{z_j}$$

다. "점수에서 로그-합-지수(log-sum-exp)를 뺀다"는 뜻이다. 모든 점수에서 같은 값을 빼도 소프트맥스는 같으므로(원고 12-5절), 지수가 넘치지 않게 먼저 **행마다 가장 큰 점수**를 뺀다. 그러면 지수는 모두 1 이하이고, 합에는 $e^0 = 1$이 하나 있어 log 안이 0이 되지 않는다.

이 문제에서 처음 쓰는 함수:

- `z.max(dim=1, keepdim=True)`: 행마다(축 1을 따라) 최댓값을 구한다. 축을 지정한 `max`는 **값과 위치 두 가지**를 함께 돌려주므로 값만 쓰려면 `.values`를 붙인다. `keepdim=True`면 결과 shape이 `(B,)`가 아니라 `(B, 1)`이라 `(B, K)`에서 바로 뺄 수 있다(02장 브로드캐스팅).
- `torch.exp`, `torch.log`: 원소별 지수·자연로그. `.sum(dim=1, keepdim=True)`는 행마다 더해 `(B, 1)`로 둔다.
- `log_p[torch.arange(B), y]`: 표본 i마다 열 `y[i]`를 고른다(원고 12-5절 `p[torch.arange(2), y]`와 같은 인덱싱).

두 함수를 쓰세요.

1. `ce_loss(z, y)`: 점수 `z`(B, K) float, 정답 `y`(B,) long을 받아 교차 엔트로피 손실(배치 평균, 스칼라 텐서)을 계산합니다. **로그 확률을 직접 계산합니다**: 행마다 가장 큰 점수를 뺀다 → 위 식으로 로그 확률 `(B, K)`를 만든다 → 표본마다 정답 범주의 로그 확률을 고른다 → 부호를 바꿔 평균한다. 점수가 커도 `inf`·`nan`이 나오면 안 됩니다. `nn.CrossEntropyLoss`·`F.cross_entropy`·`torch.softmax`·`log_softmax`·`logsumexp`는 쓰지 않습니다.
2. `accuracy(z, y)`: 점수가 가장 큰 범주(`argmax(dim=1)`)를 예측으로 삼아 정답 비율을 파이썬 `float`로 돌려줍니다.

<details><summary>힌트</summary>

`z = z - z.max(dim=1, keepdim=True).values`, `log_p = z - torch.log(torch.exp(z).sum(dim=1, keepdim=True))`, `-log_p[torch.arange(len(y)), y].mean()`. 정확도는 `(z.argmax(dim=1) == y).float().mean().item()`.
</details>
"""),
("todo", """
def ce_loss(z, y):
    pass   # 작성

def accuracy(z, y):
    pass   # 작성
""", """
def ce_loss(z, y):
    z = z - z.max(dim=1, keepdim=True).values                       # 가장 큰 점수를 빼도 소프트맥스는 같다
    log_p = z - torch.log(torch.exp(z).sum(dim=1, keepdim=True))    # 로그 확률 (B, K)
    return -log_p[torch.arange(len(y)), y].mean()                   # 정답 범주의 −log 확률, 배치 평균

def accuracy(z, y):
    return (z.argmax(dim=1) == y).float().mean().item()
"""),
("run", """
zs = torch.tensor([[2.0, 1.0, 0.1], [0.5, 2.5, 0.3]]); ys = torch.tensor([0, 2])
r5 = ce_loss(zs, ys)
assert r5 is not None, "ce_loss: 결과를 return 하세요"
assert np.isclose(float(r5), nn.CrossEntropyLoss()(zs, ys).item(), atol=1e-5), f"원고 예제에서 {float(r5):.4f} ≠ CrossEntropyLoss {nn.CrossEntropyLoss()(zs, ys).item():.4f}"
torch.manual_seed(5)
zr, yr = torch.randn(37, 10) * 3, torch.randint(0, 10, (37,))
assert np.isclose(float(ce_loss(zr, yr)), nn.CrossEntropyLoss()(zr, yr).item(), atol=1e-5), "무작위 점수(B=37, K=10)에서 CrossEntropyLoss와 다릅니다. 정답 범주를 표본마다 고르세요"
assert np.isclose(float(ce_loss(torch.zeros(5, 10), torch.tensor([0, 3, 9, 1, 2]))), math.log(10), atol=1e-5), "같은 점수(균등 예측)이면 손실은 log 10입니다"
big = ce_loss(torch.tensor([[1000.0, 0.0]]), torch.tensor([1]))
assert math.isfinite(float(big)), "점수가 크면 inf·nan이 나옵니다. 행마다 가장 큰 점수를 빼고, 확률을 거치지 말고 로그 확률을 바로 만드세요"
assert np.isclose(float(big), 1000.0, atol=1e-3), f"점수 [1000, 0], 정답 1이면 손실은 1000입니다(지금 {float(big)})"
zg = zr.clone().requires_grad_(True)
ce_loss(zg, yr).backward()
assert zg.grad is not None and torch.isfinite(zg.grad).all(), "ce_loss는 torch 연산으로 계산해 backward가 되어야 합니다"
a5 = accuracy(zr, yr)
assert a5 is not None, "accuracy: 결과를 return 하세요"
assert isinstance(a5, float), f"정확도를 파이썬 float로 돌려주세요(지금 {type(a5).__name__}). .item()"
z_acc = torch.tensor([[0.1, 2.0, -1.0],
                      [3.0, 0.0, 0.5],
                      [0.2, 0.1, 0.9],
                      [1.0, 1.5, 0.0]])             # 행마다 가장 큰 점수의 범주: 1, 0, 2, 1
y_acc = torch.tensor([1, 0, 0, 1])                   # 4개 중 3개를 맞힌다
assert np.isclose(accuracy(z_acc, y_acc), 0.75), f"정확도 {accuracy(z_acc, y_acc)}. 행마다(dim=1) 가장 큰 점수의 범주로 예측합니다"
assert accuracy(zs, ys) == 0.5, "원고 예제: 표본 0은 맞히고 표본 1은 틀립니다"
assert accuracy(z_acc, torch.tensor([1, 0, 2, 1])) == 1.0 and accuracy(z_acc, torch.tensor([0, 1, 0, 0])) == 0.0, "모두 맞히면 1.0, 모두 틀리면 0.0"
print("원고 예제 손실", round(float(r5), 4), "/ 균등 예측", round(math.log(10), 4), "/ 큰 점수", float(big))
print("통과")
"""),
("sol", """
손실은 **정답 범주 확률의 −log** 평균이다(06장 6-6절). 확률을 먼저 계산한 뒤 log를 하면 점수 차이가 클 때 확률이 0으로 반올림되어 `log 0 = −∞`가 된다. 가장 큰 점수를 빼고 로그 확률 $z_k - \\log \\sum_j e^{z_j}$를 바로 만들면 지수가 1 이하라 넘치지 않는다. `nn.CrossEntropyLoss`가 안에서 하는 일이 이것이다. 그래서 모델 마지막 층은 소프트맥스 없이 점수를 내고, 정답은 범주 번호 `(B,)` long으로 넘긴다.
"""),

("md", """
## 문제 6. CNN 조립과 shape 확인 (코드)

`make_cnn()`을 쓰세요. 원고 12-4절 표의 CNN을 `nn.Sequential`로 만들어 돌려줍니다. 층 순서(0~7)를 지킵니다.

| 번호 | 층 | 출력 shape |
|---|---|---|
| 0, 1 | `Conv2d(1, 8, 3, padding=1)`, ReLU | `(B, 8, 28, 28)` |
| 2 | `MaxPool2d(2)` | `(B, 8, 14, 14)` |
| 3, 4 | `Conv2d(8, 16, 3, padding=1)`, ReLU | `(B, 16, 14, 14)` |
| 5 | `MaxPool2d(2)` | `(B, 16, 7, 7)` |
| 6 | `Flatten` | `(B, ?)` |
| 7 | `Linear(?, 10)` | `(B, 10)` |

<details><summary>힌트</summary>

`?`는 16 × 7 × 7입니다. 원고 12-6절 `make_cnn`.
</details>
"""),
("todo", """
def make_cnn():
    pass   # 작성
""", """
def make_cnn():
    return nn.Sequential(
        nn.Conv2d(1, 8, 3, padding=1),               # 0
        nn.ReLU(),                                   # 1
        nn.MaxPool2d(2),                             # 2
        nn.Conv2d(8, 16, 3, padding=1),              # 3
        nn.ReLU(),                                   # 4
        nn.MaxPool2d(2),                             # 5
        nn.Flatten(),                                # 6
        nn.Linear(16 * 7 * 7, 10),                   # 7
    )
"""),
("run", """
torch.manual_seed(0)
cnn6 = make_cnn()
assert cnn6 is not None, "결과를 return 하세요"
assert isinstance(cnn6, nn.Sequential), "nn.Sequential로 만드세요"
kinds = [type(layer).__name__ for layer in cnn6]
want_kinds = ["Conv2d", "ReLU", "MaxPool2d", "Conv2d", "ReLU", "MaxPool2d", "Flatten", "Linear"]
assert kinds == want_kinds, f"층 순서가 {kinds}입니다. 표의 0~7 순서대로"
assert tuple(cnn6[0].weight.shape) == (8, 1, 3, 3) and tuple(cnn6[3].weight.shape) == (16, 8, 3, 3), "합성곱 층의 채널 수·커널 크기를 확인하세요"
h = xb0
shapes = []
for layer in cnn6:
    h = layer(h)
    shapes.append(tuple(h.shape))
assert shapes[0] == (64, 8, 28, 28), f"0번 뒤 {shapes[0]}. padding=1이면 크기가 유지됩니다"
assert shapes[5] == (64, 16, 7, 7), f"5번(두 번째 풀링) 뒤 {shapes[5]}입니다. (64, 16, 7, 7)이어야 합니다"
assert shapes[-1] == (64, 10), f"출력 {shapes[-1]}. 범주 10개 점수 (B, 10)"
n_params = sum(p.numel() for p in cnn6.parameters())
assert n_params == conv_params(1, 8, 3) + conv_params(8, 16, 3) + 784 * 10 + 10, f"매개변수 수 {n_params}가 다릅니다"
for i, (k, s) in enumerate(zip(kinds, shapes)):
    print(i, k, s)
print("전체 매개변수 수", n_params)
print("통과")
"""),
("sol", """
`Linear`의 입력 수는 shape을 따라가서 구한다. 28 → 풀링 → 14 → 풀링 → 7, 채널 16이라 16 × 7 × 7 = 784다. 매개변수는 80 + 1,168 + 7,850 = 9,098개로, 마지막 `Linear`가 가장 많다. 패딩이나 풀링 횟수를 바꾸면 784도 바뀐다. 잘못 적으면 첫 배치에서 `mat1 and mat2 shapes cannot be multiplied` 오류가 나므로, 이렇게 배치 하나를 층마다 통과시켜 shape을 찍어 보는 것이 가장 빠른 확인이다.
"""),

("md", """
## 문제 7. 배치 단위 평가 함수 (코드)

`evaluate(model, loader)`를 쓰세요. `loader`를 한 바퀴 돌며 `(평균 손실, 정확도)`를 파이썬 `float` 두 개로 돌려줍니다. 손실 함수는 준비 셀의 `loss_fn`(`CrossEntropyLoss`)입니다.

- `model.eval()`, `torch.no_grad()` 안에서 계산합니다.
- 예측은 `z.argmax(dim=1)`입니다.
- **배치 평가 규칙**: 손실은 `Σ(배치 평균 손실 × 배치 크기) / 전체 표본 수`, 정확도는 `전체 정답 수 / 전체 표본 수`입니다. 마지막 배치는 크기가 다르므로 배치 평균들을 단순 평균하면 틀립니다.

이 함수는 준비 셀의 `fit`이 매 에폭 검증에 씁니다. 점검 뒤 다음 셀에서 CNN을 학습합니다.

<details><summary>힌트</summary>

원고 12-6절 `evaluate`. `total += loss_fn(z, yb).item() * len(xb)`, `correct += (z.argmax(dim=1) == yb).sum().item()`, `n += len(xb)`, 끝에 `return total / n, correct / n`.
</details>
"""),
("todo", """
def evaluate(model, loader):
    pass   # 작성
""", """
def evaluate(model, loader):
    model.eval()
    total, correct, n = 0.0, 0, 0
    with torch.no_grad():
        for xb, yb in loader:
            z = model(xb)
            total += loss_fn(z, yb).item() * len(xb)              # 배치 평균 × 배치 크기
            correct += (z.argmax(dim=1) == yb).sum().item()       # 맞힌 개수
            n += len(xb)
    return total / n, correct / n                                 # 전체 표본 수로 나눈다
"""),
("run", """
torch.manual_seed(7)
m7 = nn.Sequential(nn.Flatten(), nn.Linear(784, 10))
with torch.no_grad():
    m7[1].weight.mul_(5)                                          # 범주마다 손실이 크게 다르게
order7 = torch.argsort(y_va, stable=True).tolist()                # 정답 순서로 정렬: 마지막 배치는 한 범주뿐
sorted_va = torch.utils.data.Subset(ds_va, order7)
odd_loader = DataLoader(sorted_va, batch_size=300)                # 300 × 6 + 마지막 200
res7 = evaluate(m7, odd_loader)
assert res7 is not None, "결과를 return 하세요"
l7, a7 = res7
assert isinstance(l7, float) and isinstance(a7, float), f"float 두 개를 돌려주세요(지금 {type(l7).__name__}, {type(a7).__name__})"
X_all = torch.stack([sorted_va[i][0] for i in range(len(sorted_va))])
y_all = y_va[order7]
with torch.no_grad():
    z_all = m7(X_all)
    batch_means = [loss_fn(m7(xb), yb).item() for xb, yb in odd_loader]
    batch_accs = [(m7(xb).argmax(dim=1) == yb).float().mean().item() for xb, yb in odd_loader]
want_l, want_a = loss_fn(z_all, y_all).item(), (z_all.argmax(dim=1) == y_all).sum().item() / len(y_all)
assert abs(np.mean(batch_means) - want_l) > 1e-3 * want_l and abs(np.mean(batch_accs) - want_a) > 1e-3, "점검용 모델이 규칙 차이를 드러내지 못했습니다(점검 셀 문제)"
hint = " (배치 평균들을 단순 평균했습니다. 배치 크기를 곱해 더한 뒤 전체 수로 나누세요)" if np.isclose(l7, np.mean(batch_means), rtol=1e-6) else ""
assert np.isclose(l7, want_l, rtol=1e-5), f"손실 {l7:.6f} ≠ 전체 표본 평균 {want_l:.6f}" + hint
assert np.isclose(a7, want_a, rtol=1e-9), f"정확도 {a7:.4f} ≠ 전체 정답 수 / 전체 수 {want_a:.4f}. 맞힌 개수를 더해 전체 수로 나누고, argmax(dim=1)로 예측합니다"
grad_on = []
h7 = m7.register_forward_hook(lambda mod, inp, out: grad_on.append(torch.is_grad_enabled()))
evaluate(m7, odd_loader); h7.remove()
assert grad_on and not any(grad_on), "평가 중 기울기 기록이 켜져 있습니다. torch.no_grad() 안에서 계산하세요"
m7d = nn.Sequential(nn.Flatten(), nn.Dropout(0.5), nn.Linear(784, 10)); m7d.train()
assert evaluate(m7d, va_loader) == evaluate(m7d, va_loader), "드롭아웃 모델에서 평가할 때마다 값이 다릅니다. model.eval()을 부르세요"
print(f"배치 300(정답 순서로 정렬): 손실 {l7:.4f} (배치 평균의 단순 평균이면 {np.mean(batch_means):.4f}), "
      f"정확도 {a7:.4f} (단순 평균이면 {np.mean(batch_accs):.4f})")
print("통과")
"""),
("sol", """
검증 2,000장을 300장씩 나누면 마지막 배치는 200장이다. 배치 평균 7개를 그냥 평균하면 마지막 배치의 표본 하나하나가 더 큰 비중을 가져 전체 평균과 달라진다. 배치 평균에 배치 크기를 곱해 더하면 "표본 손실의 합"이 되므로, 전체 수로 나누면 한꺼번에 넣었을 때와 같다. 정확도도 맞힌 **개수**를 더한 뒤 나눈다. 이미지는 표보다 커서 검증·테스트 전체를 한 번에 모델에 넣으면 메모리가 모자랄 수 있어 이렇게 배치로 돈다.
"""),
("md", """
### CNN 학습(실행만)

문제 6·7 함수로 CNN을 학습한다. 배치 64, Adam(학습률 0.001), 최대 `NB_EPOCHS`에폭, 인내 3에폭, 시드 0. 학습 전 손실은 균등 예측의 기준 손실 $\\log 10 \\approx 2.303$ **부근**이면 된다. 셀 하나가 CPU에서 수십 초 걸린다.
"""),
("run", """
torch.manual_seed(0)
loss0, acc0 = evaluate(make_cnn(), va_loader)
print(f"학습 전: 검증 손실 {loss0:.3f} (균등 예측 기준 {math.log(10):.3f}), 정확도 {acc0:.3f}")
runs = {"CNN": fit(make_cnn, ds_tr, seed=0)}
r = runs["CNN"]
for e, (tr, va, acc) in enumerate(r["history"], start=1):
    print(f"에폭 {e}: 훈련 손실 {tr:.3f}, 검증 손실 {va:.3f}, 검증 정확도 {acc:.3f}")
print(f"가장 좋은 에폭 {r['best']}, 학습 시간 {r['seconds']:.0f}초")
assert 1.5 < loss0 < 3.5, f"학습 전 손실 {loss0:.3f}가 log 10(2.303)에서 너무 멉니다"
assert all(math.isfinite(v) for h_ in r["history"] for v in h_[:2]), "손실에 inf·nan이 있습니다"
assert 1 <= len(r["history"]) <= NB_EPOCHS and 1 <= r["best"] <= len(r["history"]), "에폭 기록이 이상합니다"
assert np.isclose(evaluate(r["model"], va_loader)[0], min(h_[1] for h_ in r["history"]), rtol=1e-5), "돌려받은 모델이 가장 좋았던 에폭의 모델이 아닙니다"
assert best_acc(r) > 0.5, f"검증 정확도 {best_acc(r):.3f}. 기준선 0.1보다 충분히 높아야 합니다. 학습률·zero_grad·loss_fn 입력을 확인하세요"
print("통과")
"""),
("md", """
### 저장과 재로딩(실행만)

`state_dict`와 표준화 통계·범주 이름을 함께 저장하고, 같은 구조의 새 모델에 불러와 검증 예측 2,000개가 모두 같은지 본다(원고 12-9절).
"""),
("run", """
def predict(model, loader):
    model.eval()
    preds = []
    with torch.no_grad():
        for xb, _ in loader:
            preds.append(model(xb).argmax(dim=1).numpy())
    return np.concatenate(preds)

path = os.path.join(tempfile.mkdtemp(), "fashion_cnn.pt")
cnn_final = runs["CNN"]["model"]
torch.save({"model": cnn_final.state_dict(), "mean": MEAN, "std": STD, "classes": train_full.classes}, path)
ck = torch.load(path, weights_only=True)
restored = make_cnn()
restored.load_state_dict(ck["model"])
same = np.array_equal(predict(restored, va_loader), predict(cnn_final, va_loader))
print(sorted(ck), ck["mean"] == MEAN, same)
assert same, "다시 불러온 모델의 예측이 다릅니다"
print("통과")
"""),

("md", """
## 문제 8. MLP와 같은 조건으로 비교 (코드)

`make_mlp()`를 쓰세요. 원고 12-2절의 MLP(`784 → 128 → ReLU → 10`) 앞에 `nn.Flatten()`을 두어 `(B, 1, 28, 28)`을 `(B, 784)`로 펴는 `nn.Sequential`을 돌려줍니다. 점검 셀이 CNN과 **같은 분할·전처리·시드·옵티마이저·에폭 규칙**으로 학습해 비교표를 출력합니다. 어느 쪽이 이기는지는 점검하지 않습니다(시드 1개라 흔들림이 있다).

<details><summary>힌트</summary>

`nn.Sequential(nn.Flatten(), nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))`. 원고 12-7절 `make_mlp`.
</details>
"""),
("todo", """
def make_mlp():
    pass   # 작성
""", """
def make_mlp():
    return nn.Sequential(nn.Flatten(), nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))
"""),
("run", """
mlp8 = make_mlp()
assert mlp8 is not None, "결과를 return 하세요"
assert isinstance(mlp8, nn.Sequential) and isinstance(mlp8[0], nn.Flatten), "맨 앞에 nn.Flatten()을 둔 nn.Sequential"
assert tuple(mlp8(xb0).shape) == (64, 10), f"출력 {tuple(mlp8(xb0).shape)}. (B, 10)이어야 합니다"
n_mlp = sum(p.numel() for p in mlp8.parameters())
assert n_mlp == 784 * 128 + 128 + 128 * 10 + 10, f"매개변수 수 {n_mlp}. 은닉 128유닛 한 층입니다"
runs["MLP"] = fit(make_mlp, ds_tr, seed=0)                   # CNN과 같은 fit: 같은 시드·Adam·배치·에폭 규칙
for name in ["MLP", "CNN"]:
    r = runs[name]
    va_loss, va_acc = r["history"][r["best"] - 1][1:]
    print(f"{name:4s}: 매개변수 {sum(p.numel() for p in r['model'].parameters()):>7,}개, 가장 좋은 에폭 {r['best']}/{len(r['history'])}, "
          f"검증 손실 {va_loss:.3f}, 검증 정확도 {va_acc:.3f}, 학습 시간 {r['seconds']:.0f}초")
r = runs["MLP"]
assert all(math.isfinite(v) for h_ in r["history"] for v in h_[:2]), "손실에 inf·nan이 있습니다"
assert best_acc(r) > 0.5, f"MLP 검증 정확도 {best_acc(r):.3f}. 기준선 0.1보다 충분히 높아야 합니다"
print("통과")
"""),
("sol", """
공정한 비교는 모델 말고 모두 같아야 한다. `fit`은 매번 **새 모델·새 옵티마이저**를 만들고, 같은 시드로 초기화와 섞는 순서를 정한다. 원고(15에폭, 작성 PC)에서는 CNN이 매개변수가 11분의 1인데도 검증 정확도가 조금 높았다. 5에폭에서는 차이가 더 작거나 순서가 바뀔 수 있다. 시드 하나의 차이가 시드 사이 흔들림보다 작으면 어느 쪽이 낫다고 말할 수 없다(끝의 선택 셀). CNN은 모든 위치에서 커널을 곱하므로 매개변수가 적어도 한 에폭이 더 오래 걸린다.
"""),

("md", """
## 문제 9. 증강은 훈련 데이터에만 (코드)

1. `train_tf_aug`: 원고 12-8절의 훈련용 변환을 `v2.Compose`로 만드세요. 순서는 `ToImage` → **이동**(상하·좌우 각각 −2~+2픽셀, 빈자리 0, 매번) → **좌우 반전**(확률 0.5) → `ToDtype(float32, scale=True)` → `Normalize([MEAN], [STD])`.
2. `ds_tr_aug`: 훈련 이미지 `X_tr`, `y_tr`에 `train_tf_aug`를 쓰는 `ImageDataset`.

검증·테스트 데이터셋(`ds_va`, `ds_te`)은 그대로 `eval_tf`를 씁니다. 점검 뒤 다음 셀에서 증강한 CNN을 학습하고, 검증 이미지를 1·2픽셀 옮겨 세 모델을 평가합니다.

<details><summary>힌트</summary>

이동은 `v2.RandomCrop(28, padding=2)`(사방에 0을 2줄 붙인 32×32에서 28×28을 무작위로 잘라 냄), 반전은 `v2.RandomHorizontalFlip(p=0.5)`. 0 채움이 **표준화 전**에 일어나야 빈자리가 배경과 같은 값이 됩니다.
</details>
"""),
("todo", """
train_tf_aug = None   # 작성
ds_tr_aug = None      # 작성
""", """
train_tf_aug = v2.Compose([
    v2.ToImage(),
    v2.RandomCrop(28, padding=2),                    # 0을 2줄씩 붙이고 28×28을 무작위로 = −2~+2픽셀 이동
    v2.RandomHorizontalFlip(p=0.5),                  # 확률 0.5로 좌우 반전
    v2.ToDtype(torch.float32, scale=True),
    v2.Normalize([MEAN], [STD]),
])
ds_tr_aug = ImageDataset(X_tr, y_tr, train_tf_aug)   # 훈련용만 증강
"""),
("run", """
assert train_tf_aug is not None and ds_tr_aug is not None, "train_tf_aug와 ds_tr_aug를 만드세요"
assert train_tf_aug is not eval_tf, "훈련용 변환은 eval_tf와 다른 객체여야 합니다"
assert ds_va.transform is eval_tf and ds_te.transform is eval_tf, "검증·테스트 데이터셋은 eval_tf 그대로 둡니다"
assert isinstance(ds_tr_aug, ImageDataset) and ds_tr_aug.transform is train_tf_aug, "ds_tr_aug = ImageDataset(X_tr, y_tr, train_tf_aug)"
assert len(ds_tr_aug) == len(X_tr) and torch.equal(ds_tr_aug.images, X_tr), "훈련 이미지(X_tr)에만 증강을 씁니다"
mark = torch.zeros(1, 28, 28, dtype=torch.uint8)
mark[0, 10, 14], mark[0, 10, 17] = 255, 100         # 밝은 점·어두운 점: 이동과 반전을 함께 알아낸다
bright, dim = (255 - 0) / 255, 100 / 255
torch.manual_seed(0)
dys, dxs, flips = [], [], []
for _ in range(600):
    out = train_tf_aug(mark)
    assert tuple(out.shape) == (1, 28, 28) and out.dtype == torch.float32, f"출력이 {tuple(out.shape)} {out.dtype}입니다. (1, 28, 28) float32"
    raw = out[0] * STD + MEAN                        # 표준화를 되돌린 0~1 값
    rb = (raw - bright).abs().argmin().item(); rd = (raw - dim).abs().argmin().item()
    (r_b, c_b), (r_d, c_d) = divmod(rb, 28), divmod(rd, 28)
    flip = c_d < c_b                                 # 반전되면 어두운 점이 왼쪽으로
    dys.append(r_b - 10); dxs.append((27 - c_b if flip else c_b) - 14); flips.append(flip)
assert set(dys) == set(range(-2, 3)) and set(dxs) == set(range(-2, 3)), f"이동 범위가 세로 {sorted(set(dys))}, 가로 {sorted(set(dxs))}입니다. 각각 −2~+2"
assert 0.35 < np.mean(flips) < 0.65, f"좌우 반전 비율이 {np.mean(flips):.2f}입니다. 확률 0.5"
back = (0 - MEAN) / STD
torch.manual_seed(1)
outs = torch.stack([train_tf_aug(torch.full((1, 28, 28), 255, dtype=torch.uint8)) for _ in range(50)])
assert np.isclose(outs.min().item(), back, atol=1e-4), f"빈자리 값이 {outs.min().item():.3f}입니다. 배경(0)을 표준화한 {back:.3f}이어야 합니다. 이동을 표준화 전에 하세요"
assert np.isclose(outs.max().item(), (1 - MEAN) / STD, atol=1e-4), "0~1 변환과 표준화를 확인하세요"
assert torch.equal(eval_tf(mark), eval_tf(mark)), "eval_tf는 그대로여야 합니다"
print("세로 이동별 횟수:", {v: dys.count(v) for v in range(-2, 3)})
print("가로 이동별 횟수:", {v: dxs.count(v) for v in range(-2, 3)}, "/ 반전 비율", round(float(np.mean(flips)), 2))
print("통과")
"""),
("sol", """
`RandomCrop(28, padding=2)`는 사방에 0을 2줄 붙인 뒤 잘라 내므로 −2~+2의 정수 이동이 같은 확률로 일어난다. 0 채움이 표준화 **전**이라 빈자리가 원래 배경(표준화하면 약 −0.81)과 같다. 표준화 뒤에 0을 채우면 배경보다 밝은 테두리가 생긴다. 검증·테스트에 무작위 증강을 넣으면 같은 모델이라도 평가할 때마다 점수가 달라져 비교 기준이 흔들린다(원고 12-8절). 그래서 **먼저 나누고, 증강은 훈련 데이터를 꺼낼 때만** 한다.
"""),
("md", """
### 증강한 CNN 학습과 이동 평가(실행만)

증강 없는 CNN과 같은 시드·같은 규칙으로 `ds_tr_aug`만 바꿔 학습한다. 그다음 검증 2,000장을 원본, {위·아래·왼·오른} × {1, 2픽셀}로 옮겨(빈자리는 표준화 전 0) 세 모델을 평가한다. 결과는 원고와 다를 수 있다. 어떤 모델이 이기는지는 점검하지 않는다.
"""),
("run", """
runs["CNN+증강"] = fit(make_cnn, ds_tr_aug, seed=0)
r = runs["CNN+증강"]
print(f"CNN+증강: 가장 좋은 에폭 {r['best']}/{len(r['history'])}, 검증 정확도 {best_acc(r):.3f}, 학습 시간 {r['seconds']:.0f}초")

CONDS = [("원본", 0, 0), ("위 1", -1, 0), ("위 2", -2, 0), ("아래 1", 1, 0), ("아래 2", 2, 0),
         ("왼 1", 0, -1), ("왼 2", 0, -2), ("오른 1", 0, 1), ("오른 2", 0, 2)]
shift_loaders = [DataLoader(ImageDataset(shift(X_va, dy, dx), y_va, eval_tf), batch_size=256) for _, dy, dx in CONDS]
print(" " * 9 + " ".join(f"{c[0]:>6s}" for c in CONDS) + "   평균   최악")
shift_acc = {}
for name in ["MLP", "CNN", "CNN+증강"]:
    acc = np.array([evaluate(runs[name]["model"], loader)[1] for loader in shift_loaders])
    shift_acc[name] = acc
    print(f"{name:8s} " + " ".join(f"{a:6.3f}" for a in acc) + f" {acc.mean():6.3f} {acc.min():6.3f}")
for name, acc in shift_acc.items():
    print(f"{name:8s} 원본 {acc[0]:.3f} → 1픽셀 평균 {acc[[1, 3, 5, 7]].mean():.3f} → 2픽셀 평균 {acc[[2, 4, 6, 8]].mean():.3f}")
assert all(math.isfinite(v) for h_ in r["history"] for v in h_[:2]), "손실에 inf·nan이 있습니다"
assert best_acc(r) > 0.5, f"증강 CNN 검증 정확도 {best_acc(r):.3f}. 기준선 0.1보다 충분히 높아야 합니다"
assert all(acc.shape == (9,) and (acc > 0.2).all() for acc in shift_acc.values()), "이동 평가 정확도가 이상합니다"
print("통과")
"""),

("md", """
## 문제 10. 혼동행렬 읽기와 선택 기준 (코드 + 사례)

1. `most_confused_pair(cm)`를 쓰세요. K×K 혼동행렬(K ≥ 2, 행 정답, 열 예측)을 받아 **서로 헷갈린 수의 합** `cm[i, j] + cm[j, i]`가 가장 큰 범주 쌍 `(i, j)`를 `i < j`인 파이썬 정수 튜플로 돌려줍니다. 대각선(맞힌 수)은 후보가 아니므로 **`i < j`인 쌍만** 비교하고, 입력 배열은 바꾸지 않습니다. 동률이면(오분류가 하나도 없을 때 포함) `i`가 작은 쌍, `i`가 같으면 `j`가 작은 쌍을 고릅니다. 예를 들어 모두 0이면 `(0, 1)`입니다.
2. 각 상황에 가장 알맞은 선택을 고르세요. (a)~(d) 순서대로 이어 쓴 문자열을 `q10`에 적으세요.

- `C`: CNN(합성곱 + 풀링 + 마지막 `Linear`)을 기본으로, 펴서 MLP는 기준선으로
- `T`: 트리 앙상블(07·09장)
- `A`: 훈련 데이터에만 라벨을 보존하는 증강(이동·좌우 반전), 검증·테스트는 전처리만
- `P`: 큰 데이터로 미리 학습한 CNN을 가져와 쓴다(15장)

(a) 64×64 흑백 부품 사진이 5만 장 있다. 결함 종류 5가지를 분류한다.
(b) 고객 표(나이, 가입 기간, 월 사용액 등 20개 열)로 해지 여부를 예측한다.
(c) 28×28 흑백 상품 사진이 2,000장뿐이고, 촬영 때 상품 위치가 1~2픽셀씩 흔들린다.
(d) 224×224 컬러 사진이 범주마다 100장 정도밖에 없다.

<details><summary>힌트</summary>

1. `K = len(cm)`, `best = None`. `for i in range(K): for j in range(i + 1, K):`에서 `s = cm[i, j] + cm[j, i]`가 지금까지보다 **클 때만**(`>`) `best`를 바꾸면 동률에서 앞의 쌍이 남습니다. 첫 쌍 `(0, 1)`로 시작하세요.
2. 원고 12-10절 표.
</details>
"""),
("todo", """
def most_confused_pair(cm):
    pass   # 작성

q10 = None
""", """
def most_confused_pair(cm):
    K = len(cm)
    best, best_sum = (0, 1), cm[0, 1] + cm[1, 0]     # 첫 유효 쌍에서 시작
    for i in range(K):
        for j in range(i + 1, K):                    # i < j인 쌍만(대각선은 후보가 아니다)
            s = cm[i, j] + cm[j, i]                  # i→j와 j→i 오답을 합친다
            if s > best_sum:                         # 동률이면 앞의 쌍을 그대로 둔다
                best, best_sum = (i, j), s
    return int(best[0]), int(best[1])

q10 = "CTAP"
"""),
("run", """
c1 = np.array([[50, 9, 0],
               [2, 40, 8],
               [0, 7, 30]])                          # 칸 하나는 0→1(9)이 가장 크지만 쌍의 합은 1·2(8 + 7)가 크다
c1_before = c1.copy()
p1 = most_confused_pair(c1)
assert p1 is not None, "결과를 return 하세요"
assert np.array_equal(c1, c1_before), "입력 혼동행렬이 바뀌었습니다"
assert isinstance(p1, tuple) and len(p1) == 2 and all(isinstance(v, int) for v in p1), f"파이썬 정수 두 개의 튜플을 돌려주세요(지금 {p1!r})"
assert p1 == (1, 2), f"{p1}. 한 칸이 아니라 cm[i, j] + cm[j, i]를 봅니다"
c2 = np.array([[90, 0, 0, 0], [0, 95, 1, 0], [0, 0, 80, 0], [0, 0, 0, 99]])
assert most_confused_pair(c2) == (1, 2), "대각선은 빼고, i < j 순서로 돌려줍니다"
assert most_confused_pair(np.diag([10, 20, 30])) == (0, 1), f"오분류가 하나도 없으면 첫 유효 쌍 (0, 1)입니다(지금 {most_confused_pair(np.diag([10, 20, 30]))}). 대각선 (i, i)는 답이 될 수 없습니다"
assert most_confused_pair(np.zeros((2, 2), dtype=int)) == (0, 1), "2×2 영행렬이면 (0, 1)입니다"
c3 = np.array([[5, 3, 0, 0],
               [0, 5, 0, 0],
               [0, 0, 5, 1],
               [0, 0, 2, 5]])                        # (0, 1)과 (2, 3)이 모두 3으로 동률
assert most_confused_pair(c3) == (0, 1), f"동률이면 앞의 쌍을 고릅니다(지금 {most_confused_pair(c3)})"
mean_acc = {name: best_acc(runs[name]) for name in runs}
final_name = max(mean_acc, key=mean_acc.get)         # 시드 하나뿐이라 원고(시드 3개 평균)보다 흔들림에 좌우되기 쉽다
final = runs[final_name]["model"]
cm = confusion_matrix(y_va.numpy(), predict(final, va_loader), labels=list(range(10)))
i, j = most_confused_pair(cm)
print("최종 모델(검증 정확도 기준):", final_name, {k: round(v, 3) for k, v in mean_acc.items()})
print(cm)
print(f"가장 헷갈리는 쌍: {KO[i]}·{KO[j]} ({cm[i, j]} + {cm[j, i]}장)")
print("범주별 재현율:", {KO[k]: round(float(cm[k, k] / cm[k].sum()), 2) for k in range(10)})
assert cm.sum() == 2000 and (cm.sum(axis=1) == 200).all(), "혼동행렬의 행 합은 범주마다 200장입니다"
""" + f"""check("q10", q10, "{H('CTAP')}")
"""),
("sol", """
1. 한 방향의 가장 큰 칸만 보면 "A를 B로" 틀린 것만 보인다. 두 범주가 서로 헷갈리는 정도는 두 칸의 합으로 본다. 원고 작성 PC에서는 티셔츠/상의·셔츠(16 + 28장)였고, 셔츠의 재현율이 0.6 근처로 가장 낮았다. 노트북의 5에폭 모델에서도 윗옷끼리(티셔츠/상의·셔츠·풀오버·코트) 헷갈리는 칸이 큰지 확인한다. 헷갈리는 쌍을 찾으면 그 범주의 틀린 이미지를 직접 보고, 사람에게도 어려운지·라벨이 틀린 것은 아닌지부터 본다.
2. (a) 격자 모양 입력이고 데이터가 충분하면 CNN이 기본이다. (b) 열마다 뜻이 있는 표 데이터에는 "이웃 픽셀"이 없다. 트리 앙상블이 기본이다. (c) 데이터가 적고 위치가 흔들리면 그 흔들림을 훈련 증강으로 넣는다. 검증은 증강하지 않는다. (d) 크고 적은 컬러 이미지는 처음부터 학습하기보다 사전학습 CNN을 가져와 쓴다(15장).
"""),
("md", """
### 최종 테스트 한 번(실행만)

모델 선택이 끝났으므로 테스트 10,000장으로 **한 번만** 평가한다. 이 숫자를 보고 모델을 다시 고르면 테스트 데이터가 검증 데이터로 바뀐다(05장).
"""),
("run", """
te_loss, te_acc = evaluate(final, te_loader)
print(f"{final_name} 테스트: 손실 {te_loss:.3f}, 정확도 {te_acc:.3f}")
assert math.isfinite(te_loss) and te_acc > 0.5, "테스트 결과가 이상합니다"
print("통과")
"""),
("md", """
### 선택: 시드 3개 반복

시드 하나의 차이가 시드 사이의 흔들림보다 작으면 "어느 쪽이 낫다"고 말할 수 없다. 아래 셀의 `RUN_OPTIONAL`을 `True`로 바꾸면 시드 1·2로 세 모델을 더 학습해 평균을 낸다(CPU에서 몇 분 걸린다). 에폭을 원고처럼 15로 늘리려면 `NB_EPOCHS = 15`로 바꾸고 준비 셀부터 다시 실행한다.
"""),
("run", """
RUN_OPTIONAL = False
if RUN_OPTIONAL:
    seeds = {name: {0: runs[name]} for name in runs}
    for name, make, ds in [("MLP", make_mlp, ds_tr), ("CNN", make_cnn, ds_tr), ("CNN+증강", make_cnn, ds_tr_aug)]:
        for s in [1, 2]:
            seeds[name][s] = fit(make, ds, seed=s)
        accs = [best_acc(seeds[name][s]) for s in [0, 1, 2]]
        print(f"{name}: 시드 0·1·2 검증 정확도 {[round(a, 3) for a in accs]}, 평균 {np.mean(accs):.3f}")
else:
    print("건너뜀(RUN_OPTIONAL = False)")
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 5에서 가장 큰 점수를 빼는 줄을 지우고 점수 [1000, 0] 점검이 실패하는 것을 확인했다.
- [ ] 문제 7에서 손실을 배치 평균의 단순 평균으로 바꾸고 점검 셀이 실패하는 것을 확인했다.
- [ ] 문제 9의 이동 평가 표에서, 내 결과의 원본·2픽셀 평균을 원고 12-8절과 비교해 같은 점과 다른 점을 적었다.
- [ ] 원고 12-12절 선택 기준표의 세 줄을 내 말로 다시 적어 두었다.

다음 장(13장)에서는 순서가 있는 데이터(텍스트)를 다룬다.
"""),
]
