from hashlib import sha256


def H(v):
    """객관식·예측 답의 지문(문제지에 답이 그대로 보이지 않게)."""
    return sha256(str(v).strip().upper().encode()).hexdigest()[:12]


CELLS = [
("md", """
# 13장 실습. 시퀀스와 RNN

**목표:** 어휘 사전과 ID·패딩을 만들고, 임베딩 조회와 순환 층·LSTM이 한 시점에 하는 계산을 NumPy로 해 보고 PyTorch와 맞춘다. 첫 입력의 기울기를 재고, 패딩이 섞인 배치에서 마지막 실제 시점을 고른다. 모델 클래스를 만들어 합성 기억 과제를 학습하고, 영화 리뷰(NSMC)에서 기준선과 임베딩 + LSTM을 같은 조건으로 비교한다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 점검 셀은 **승패를 보지 않는다.** shape, NumPy 계산과 `nn.RNN`·`nn.LSTM`의 일치, 길이·패딩 계약, 손실이 유한한지 같은 조건만 본다. 정확도는 찍기 수준보다 높은지만 본다.
- 함수 문제는 **입력 배열을 바꾸지 않는다.**
- 뒤 문제가 앞 문제의 함수를 쓴다(문제 3 → 5·7, 문제 6 → 8, 문제 1 → 9). 순서대로 푼다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

**데이터:** 문제 9부터 NSMC(약 19.5MB)를 쓴다. 먼저 한 번 내려받아 둔다(원고 13-9절). 이 노트북은 환경 변수 `EDU_DATA_DIR`에 폴더가 있으면 그 폴더를, 없으면 `~/.cache/edu-app/data`를 읽는다. 아래 명령도 같은 규칙으로 폴더를 고른다. 터미널에서:

```bash
python -c "import os, urllib.request; from pathlib import Path; d = Path(os.environ.get('EDU_DATA_DIR', str(Path.home() / '.cache' / 'edu-app' / 'data'))) / 'nsmc'; d.mkdir(parents=True, exist_ok=True); [urllib.request.urlretrieve('https://raw.githubusercontent.com/e9t/nsmc/master/' + f, d / f) for f in ['ratings_train.txt', 'ratings_test.txt']]"
```

**노트북 전용 설정:** NSMC의 분할(층화 8,000건 → 훈련 6,000 / 검증 2,000, 테스트 10,000), 어휘(훈련 6,000건만으로 상위 3,000개 + 패딩·`<unk>`), 앞 30단어 절단은 원고와 같다. 학습만 줄였다. 원고는 작성 PC에서 기억 과제를 길이 T = 5·10·20 × RNN·LSTM × 시드 3개 × 1,500스텝, NSMC 신경망을 학습률 두 개 × 시드 3개 × 최대 8에폭으로 돌렸다. 독자 PC(CPU)에서 노트북 전체가 몇 분 안에 끝나게 하려고 기억 과제는 **T = 5·10, 시드 0 하나, 600스텝**(`NB_STEPS`), NSMC 신경망은 학습률 고르기를 건너뛰고 **원고가 고른 학습률(평균 임베딩 0.003, LSTM 0.01)로 시드 0 하나**만 학습한다(최대 8에폭·인내 2는 원고와 같다). 그래서 정확도는 원고와 다를 수 있고, 모델 사이의 차이나 순서도 바뀔 수 있다. 시드 사이의 흔들림은 원고 13-8절의 세 시드 결과를 읽는 것으로 대신한다.

권장 시간: 1시간 30분. 해설 노트북 전체 실행은 작성 PC(CPU)에서 약 30초 걸렸다.
"""),
("run", """
import copy, csv, hashlib, math, os, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression

def check(name, value, digest):
    assert value is not None, f"{name}: 답을 적으세요"
    got = hashlib.sha256(str(value).strip().upper().encode()).hexdigest()[:12]
    assert got == digest, f"{name}: 다시 생각해 보세요"
    print(name, "통과")

NB_STEPS = 600       # 원고는 1,500스텝. 노트북은 독자 CPU 시간을 줄이려고 600스텝
NB_TS = [5, 10]      # 원고는 T = 5, 10, 20
NB_EPOCHS = 8        # 원고와 같다(최대 8에폭, 인내 2)
PATIENCE = 2
LR_TEXT = {"평균 임베딩": 0.003, "LSTM": 0.01}   # 원고 13-10절에서 검증 정확도로 고른 학습률

DATA = os.environ.get("EDU_DATA_DIR") or str(Path.home() / ".cache" / "edu-app" / "data")
PATH_TR = os.path.join(DATA, "nsmc", "ratings_train.txt")
PATH_TE = os.path.join(DATA, "nsmc", "ratings_test.txt")
print("NSMC 파일:", os.path.exists(PATH_TR), os.path.exists(PATH_TE), "(False면 위 명령으로 먼저 내려받는다)")
print("torch", torch.__version__)
"""),

("md", """
## 문제 1. 어휘 사전과 ID·패딩 (코드)

두 함수를 쓰세요.

1. `build_vocab(token_lists, max_size)`: 단어 리스트들(문장마다 단어 리스트)에서 단어마다 등장 횟수를 세고, **횟수 내림차순, 같으면 단어 사전순**으로 앞 `max_size`개를 골라 사전을 돌려줍니다. ID는 `"<pad>"` 0, `"<unk>"` 1, 고른 단어는 2부터 차례로 붙입니다.
2. `encode(token_lists, vocab, L)`: 문장마다 **앞 `L`개 단어**만 ID로 바꾸고(사전에 없으면 `<unk>` 1), 오른쪽을 0으로 채운 `(N, L)` `np.int64` 배열을 돌려줍니다.

<details><summary>힌트</summary>

1. `counts[w] = counts.get(w, 0) + 1`로 센 뒤 `sorted(counts, key=lambda w: (-counts[w], w))[:max_size]`. 사전은 `{"<pad>": 0, "<unk>": 1}`에서 시작해 `vocab[w] = len(vocab)`.
2. `ids = np.zeros((len(token_lists), L), dtype=np.int64)`, 문장마다 `seq = [vocab.get(w, 1) for w in toks[:L]]`, `ids[i, :len(seq)] = seq`.
</details>
"""),
("todo", """
def build_vocab(token_lists, max_size):
    pass   # 작성

def encode(token_lists, vocab, L):
    pass   # 작성
""", """
def build_vocab(token_lists, max_size):
    counts = {}
    for toks in token_lists:
        for w in toks:
            counts[w] = counts.get(w, 0) + 1
    top = sorted(counts, key=lambda w: (-counts[w], w))[:max_size]   # count desc, then word asc
    vocab = {"<pad>": 0, "<unk>": 1}
    for w in top:
        vocab[w] = len(vocab)                        # 2, 3, 4, ...
    return vocab

def encode(token_lists, vocab, L):
    ids = np.zeros((len(token_lists), L), dtype=np.int64)    # right padding with 0
    for i, toks in enumerate(token_lists):
        seq = [vocab.get(w, 1) for w in toks[:L]]            # first L words, unknown -> 1
        ids[i, :len(seq)] = seq
    return ids
"""),
("run", """
toks1 = [["좋다", "정말", "좋다"], ["별로", "정말"], ["좋다"]]
toks1_before = copy.deepcopy(toks1)
v1 = build_vocab(toks1, 2)
assert v1 is not None, "build_vocab: 결과를 return 하세요"
assert v1 == {"<pad>": 0, "<unk>": 1, "좋다": 2, "정말": 3}, f"사전이 {v1}입니다. 횟수가 많은 순서로 2부터 번호를 붙이고, max_size개만 남깁니다"
assert toks1 == toks1_before, "입력 리스트가 바뀌었습니다"
assert build_vocab([["b", "a"], ["c"]], 2) == {"<pad>": 0, "<unk>": 1, "a": 2, "b": 3}, "횟수가 같으면 단어 사전순으로 고릅니다"
assert len(build_vocab(toks1, 100)) == 5, "max_size가 서로 다른 단어 수보다 크면 모든 단어를 넣습니다"
e1 = encode([["좋다", "별로", "정말", "좋다"], ["정말"], ["처음", "좋다"]], v1, 3)
assert e1 is not None, "encode: 결과를 return 하세요"
e1 = np.asarray(e1)
assert e1.shape == (3, 3) and e1.dtype == np.int64, f"(N, L) int64여야 합니다(지금 {e1.shape} {e1.dtype})"
assert e1.tolist() == [[2, 1, 3], [3, 0, 0], [1, 2, 0]], f"ID 배열이 {e1.tolist()}입니다. 앞 L개만, 사전에 없으면 1, 오른쪽은 0"
print(v1)
print(e1)
print("통과")
"""),
("sol", """
어휘는 **훈련 데이터로만** 만든다. 검증·테스트 문장까지 넣으면 평가할 문장의 단어 정보가 전처리에 새어 들어간다(05장 데이터 누수). 동률을 단어 사전순으로 정해 두면 실행마다 같은 어휘가 나온다. 0(패딩)은 "단어가 없는 자리", 1(`<unk>`)은 "단어는 있지만 어휘에 없는 자리"라 뜻이 다르다. 실제 단어가 2부터 시작하므로 `ids != 0`이 곧 실제 단어 자리다(문제 6).
"""),

("md", """
## 문제 2. 원-핫 × 행렬 = 임베딩 조회 (코드 + 예측)

1. `onehot_embed(ids, W)`를 쓰세요. 정수 ID 텐서 `ids`(B, L)와 가중치 `W`(V, E)를 받아, 단위행렬의 행을 ID로 골라 원-핫 `(B, L, V)`를 만들고 `W`를 곱한 `(B, L, E)`를 돌려줍니다. `nn.Embedding`은 쓰지 않습니다.
2. `nn.Embedding(3002, 32, padding_idx=0)`의 매개변수 수를 정수로 `q2`에 적으세요.

<details><summary>힌트</summary>

1. `torch.eye(W.shape[0])[ids] @ W`. `torch.eye(V)`는 `(V, V)` 단위행렬이고, ID 배열로 행을 고르면 마지막 축에 원-핫이 붙는다.
2. 가중치 `(V, E)`가 전부다. `padding_idx`는 행 수를 바꾸지 않는다.
</details>
"""),
("todo", """
def onehot_embed(ids, W):
    pass   # 작성

q2 = None
""", """
def onehot_embed(ids, W):
    onehot = torch.eye(W.shape[0])[ids]              # (B, L, V)
    return onehot @ W                                # (B, L, V) @ (V, E) -> (B, L, E)

q2 = 3002 * 32                                       # 96,064: the (V, E) table only
"""),
("run", """
torch.manual_seed(0)
W2 = torch.randn(7, 4)
ids2 = torch.tensor([[1, 5, 2, 3],
                     [1, 4, 2, 6],
                     [5, 2, 6, 0]])                  # 원고 13-3절의 (3, 4) ID 배열
ids2_before = ids2.clone()
r2 = onehot_embed(ids2, W2)
assert r2 is not None, "결과를 return 하세요"
assert torch.equal(ids2, ids2_before), "입력 ID 배열이 바뀌었습니다"
assert tuple(r2.shape) == (3, 4, 4), f"shape이 {tuple(r2.shape)}입니다. (B, L) = (3, 4), E = 4이면 (3, 4, 4)"
emb2 = nn.Embedding(7, 4)
with torch.no_grad():
    emb2.weight.copy_(W2)
assert torch.equal(r2, emb2(ids2)), "nn.Embedding 조회 결과와 다릅니다. 원-핫 (B, L, V)에 W (V, E)를 곱합니다"
assert torch.equal(r2[2, 1], W2[2]), "ID 2의 결과는 W의 2번 행과 같아야 합니다"
W2b = torch.randn(11, 3)
ids2b = torch.randint(0, 11, (5, 6), generator=torch.Generator().manual_seed(1))
assert torch.equal(onehot_embed(ids2b, W2b), W2b[ids2b]), "V = 11, E = 3에서도 행을 고른 결과와 같아야 합니다"
print(tuple(ids2.shape), "→", tuple(r2.shape), "/ 조회와 같음:", torch.equal(r2, emb2(ids2)))
""" + f"""check("q2", q2, "{H(96064)}")
"""),
("sol", """
원-핫 행 하나는 ID 위치만 1이라, `W`를 곱하면 0을 곱한 나머지 행은 사라지고 그 ID 번째 행만 남는다. 그래서 큰 원-핫을 만들지 않고 행을 바로 골라 오는 `nn.Embedding`과 결과가 같다. 매개변수는 `(V, E)` 표 하나, 3,002 × 32 = **96,064**개다. 원고 13-10절의 LSTM 분류기에서도 매개변수의 약 80%가 이 표다. `padding_idx=0`은 0번 행을 0벡터로 두고 기울기를 막을 뿐 행 수는 그대로다.
"""),

("md", """
## 문제 3. 순환 층 한 시점 계산을 NumPy로 (코드)

두 함수를 쓰세요.

1. `rnn_weights(layer)`: `nn.RNN`(한 층·한 방향)에서 이 장의 표기 `Wx (E, H)`, `Wh (H, H)`, `b (H,)`를 NumPy 배열로 꺼내 `(Wx, Wh, b)`로 돌려줍니다. PyTorch 가중치는 `(출력, 입력)` 방향이라 전치하고, 절편 두 개(`bias_ih_l0`, `bias_hh_l0`)는 더합니다.
2. `rnn_step(x_t, h, Wx, Wh, b)`: 시점 하나의 입력 `x_t`(B, E)와 이전 상태 `h`(B, H)로 새 상태 $h_t = \\tanh(x_t W_x + h_{t-1} W_h + b)$ `(B, H)`를 돌려줍니다.

점검 셀이 `h₀ = 0`에서 시작해 시점마다 `rnn_step`을 부르고 `nn.RNN`의 `output`·`h_n`과 허용 오차 `atol=1e-5` 안에서 같은지 봅니다. `rnn_weights`는 문제 7에서 `nn.LSTM`에도 씁니다(가중치 이름이 같다).

<details><summary>힌트</summary>

1. `layer.weight_ih_l0.detach().numpy().T`, `layer.weight_hh_l0.detach().numpy().T`, `(layer.bias_ih_l0 + layer.bias_hh_l0).detach().numpy()`.
2. `np.tanh(x_t @ Wx + h @ Wh + b)`.
</details>
"""),
("todo", """
def rnn_weights(layer):
    pass   # 작성

def rnn_step(x_t, h, Wx, Wh, b):
    pass   # 작성
""", """
def rnn_weights(layer):
    Wx = layer.weight_ih_l0.detach().numpy().T                   # (out, in) -> (E, H)
    Wh = layer.weight_hh_l0.detach().numpy().T
    b = (layer.bias_ih_l0 + layer.bias_hh_l0).detach().numpy()   # the two biases are always added
    return Wx, Wh, b

def rnn_step(x_t, h, Wx, Wh, b):
    return np.tanh(x_t @ Wx + h @ Wh + b)
"""),
("run", """
Wx3 = np.array([[0.5, -0.3, 0.1], [0.2, 0.4, -0.5]])
Wh3 = np.array([[0.1, 0.2, 0.0], [0.0, 0.3, -0.2], [0.4, 0.0, 0.1]])
b3 = np.array([0.0, 0.1, -0.1])
h1 = rnn_step(np.array([[1.0, 0.0]]), np.zeros((1, 3)), Wx3, Wh3, b3)
assert h1 is not None, "rnn_step: 결과를 return 하세요"
assert np.allclose(h1, [[0.4621, -0.1974, 0.0]], atol=1e-4), f"원고 13-4절 손계산의 시점 1과 다릅니다: {np.round(h1, 4)}"

def run_rnn_numpy(X, Wx, Wh, b):
    # loop rnn_step over time, starting from h0 = 0
    B, L, _ = X.shape
    h = np.zeros((B, Wh.shape[0]))
    outs = []
    for t in range(L):
        h = rnn_step(X[:, t, :], h, Wx, Wh, b)
        outs.append(h)
    return np.stack(outs, axis=1), h

torch.manual_seed(3)
rnn3 = nn.RNN(3, 4, batch_first=True)
w3 = rnn_weights(rnn3)
assert w3 is not None and len(w3) == 3, "rnn_weights: (Wx, Wh, b) 세 개를 return 하세요"
Wx_r, Wh_r, b_r = w3
assert isinstance(Wx_r, np.ndarray), "NumPy 배열로 돌려주세요(.detach().numpy())"
assert Wx_r.shape == (3, 4) and Wh_r.shape == (4, 4) and b_r.shape == (4,), f"shape이 {Wx_r.shape}, {Wh_r.shape}, {b_r.shape}입니다. Wx (E, H), Wh (H, H), b (H,)이므로 전치합니다"
X3 = torch.randn(5, 6, 3)                            # (B, L, E)
X3_before = X3.clone()
out_np, h_np = run_rnn_numpy(X3.numpy(), Wx_r, Wh_r, b_r)
with torch.no_grad():
    output3, h_n3 = rnn3(X3)
assert torch.equal(X3, X3_before), "입력이 바뀌었습니다"
assert np.allclose(out_np, output3.numpy(), atol=1e-5), "nn.RNN의 output과 다릅니다. 절편 두 개를 더했는지, Wh도 전치했는지 확인하세요"
assert np.allclose(h_np, h_n3[0].numpy(), atol=1e-5), "nn.RNN의 h_n[0]과 다릅니다"
print("output", tuple(output3.shape), "h_n", tuple(h_n3.shape), "/ 최대 차이", float(np.abs(out_np - output3.numpy()).max()))
print("통과")
"""),
("sol", """
`nn.RNN`의 식은 $\\tanh(x_t W_{ih}^\\top + b_{ih} + h_{t-1} W_{hh}^\\top + b_{hh})$이다. 가중치를 전치하면 이 장의 $W_x$, $W_h$가 되고, 두 절편은 늘 더해져 쓰이므로 합이 $b$다. 같은 `Wx`, `Wh`, `b`를 모든 시점에 쓴다(가중치 공유). float32(PyTorch)와 float64(NumPy)의 반올림 차이 때문에 `==`가 아니라 허용 오차로 비교한다.
"""),

("md", """
## 문제 4. 매개변수 수와 shape (코드 + 예측)

1. `rnn_params(E, H)`, `lstm_params(E, H)`: `nn.RNN(E, H)`, `nn.LSTM(E, H)`(한 층, 절편 있음)의 매개변수 수를 정수로 돌려줍니다.
2. 아래 코드에서 세 shape을 튜플로 적으세요. `q4a`: `out_a.shape`, `q4b`: `h_a.shape`, `q4c`: `c_b.shape`. 예: `(1, 2, 3)`.

```python
X = torch.zeros(8, 12, 5)
out_a, h_a = nn.RNN(5, 7, batch_first=True)(X)
out_b, (h_b, c_b) = nn.LSTM(5, 7)(X)          # batch_first를 주지 않았다
```

<details><summary>힌트</summary>

1. 순환 층은 $EH + H^2 + 2H$(절편 두 개). LSTM은 묶음이 네 개라 그 4배.
2. `batch_first=True`면 입력이 `(B, L, E)`, 아니면 `(L, B, E)`로 읽힌다. `h_n`·`c_n`의 맨 앞 축은 층 수 × 방향 수 = 1, 둘째 축은 배치다.
</details>
"""),
("todo", """
def rnn_params(E, H):
    pass   # 작성

def lstm_params(E, H):
    pass   # 작성

q4a = None
q4b = None
q4c = None
""", """
def rnn_params(E, H):
    return E * H + H * H + 2 * H                     # Wx, Wh, two biases

def lstm_params(E, H):
    return 4 * rnn_params(E, H)                      # four blocks: i, f, g, o

q4a = (8, 12, 7)                                     # (B, L, H)
q4b = (1, 8, 7)                                      # (layers x directions, B, H)
q4c = (1, 12, 7)                                     # without batch_first the batch axis is 12
"""),
("run", """
assert rnn_params(2, 3) is not None and lstm_params(2, 3) is not None, "결과를 return 하세요"
for E_, H_ in [(2, 3), (16, 32), (32, 64), (5, 1)]:
    want_r = sum(p.numel() for p in nn.RNN(E_, H_).parameters())
    want_l = sum(p.numel() for p in nn.LSTM(E_, H_).parameters())
    assert rnn_params(E_, H_) == want_r, f"nn.RNN({E_}, {H_})의 매개변수 수 {want_r} ≠ {rnn_params(E_, H_)}. 절편은 두 개입니다"
    assert lstm_params(E_, H_) == want_l, f"nn.LSTM({E_}, {H_})의 매개변수 수 {want_l} ≠ {lstm_params(E_, H_)}"
print("RNN(32, 64):", rnn_params(32, 64), "/ LSTM(32, 64):", lstm_params(32, 64), "/ 문장 길이 L은 식에 없다")
for name, q in [("q4a", q4a), ("q4b", q4b), ("q4c", q4c)]:
    assert q is not None, f"{name}: 답을 적으세요"
""" + f"""check("q4a", tuple(q4a), "{H((8, 12, 7))}")
check("q4b", tuple(q4b), "{H((1, 8, 7))}")
check("q4c", tuple(q4c), "{H((1, 12, 7))}")
"""),
("sol", """
1. 같은 가중치를 모든 시점에 쓰므로 매개변수 수에 길이 L이 없다. LSTM은 i·f·g·o 네 묶음이라 `weight_ih_l0`이 `(4H, E)`이고 매개변수는 순환 층의 4배다.
2. `batch_first=True`면 `output (B, L, H) = (8, 12, 7)`, `h_n (1, B, H) = (1, 8, 7)`. `batch_first`를 빠뜨리면 `(8, 12, 5)`를 `(L=8, B=12, E=5)`로 읽어 오류 없이 계산하고, `c_n`은 `(1, 12, 7)`이 된다. 배치 축이 12로 나오는 것을 보고 실수를 알아챈다(원고 13-4절).
"""),

("md", """
## 문제 5. 첫 입력의 기울기 재기 (코드)

`grad_by_time(layer, X)`를 쓰세요. 순환 층 `layer`(`batch_first=True`, `nn.RNN` 또는 `nn.LSTM`)와 실수 입력 `X`(B, T, E)를 받아, 시점마다의 입력 기울기 크기 `(T,)` NumPy 배열을 돌려줍니다. 측정 방법은 원고 13-5절과 같습니다.

- `X`를 복사해 기울기 기록을 켭니다. **넘겨받은 `X`는 바꾸지 않습니다**(`clone().requires_grad_()`).
- 층의 반환 묶음에서 첫 값 `output`(B, T, H)을 꺼내고, 마지막 시점 출력의 합 `output[:, -1, :].sum()`에서 `backward()`합니다. LSTM도 첫 값이 `output`입니다.
- 복사본의 `.grad`(B, T, E)에서 문장마다·시점마다 L2 노름(`norm(dim=2)`)을 구하고 배치 평균(`mean(dim=0)`)을 냅니다.

점검 셀은 `nn.RNN`에서 문제 3의 가중치로 13-5절의 거슬러 가는 식 `g_prev = (g * (1 - h**2)) @ Wh.T`를 손으로 적용한 값과 비교합니다.

<details><summary>힌트</summary>

`Xg = X.clone().requires_grad_()`, `out = layer(Xg)[0]`, `out[:, -1, :].sum().backward()`, `return Xg.grad.norm(dim=2).mean(dim=0).numpy()`.
</details>
"""),
("todo", """
def grad_by_time(layer, X):
    pass   # 작성
""", """
def grad_by_time(layer, X):
    Xg = X.clone().requires_grad_()                  # keep the caller's X untouched
    out = layer(Xg)[0]                               # first item is output for both RNN and LSTM
    out[:, -1, :].sum().backward()                   # S = sum of the last-step outputs
    return Xg.grad.norm(dim=2).mean(dim=0).numpy()   # (B, T) norms -> batch mean (T,)
"""),
("run", """
def bptt_input_grads(layer, X):
    # hand backprop through time for nn.RNN (manuscript 13-5): per-time input-gradient norms, batch mean
    Wx, Wh, b = rnn_weights(layer)
    Xn = X.numpy().astype(np.float64)
    B, T, _ = Xn.shape
    h, hs = np.zeros((B, Wh.shape[0])), []
    for t in range(T):
        h = rnn_step(Xn[:, t, :], h, Wx, Wh, b)
        hs.append(h)
    g, norms = np.ones_like(h), np.zeros(T)
    for t in range(T - 1, -1, -1):
        a = g * (1 - hs[t] ** 2)
        norms[t] = np.linalg.norm(a @ Wx.T, axis=1).mean()
        g = a @ Wh.T
    return norms

torch.manual_seed(0)
rnn5 = nn.RNN(4, 6, batch_first=True)
X5 = torch.randn(10, 7, 4)
r5 = grad_by_time(rnn5, X5)
assert r5 is not None, "결과를 return 하세요"
r5 = np.asarray(r5)
assert X5.grad is None and not X5.requires_grad, "넘겨받은 X에 기울기 기록이 켜졌습니다. 복사본(clone)에서 재세요"
assert r5.shape == (7,), f"shape이 {r5.shape}입니다. 시점마다 하나씩 (T,)"
assert np.isfinite(r5).all() and (r5 > 0).all(), "기울기 크기는 유한한 양수여야 합니다"
assert np.allclose(r5, bptt_input_grads(rnn5, X5), rtol=1e-4, atol=1e-7), "손으로 거슬러 간 값과 다릅니다. output[:, -1, :].sum()에서 backward하고, 시점마다 norm(dim=2) 뒤 mean(dim=0)입니다"
torch.manual_seed(0)
lstm5 = nn.LSTM(4, 6, batch_first=True)
r5l = np.asarray(grad_by_time(lstm5, X5))
assert r5l.shape == (7,) and np.isfinite(r5l).all(), "nn.LSTM에서도 (T,) 유한한 값이어야 합니다. 반환 묶음의 첫 값이 output입니다"
print("RNN 시점별:", np.round(r5, 4))
print("통과")
"""),
("sol", """
`backward()`는 펼친 그래프를 시점 역순으로 거슬러 간다. 점검 셀의 손 계산은 한 시점 거슬러 갈 때마다 $(1 - h_t^2)$를 원소별로 곱하고 $W_h^\\top$을 곱한다. 첫 입력까지 가려면 이 곱을 T − 1번 거친다. 정수 ID는 미분할 수 없고 임베딩 출력은 중간 텐서라, 이렇게 실수 입력을 바로 넣어 잰다.
"""),
("md", """
### 길이별 측정(실행만)

원고 13-5·13-7절과 같은 규칙(은닉 32, 입력 `(64, 40, 16)`을 층 초기화와 다른 생성기로 한 번 만들고 앞 T개만 사용)으로 시드 0 하나만 잰다. 값은 PC마다 조금 다를 수 있다. 원고의 세 시드 표와 방향을 비교한다.
"""),
("run", """
def first_last(layer_type, T, seed=0):
    torch.manual_seed(seed)                                                  # layer init
    layer = layer_type(16, 32, batch_first=True)
    X = torch.randn(64, 40, 16, generator=torch.Generator().manual_seed(seed))[:, :T]   # inputs: separate generator
    g = grad_by_time(layer, X)
    return g[0], g[-1]

for layer_type in [nn.RNN, nn.LSTM]:
    cells = {T: first_last(layer_type, T) for T in [5, 10, 20, 40]}
    print(f"{layer_type.__name__:4s} 첫/마지막: " + ", ".join(f"T={T} {f:.1e}/{l:.1e}" for T, (f, l) in cells.items()))
    assert all(np.isfinite(v).all() for v in cells.values()), "기울기에 inf·nan이 있습니다"
print("통과")
"""),

("md", """
## 문제 6. 실제 길이와 마지막 실제 시점 (코드)

`last_real(output, ids)`를 쓰세요. 순환 층 출력 `output`(B, L, H)과 오른쪽 0 패딩 ID 배열 `ids`(B, L)를 받아, 문장마다 **마지막 실제 단어 시점**의 상태 `(B, H)`를 돌려줍니다.

- 실제 길이는 `lengths = (ids != 0).sum(1)`, 마지막 실제 시점은 `lengths - 1`입니다.
- 행 번호 배열과 시점 번호 배열을 함께 넣어 짝마다 하나씩 고릅니다(원고 13-6절).
- **실제 길이가 0인 문장이 있으면 `assert`로 멈춥니다.** `lengths - 1 = -1`은 오류 없이 마지막 칸(패딩)을 고르기 때문입니다.

<details><summary>힌트</summary>

`lengths = (ids != 0).sum(1)`, `assert (lengths >= 1).all(), "길이 0인 문장"`, `return output[torch.arange(len(ids)), lengths - 1]`.
</details>
"""),
("todo", """
def last_real(output, ids):
    pass   # 작성
""", """
def last_real(output, ids):
    lengths = (ids != 0).sum(1)                      # real length per sentence
    assert (lengths >= 1).all(), "길이 0인 문장이 있습니다"   # -1 would silently pick a padding step
    return output[torch.arange(len(ids)), lengths - 1]
"""),
("run", """
ids6 = torch.tensor([[3, 5, 2, 0, 0],
                     [4, 1, 6, 2, 7],
                     [5, 2, 0, 0, 0]])
out_toy = torch.arange(3 * 5 * 2).reshape(3, 5, 2)
ids6_before = ids6.clone()
r6 = last_real(out_toy, ids6)
assert r6 is not None, "결과를 return 하세요"
assert torch.equal(ids6, ids6_before), "입력 ID 배열이 바뀌었습니다"
assert tuple(r6.shape) == (3, 2), f"shape이 {tuple(r6.shape)}입니다. (B, H)"
assert r6.tolist() == [[4, 5], [18, 19], [22, 23]], f"{r6.tolist()}. 문장 0은 인덱스 2, 문장 1은 인덱스 4, 문장 2는 인덱스 1입니다([:, -1]이 아님)"
torch.manual_seed(0)
emb6, rnn6 = nn.Embedding(8, 4, padding_idx=0), nn.RNN(4, 6, batch_first=True)
def summary6(ids):
    with torch.no_grad():
        return last_real(rnn6(emb6(ids))[0], ids)
short, long = torch.tensor([[3, 5, 2, 0, 0], [4, 1, 6, 2, 7]]), torch.zeros(2, 9, dtype=torch.int64)
long[:, :5] = short                                  # same sentences, 4 more padding steps
assert torch.allclose(summary6(short), summary6(long)), "패딩 길이를 바꾸면 요약이 달라집니다. 마지막 실제 시점을 고르세요"
try:
    last_real(out_toy[:2], torch.tensor([[2, 3, 0, 0, 0], [0, 0, 0, 0, 0]]))
    raise RuntimeError("no assert")
except AssertionError:
    pass
except RuntimeError:
    raise AssertionError("길이 0인 문장에서 멈추지 않았습니다. lengths가 1 이상인지 assert로 확인하세요")
print(r6.tolist(), "/ 패딩 길이와 무관:", torch.allclose(summary6(short), summary6(long)))
print("통과")
"""),
("sol", """
순환 층은 패딩 칸에서도 계산을 멈추지 않는다. 입력이 0벡터여도 $h_t = \\tanh(0 \\cdot W_x + h_{t-1} W_h + b)$에 앞 상태와 절편이 남아 상태가 바뀐다. 그래서 `output[:, -1]`은 짧은 문장일수록 패딩을 여러 번 더 거친 상태이고, 배치를 어떻게 묶었는지(패딩 길이)가 예측을 바꾼다. `lengths - 1`로 고르면 패딩 길이와 무관하다. 길이 0 문장은 −1 인덱스가 오류 없이 패딩을 고르므로 미리 빼고 `assert`로 막는다(원고 13-9절은 모집단에서 뺀다).
"""),

("md", """
## 문제 7. LSTM 한 시점 계산을 NumPy로 (코드)

`lstm_step(x_t, h, c, Wx, Wh, b)`를 쓰세요. `Wx`(E, 4H), `Wh`(H, 4H), `b`(4H,)는 문제 3의 `rnn_weights`로 `nn.LSTM`에서 꺼낸 값입니다. 새 `(h, c)` 두 배열(각 `(B, H)`)을 돌려줍니다.

- `z = x_t @ Wx + h @ Wh + b`는 `(B, 4H)`이고, **저장 순서는 i·f·g·o**입니다: `z[:, 0:H]` 입력 게이트, `z[:, H:2H]` 망각 게이트, `z[:, 2H:3H]` 후보, `z[:, 3H:4H]` 출력 게이트.
- 게이트 세 개는 시그모이드, 후보는 `tanh`입니다.
- $c_t = f \\odot c_{t-1} + i \\odot g$, $h_t = o \\odot \\tanh(c_t)$. `⊙`는 원소별 곱 `*`입니다.

점검 셀이 `h₀ = c₀ = 0`에서 시점마다 `lstm_step`을 불러 `nn.LSTM`의 `output`, `h_n`, `c_n`과 비교합니다.

<details><summary>힌트</summary>

`H = Wh.shape[0]`, 시그모이드는 `1 / (1 + np.exp(-v))`. `i = sig(z[:, 0:H])`, `f = sig(z[:, H:2 * H])`, `g = np.tanh(z[:, 2 * H:3 * H])`, `o = sig(z[:, 3 * H:])`, `c = f * c + i * g`, `h = o * np.tanh(c)`.
</details>
"""),
("todo", """
def lstm_step(x_t, h, c, Wx, Wh, b):
    pass   # 작성
""", """
def lstm_step(x_t, h, c, Wx, Wh, b):
    H = Wh.shape[0]
    sig = lambda v: 1 / (1 + np.exp(-v))
    z = x_t @ Wx + h @ Wh + b                        # (B, 4H) in the order i, f, g, o
    i, f = sig(z[:, 0:H]), sig(z[:, H:2 * H])
    g, o = np.tanh(z[:, 2 * H:3 * H]), sig(z[:, 3 * H:4 * H])
    c_new = f * c + i * g                            # keep part of the old cell, add part of the candidate
    return o * np.tanh(c_new), c_new
"""),
("run", """
torch.manual_seed(7)
lstm7 = nn.LSTM(3, 4, batch_first=True)
Wx7, Wh7, b7 = rnn_weights(lstm7)
assert Wx7.shape == (3, 16) and Wh7.shape == (4, 16) and b7.shape == (16,), "rnn_weights가 LSTM에서 (E, 4H), (H, 4H), (4H,)를 돌려줘야 합니다"
X7 = torch.randn(5, 6, 3)
Xn7 = X7.numpy()
h7, c7 = np.zeros((5, 4)), np.zeros((5, 4))
step7 = lstm_step(Xn7[:, 0, :], h7, c7, Wx7, Wh7, b7)
assert step7 is not None and len(step7) == 2, "lstm_step: (h, c) 두 개를 return 하세요"
outs7 = []
for t in range(6):
    h7, c7 = lstm_step(Xn7[:, t, :], h7, c7, Wx7, Wh7, b7)
    assert h7.shape == (5, 4) and c7.shape == (5, 4), f"h, c의 shape이 {h7.shape}, {c7.shape}입니다. 각각 (B, H)"
    outs7.append(h7)
with torch.no_grad():
    output7, (h_n7, c_n7) = lstm7(X7)
assert np.allclose(np.stack(outs7, axis=1), output7.numpy(), atol=1e-5), "nn.LSTM의 output과 다릅니다. 저장 순서 i·f·g·o로 잘랐는지, 후보만 tanh인지 확인하세요"
assert np.allclose(h7, h_n7[0].numpy(), atol=1e-5) and np.allclose(c7, c_n7[0].numpy(), atol=1e-5), "마지막 h·c가 h_n·c_n과 다릅니다"
print("output", tuple(output7.shape), "h_n", tuple(h_n7.shape), "c_n", tuple(c_n7.shape))
print("통과")
"""),
("sol", """
LSTM은 상태를 매번 새로 만들지 않고 "남길 비율"(망각 게이트)과 "더할 비율"(입력 게이트)을 정해 셀 상태를 덧셈으로 갱신한다. 셀 상태의 길만 보면 $\\partial c_t / \\partial c_{t-1}$은 망각 게이트 값이라, $f$가 1에 가까우면 기울기가 줄지 않는다. 다만 기본 초기화에서는 게이트가 0.5 근처라 문제 5의 측정처럼 LSTM의 첫 입력 기울기도 길이에 따라 줄어든다(원고 13-7절).
"""),

("md", """
## 문제 8. 모델 클래스와 기억 과제 (코드)

1. `SeqClassifier(rnn_type, vocab_size, emb_dim, hidden, n_out)`를 완성하세요. `nn.Module`을 상속한 클래스입니다.
   - `__init__`: `super().__init__()`을 먼저 부르고, `self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)`, `self.rnn = rnn_type(emb_dim, hidden, batch_first=True)`, `self.head = nn.Linear(hidden, n_out)`을 만듭니다(이름을 지킵니다).
   - `forward(ids)`: 임베딩 → 순환 층(반환 묶음에서 `output`을 꺼낸다) → 문제 6의 `last_real`로 마지막 실제 시점 → `head`. 점수 `(B, n_out)`을 돌려줍니다.
2. `train_step(model, optimizer, xb, yb, loss_fn, max_norm)`을 쓰세요. 기울기 비우기 → 손실 계산 → `backward()` → **전체 노름 클리핑** `nn.utils.clip_grad_norm_(model.parameters(), max_norm)` → `step()` 순서로 한 스텝 학습하고, `(손실, 자르기 전 전체 노름)`을 파이썬 `float` 두 개로 돌려줍니다.

점검 뒤 다음 셀에서 합성 기억 과제(정답 = 첫 숫자 − 1)를 노트북 전용 설정으로 학습합니다.

<details><summary>힌트</summary>

1. `output = self.rnn(self.emb(ids))[0]`, `return self.head(last_real(output, ids))`. 순환 층은 튜플을 돌려주므로 `nn.Sequential`에 바로 넣을 수 없다(원고 13-8절).
2. `optimizer.zero_grad()`, `loss = loss_fn(model(xb), yb)`, `loss.backward()`, `norm = nn.utils.clip_grad_norm_(...)`, `optimizer.step()`, `return loss.item(), norm.item()`.
</details>
"""),
("todo", """
class SeqClassifier(nn.Module):
    def __init__(self, rnn_type, vocab_size, emb_dim, hidden, n_out):
        super().__init__()
        pass   # 작성

    def forward(self, ids):
        pass   # 작성

def train_step(model, optimizer, xb, yb, loss_fn, max_norm):
    pass   # 작성
""", """
class SeqClassifier(nn.Module):
    def __init__(self, rnn_type, vocab_size, emb_dim, hidden, n_out):
        super().__init__()                           # registers parameters of layers stored on self
        self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.rnn = rnn_type(emb_dim, hidden, batch_first=True)
        self.head = nn.Linear(hidden, n_out)

    def forward(self, ids):
        output = self.rnn(self.emb(ids))[0]          # (B, L, H); drop h_n or (h_n, c_n)
        return self.head(last_real(output, ids))     # last real step -> scores (B, n_out)

def train_step(model, optimizer, xb, yb, loss_fn, max_norm):
    optimizer.zero_grad()
    loss = loss_fn(model(xb), yb)
    loss.backward()
    norm = nn.utils.clip_grad_norm_(model.parameters(), max_norm)   # between backward() and step()
    optimizer.step()
    return loss.item(), norm.item()
"""),
("run", """
torch.manual_seed(0)
m8 = SeqClassifier(nn.RNN, 11, 16, 32, 10)
names8 = [n for n, _ in m8.named_parameters()]
want8 = ["emb.weight", "rnn.weight_ih_l0", "rnn.weight_hh_l0", "rnn.bias_ih_l0", "rnn.bias_hh_l0", "head.weight", "head.bias"]
assert names8 == want8, f"등록된 매개변수 이름이 {names8}입니다. 층을 self.emb, self.rnn, self.head에 저장하세요"
assert sum(p.numel() for p in m8.parameters()) == 2106, "RNN 모델의 매개변수 수는 2,106개입니다(원고 13-8절)"
assert sum(p.numel() for p in SeqClassifier(nn.LSTM, 11, 16, 32, 10).parameters()) == 6906, "LSTM 모델은 6,906개입니다"
assert m8.emb.padding_idx == 0 and m8.rnn.batch_first, "Embedding(padding_idx=0), 순환 층 batch_first=True"
ids8 = torch.tensor([[3, 1, 4, 1, 5], [2, 7, 0, 0, 0], [9, 0, 0, 0, 0]])
z8 = m8(ids8)
assert z8 is not None, "forward: 점수를 return 하세요"
assert tuple(z8.shape) == (3, 10), f"출력 shape이 {tuple(z8.shape)}입니다. (B, n_out)"
with torch.no_grad():
    want_z8 = m8.head(last_real(m8.rnn(m8.emb(ids8))[0], ids8))
    longer = torch.zeros(3, 9, dtype=torch.int64); longer[:, :5] = ids8
    assert torch.allclose(m8(ids8), want_z8, atol=1e-6), "마지막 실제 시점(last_real)의 상태를 head에 넣으세요"
    assert torch.allclose(m8(ids8), m8(longer), atol=1e-6), "패딩 길이를 바꾸면 점수가 달라집니다"
lstm8 = SeqClassifier(nn.LSTM, 11, 16, 32, 10)
assert tuple(lstm8(ids8).shape) == (3, 10), "nn.LSTM을 넘겨도 같은 코드로 동작해야 합니다(반환 묶음의 첫 값이 output)"

# train_step: with SGD(lr=1) and a tiny max_norm, parameters may move by at most max_norm
loss_fn8 = nn.CrossEntropyLoss()
xb8 = torch.randint(1, 11, (16, 5), generator=torch.Generator().manual_seed(2)); yb8 = xb8[:, 0] - 1
ref8 = copy.deepcopy(m8)
ref8.zero_grad(); loss_fn8(ref8(xb8), yb8).backward()
want_norm = torch.sqrt(sum((p.grad ** 2).sum() for p in ref8.parameters())).item()
for p in m8.parameters():
    p.grad = torch.full_like(p, 100.0)               # stale gradients must be cleared
before8 = [p.detach().clone() for p in m8.parameters()]
res8 = train_step(m8, torch.optim.SGD(m8.parameters(), lr=1.0), xb8, yb8, loss_fn8, 1e-3)
assert res8 is not None and len(res8) == 2, "train_step: (손실, 노름) 두 개를 return 하세요"
loss8, norm8 = res8
assert isinstance(loss8, float) and isinstance(norm8, float), f"파이썬 float 두 개를 돌려주세요(지금 {type(loss8).__name__}, {type(norm8).__name__})"
assert np.isclose(norm8, want_norm, rtol=1e-4), f"자르기 전 노름 {norm8:.4f} ≠ {want_norm:.4f}. 먼저 zero_grad()로 기울기를 비우세요"
moved = torch.sqrt(sum(((p.detach() - q) ** 2).sum() for p, q in zip(m8.parameters(), before8))).item()
assert 0 < moved <= 1e-3 * 1.001, f"매개변수가 {moved:.4g}만큼 움직였습니다. SGD(lr=1)에서 max_norm=1e-3이면 1e-3 이하여야 합니다. clip_grad_norm_을 backward()와 step() 사이에 두세요"
print("출력", tuple(z8.shape), "/ 매개변수", sum(p.numel() for p in m8.parameters()), "/ 자르기 전 노름", round(norm8, 4), "→ 움직인 거리", round(moved, 6))
print("통과")
"""),
("sol", """
층을 `self.이름`에 저장해야 `nn.Module`이 매개변수를 찾아 `parameters()`로 옵티마이저에 넘긴다(파이썬 리스트에 담으면 0개로 센다). `forward`에서 순환 층의 튜플을 풀고 마지막 실제 시점을 고르는 일을 하므로 `nn.Sequential`로는 만들 수 없다. 클리핑은 기울기가 만들어진 뒤, 갱신 전에 해야 하므로 `backward()`와 `step()` 사이다. 점검은 SGD(학습률 1)에서 매개변수가 움직인 거리가 `max_norm` 이하인지로 이 순서를 확인했다. 손실이 이미 `nan`이면 클리핑으로 고쳐지지 않으므로 먼저 손실·입력·기울기가 유한한지와 학습률을 본다.
"""),
("md", """
### 기억 과제 학습(실행만)

입력은 숫자 1~10(0은 패딩용으로 비워 둔다), 정답은 첫 숫자 − 1이다. 난수는 원고 13-8절처럼 세 갈래로 나눈다: 훈련 데이터(전용 생성기, 시드 0), 모델 초기화(`torch.manual_seed`), 배치 섞기(전용 생성기). 평가 데이터 2,000개는 시드 1로 따로 만들어 두 모델이 함께 쓴다. 노트북은 T = 5·10, 시드 0, `NB_STEPS`스텝이다(원고는 T = 5·10·20, 시드 3개, 1,500스텝). 셀 하나가 CPU에서 몇 초~수십 초 걸린다.
"""),
("run", """
def make_memory_data(n, T, gen):
    ids = torch.randint(1, 11, (n, T), generator=gen)   # digits 1-10, 0 is reserved for padding
    return ids, ids[:, 0] - 1                           # label: first digit - 1

def train_memory(rnn_type, T, seed, steps=NB_STEPS, n_train=20_000, batch=64):
    X, y = make_memory_data(n_train, T, torch.Generator().manual_seed(0))   # same training data for both models
    torch.manual_seed(seed)                                                 # model init
    model = SeqClassifier(rnn_type, 11, 16, 32, 10)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    g_shuffle = torch.Generator().manual_seed(seed)                         # batch order
    losses, norms = [], []
    while len(losses) < steps:
        perm = torch.randperm(n_train, generator=g_shuffle)
        for k in range(0, n_train - batch + 1, batch):
            idx = perm[k:k + batch]
            loss, norm = train_step(model, optimizer, X[idx], y[idx], loss_fn_mem, 1.0)
            losses.append(loss); norms.append(norm)
            if len(losses) == steps:
                break
    return model, losses, norms

loss_fn_mem = nn.CrossEntropyLoss()
mem = {}
t0 = time.perf_counter()
for T in NB_TS:
    X_ev, y_ev = make_memory_data(2_000, T, torch.Generator().manual_seed(1))   # shared evaluation data
    for name, rnn_type in [("RNN", nn.RNN), ("LSTM", nn.LSTM)]:
        model, losses, norms = train_memory(rnn_type, T, seed=0)
        model.eval()
        with torch.no_grad():
            z = model(X_ev)
        mem[(T, name)] = dict(first=losses[0], last=float(np.mean(losses[-50:])), eval_loss=loss_fn_mem(z, y_ev).item(),
                              acc=(z.argmax(dim=1) == y_ev).float().mean().item(), clip=float(np.mean(np.array(norms) > 1.0)))
print(f"학습 {len(mem)}회, {time.perf_counter() - t0:.0f}초")
for (T, name), r in mem.items():
    print(f"T={T:2d} {name:4s} 평가 정확도 {r['acc']:.2f}, 평가 손실 {r['eval_loss']:.2f}, 첫 손실 {r['first']:.2f}, "
          f"마지막 50스텝 평균 손실 {r['last']:.2f}, 클리핑 비율 {r['clip']:.2f}")
print(f"균등 예측 기준 손실 {math.log(10):.3f}, 찍기 수준 정확도 0.1")
assert all(math.isfinite(r["eval_loss"]) and math.isfinite(r["last"]) for r in mem.values()), "손실에 inf·nan이 있습니다"
assert all(1.5 < r["first"] < 3.5 for r in mem.values()), "첫 손실이 log 10(2.303)에서 너무 멉니다. 출력·정답 형식을 확인하세요"
assert mem[(5, "RNN")]["acc"] > 0.2 and mem[(5, "LSTM")]["acc"] > 0.2, "T = 5에서도 찍기 수준(0.1)을 크게 넘지 못했습니다. 학습 루프(zero_grad, step)와 forward를 확인하세요"
print("통과")
"""),
("md", """
결과를 원고 13-8절의 세 시드 표와 비교해 본다. 원고에서는 T = 10의 RNN이 시드에 따라 0.20·0.90·1.00으로 흔들렸고, T = 20의 LSTM은 세 시드 모두 0.1 근처에서 학습하지 못했다. 시드 하나, 600스텝의 결과로는 어느 모델이 낫다고 말할 수 없다. 학습이 멈춘 것처럼 보이면 원고의 진단 순서(첫 손실 → 짧은 길이 → 고정 미니배치 → 유한성·클리핑 전 노름)를 따른다.
"""),

("md", """
### NSMC 준비(실행만)

원고 13-9절과 같은 모집단·분할·어휘·절단을 문제 1의 함수로 만든다. 각 원본 파일에서 결측과 빈 문장(공백뿐인 리뷰)을 먼저 빼고, 층화 추출로 훈련 6,000 / 검증 2,000, 테스트 10,000을 뽑는다. 어휘는 훈련 6,000건만으로 상위 3,000개다.
"""),
("run", """
def load_population(path):
    df = pd.read_csv(path, sep="\\t", quoting=csv.QUOTE_NONE)       # read quotes as plain characters
    n_raw = len(df)
    df = df.dropna(subset=["document"])
    tokens = [s.split() for s in df["document"]]
    keep = np.array([len(t) > 0 for t in tokens])                  # drop whitespace-only reviews
    return [t for t, k in zip(tokens, keep) if k], df["label"].to_numpy()[keep], (n_raw, len(df), int(keep.sum()))

tok_pool, y_pool, n_tr = load_population(PATH_TR)
tok_pool_te, y_pool_te, n_te = load_population(PATH_TE)
idx_8k, _ = train_test_split(np.arange(len(y_pool)), train_size=8_000, stratify=y_pool, random_state=0)
idx_tr, idx_va = train_test_split(idx_8k, test_size=2_000, stratify=y_pool[idx_8k], random_state=0)
idx_te, _ = train_test_split(np.arange(len(y_pool_te)), train_size=10_000, stratify=y_pool_te, random_state=0)
tok_tr, y_tr = [tok_pool[i] for i in idx_tr], y_pool[idx_tr]
tok_va, y_va = [tok_pool[i] for i in idx_va], y_pool[idx_va]
tok_te, y_te = [tok_pool_te[i] for i in idx_te], y_pool_te[idx_te]

L = 30
vocab = build_vocab(tok_tr, 3000)                    # training reviews only
V = len(vocab)
ids_tr, ids_va, ids_te = encode(tok_tr, vocab, L), encode(tok_va, vocab, L), encode(tok_te, vocab, L)
print("훈련 파일", n_tr, "/ 테스트 파일", n_te)
print(len(tok_tr), len(tok_va), len(tok_te), "/ 훈련·검증 겹치는 인덱스", len(set(idx_tr) & set(idx_va)), "/ V", V)
for name, ids in [("훈련", ids_tr), ("검증", ids_va), ("테스트", ids_te)]:
    lengths = (ids != 0).sum(1)
    assert 1 <= lengths.min() and lengths.max() <= L, "길이가 0이거나 30을 넘는다"
    print(f"{name} {ids.shape}: 길이 중앙값 {np.median(lengths):.0f}, <unk> 비율 {(ids == 1).sum() / (ids != 0).sum():.3f}")
assert V == 3002 and len(set(idx_tr) & set(idx_va)) == 0
"""),

("md", """
## 문제 9. 순서를 쓰지 않는 기준선 (코드)

두 함수를 쓰세요.

1. `bag_of_words(ids, V)`: ID 배열 `ids`(N, L) NumPy에서 문장마다 ID별 등장 횟수를 센 `(N, V)` `np.float32` 배열을 돌려줍니다. **패딩(ID 0) 열은 0**으로 둡니다. 원-핫 `(N, L, V)`를 만들지 않고 ID에서 바로 셉니다(원-핫이면 훈련 데이터만으로 약 2.16GB).
2. `masked_mean(vectors, ids)`: 임베딩 결과 `vectors`(B, L, E) 텐서와 `ids`(B, L)를 받아, **실제 단어 칸만** 더해 실제 길이로 나눈 평균 `(B, E)`를 돌려줍니다. 패딩 칸을 몇 개 붙여도 결과가 같아야 합니다.

점검 뒤 다음 셀에서 최빈 라벨, 단어 주머니 + 로지스틱 회귀, 평균 임베딩 + `Linear`(이 `masked_mean`을 쓴다)를 만든다.

<details><summary>힌트</summary>

1. `X = np.zeros((len(ids), V), dtype=np.float32)`, `rows = np.repeat(np.arange(len(ids)), ids.shape[1])`, `np.add.at(X, (rows, ids.reshape(-1)), 1)`, `X[:, 0] = 0`.
2. `valid = (ids != 0).float()`, `total = (vectors * valid[:, :, None]).sum(1)`, `total / valid.sum(1)[:, None]`.
</details>
"""),
("todo", """
def bag_of_words(ids, V):
    pass   # 작성

def masked_mean(vectors, ids):
    pass   # 작성
""", """
def bag_of_words(ids, V):
    X = np.zeros((len(ids), V), dtype=np.float32)
    rows = np.repeat(np.arange(len(ids)), ids.shape[1])     # sentence index of every id
    np.add.at(X, (rows, ids.reshape(-1)), 1)                # +1 for each (sentence, id) pair
    X[:, 0] = 0                                             # padding is not a word
    return X

def masked_mean(vectors, ids):
    valid = (ids != 0).float()                              # (B, L): 1 real, 0 padding
    total = (vectors * valid[:, :, None]).sum(1)            # sum of real vectors (B, E)
    return total / valid.sum(1)[:, None]                    # divide by the real length
"""),
("run", """
small9 = np.array([[2, 3, 2, 0, 0], [4, 4, 4, 4, 1]])
small9_before = small9.copy()
b9 = bag_of_words(small9, 6)
assert b9 is not None, "bag_of_words: 결과를 return 하세요"
assert np.array_equal(small9, small9_before), "입력 배열이 바뀌었습니다"
assert b9.shape == (2, 6) and b9.dtype == np.float32, f"(N, V) float32여야 합니다(지금 {b9.shape} {b9.dtype})"
assert b9.tolist() == [[0, 0, 2, 1, 0, 0], [0, 1, 0, 0, 4, 0]], f"{b9.tolist()}. 같은 ID가 여러 번 나오면 그만큼 더하고, 패딩 열(0)은 0입니다"
X_tr_bow = bag_of_words(ids_tr, V)
assert np.array_equal(X_tr_bow.sum(1), (ids_tr != 0).sum(1)), "행 합이 실제 길이와 같아야 합니다"
torch.manual_seed(0)
emb9 = nn.Embedding(V, 8, padding_idx=0)
a30 = torch.tensor(ids_va[:5])
a40 = torch.zeros(5, 40, dtype=torch.int64); a40[:, :30] = a30
vec30 = emb9(a30)
vec30_before = vec30.detach().clone()
m9 = masked_mean(vec30, a30)
assert m9 is not None, "masked_mean: 결과를 return 하세요"
assert tuple(m9.shape) == (5, 8), f"shape이 {tuple(m9.shape)}입니다. (B, E)"
assert torch.equal(vec30.detach(), vec30_before), "입력 텐서가 바뀌었습니다"
n0 = int((a30[0] != 0).sum())
assert torch.allclose(m9[0], vec30[0, :n0].mean(0), atol=1e-6), "첫 문장의 실제 단어 벡터 평균과 다릅니다. 실제 길이로 나누세요"
assert torch.allclose(m9, masked_mean(emb9(a40), a40), atol=1e-6), "패딩 칸을 더 붙이면 결과가 달라집니다. 패딩 칸을 빼고 평균하세요"
m9.sum().backward()
assert emb9.weight.grad is not None and torch.isfinite(emb9.weight.grad).all(), "torch 연산으로 계산해 backward가 되어야 합니다"
print(b9.tolist(), "/ 훈련 단어 주머니", X_tr_bow.shape, round(X_tr_bow.nbytes / 1e6, 1), "MB")
print("통과")
"""),
("sol", """
`np.add.at`은 같은 (문장, ID) 칸이 여러 번 나오면 그만큼 더한다. `X[rows, cols] += 1`은 같은 칸이 여러 번 나와도 한 번만 더하므로 개수가 틀린다. 평균 임베딩은 실제 단어 칸만 더하고 실제 길이로 나눠야 패딩 길이와 무관하다. 두 기준선 모두 **순서를 쓰지 않는다.** 단어 주머니와 평균 임베딩은 같은 단어를 다른 순서로 넣어도 결과가 같다(문제 10).
"""),
("md", """
### 기준선과 임베딩 + LSTM 학습(실행만)

같은 분할·어휘·절단으로 네 모델을 만든다. 로지스틱 회귀의 `C`는 {0.1, 1, 10} 중 검증 정확도로 고른다. 신경망 두 개는 같은 학습 함수(배치 64, Adam, 클리핑 1.0, 검증 손실이 가장 낮은 에폭의 `state_dict` 복원, 인내 `PATIENCE`)로 학습한다. 학습률은 원고가 고른 값을 그대로 쓰고(원고는 {0.003, 0.01}을 비교해 골랐다), 시드 0 하나, 최대 `NB_EPOCHS`에폭이다. 셀 하나가 CPU에서 몇 초~수십 초 걸린다.
"""),
("run", """
majority = np.bincount(y_tr).argmax()
X_va_bow = bag_of_words(ids_va, V)
bow_acc, bow_models = {}, {}
for C in [0.1, 1, 10]:
    bow_models[C] = LogisticRegression(C=C, max_iter=1000).fit(X_tr_bow, y_tr)
    bow_acc[C] = bow_models[C].score(X_va_bow, y_va)
best_C = max(bow_acc, key=bow_acc.get)

class MeanEmbedding(nn.Module):
    # padding-free mean of word vectors + Linear: a neural baseline that ignores order
    def __init__(self, vocab_size, emb_dim):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.head = nn.Linear(emb_dim, 1)

    def forward(self, ids):
        return self.head(masked_mean(self.emb(ids), ids))

class ReviewDataset(Dataset):
    def __init__(self, ids, labels):
        self.ids = torch.tensor(ids)                                              # (N, 30) int64
        self.labels = torch.tensor(labels, dtype=torch.float32).reshape(-1, 1)    # (N, 1) float32

    def __len__(self):
        return len(self.ids)

    def __getitem__(self, i):
        return self.ids[i], self.labels[i]

ds_tr, ds_va, ds_te = ReviewDataset(ids_tr, y_tr), ReviewDataset(ids_va, y_va), ReviewDataset(ids_te, y_te)
va_loader, te_loader = DataLoader(ds_va, batch_size=256), DataLoader(ds_te, batch_size=256)
bce = nn.BCEWithLogitsLoss()

def evaluate_bin(model, loader):
    model.eval()
    total, correct, n = 0.0, 0, 0
    with torch.no_grad():
        for xb, yb in loader:
            z = model(xb)
            total += bce(z, yb).item() * len(xb)
            correct += ((z > 0).float() == yb).sum().item()
            n += len(xb)
    return total / n, correct / n

def fit_text(make_model, lr, seed=0, max_epochs=NB_EPOCHS, patience=PATIENCE):
    torch.manual_seed(seed)
    model = make_model()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    loader = DataLoader(ds_tr, batch_size=64, shuffle=True, generator=torch.Generator().manual_seed(seed))
    best, wait, history, t0 = {"loss": math.inf}, 0, [], time.perf_counter()
    for epoch in range(1, max_epochs + 1):
        model.train()
        for xb, yb in loader:
            train_step(model, optimizer, xb, yb, bce, 1.0)      # problem 8: clipping between backward and step
        va_loss, va_acc = evaluate_bin(model, va_loader)
        history.append((va_loss, va_acc))
        if va_loss < best["loss"]:
            best, wait = {"loss": va_loss, "acc": va_acc, "epoch": epoch, "state": copy.deepcopy(model.state_dict())}, 0
        else:
            wait += 1
            if wait >= patience:
                break
    model.load_state_dict(best["state"])
    return {"model": model, "history": history, "best": best["epoch"], "acc": best["acc"], "seconds": time.perf_counter() - t0}

makers = {"평균 임베딩": lambda: MeanEmbedding(V, 32), "LSTM": lambda: SeqClassifier(nn.LSTM, V, 32, 64, 1)}
text_runs = {name: fit_text(make, LR_TEXT[name]) for name, make in makers.items()}
xb_chk, yb_chk = next(iter(DataLoader(ds_tr, batch_size=64)))
print("배치", tuple(xb_chk.shape), xb_chk.dtype, tuple(yb_chk.shape), yb_chk.dtype)
print("최빈 라벨", majority, "검증 정확도", round((y_va == majority).mean(), 3))
print("단어 주머니 + 로지스틱", {C: round(a, 3) for C, a in bow_acc.items()}, "→ C =", best_C)
for name, r in text_runs.items():
    hist = ", ".join(f"{l:.3f}/{a:.3f}" for l, a in r["history"])
    print(f"{name}: 학습률 {LR_TEXT[name]}, 가장 좋은 에폭 {r['best']}/{len(r['history'])}, 검증 정확도 {r['acc']:.3f}, "
          f"{r['seconds']:.1f}초 (에폭별 검증 손실/정확도 {hist})")
assert tuple(xb_chk.shape) == (64, 30) and xb_chk.dtype == torch.int64 and tuple(yb_chk.shape) == (64, 1) and yb_chk.dtype == torch.float32
assert all(math.isfinite(l) for r in text_runs.values() for l, _ in r["history"]), "손실에 inf·nan이 있습니다"
assert bow_acc[best_C] > 0.55 and all(r["acc"] > 0.55 for r in text_runs.values()), "검증 정확도가 찍기 수준(0.5) 근처입니다. 학습 과정을 확인하세요"
print("통과")
"""),

("md", """
## 문제 10. 순서만 바꾼 검산과 선택 기준 (코드 + 사례)

1. `reverse_real(ids)`를 쓰세요. 오른쪽 0 패딩 ID 배열 `ids`(N, L) NumPy를 받아, 문장마다 **실제 단어 부분만 거꾸로** 뒤집고 패딩은 오른쪽에 그대로 둔 새 배열을 돌려줍니다. 입력은 바꾸지 않습니다. 예: `[3, 5, 2, 0, 0]` → `[2, 5, 3, 0, 0]`.
2. 각 상황에 가장 알맞은 선택을 고르세요. (a)~(d) 순서대로 이어 쓴 문자열을 `q10`에 적으세요.

- `R`: 임베딩 + 순환 층(LSTM), 마지막 실제 시점의 상태로 예측. 단어 주머니 기준선을 먼저 돌린다
- `B`: 단어 주머니 + 로지스틱 회귀(또는 평균 임베딩)
- `A`: 어텐션 기반 모델(14장)
- `T`: 트리 앙상블(07·09장)

(a) 짧은 명령문 "불 끄고 문 열어"와 "문 열고 불 꺼"처럼 같은 동작이라도 나열 순서에 따라 수행할 순서가 바뀐다. 동작 순서를 분류한다.
(b) 뉴스 기사를 정치·경제·스포츠로 분류한다. 어떤 단어가 나왔는지가 핵심이고, 빠르고 단순한 모델이 필요하다.
(c) 수천 단어 길이의 문서에서 맨 앞부분의 정보가 정답을 정하고, 큰 데이터를 빠르게 학습해야 한다.
(d) 고객 표(나이, 가입 기간, 월 사용액 등 20개 열)로 해지 여부를 예측한다.

<details><summary>힌트</summary>

1. `out = np.zeros_like(ids)`, 문장마다 `n = int((ids[i] != 0).sum())`, `out[i, :n] = ids[i, :n][::-1]`.
2. 원고 13-11절 표와 13-13절 선택 기준표.
</details>
"""),
("todo", """
def reverse_real(ids):
    pass   # 작성

q10 = None
""", """
def reverse_real(ids):
    out = np.zeros_like(ids)                         # new array; padding stays 0 on the right
    for i in range(len(ids)):
        n = int((ids[i] != 0).sum())
        out[i, :n] = ids[i, :n][::-1]                # reverse only the real words
    return out

q10 = "RBAT"
"""),
("run", """
r10 = reverse_real(np.array([[3, 5, 2, 0, 0], [4, 1, 6, 2, 7], [9, 0, 0, 0, 0]]))
assert r10 is not None, "결과를 return 하세요"
assert np.asarray(r10).tolist() == [[2, 5, 3, 0, 0], [7, 2, 6, 1, 4], [9, 0, 0, 0, 0]], f"{np.asarray(r10).tolist()}. 실제 단어만 뒤집고 패딩은 오른쪽에 둡니다"
sample10 = ids_va[:200].copy()
rev10 = reverse_real(sample10)
assert np.array_equal(sample10, ids_va[:200]), "입력 배열이 바뀌었습니다"
assert np.array_equal((rev10 != 0).sum(1), (sample10 != 0).sum(1)), "실제 길이가 바뀌면 안 됩니다"
assert np.array_equal(bag_of_words(rev10, V), bag_of_words(sample10, V)), "단어 주머니는 순서를 바꿔도 같아야 합니다"
with torch.no_grad():
    p_mean = [torch.sigmoid(text_runs["평균 임베딩"]["model"](torch.tensor(a))).flatten() for a in (sample10, rev10)]
    p_lstm = [torch.sigmoid(text_runs["LSTM"]["model"](torch.tensor(a))).flatten() for a in (sample10, rev10)]
assert torch.allclose(p_mean[0], p_mean[1], atol=1e-5), "평균 임베딩은 순서를 뒤집어도 확률이 같아야 합니다"
k = int(np.argmax((sample10 != 0).sum(1) >= 6))
print("원래:", tok_va[k][:L])
print(f"평균 임베딩 긍정 확률: 원래 {p_mean[0][k]:.3f}, 뒤집음 {p_mean[1][k]:.3f}")
print(f"LSTM 긍정 확률: 원래 {p_lstm[0][k]:.3f}, 뒤집음 {p_lstm[1][k]:.3f}")
print("검증 200개 중 LSTM 확률이 0.01 넘게 달라진 리뷰:", int(((p_lstm[0] - p_lstm[1]).abs() > 0.01).sum()))
""" + f"""check("q10", q10, "{H('RBAT')}")
"""),
("sol", """
1. 단어 주머니와 평균 임베딩은 같은 단어를 다른 순서로 넣어도 결과가 같다. 구조상 순서를 쓸 수 없다. LSTM은 같은 단어를 다른 순서로 읽으면 확률이 달라진다. 순서를 **표현할 수 있는** 구조다. 그 차이가 정확도를 올리는지는 과제와 데이터가 정한다. 원고 13-10절에서는 LSTM(세 시드 평균 0.665)이 두 기준선(약 0.69)보다 낮았다. 감정 분류는 단어 자체가 강한 신호이기 때문이다. 그래서 선택 기준은 "순서를 표현할 수 있는 구조인가"와 "이번 과제에서 점수로 이어졌는가"를 나눠 본다.
2. (a) 순서가 뜻을 바꾸는 짧은 시퀀스 → `R`(기준선도 함께). (b) 어떤 단어가 나왔는지가 핵심이고 빠르고 단순한 모델이 필요하다. 순환 층이 기준선보다 낫다는 보장이 없고, 이 장의 NSMC 조건에서도 기준선이 LSTM과 비슷하거나 나았다 → `B`. (c) 아주 긴 시퀀스에서 먼 과거가 중요하고 빠른 병렬 학습이 필요하다 → 순환 층은 순차 계산이고 첫 입력의 기울기가 잘 오지 않으므로 `A`. (d) 열마다 뜻이 있고 열의 순서에는 뜻이 없는 표 데이터 → `T`(원고 13-11절 표).
"""),
("md", """
### 최종 테스트 한 번(실행만)

선택은 검증 데이터로 끝냈다. 테스트 10,000건으로 한 번씩 평가하고, 이 숫자를 보고 다시 고르지 않는다(05장).
"""),
("run", """
X_te_bow = bag_of_words(ids_te, V)
print("최빈 라벨", round(float((y_te == majority).mean()), 3))
print(f"단어 주머니 + 로지스틱(C={best_C})", round(bow_models[best_C].score(X_te_bow, y_te), 3))
te_acc = {}
for name in makers:
    te_acc[name] = evaluate_bin(text_runs[name]["model"], te_loader)[1]
    print(name, "(시드 0)", round(te_acc[name], 3))
assert all(a > 0.55 for a in te_acc.values()), "테스트 결과가 이상합니다"
print("통과")
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 6의 `last_real`을 `output[:, -1]`로 바꾸고 점검 셀이 실패하는 것을 확인했다.
- [ ] 문제 8의 `clip_grad_norm_`을 `step()` 뒤로 옮기고 점검 셀이 실패하는 것을 확인했다.
- [ ] 문제 5의 길이별 측정을 원고 13-5·13-7절의 표와 비교해 같은 점과 다른 점을 적었다.
- [ ] 원고 13-13절 선택 기준표의 네 줄을 내 말로 다시 적어 두었다.

다음 장(14장)에서는 순환 없이 모든 위치를 한 번에 보는 어텐션을 다룬다.
"""),
]
