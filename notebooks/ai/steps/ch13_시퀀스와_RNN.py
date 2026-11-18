from hashlib import sha256


def H(v):
    """객관식·예측 답의 지문(문제지에 답이 그대로 보이지 않게)."""
    return sha256(str(v).strip().upper().encode()).hexdigest()[:12]


CELLS = [
("md", """
# 13장 실습. 시퀀스와 RNN

**목표:** 어휘·ID·패딩을 만들고, 원-핫 × 행렬이 임베딩 조회와 같음을 확인한다. 순환 층과 LSTM의 한 시점 계산을 NumPy로 구현해 PyTorch와 맞추고, 첫 입력 기울기를 재고, 패딩된 배치에서 마지막 실제 시점을 고른다. 모델 클래스를 만들어 기억 과제를 학습하고, NSMC 리뷰로 기준선과 임베딩 + LSTM을 비교한다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 점검 셀은 **승패를 보지 않는다.** shape, NumPy와 내장 층의 일치(허용 오차 `atol=1e-6`), 데이터 계약(ID 범위, `1 ≤ lengths ≤ 30` 등)만 본다.
- 함수 문제는 **입력 배열을 바꾸지 않는다.**
- 문제 9는 문제 1의 함수를, 문제 10은 문제 8의 모델 클래스를 쓴다. 순서대로 푼다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

**데이터:** 문제 9·10은 NSMC 리뷰 파일 두 개(약 19.5MB)가 있어야 한다. 원고 13-9절의 명령으로 먼저 한 번 내려받아 둔다. 이 노트북은 환경 변수 `EDU_DATA_DIR`에 폴더가 있으면 그 폴더를, 없으면 `~/.cache/edu-app/data`를 읽는다(그 안의 `nsmc/ratings_train.txt`, `nsmc/ratings_test.txt`). 문제 1~8은 내려받을 것이 없다.

**노트북 전용 설정:** NSMC의 분할(훈련 6,000 / 검증 2,000 / 테스트 10,000)·어휘(훈련만, 3,000개 + 패딩 0 + `<unk>` 1)·절단(앞 30단어)은 원고와 같다. 기억 과제는 원고의 길이 5·10·20 × 시드 3개 × 1,500스텝 대신 **길이 5·10 × 시드 1개(0) × 600스텝**(`NB_STEPS`)으로 줄였다. 독자 PC(CPU)에서 노트북 전체가 몇 분 안에 끝나게 하려는 것이다. 그래서 정확도는 원고와 다를 수 있고, 시드 사이의 흔들림은 원고 13-8절의 시드 3개 결과를 읽어 해석한다.

권장 시간: 1시간 30분. 해설 노트북 전체 실행은 CPU에서 1~2분 걸린다.
"""),
("run", """
import copy, hashlib, math, os, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression

def check(name, value, digest):
    assert value is not None, f"{name}: 답을 적으세요"
    got = hashlib.sha256(str(value).strip().upper().encode()).hexdigest()[:12]
    assert got == digest, f"{name}: 다시 생각해 보세요"
    print(name, "통과")

PAD, UNK = 0, 1           # 0은 패딩, 1은 <unk>, 실제 단어는 2부터(원고 13-3절)
NB_STEPS = 600            # 원고는 1,500스텝. 노트북은 독자 CPU 시간을 줄이려고 600스텝
NB_TS = [5, 10]           # 원고는 5·10·20. 노트북은 5·10
NB_SEED = 0               # 원고는 시드 0·1·2. 노트북은 0 하나

small_docs = ["배우 연기 가 좋다", "연기 가 별로 다", "배우 가 좋다 정말 좋다"]
print("준비 완료: torch", torch.__version__)
"""),

("md", """
## 문제 1. 어휘 사전·ID·패딩 만들기 (코드)

두 함수를 쓰세요.

1. `build_vocab(docs, max_words)`: 문장 목록 `docs`를 공백으로 잘라(`.split()`) 단어마다 등장 횟수를 세고, **횟수가 큰 순서, 같으면 단어의 사전순**으로 앞 `max_words`개를 골라 `{단어: ID}` 사전을 돌려줍니다. ID는 2부터 차례로 붙입니다(0 패딩, 1 `<unk>`).
2. `encode(docs, word_to_id, max_len)`: 문장마다 앞 `max_len`단어까지만 쓰고, 사전에 없는 단어는 `UNK`(1), 남는 오른쪽 칸은 `PAD`(0)로 채운 `(N, max_len)` 정수 배열(`np.int64`)을 돌려줍니다.

<details><summary>힌트</summary>

1. `counts = {}`에 `counts[w] = counts.get(w, 0) + 1`로 센 뒤 `sorted(counts, key=lambda w: (-counts[w], w))[:max_words]`. `{w: i + 2 for i, w in enumerate(top)}`.
2. `ids = np.zeros((len(docs), max_len), dtype=np.int64)`, 문장마다 `seq = [word_to_id.get(w, UNK) for w in s.split()[:max_len]]`, `ids[r, :len(seq)] = seq` (원고 13-9절 `encode`).
</details>
"""),
("todo", """
def build_vocab(docs, max_words):
    pass   # 작성

def encode(docs, word_to_id, max_len):
    pass   # 작성
""", """
def build_vocab(docs, max_words):
    counts = {}
    for s in docs:
        for w in s.split():
            counts[w] = counts.get(w, 0) + 1
    top = sorted(counts, key=lambda w: (-counts[w], w))[:max_words]   # 횟수 큰 순, 같으면 사전순
    return {w: i + 2 for i, w in enumerate(top)}                     # 0 패딩, 1 <unk>

def encode(docs, word_to_id, max_len):
    ids = np.zeros((len(docs), max_len), dtype=np.int64)
    for r, s in enumerate(docs):
        seq = [word_to_id.get(w, UNK) for w in s.split()[:max_len]]  # 앞 max_len단어, 없는 단어는 <unk>
        ids[r, :len(seq)] = seq
    return ids
"""),
("run", """
docs_before = list(small_docs)
v1 = build_vocab(small_docs, 3)
assert v1 is not None, "build_vocab: 결과를 return 하세요"
assert small_docs == docs_before, "입력 목록이 바뀌었습니다"
assert v1 == {"가": 2, "좋다": 3, "배우": 4}, f"{v1}. 횟수: 가 3, 좋다 3, 배우 2, 연기 2 … 같은 횟수는 사전순(배우 < 연기)입니다"
assert build_vocab(small_docs, 100) == {"가": 2, "좋다": 3, "배우": 4, "연기": 5, "다": 6, "별로": 7, "정말": 8}, "max_words가 단어 수보다 크면 모든 단어가 들어갑니다"
e1 = encode(small_docs + ["최고 다"], v1, 4)
assert e1 is not None, "encode: 결과를 return 하세요"
e1 = np.asarray(e1)
assert e1.shape == (4, 4) and e1.dtype == np.int64, f"shape {e1.shape}, dtype {e1.dtype}. (N, max_len) int64입니다"
assert e1.tolist() == [[4, 1, 2, 3], [1, 2, 1, 1], [4, 2, 3, 1], [1, 1, 0, 0]], f"{e1.tolist()}. 없는 단어는 1, 남는 칸은 0, 앞 max_len단어만"
print(v1)
print(e1)
print("통과")
"""),
("sol", """
ID는 이름표라 크기에 뜻이 없다. 0(패딩, "여기에는 단어가 없다")과 1(`<unk>`, "단어가 있지만 사전에 없다")은 뜻이 달라서 따로 둔다. 동률을 사전순으로 정해 두면 실행마다 같은 어휘가 나온다. 어휘는 **훈련 문장만으로** 만든다(문제 9).
"""),

("md", """
## 문제 2. 원-핫 × 행렬 = `nn.Embedding` (코드)

`onehot_embed(ids, weight)`를 쓰세요. 정수 ID 텐서 `ids`(B, L)와 가중치 `weight`(V, E)를 받아, ID를 원-핫 `(B, L, V)`로 바꾼 뒤 `weight`를 곱한 `(B, L, E)` 텐서를 돌려줍니다. `nn.Embedding`을 쓰지 않습니다.

<details><summary>힌트</summary>

`torch.eye(V)[ids]`가 원-핫 `(B, L, V)`입니다(원고 13-3절). 그다음 `@ weight`.
</details>
"""),
("todo", """
def onehot_embed(ids, weight):
    pass   # 작성
""", """
def onehot_embed(ids, weight):
    V = weight.shape[0]
    onehot = torch.eye(V)[ids]                       # (B, L) → (B, L, V)
    return onehot @ weight                           # (B, L, V) @ (V, E) → (B, L, E)
"""),
("run", """
torch.manual_seed(0)
emb2 = nn.Embedding(9, 4)
ids2 = torch.tensor([[1, 5, 2, 0], [8, 8, 3, 0]])
with torch.no_grad():
    r2 = onehot_embed(ids2, emb2.weight)
    assert r2 is not None, "결과를 return 하세요"
    assert tuple(r2.shape) == (2, 4, 4), f"shape {tuple(r2.shape)}. (B, L, E) = (2, 4, 4)입니다"
    assert torch.equal(r2, emb2(ids2)), "nn.Embedding 조회와 값이 다릅니다. 원-핫 행렬에 weight를 곱하세요"
    assert torch.equal(r2[1, 0], emb2.weight[8]), "ID 8의 벡터는 가중치의 8번 행입니다"
print("매개변수 수(V × E):", emb2.weight.numel())
print("통과")
"""),
("sol", """
원-핫 곱셈은 1이 있는 자리의 가중치 행만 남기므로 "ID 번째 행 고르기"와 같다. `nn.Embedding`은 원-핫 행렬을 만들지 않고 행을 바로 꺼내 메모리와 계산을 아낀다. 매개변수는 `V × E`개이고 다른 가중치처럼 학습된다.
"""),

("md", """
## 문제 3. 순환 층 한 시점 계산을 NumPy로 (코드)

`rnn_numpy(X, W_x, W_h, b)`를 쓰세요. 입력 `X`(B, L, E), `W_x`(E, H), `W_h`(H, H), `b`(H,)로 $h_0 = 0$에서 시작해 시점마다 $h_t = \\tanh(x_t W_x + h_{t-1} W_h + b)$를 계산하고, 모든 시점의 상태를 쌓은 `(B, L, H)` 배열을 돌려줍니다.

점검 셀은 `nn.RNN`의 가중치를 `W_x = weight_ih_l0.T`, `W_h = weight_hh_l0.T`, `b = bias_ih_l0 + bias_hh_l0`로 바꿔 넣고, 출력이 허용 오차 `atol=1e-6` 안에서 같은지 봅니다.

<details><summary>힌트</summary>

`h = np.zeros((B, H))`, `for t in range(L): h = np.tanh(X[:, t, :] @ W_x + h @ W_h + b)`, 매 시점 `outs.append(h)`, 끝에 `np.stack(outs, axis=1)`.
</details>
"""),
("todo", """
def rnn_numpy(X, W_x, W_h, b):
    pass   # 작성
""", """
def rnn_numpy(X, W_x, W_h, b):
    B, L, E = X.shape
    h = np.zeros((B, W_h.shape[0]))                  # h_0 = 0
    outs = []
    for t in range(L):
        h = np.tanh(X[:, t, :] @ W_x + h @ W_h + b)  # (B, E) @ (E, H) + (B, H) @ (H, H) + (H,)
        outs.append(h)
    return np.stack(outs, axis=1)                    # (B, L, H)
"""),
("run", """
torch.manual_seed(0)
rnn3 = nn.RNN(input_size=3, hidden_size=5, batch_first=True)
P3 = {n: p.detach().numpy().astype(np.float64) for n, p in rnn3.named_parameters()}
X3 = np.random.default_rng(0).normal(size=(4, 6, 3))
X3_before = X3.copy()
r3 = rnn_numpy(X3, P3["weight_ih_l0"].T, P3["weight_hh_l0"].T, P3["bias_ih_l0"] + P3["bias_hh_l0"])
assert r3 is not None, "결과를 return 하세요"
r3 = np.asarray(r3)
assert np.array_equal(X3, X3_before), "입력 배열이 바뀌었습니다"
assert r3.shape == (4, 6, 5), f"shape {r3.shape}. (B, L, H) = (4, 6, 5)입니다. 시점 축(1번)에 쌓으세요"
out3, h3 = rnn3(torch.tensor(X3, dtype=torch.float32))
assert np.allclose(r3, out3.detach().numpy(), atol=1e-6), "nn.RNN과 값이 다릅니다. h_0 = 0에서 시작해 이전 상태를 다음 시점에 넘기세요"
assert np.allclose(r3[:, -1], h3[0].detach().numpy(), atol=1e-6), "마지막 시점 상태가 h_n[0]과 같아야 합니다"
print("최대 차이:", float(np.abs(r3 - out3.detach().numpy()).max()))
print("통과")
"""),
("sol", """
같은 $W_x$, $W_h$, $b$를 모든 시점에서 쓴다(가중치 공유). PyTorch는 가중치를 `(출력 수, 입력 수)`로 저장하므로 `x W` 꼴의 식에 쓰려면 전치한다. 절편은 둘이지만 늘 더해지므로 합이 식의 $b$다. 차이가 0이 아닌 것은 `nn.RNN`이 float32로 계산하기 때문이다.
"""),

("md", """
## 문제 4. 매개변수 수·shape 추적 (코드 + 예측)

1. `rnn_params(E, H)`와 `lstm_params(E, H)`를 쓰세요. `nn.RNN(E, H)`, `nn.LSTM(E, H)`(절편 있음, 단층)의 매개변수 수를 공식으로 돌려줍니다.
2. 입력 `(6, 11, 4)`를 `nn.RNN(4, 9, batch_first=True)`에 넣었을 때 `h_n`의 shape을 튜플로 `q4`에 적으세요(실행해 보지 말고 먼저 예측).

<details><summary>힌트</summary>

1. 순환 층은 $E \\cdot H + H \\cdot H + 2H$, LSTM은 그 4배(네 가중치 묶음, 원고 13-7절 ⑤).
2. `h_n`은 `(층 수 × 방향 수, B, H)`입니다(원고 13-4절 ⑥).
</details>
"""),
("todo", """
def rnn_params(E, H):
    pass   # 작성

def lstm_params(E, H):
    pass   # 작성

q4 = None
""", """
def rnn_params(E, H):
    return E * H + H * H + 2 * H

def lstm_params(E, H):
    return 4 * rnn_params(E, H)                      # i·f·g·o 네 묶음

q4 = (1, 6, 9)
"""),
("run", """
assert rnn_params(2, 3) is not None and lstm_params(2, 3) is not None, "결과를 return 하세요"
for E_, H_ in [(2, 3), (8, 16), (16, 32), (32, 64)]:
    want_r = sum(p.numel() for p in nn.RNN(E_, H_).parameters())
    want_l = sum(p.numel() for p in nn.LSTM(E_, H_).parameters())
    assert rnn_params(E_, H_) == want_r, f"RNN({E_}, {H_}): 내 값 {rnn_params(E_, H_)}, 실제 {want_r}. 절편이 둘입니다"
    assert lstm_params(E_, H_) == want_l, f"LSTM({E_}, {H_}): 내 값 {lstm_params(E_, H_)}, 실제 {want_l}"
print("RNN(32, 64)", rnn_params(32, 64), "/ LSTM(32, 64)", lstm_params(32, 64))
""" + f"""check("q4", q4, "{H((1, 6, 9))}")
"""),
("sol", """
입력 길이 L은 매개변수 수 공식에 없다. 모든 시점이 같은 가중치를 쓰기 때문이다. `batch_first=True`는 입력과 `output`의 축 순서만 바꾸고 `h_n`은 늘 `(층 수 × 방향 수, B, H)`다. `batch_first`를 빠뜨리면 오류 없이 `(L, B, E)`로 읽어 `h_n`의 가운데 축이 L이 된다. 문장 수와 길이가 다르면 가운데 축이 B인지로 잡아낼 수 있지만, 둘이 같으면 shape으로는 들키지 않으므로 층을 만드는 줄에 `batch_first=True`가 있는지 직접 확인한다(원고 13-4절 ⑥).
"""),

("md", """
## 문제 5. 첫 입력 기울기 측정 함수 (코드)

`grad_at_ends(layer, X)`를 쓰세요. 원고 13-5절의 측정 정의를 그대로 따릅니다.

- 실수 입력 `X`(B, T, E)의 **복사본**을 기울기를 기록하는 잎 텐서로 만들어 순환 층 `layer`(`batch_first=True`)에 넣습니다. `X` 자체는 바꾸지 않습니다.
- 스칼라 `output[:, -1, :].sum()`에서 `backward()`합니다.
- 시점 t 입력의 기울기 `grad[:, t, :]`의 표본별 L2 노름을 배치 평균한 값을, 첫 입력(`t=0`)과 마지막 입력(`t=T-1`)에 대해 파이썬 실수 두 개 `(first, last)`로 돌려줍니다.
- `layer`가 `nn.LSTM`이어도 동작해야 합니다(출력 튜플의 첫 값이 `output`).
- 입력은 점검 셀이 모델 초기화와 따로 전용 생성기로 만들어 넘깁니다. 그래서 같은 시드의 RNN과 LSTM이 같은 입력을 받습니다(원고 13-5절).

<details><summary>힌트</summary>

`Xg = X.clone().requires_grad_()`, `out, _ = layer(Xg)`, `out[:, -1, :].sum().backward()`, `per_t = Xg.grad.norm(dim=2).mean(dim=0)`, `return per_t[0].item(), per_t[-1].item()`.
</details>
"""),
("todo", """
def grad_at_ends(layer, X):
    pass   # 작성
""", """
def grad_at_ends(layer, X):
    Xg = X.clone().requires_grad_()                  # 복사본을 잎 텐서로
    out, _ = layer(Xg)
    out[:, -1, :].sum().backward()                   # 마지막 시점 출력의 합
    per_t = Xg.grad.norm(dim=2).mean(dim=0)          # 시점별 노름의 배치 평균 (T,)
    return per_t[0].item(), per_t[-1].item()
"""),
("run", """
def ref_ends(layer, X):
    Xg = X.clone().requires_grad_()
    out, _ = layer(Xg)
    gx, = torch.autograd.grad(out[:, -1, :].sum(), Xg)
    per_t = gx.norm(dim=2).mean(dim=0)
    return per_t[0].item(), per_t[-1].item()

X5 = torch.randn(64, 40, 16, generator=torch.Generator().manual_seed(0))   # 입력은 모델 초기화와 따로(원고 13-5절)
X5_before = X5.clone()
for make in [lambda: nn.RNN(16, 32, batch_first=True), lambda: nn.LSTM(16, 32, batch_first=True)]:
    torch.manual_seed(0)
    layer5 = make()
    r5 = grad_at_ends(layer5, X5[:, :10])
    assert r5 is not None, "결과를 return 하세요"
    assert len(r5) == 2 and all(isinstance(v, float) for v in r5), f"파이썬 실수 두 개의 튜플을 돌려주세요(지금 {r5!r})"
    want5 = ref_ends(layer5, X5[:, :10])
    assert np.allclose(r5, want5, rtol=1e-5), f"{r5} / 기대 {want5}. 스칼라는 output[:, -1, :].sum(), 노름은 E 축, 평균은 배치 축입니다"
assert torch.equal(X5, X5_before) and not X5.requires_grad, "입력 X가 바뀌었습니다. clone() 한 복사본에서 기울기를 켜세요"
print("이 노트북의 측정(시드 0, RNN과 LSTM이 같은 입력): 길이별 첫 입력 기울기")
for T in [5, 10, 20, 40]:
    row5 = []
    for make in [lambda: nn.RNN(16, 32, batch_first=True), lambda: nn.LSTM(16, 32, batch_first=True)]:
        torch.manual_seed(0)                         # 층 초기화
        row5.append(grad_at_ends(make(), X5[:, :T])[0])
    print(f"  T={T:2d}  RNN {row5[0]:.1e}  LSTM {row5[1]:.1e}")
print("통과")
"""),
("sol", """
정수 ID는 미분할 수 없고 임베딩 출력은 중간 텐서라, 순환 층만 보려고 실수 입력을 잎 텐서로 넣는다. 첫 입력까지의 기울기는 시점마다 `(1 - h²)`와 `W_h.T`를 곱하며 거꾸로 전해지므로, 이 조건에서는 길이가 길수록 빠르게 작아진다. 표의 값은 이 초기화·입력 분포라는 **한 조건의 관측**이다(원고 13-5절).
"""),

("md", """
## 문제 6. 길이·유효 위치·마지막 실제 시점 (코드)

`last_real(output, ids)`를 쓰세요. 순환 층 출력 `output`(B, L, H)과 오른쪽을 0으로 패딩한 ID `ids`(B, L)를 받아, 표본마다 **마지막 실제 시점**의 벡터를 모은 `(B, H)` 텐서를 돌려줍니다. ID 1(`<unk>`)도 실제 단어입니다. 모든 문장의 길이는 1 이상이라고 가정합니다.

<details><summary>힌트</summary>

`lengths = (ids != 0).sum(dim=1)`, `output[torch.arange(len(ids)), lengths - 1]` (원고 13-6절).
</details>
"""),
("todo", """
def last_real(output, ids):
    pass   # 작성
""", """
def last_real(output, ids):
    lengths = (ids != 0).sum(dim=1)                  # 유효 길이 (B,)
    return output[torch.arange(len(ids)), lengths - 1]   # 표본 b에서 시점 lengths[b] - 1
"""),
("run", """
ids6 = torch.tensor([[3, 5, 2, 0, 0],
                     [4, 1, 0, 0, 0],
                     [2, 2, 6, 1, 3]])
out6 = torch.arange(3 * 5 * 2).reshape(3, 5, 2)
r6 = last_real(out6, ids6)
assert r6 is not None, "결과를 return 하세요"
assert tuple(r6.shape) == (3, 2), f"shape {tuple(r6.shape)}. (B, H)입니다"
assert r6.tolist() == [[4, 5], [12, 13], [28, 29]], f"{r6.tolist()}. 시점 [2, 1, 4]를 골라야 합니다. ID 1도 실제 단어입니다"
torch.manual_seed(0)
emb6, rnn6 = nn.Embedding(7, 2, padding_idx=0), nn.RNN(2, 3, batch_first=True)
picked = []
for L in [3, 5, 8]:                                  # 같은 문장 [3, 5, 2]를 패딩 길이만 바꿔 넣는다
    ids_one = torch.zeros(1, L, dtype=torch.long)
    ids_one[0, :3] = torch.tensor([3, 5, 2])
    with torch.no_grad():
        o, _ = rnn6(emb6(ids_one))
    picked.append(last_real(o, ids_one))
assert all(torch.allclose(picked[0], p, atol=1e-6) for p in picked), "패딩 길이를 바꾸면 결과가 달라졌습니다. [:, -1]이 아니라 lengths - 1을 쓰세요"
print("고른 시점:", ((ids6 != 0).sum(dim=1) - 1).tolist())
print("통과")
"""),
("sol", """
순환 층은 패딩 시점도 계산한다. 입력이 0 벡터여도 이전 상태와 절편으로 상태가 바뀌므로 `[:, -1]`은 짧은 문장에서 패딩 시점의 상태이고, 패딩 길이에 따라 값이 달라진다. `lengths - 1`로 고르면 패딩 길이와 상관없이 같다. 길이 0인 문장은 −1이 마지막 패딩 시점을 조용히 고르므로 미리 지운다(문제 9의 점검).
"""),

("md", """
## 문제 7. LSTM 한 시점 계산을 NumPy로 (코드)

`lstm_numpy(X, W_ih, W_hh, b_ih, b_hh)`를 쓰세요. PyTorch의 가중치를 그대로 받습니다: `W_ih`(4H, E), `W_hh`(4H, H), `b_ih`·`b_hh`(4H,). $h_0 = c_0 = 0$에서 시작해 모든 시점의 은닉 상태 `(B, L, H)`, 마지막 은닉 상태 `(B, H)`, 마지막 셀 상태 `(B, H)` 세 값을 돌려줍니다.

- 네 묶음의 **저장 순서는 i, f, g, o**입니다(행 `0:H`, `H:2H`, `2H:3H`, `3H:4H`).
- $c_t = f \\odot c_{t-1} + i \\odot g$, $h_t = o \\odot \\tanh(c_t)$. i·f·o는 시그모이드, g는 `tanh`.

<details><summary>힌트</summary>

`z = X[:, t, :] @ W_ih.T + h @ W_hh.T + b_ih + b_hh`가 `(B, 4H)`. `i = sigmoid(z[:, 0:H])`, `f = sigmoid(z[:, H:2*H])`, `g = np.tanh(z[:, 2*H:3*H])`, `o = sigmoid(z[:, 3*H:4*H])` (원고 13-7절 ⑥).
</details>
"""),
("todo", """
def sigmoid(z):
    return 1 / (1 + np.exp(-z))

def lstm_numpy(X, W_ih, W_hh, b_ih, b_hh):
    pass   # 작성
""", """
def sigmoid(z):
    return 1 / (1 + np.exp(-z))

def lstm_numpy(X, W_ih, W_hh, b_ih, b_hh):
    B, L, _ = X.shape
    H = W_hh.shape[1]
    h, c, outs = np.zeros((B, H)), np.zeros((B, H)), []
    for t in range(L):
        z = X[:, t, :] @ W_ih.T + h @ W_hh.T + b_ih + b_hh       # (B, 4H) 네 묶음을 한 번에
        i = sigmoid(z[:, 0:H])                                   # 저장 순서 i·f·g·o
        f = sigmoid(z[:, H:2 * H])
        g = np.tanh(z[:, 2 * H:3 * H])
        o = sigmoid(z[:, 3 * H:4 * H])
        c = f * c + i * g
        h = o * np.tanh(c)
        outs.append(h)
    return np.stack(outs, axis=1), h, c
"""),
("run", """
torch.manual_seed(0)
lstm7 = nn.LSTM(input_size=3, hidden_size=4, batch_first=True)
Q7 = {n: p.detach().numpy().astype(np.float64) for n, p in lstm7.named_parameters()}
X7 = np.random.default_rng(1).normal(size=(2, 5, 3))
X7_before = X7.copy()
r7 = lstm_numpy(X7, Q7["weight_ih_l0"], Q7["weight_hh_l0"], Q7["bias_ih_l0"], Q7["bias_hh_l0"])
assert r7 is not None, "결과를 return 하세요"
assert len(r7) == 3, "세 값 (모든 시점 출력, 마지막 h, 마지막 c)을 돌려주세요"
o7, hl7, cl7 = (np.asarray(v) for v in r7)
assert np.array_equal(X7, X7_before), "입력 배열이 바뀌었습니다"
assert o7.shape == (2, 5, 4) and hl7.shape == (2, 4) and cl7.shape == (2, 4), f"shape {o7.shape}, {hl7.shape}, {cl7.shape}"
out7, (h_n7, c_n7) = lstm7(torch.tensor(X7, dtype=torch.float32))
assert np.allclose(o7, out7.detach().numpy(), atol=1e-6), "출력이 nn.LSTM과 다릅니다. 행 순서 i·f·g·o와 g의 tanh를 확인하세요"
assert np.allclose(cl7, c_n7[0].detach().numpy(), atol=1e-6), "마지막 셀 상태가 c_n과 다릅니다"
assert np.allclose(hl7, h_n7[0].detach().numpy(), atol=1e-6), "마지막 은닉 상태가 h_n과 다릅니다"
print("weight_ih_l0", Q7["weight_ih_l0"].shape, "= (4H, E)")
print("통과")
"""),
("sol", """
LSTM은 "게이트 네 개"가 아니라 **세 게이트와 후보, 네 가중치 묶음**이다. 셀 상태는 곱하고 더하는 경로로만 바뀌어, 망각 게이트가 1에 가깝고 입력 게이트가 0에 가까우면 값이 거의 그대로 전달될 수 있다. 다만 기본 초기화에서는 망각 게이트가 0.5 근처라 셀 상태도 줄어든다(원고 13-7절 ⑧). 보존은 가능성이고, 게이트를 그렇게 여는 것은 학습으로 얻는다.
"""),

("md", """
## 문제 8. 모델 클래스와 기억 과제 (코드)

`nn.Module`을 상속한 `SeqClassifier(cell, vocab_size, emb_dim, hidden, n_out)`를 완성하세요(원고 13-8절 ②).

- `__init__`: `super().__init__()` 뒤에 `self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)`, `self.rnn = cell(emb_dim, hidden, batch_first=True)`, `self.head = nn.Linear(hidden, n_out)`.
- `forward(ids)`: 임베딩 → 순환 층(튜플을 푼다) → **마지막 실제 시점**(문제 6의 `last_real`) → `head`. 출력은 `(B, n_out)`.

점검 뒤의 실행 셀은 기억 과제(정답 = 첫 숫자)를 노트북 전용 설정(길이 5·10, 시드 0, 600스텝)으로 RNN과 LSTM에 학습한다. 데이터 생성·모델 초기화·배치 섞기의 난수를 따로 두고 학습 함수 맨 앞에서 다시 설정한다(원고 13-8절 ④).

<details><summary>힌트</summary>

`out, _ = self.rnn(self.emb(ids))`, `return self.head(last_real(out, ids))`. 층은 리스트가 아니라 `self.이름`에 하나씩 붙여야 `parameters()`에 등록됩니다.
</details>
"""),
("todo", """
class SeqClassifier(nn.Module):
    def __init__(self, cell, vocab_size, emb_dim, hidden, n_out):
        super().__init__()
        pass   # 작성

    def forward(self, ids):
        pass   # 작성
""", """
class SeqClassifier(nn.Module):
    def __init__(self, cell, vocab_size, emb_dim, hidden, n_out):
        super().__init__()                                   # nn.Module의 준비 작업을 먼저
        self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.rnn = cell(emb_dim, hidden, batch_first=True)   # cell 자리에 nn.RNN 또는 nn.LSTM
        self.head = nn.Linear(hidden, n_out)

    def forward(self, ids):                                  # ids: (B, L) long, 패딩 0
        out, _ = self.rnn(self.emb(ids))                     # 튜플을 푼다. out (B, L, H)
        return self.head(last_real(out, ids))                # 마지막 실제 시점 → 점수 (B, n_out)
"""),
("run", """
torch.manual_seed(0)
m8 = SeqClassifier(nn.RNN, 11, 16, 32, 10)
names8 = [n for n, _ in m8.named_parameters()]
assert "emb.weight" in names8 and "rnn.weight_hh_l0" in names8 and "head.weight" in names8, f"매개변수 이름 {names8}. 층을 self.emb, self.rnn, self.head에 붙이세요"
assert sum(p.numel() for p in m8.parameters()) == 2106, "RNN 모델의 매개변수 수는 176 + 1,600 + 330 = 2,106개입니다"
assert sum(p.numel() for p in SeqClassifier(nn.LSTM, 11, 16, 32, 10).parameters()) == 6906, "LSTM 모델은 6,906개입니다"
ids8 = torch.tensor([[3, 1, 4, 1, 5], [9, 2, 0, 0, 0]])
z8 = m8(ids8)
assert z8 is not None and tuple(z8.shape) == (2, 10), "forward의 출력은 (B, n_out) = (2, 10)입니다"
assert torch.allclose(m8(ids8[:, :3])[1], z8[1], atol=1e-6), "패딩 길이를 바꾸면 결과가 달라집니다. 마지막 실제 시점을 고르세요"
assert m8.emb.padding_idx == 0, "임베딩에 padding_idx=0을 주세요"
print("통과")
"""),
("run", """
def make_memory(n, T, gen):
    X = torch.randint(1, 11, (n, T), generator=gen)  # ID 1~10, 0은 패딩에 예약
    return X, X[:, 0] - 1                            # 정답: 첫 ID − 1 (0~9)

loss_fn = nn.CrossEntropyLoss()

def train_memory(cell, T, seed, steps=NB_STEPS):     # 원고 13-8절 ⑥과 같고 스텝 수만 노트북 설정
    X_tr, y_tr = make_memory(19_200, T, torch.Generator().manual_seed(100 + seed))   # 데이터 생성
    X_ev, y_ev = make_memory(2_000, T, torch.Generator().manual_seed(999))           # 평가: 고정, 공통
    torch.manual_seed(seed)                                                         # 모델 초기화
    model = SeqClassifier(cell, 11, 16, 32, 10)
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    loader = DataLoader(TensorDataset(X_tr, y_tr), batch_size=64, shuffle=True, num_workers=0,
                        generator=torch.Generator().manual_seed(seed))               # 배치 섞기
    step, first = 0, None
    model.train()
    while step < steps:
        for xb, yb in loader:
            opt.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)   # backward()와 step() 사이
            opt.step()
            first = loss.item() if first is None else first
            step += 1
            if step == steps:
                break
    model.eval()
    with torch.no_grad():
        z = model(X_ev)
        return {"acc": (z.argmax(dim=1) == y_ev).float().mean().item(), "first": first,
                "eval": loss_fn(z, y_ev).item()}

t0 = time.perf_counter()
mem = {}
for T in NB_TS:
    for name, cell in [("RNN", nn.RNN), ("LSTM", nn.LSTM)]:
        r = mem[(name, T)] = train_memory(cell, T, NB_SEED)
        assert math.isfinite(r["eval"]) and abs(r["first"] - math.log(10)) < 0.3, f"{name} T={T}: 첫 손실이 log 10 근처가 아니거나 손실이 유한하지 않습니다"
        print(f"T={T:2d} {name:4s} 평가 정확도 {r['acc']:.3f}, 첫 손실 {r['first']:.2f}, 평가 손실 {r['eval']:.2f}")
print(f"균등 예측 기준 손실 log 10 = {math.log(10):.3f}, 학습 시간 {time.perf_counter() - t0:.0f}초")
"""),
("sol", """
순환 층은 `(output, h_n)` 튜플을 돌려주므로 `nn.Sequential`에 바로 넣을 수 없고, `forward`에서 풀어 마지막 실제 시점을 골라 `Linear`에 넘긴다. 정확도는 시드·길이·스텝 수에 좌우된다. 원고 13-8절에서는 같은 길이에서도 시드에 따라 RNN과 LSTM의 우열이 뒤집혔고, 길이 20에서 LSTM은 세 시드 모두 학습에 실패했다. 이 노트북의 시드 하나만으로 "어느 쪽이 낫다"고 말하지 않는다.
"""),

("md", """
## 문제 9. NSMC 전처리와 기준선 (코드)

아래 준비 셀은 원고 13-9절과 같이 NSMC를 읽고(`quoting=3`), 결측과 빈 문장을 지우고, 층화 추출로 훈련 6,000 / 검증 2,000 / 테스트 10,000을 만든다. 빈칸에서는 다음을 하세요.

1. 문제 1의 `build_vocab`으로 **훈련 문장만으로** 어휘 3,000개를 만들어 `word_to_id`에 넣고, `V`(패딩·`<unk>` 포함 3,002)를 정합니다.
2. 문제 1의 `encode`로 세 묶음을 길이 30으로 바꿔 `ids_tr`, `ids_va`, `ids_te`에 넣습니다.
3. `bag_of_words(ids, V)`를 쓰세요. ID 배열 `(N, L)`에서 문장마다 ID별 등장 횟수를 센 `(N, V)` float32 배열을 돌려주고, 패딩(0) 열은 0으로 둡니다. 원-핫 `(N, L, V)`는 만들지 않습니다.

<details><summary>힌트</summary>

`word_to_id = build_vocab(docs_tr, 3000)`, `V = len(word_to_id) + 2`. 단어 주머니는 `bow[r] = np.bincount(row, minlength=V)`를 행마다 넣고 `bow[:, PAD] = 0` (원고 13-9절).
</details>
"""),
("run", """
DATA = os.environ.get("EDU_DATA_DIR") or str(Path.home() / ".cache" / "edu-app" / "data")
NSMC = Path(DATA) / "nsmc"
raw_tr = pd.read_csv(NSMC / "ratings_train.txt", sep="\\t", quoting=3)
raw_te = pd.read_csv(NSMC / "ratings_test.txt", sep="\\t", quoting=3)

def population(df):
    df = df.dropna(subset=["document"])                                   # 결측 제거
    has_words = np.array([len(s.split()) > 0 for s in df["document"]])    # 공백만 있는 리뷰 제거
    return df[has_words]

pop_tr, pop_te = population(raw_tr), population(raw_te)
lab_pool = pop_tr["label"].to_numpy()
idx_8k, _ = train_test_split(np.arange(len(pop_tr)), train_size=8_000, stratify=lab_pool, random_state=0)
idx_tr, idx_va = train_test_split(idx_8k, test_size=2_000, stratify=lab_pool[idx_8k], random_state=0)
idx_te, _ = train_test_split(np.arange(len(pop_te)), train_size=10_000, stratify=pop_te["label"].to_numpy(), random_state=0)
docs_tr, y_tr = pop_tr["document"].to_numpy()[idx_tr], lab_pool[idx_tr]
docs_va, y_va = pop_tr["document"].to_numpy()[idx_va], lab_pool[idx_va]
docs_te, y_te = pop_te["document"].to_numpy()[idx_te], pop_te["label"].to_numpy()[idx_te]
print("훈련 파일", len(raw_tr), "→", len(pop_tr), "/ 테스트 파일", len(raw_te), "→", len(pop_te))
print(len(docs_tr), len(docs_va), len(docs_te), "훈련·검증 겹침", len(set(idx_tr) & set(idx_va)))
"""),
("todo", """
word_to_id = None
V = None
ids_tr = ids_va = ids_te = None

def bag_of_words(ids, V):
    pass   # 작성
""", """
word_to_id = build_vocab(docs_tr, 3000)              # 훈련 6,000건만
V = len(word_to_id) + 2                              # 0 패딩, 1 <unk>
ids_tr, ids_va, ids_te = (encode(d, word_to_id, 30) for d in (docs_tr, docs_va, docs_te))

def bag_of_words(ids, V):
    bow = np.zeros((len(ids), V), dtype=np.float32)
    for r, row in enumerate(ids):
        bow[r] = np.bincount(row, minlength=V)       # ID별 등장 횟수 (V,)
    bow[:, PAD] = 0                                  # 패딩 개수는 지운다
    return bow
"""),
("run", """
assert word_to_id is not None and V is not None, "word_to_id와 V를 정하세요"
counts9 = {}
for s in docs_tr:
    for w in s.split():
        counts9[w] = counts9.get(w, 0) + 1
assert set(word_to_id) == set(sorted(counts9, key=lambda w: (-counts9[w], w))[:3000]), "어휘가 훈련 6,000건의 상위 3,000개와 다릅니다. 검증·테스트 문장을 넣지 마세요"
assert V == 3002 and sorted(word_to_id.values()) == list(range(2, 3002)), f"V = {V}. ID는 2~3001, V = 3,002입니다"
for name, ids_ in [("훈련", ids_tr), ("검증", ids_va), ("테스트", ids_te)]:
    assert ids_ is not None, f"{name} ID 배열을 만드세요"
    ids_ = np.asarray(ids_)
    lens = (ids_ != PAD).sum(axis=1)
    assert lens.min() >= 1 and lens.max() <= 30, f"{name}: 길이 {lens.min()}~{lens.max()}. 1 ≤ lengths ≤ 30이어야 lengths - 1이 안전합니다"
    print(f"{name}: {ids_.shape}, <unk> 비율 {(ids_ == UNK).sum() / (ids_ != PAD).sum():.3f}")
assert np.asarray(ids_tr).shape == (6000, 30) and np.asarray(ids_te).shape == (10000, 30), "shape은 (N, 30)입니다"
bw = bag_of_words(np.asarray(ids_va[:50]), V)
assert bw is not None and bw.shape == (50, V) and bw.dtype == np.float32, "bag_of_words는 (N, V) float32입니다"
assert np.array_equal(bw.sum(axis=1), (np.asarray(ids_va[:50]) != PAD).sum(axis=1)), "행 합이 실제 길이와 같아야 합니다(패딩 열은 0)"
print("통과")
"""),
("run", """
most = np.bincount(y_tr).argmax()                    # 훈련의 최빈 라벨
bow_tr, bow_va = bag_of_words(ids_tr, V), bag_of_words(ids_va, V)
bow_runs = {}
for C in [0.1, 1, 10]:
    clf = LogisticRegression(C=C, max_iter=2000).fit(bow_tr, y_tr)
    bow_runs[C] = (clf, clf.score(bow_va, y_va))
    print(f"C={C}: 검증 정확도 {bow_runs[C][1]:.3f}")
best_C = max(bow_runs, key=lambda C: bow_runs[C][1])
print("최빈 라벨", most, "검증 정확도", round(float((y_va == most).mean()), 3), "/ 고른 C:", best_C)
"""),
("sol", """
어휘·단어 빈도·최빈 라벨은 데이터에서 계산하는 값이라 훈련 데이터로만 정한다. 평가 문장을 넣으면 누수다. 절단·패딩·공백 토큰화는 고정 규칙이라 세 묶음에 똑같이 적용한다. `<unk>` 비율이 절반을 넘는 것은 조사·어미가 붙은 공백 단어의 변형이 많고 어휘가 3,000개뿐이기 때문이다(원고 13-9절, 서브워드는 16장).
"""),

("md", """
## 문제 10. 임베딩 + LSTM 학습과 선택 기준 (사례)

아래 실행 셀은 원고 13-10절과 같은 학습 루프·선택 규칙(검증 손실 최저 에폭 복원, 인내 2, 최대 8에폭, 학습률 {0.003, 0.01} 중 검증 정확도로 선택)으로 평균 임베딩과 임베딩 + LSTM을 학습하고, 테스트는 선택이 끝난 뒤 한 번만 쓴다. 그다음 빈칸에서:

1. `reverse_real(row)`를 쓰세요. 오른쪽 패딩된 ID 한 줄 `row`(L,)에서 **실제 단어만** 순서를 거꾸로 하고 패딩은 그대로 둔 새 배열을 돌려줍니다. 입력은 바꾸지 않습니다.
2. 각 상황에 가장 알맞은 선택을 고르세요. (a)~(d) 순서대로 이어 쓴 문자열을 `q10`에 적으세요.

- `R`: 임베딩 + 순환 층(LSTM). 단, 순서 없는 기준선을 먼저 돌려 같은 분할에서 비교
- `T`: 트리 앙상블(07·09장)
- `A`: 모든 위치를 한 번에 보는 어텐션 기반 모델(14장)
- `B`: 단어 주머니+로지스틱 기준선을 그대로 쓴다

(a) 공장 센서 값 50시점으로 이상 여부를 판단한다. 같은 값들도 나온 순서에 따라 뜻이 다르다.
(b) 고객 표(나이, 가입 기간, 월 사용액 등 20개 열)로 해지 여부를 예측한다.
(c) 수천 단어 길이의 계약서 전체를 보고 판단해야 하고, 학습을 크게 병렬화해야 한다.
(d) 리뷰 감정 분류에서 같은 분할로 비교했더니 LSTM이 기준선보다 낮았고, 빠르고 단순한 모델이 필요하다.

<details><summary>힌트</summary>

1. `n = int((row != 0).sum())`, `out = row.copy()`, `out[:n] = row[:n][::-1]`.
2. 원고 13-11절 표와 13-13절 선택 기준표.
</details>
"""),
("run", """
class TextDataset(Dataset):
    def __init__(self, ids, labels):
        self.ids = torch.tensor(np.asarray(ids), dtype=torch.long)                # (N, L)
        self.y = torch.tensor(labels, dtype=torch.float32).reshape(-1, 1)        # (N, 1)

    def __len__(self):
        return len(self.ids)

    def __getitem__(self, i):
        return self.ids[i], self.y[i]                                            # (L,) long, (1,) float

class MeanEmbed(nn.Module):                          # 패딩을 뺀 평균 임베딩 + Linear(원고 13-9절)
    def __init__(self, vocab_size, emb_dim):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.head = nn.Linear(emb_dim, 1)

    def forward(self, ids):
        valid = (ids != 0).float()
        summed = (self.emb(ids) * valid[:, :, None]).sum(dim=1)
        return self.head(summed / valid.sum(dim=1, keepdim=True))

ds_tr, ds_va, ds_te = TextDataset(ids_tr, y_tr), TextDataset(ids_va, y_va), TextDataset(ids_te, y_te)
va_loader, te_loader = DataLoader(ds_va, batch_size=256), DataLoader(ds_te, batch_size=256)
bce = nn.BCEWithLogitsLoss()

def evaluate_text(model, loader):
    model.eval()
    total, correct, n = 0.0, 0, 0
    with torch.no_grad():
        for xb, yb in loader:
            z = model(xb)
            total += bce(z, yb).item() * len(xb)
            correct += ((z > 0).float() == yb).sum().item()
            n += len(xb)
    return total / n, correct / n

def fit_text(make_model, lr, seed=0, max_epochs=8, patience=2):
    torch.manual_seed(seed)
    model = make_model()
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loader = DataLoader(ds_tr, batch_size=64, shuffle=True, num_workers=0,
                        generator=torch.Generator().manual_seed(seed))
    best, wait = {"loss": math.inf}, 0
    for epoch in range(1, max_epochs + 1):
        model.train()
        for xb, yb in loader:
            opt.zero_grad()
            loss = bce(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            opt.step()
        va_loss, va_acc = evaluate_text(model, va_loader)
        if va_loss < best["loss"]:
            best, wait = {"loss": va_loss, "acc": va_acc, "epoch": epoch, "state": copy.deepcopy(model.state_dict())}, 0
        else:
            wait += 1
            if wait >= patience:
                break
    model.load_state_dict(best["state"])
    return {"model": model, "best": best}

t0 = time.perf_counter()
makers = {"평균 임베딩": lambda: MeanEmbed(V, 32), "LSTM": lambda: SeqClassifier(nn.LSTM, V, 32, 64, 1)}
nn_runs = {(name, lr): fit_text(make, lr) for name, make in makers.items() for lr in [0.003, 0.01]}
chosen = {name: max([0.003, 0.01], key=lambda lr: nn_runs[(name, lr)]["best"]["acc"]) for name in makers}
bow_te = bag_of_words(ids_te, V)
final = {"최빈 라벨": ((y_va == most).mean(), (y_te == most).mean()),
         f"단어 주머니+로지스틱(C={best_C})": (bow_runs[best_C][1], bow_runs[best_C][0].score(bow_te, y_te))}
for name in makers:
    r = nn_runs[(name, chosen[name])]
    final[f"{name}(lr={chosen[name]})"] = (r["best"]["acc"], evaluate_text(r["model"], te_loader)[1])
for name, (va, te) in final.items():
    print(f"{name:24s} 검증 {va:.3f}  테스트 {te:.3f}")
print(f"학습 시간 {time.perf_counter() - t0:.0f}초")
"""),
("todo", """
def reverse_real(row):
    pass   # 작성

q10 = None
""", """
def reverse_real(row):
    n = int((row != 0).sum())                        # 실제 단어 수
    out = row.copy()
    out[:n] = row[:n][::-1]                          # 실제 단어만 거꾸로, 패딩은 그대로
    return out

q10 = "RTAB"
"""),
("run", """
row_a = np.array([5, 7, 9, 2, 0, 0])
row_a_before = row_a.copy()
r10 = reverse_real(row_a)
assert r10 is not None, "결과를 return 하세요"
assert np.array_equal(row_a, row_a_before), "입력 배열이 바뀌었습니다. copy()한 배열을 고치세요"
assert np.asarray(r10).tolist() == [2, 9, 7, 5, 0, 0], f"{np.asarray(r10).tolist()}. 패딩은 오른쪽에 그대로 둡니다"
assert np.asarray(reverse_real(np.array([4, 1, 3]))).tolist() == [3, 1, 4], "패딩이 없는 줄도 다룹니다"
lens_va = (np.asarray(ids_va) != PAD).sum(axis=1)
k = int(np.argmax(lens_va >= 6))                     # 단어가 6개 이상인 첫 검증 문장
row, rev = np.asarray(ids_va[k]), np.asarray(reverse_real(np.asarray(ids_va[k])))
assert np.array_equal(bag_of_words(row[None], V), bag_of_words(rev[None], V)), "거꾸로 해도 단어 주머니는 같아야 합니다"
lstm_final = nn_runs[("LSTM", chosen["LSTM"])]["model"]
lstm_final.eval()
with torch.no_grad():
    p = torch.sigmoid(lstm_final(torch.tensor(np.stack([row, rev])))).squeeze(1).tolist()
print(docs_va[k])
print("LSTM 긍정 확률(원래, 거꾸로):", [round(v, 3) for v in p])
""" + f"""check("q10", q10, "{H('RTAB')}")
"""),
("sol", """
단어 주머니는 순서를 바꿔도 같은 벡터를 받으므로 점수가 같고, LSTM은 출력이 달라질 수 있다. "순서를 표현할 수 있는 구조인가"와 "이 과제에서 그것이 유리했는가"는 따로 판단한다. 원고 13-10절에서는 LSTM이 기준선보다 조금 낮았다. 그래서 (d)처럼 기준선이 비슷하거나 나으면 단순한 쪽을 쓴다. (a)는 순서가 뜻을 바꾸는 짧은 시퀀스라 순환 층을 쓰되 기준선과 비교하고, (b)는 순서에 뜻이 없는 표 데이터, (c)는 아주 긴 시퀀스와 병렬 학습이라 어텐션(14장)을 고려한다.
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 6에서 `lengths - 1` 대신 `[:, -1]`을 쓰면 점검이 실패하는 것을 확인했다.
- [ ] 문제 8의 결과를 원고 13-8절의 시드 3개 결과와 비교해, 시드 하나로 결론 내면 안 되는 이유를 적었다.
- [ ] 문제 10의 네 모델 결과를 원고 13-10절과 비교했다.
- [ ] 원고 13-13절 선택 기준표의 네 줄을 내 말로 다시 적어 두었다.

다음 장(14장)에서는 순환의 한계(순차 계산, 먼 과거)를 다른 방식으로 푸는 어텐션을 다룬다.
"""),
]
