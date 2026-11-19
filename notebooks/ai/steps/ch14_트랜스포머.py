from hashlib import sha256


def H(v):
    """객관식·예측 답의 지문(문제지에 답이 그대로 보이지 않게)."""
    return sha256(str(v).strip().upper().encode()).hexdigest()[:12]


CELLS = [
("md", """
# 14장 실습. 트랜스포머

**목표:** 어텐션 한 번을 NumPy로 계산하고, √d로 나누는 이유를 재고, 패딩 마스크와 인과 마스크를 만든다. 다중 헤드 어텐션·위치 인코딩·레이어 정규화·인코더 블록을 직접 만들어 `nn.MultiheadAttention`·`nn.LayerNorm`·`nn.TransformerEncoderLayer`와 맞추고, 13장의 기억 과제에서 트랜스포머(위치 정보 있음·없음)를 학습한다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 점검 셀은 **승패를 보지 않는다.** shape, 직접 만든 함수와 PyTorch 층의 일치(허용 오차 `atol=1e-6`), 마스크 계약, 손실이 유한한지 같은 조건만 본다. 정확도는 찍기 수준보다 높은지만 본다.
- 함수 문제는 **입력 배열을 바꾸지 않는다.**
- 뒤 문제가 앞 문제의 함수를 쓴다(문제 1 → 3·4, 문제 3 → 4, 문제 6 → 9, 문제 8 → 9). 순서대로 푼다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

**데이터:** 내려받을 것이 없다. 모든 데이터는 시드를 고정한 난수와 본문에 공개한 단순 규칙(원고 14-12절)으로 만든다.

**노트북 전용 설정:** 원고 14-12절은 기억 과제를 길이 T = 5·10·20·40 × 네 모델 × 시드 3개 × 1,500스텝으로 학습했고(실행 PC에서 약 6분), 숫자 1의 개수와 패리티도 돌렸다. 독자 PC(CPU)에서 노트북 전체가 1분 안팎에 끝나게 하려고, 문제 9는 **T = 20, 시드 0 하나, 600스텝**(`NB_T`, `NB_SEED`, `NB_STEPS`)으로 트랜스포머(위치 정보 있음·없음) 두 모델만 학습한다. 데이터 생성 규칙·난수 분리·Adam 0.01·배치 64·클리핑 1.0은 원고와 같다. 스텝이 적어 정확도가 원고와 다를 수 있다. LSTM 비교와 패리티의 시드 사이 흔들림은 원고 14-12절의 결과를 읽는 활동(문제 10)으로 대신한다.

권장 시간: 1시간 40분. 해설 노트북 전체 실행은 제작 PC(CPU, i7-9700)에서 약 12초 걸렸다(문제 9의 학습 두 번이 약 6초).
"""),
("run", """
import copy, hashlib, math, time
import numpy as np
import torch
from torch import nn

def check(name, value, digest):
    assert value is not None, f"{name}: 답을 적으세요"
    got = hashlib.sha256(str(value).strip().upper().encode()).hexdigest()[:12]
    assert got == digest, f"{name}: 다시 생각해 보세요"
    print(name, "통과")

def identity_mha(d):
    # nn.MultiheadAttention(d, 1) with W_q = W_k = W_v = I, out_proj = I, all biases 0:
    # its output is softmax(X X^T / sqrt(d)) X, the same as attention(X, X, X)
    layer = nn.MultiheadAttention(d, 1, batch_first=True)
    with torch.no_grad():
        layer.in_proj_weight.copy_(torch.cat([torch.eye(d)] * 3))
        layer.in_proj_bias.zero_()
        layer.out_proj.weight.copy_(torch.eye(d))
        layer.out_proj.bias.zero_()
    return layer.eval()

NB_T = 20          # 원고 14-12절은 T = 5, 10, 20, 40
NB_SEED = 0        # 원고는 시드 0, 1, 2
NB_STEPS = 600     # 원고는 1,500스텝. 노트북은 독자 CPU 시간을 줄이려고 600스텝
print("torch", torch.__version__, "/ numpy", np.__version__)
"""),

("md", """
## 문제 1. 어텐션 한 번 (코드)

두 함수를 NumPy로 쓰세요.

1. `softmax(S)`: 마지막 축(행)마다 소프트맥스. **행마다 자기 최댓값을 빼고** 계산해 큰 점수에서도 넘치지 않게 합니다.
2. `attention(Q, K, V)`: 질의 `Q (L, d)`, 키 `K (S, d)`, 값 `V (S, d_v)`에서 점수 `Q @ K.T / √d`(d는 `Q`의 마지막 축 길이), 행마다 소프트맥스로 어텐션 가중치 `A (L, S)`, 값의 가중합 `A @ V (L, d_v)`를 계산해 `(출력, A)`를 돌려줍니다.

점검 셀은 행 합이 1인지, shape이 `(L, d_v)`인지, 그리고 `nn.MultiheadAttention(d, 1)`의 질의·키·값 가중치와 출력 투영을 단위행렬로, 절편을 0으로 둔 층(`identity_mha`, 위 준비 셀)과 `allclose(atol=1e-6)`인지 봅니다. 이 층의 출력은 `softmax(X Xᵀ / √d) X`, 곧 `attention(X, X, X)`의 출력과 같습니다.

<details><summary>힌트</summary>

1. `e = np.exp(S - S.max(axis=-1, keepdims=True))`, `return e / e.sum(axis=-1, keepdims=True)`.
2. `S = Q @ K.T / np.sqrt(Q.shape[-1])`, `A = softmax(S)`, `return A @ V, A`.
</details>
"""),
("todo", """
def softmax(S):
    pass   # 작성

def attention(Q, K, V):
    pass   # 작성
""", """
def softmax(S):
    e = np.exp(S - S.max(axis=-1, keepdims=True))      # subtract each row's own max
    return e / e.sum(axis=-1, keepdims=True)

def attention(Q, K, V):
    S = Q @ K.T / np.sqrt(Q.shape[-1])                  # scores (L, S)
    A = softmax(S)                                      # attention weights, rows sum to 1
    return A @ V, A                                     # (L, d_v), (L, S)
"""),
("run", """
Q1 = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
K1 = np.array([[1.0, 0.0], [0.0, 2.0], [1.0, 1.0]])
V1 = np.array([[1.0, 0.0], [0.0, 1.0], [5.0, 5.0]])
sm = softmax(Q1 @ K1.T)
assert sm is not None, "softmax: 결과를 return 하세요"
assert np.allclose(sm[2], [0.155, 0.422, 0.422], atol=1e-3), f"원고 14-3절 손계산의 위치 2와 다릅니다: {np.round(sm[2], 3)}"
assert np.allclose(softmax(Q1 @ K1.T + 1000), sm), "점수에 1000을 더하면 결과가 같아야 합니다. 행마다 최댓값을 빼세요"
big = np.array([[0.0, 1000.0, -1000.0], [5.0, 5.0, 5.0]])
assert np.allclose(softmax(big), [[0, 1, 0], [1 / 3, 1 / 3, 1 / 3]]), "행마다 따로 최댓값을 빼야 합니다(전체 최댓값 하나가 아니라)"
rng1 = np.random.default_rng(0)
Qa, Ka, Va = rng1.normal(size=(4, 3)), rng1.normal(size=(6, 3)), rng1.normal(size=(6, 5))
before = [m.copy() for m in (Qa, Ka, Va)]
r1 = attention(Qa, Ka, Va)
assert r1 is not None and len(r1) == 2, "attention: (출력, 가중치) 두 개를 return 하세요"
out1, A1 = r1
assert all(np.array_equal(m, b) for m, b in zip((Qa, Ka, Va), before)), "입력 배열이 바뀌었습니다"
assert out1.shape == (4, 5) and A1.shape == (4, 6), f"shape이 {out1.shape}, {A1.shape}입니다. 출력 (L, d_v) = (4, 5), 가중치 (L, S) = (4, 6)"
assert np.allclose(A1.sum(axis=-1), 1), "가중치의 행 합이 1이 아닙니다"
assert np.allclose(A1, softmax(Qa @ Ka.T / np.sqrt(3))), "점수를 √d(d = 질의 길이 3)로 나눴는지 확인하세요"
for d in (4, 8):
    X1 = torch.randn(1, 5, d, generator=torch.Generator().manual_seed(d))
    with torch.no_grad():
        ref_out, ref_w = identity_mha(d)(X1, X1, X1)
    mine_out, mine_w = attention(X1[0].numpy(), X1[0].numpy(), X1[0].numpy())
    assert np.allclose(mine_out, ref_out[0].numpy(), atol=1e-6), f"d = {d}: nn.MultiheadAttention(단위행렬 설정)의 출력과 다릅니다"
    assert np.allclose(mine_w, ref_w[0].numpy(), atol=1e-6), f"d = {d}: nn.MultiheadAttention의 가중치와 다릅니다"
print("출력", out1.shape, "/ 가중치", A1.shape, "/ 행 합", A1.sum(axis=-1).round(6))
print("통과")
"""),
("sol", """
점수 행렬 `S[i, j]`는 질의 i와 키 j의 내적이고, 소프트맥스는 행(키 축)마다 적용한다. 출력은 질의 수만큼의 행과 값 길이만큼의 열을 갖는다. 행마다 자기 최댓값을 빼면 같은 값을 뺀 것이라 결과는 그대로이고 `exp`가 넘치지 않는다. 전체 최댓값 하나만 빼면 점수가 작은 행이 모두 0으로 밀려 `0/0 = nan`이 될 수 있다(점검의 `[5, 5, 5]` 행은 `big` 전체 최댓값 1000을 빼면 `exp(-995)`가 0이 된다). `nn.MultiheadAttention`은 질의·키·값을 각각 선형 층으로 만들고 출력 투영을 거치므로, 그 가중치를 단위행렬로 두면 이 함수와 같아진다.
"""),

("md", """
## 문제 2. 점수의 크기와 √d (코드)

`score_stats(d, rng, n=10_000, n_keys=10)`를 쓰세요. 원고 14-4절의 측정을 함수 하나로 만듭니다.

- 먼저 질의 `q = rng.normal(size=(n, d))`, **그다음** 질의마다 새로 뽑은 키 `k = rng.normal(size=(n, n_keys, d))`를 뽑습니다(이 순서를 지킵니다).
- 질의와 자기 키의 내적 `s (n, n_keys)`를 브로드캐스팅으로 구합니다(`q[:, None, :] * k`를 마지막 축으로 더함).
- `(s의 표준편차, s / √d의 표준편차, s의 소프트맥스 최대 가중치 평균, s / √d의 소프트맥스 최대 가중치 평균)` 네 개를 파이썬 `float`로 돌려줍니다. 소프트맥스는 문제 1의 `softmax`를 씁니다.

점검 셀은 d = 4, 16, 64, 256에서 표준편차 / √d가 0.9~1.1인지, 나눈 뒤 표준편차가 0.9~1.1인지, 나누기 전 최대 가중치가 d에 따라 커지는지, 같은 시드로 같은 순서를 지킨 계산과 같은지 봅니다.

<details><summary>힌트</summary>

`s = (q[:, None, :] * k).sum(axis=-1)`, `t = s / np.sqrt(d)`, `softmax(s).max(axis=-1).mean()`.
</details>
"""),
("todo", """
def score_stats(d, rng, n=10_000, n_keys=10):
    pass   # 작성
""", """
def score_stats(d, rng, n=10_000, n_keys=10):
    q = rng.normal(size=(n, d))                          # queries first
    k = rng.normal(size=(n, n_keys, d))                  # then fresh keys for every query
    s = (q[:, None, :] * k).sum(axis=-1)                 # (n, n_keys) dot products by broadcasting
    t = s / np.sqrt(d)
    return (float(s.std()), float(t.std()),
            float(softmax(s).max(axis=-1).mean()), float(softmax(t).max(axis=-1).mean()))
"""),
("run", """
r2 = score_stats(4, np.random.default_rng(0), n=500)
assert r2 is not None and len(r2) == 4, "score_stats: 네 값을 return 하세요"
rows2 = {}
for d in [4, 16, 64, 256]:
    rows2[d] = score_stats(d, np.random.default_rng(0))
    assert all(isinstance(v, float) for v in rows2[d]), "파이썬 float로 돌려주세요(float(…))"
    raw, scaled, w_raw, w_scaled = rows2[d]
    print(f"d={d:3d} | 점수 표준편차 {raw:5.2f} (÷√d = {raw / math.sqrt(d):.2f}), 최대 가중치 {w_raw:.3f} | 나눈 뒤 {scaled:.2f}, {w_scaled:.3f}")
    assert 0.9 < raw / math.sqrt(d) < 1.1, f"d = {d}: 점수 표준편차가 √d 근처가 아닙니다. 내적을 마지막 축으로 더했는지 확인하세요"
    assert 0.9 < scaled < 1.1, f"d = {d}: √d로 나눈 뒤 표준편차가 1 근처가 아닙니다"
    rng_ref = np.random.default_rng(0)
    q_ref = rng_ref.normal(size=(10_000, d)); k_ref = rng_ref.normal(size=(10_000, 10, d))
    s_ref = (q_ref[:, None, :] * k_ref).sum(axis=-1)
    assert np.isclose(raw, s_ref.std()) and np.isclose(w_raw, softmax(s_ref).max(axis=-1).mean()), "질의를 먼저, 키를 그다음에 뽑았는지 확인하세요"
w = [rows2[d][2] for d in [4, 16, 64, 256]]
assert all(a < b for a, b in zip(w, w[1:])), "나누기 전 최대 가중치는 d가 커질수록 커져야 합니다"
assert all(0.25 < rows2[d][3] < 0.4 for d in rows2), "나눈 뒤 최대 가중치는 d와 무관하게 0.3 근처여야 합니다"
print("통과")
"""),
("sol", """
성분이 평균 0, 분산 1로 독립이면 곱 하나의 분산이 1이고 d개를 더한 내적의 분산은 d, 표준편차는 √d다. 점수가 커지면 소프트맥스가 가장 큰 점수 하나에 거의 모든 비율을 준다(나누기 전 최대 가중치가 d = 4의 약 0.49에서 d = 256의 약 0.93으로). 그러면 점수를 조금 바꿔도 가중치가 거의 변하지 않아 기울기가 작아진다(포화). √d로 나누면 표준편차가 d와 무관하게 1이 되고 최대 가중치도 약 0.31로 고르다. 이 노트북은 d마다 시드 0의 새 생성기를 써서, 생성기 하나를 이어 쓴 원고 14-4절과 d = 4 밖의 숫자가 조금 다르다. 방향은 같다.
"""),

("md", """
## 문제 3. 패딩 마스크 (코드)

두 함수를 쓰세요.

1. `masked_attention(Q, K, V, hide=None)`: 문제 1의 `attention`에 가릴 곳을 더한 판입니다. `hide`는 점수 `(L, S)`에 브로드캐스팅되는 불리언 배열이고 **True인 칸(그 키를 보면 안 됨)의 점수를 `-inf`로** 바꾼 뒤 소프트맥스합니다. `hide`가 `None`이면 문제 1과 같습니다. `(출력, 가중치)`를 돌려줍니다.
2. `padding_mask(ids)`: 정수 ID 텐서 `ids`(B, L)(패딩 ID 0)를 받아 `nn.MultiheadAttention`의 `key_padding_mask`로 넘길 불리언 텐서를 돌려줍니다. MHA에서는 **True가 "이 키를 무시"**입니다. 13장의 유효 위치 표시(`ids != 0`, True = 실제 단어)와 방향이 반대입니다.

점검 셀은 패딩 열의 가중치가 정확히 0인지, 행 합이 1인지, 같은 단위행렬 설정의 MHA에 `key_padding_mask=padding_mask(ids)`를 준 결과와 문장마다 `allclose(atol=1e-6)`인지, 모든 키를 가린 행의 가중치가 `nan`인지 봅니다.

<details><summary>힌트</summary>

1. 점수 `S`를 만든 뒤 `if hide is not None: S = np.where(hide, -np.inf, S)`, 그다음 `softmax(S)`.
2. `return ids == 0`.
</details>
"""),
("todo", """
def masked_attention(Q, K, V, hide=None):
    pass   # 작성

def padding_mask(ids):
    pass   # 작성
""", """
def masked_attention(Q, K, V, hide=None):
    S = Q @ K.T / np.sqrt(Q.shape[-1])
    if hide is not None:
        S = np.where(hide, -np.inf, S)                  # hidden keys -> exp(-inf) = 0
    A = softmax(S)
    return A @ V, A

def padding_mask(ids):
    return ids == 0                                     # MHA: True = ignore this key
"""),
("run", """
ids3 = torch.tensor([[3, 5, 2, 0, 0],
                     [4, 1, 6, 2, 7],
                     [5, 2, 0, 0, 0]])                  # 13-6의 패딩 배치 (B, L) = (3, 5)
kpm = padding_mask(ids3)
assert kpm is not None, "padding_mask: 결과를 return 하세요"
assert kpm.dtype == torch.bool and tuple(kpm.shape) == (3, 5), f"(B, L) 불리언 텐서여야 합니다(지금 {kpm.dtype} {tuple(kpm.shape)})"
assert kpm.tolist()[0] == [False, False, False, True, True], "MHA의 key_padding_mask는 True = 패딩(무시)입니다. ids != 0과 반대 방향"
X3 = torch.randn(3, 5, 4, generator=torch.Generator().manual_seed(1))
with torch.no_grad():
    ref3, w3 = identity_mha(4)(X3, X3, X3, key_padding_mask=kpm)
for b in range(3):
    x = X3[b].numpy()
    x_before = x.copy()
    r3 = masked_attention(x, x, x, hide=kpm[b].numpy())
    assert r3 is not None and len(r3) == 2, "masked_attention: (출력, 가중치) 두 개를 return 하세요"
    out3, A3 = r3
    assert np.array_equal(x, x_before), "입력 배열이 바뀌었습니다"
    assert (A3[:, kpm[b].numpy()] == 0).all(), f"문장 {b}: 패딩 열의 가중치가 정확히 0이어야 합니다"
    assert np.allclose(A3.sum(axis=-1), 1), f"문장 {b}: 행 합이 1이 아닙니다"
    assert np.allclose(out3, ref3[b].numpy(), atol=1e-6) and np.allclose(A3, w3[b].numpy(), atol=1e-6), f"문장 {b}: MHA(key_padding_mask)와 다릅니다"
xa = X3[0].numpy()
assert np.allclose(masked_attention(xa, xa, xa)[1], attention(xa, xa, xa)[1]), "hide=None이면 문제 1과 같아야 합니다"
with np.errstate(invalid="ignore"):
    _, A_empty = masked_attention(xa, xa, xa, hide=np.ones(5, dtype=bool))   # every key hidden (length-0 sentence)
assert np.isnan(A_empty).all(), "모든 키를 가리면 0/0이라 가중치가 nan이어야 합니다(점수를 -inf로 바꿨는지 확인)"
with torch.no_grad():
    _, w_wrong = identity_mha(4)(X3, X3, X3, key_padding_mask=ids3 != 0)
print("패딩 마스크", kpm.tolist()[0], "/ 문장 0 가중치 행 0", np.round(masked_attention(xa, xa, xa, hide=kpm[0].numpy())[1][0], 3))
print("반대 방향(ids != 0)을 넣으면 문장 0의 실제 단어 가중치 최댓값:", w_wrong[0, :, :3].abs().max().item())
print("통과")
"""),
("sol", """
가릴 칸의 점수를 −∞로 바꾸면 `exp(-inf) = 0`이라 그 키의 가중치가 정확히 0이 되고, 남은 키끼리 합 1을 나눠 가진다. 패딩 **질의** 행(위치 3·4)은 가리지 않았으므로 출력이 계산된다. 그래서 문장 요약은 유효 위치만 평균한다(문제 9). 모든 키를 가리면 `0/0 = nan`이다. PyTorch 층은 경로에 따라 학습 중에는 0이나 유한값으로 숨기도 하므로(원고 14-7절) 길이 0 문장은 데이터 단계에서 미리 뺀다. 마지막 줄처럼 13장의 `ids != 0`을 그대로 넣으면 오류 없이 실제 단어를 가리고 패딩만 본다(가중치 0.0).
"""),

("md", """
## 문제 4. 인과 마스크 (코드)

`causal_mask(L)`을 쓰세요. 질의 i가 키 j를 볼 수 없는 칸, 곧 **대각선 위(j > i)만 True**인 `(L, L)` NumPy 불리언 배열을 돌려줍니다(True = 가림).

점검 셀은 칸 수가 L(L − 1)/2인지, 문제 3의 `masked_attention`에 넣었을 때 **마지막 위치의 입력만 바꿔도 앞 위치 출력이 그대로**인지, 같은 마스크를 `nn.MultiheadAttention`의 `attn_mask`(True = 보지 못하게 막음)로 준 결과와 같은지 봅니다.

<details><summary>힌트</summary>

`np.triu(np.ones((L, L), dtype=bool), k=1)`. `k=1`이면 대각선은 빼고 그 위만 남는다.
</details>
"""),
("todo", """
def causal_mask(L):
    pass   # 작성
""", """
def causal_mask(L):
    return np.triu(np.ones((L, L), dtype=bool), k=1)    # True above the diagonal = future keys
"""),
("run", """
cm = causal_mask(4)
assert cm is not None, "causal_mask: 결과를 return 하세요"
cm = np.asarray(cm)
assert cm.dtype == bool and cm.shape == (4, 4), f"(L, L) 불리언 배열이어야 합니다(지금 {cm.dtype} {cm.shape})"
assert cm.tolist()[0] == [False, True, True, True] and not cm.diagonal().any(), "대각선 위만 True입니다(자기 자신은 본다)"
for L in [1, 2, 5, 9]:
    assert int(np.asarray(causal_mask(L)).sum()) == L * (L - 1) // 2, f"L = {L}: 가리는 칸 수는 L(L-1)/2"
X4 = np.random.default_rng(2).normal(size=(5, 4))
X4b = X4.copy(); X4b[-1] += 1.0                         # change the last input only
out_c, A_c = masked_attention(X4, X4, X4, hide=causal_mask(5))
out_cb, _ = masked_attention(X4b, X4b, X4b, hide=causal_mask(5))
out_n, _ = masked_attention(X4, X4, X4)
out_nb, _ = masked_attention(X4b, X4b, X4b)
assert np.allclose(out_c[:-1], out_cb[:-1]) and not np.allclose(out_c[-1], out_cb[-1]), "인과 마스크가 있으면 앞 위치 출력은 그대로, 마지막 위치만 바뀌어야 합니다"
assert not np.allclose(out_n[:-1], out_nb[:-1]), "마스크가 없으면 앞 위치 출력도 바뀌어야 합니다"
assert np.allclose(A_c[0], [1, 0, 0, 0, 0]), "위치 0은 자기 자신만 봅니다"
Xt4 = torch.tensor(X4, dtype=torch.float32)[None]
with torch.no_grad():
    ref4, _ = identity_mha(4)(Xt4, Xt4, Xt4, attn_mask=torch.from_numpy(causal_mask(5)))
assert np.allclose(out_c, ref4[0].numpy(), atol=1e-6), "MHA의 attn_mask(True = 막음)로 준 결과와 다릅니다"
assert torch.equal(torch.zeros(5, 5).masked_fill(torch.from_numpy(causal_mask(5)), float("-inf")),
                   nn.Transformer.generate_square_subsequent_mask(5)), "PyTorch의 실수 인과 마스크와 칸이 다릅니다"
print(cm.astype(int))
print("앞 4위치 그대로:", np.allclose(out_c[:-1], out_cb[:-1]), "/ 마스크 없음이면:", np.allclose(out_n[:-1], out_nb[:-1]))
print("통과")
"""),
("sol", """
행 i의 True 칸이 위치 i보다 뒤의 키다. 위치 0은 자기 자신만, 마지막 위치는 모든 위치를 본다. 미래 입력을 바꿔도 앞 위치 출력이 그대로라는 검산이 "미래를 보지 않는다"의 결정적 확인이다. PyTorch에서는 같은 배열을 `attn_mask`에 불리언으로 주거나, 막을 칸을 −∞로 채운 실수 마스크(`nn.Transformer.generate_square_subsequent_mask`)로 준다. `is_causal=True`만 주는 방법은 쓰지 않는다(학습 중에는 오류, 평가의 빠른 경로에서는 조용히 무시된다. 원고 14-7절).
"""),

("md", """
## 문제 5. 다중 헤드 어텐션을 `nn.MultiheadAttention`과 맞추기 (코드 + 예측)

1. `split_heads(M, h)`: `(B, L, E)`를 헤드 h개로 나눠 `(B, h, L, d)`(d = E / h)로 만듭니다. **`reshape(B, L, h, d)` 다음에** 축 순서를 바꿉니다(`reshape(B, h, L, d)`로 바로 자르면 값이 섞입니다).
2. `mha_numpy(X, layer, hide=None)`: `nn.MultiheadAttention(batch_first=True)` 층 `layer`의 가중치로 같은 계산을 NumPy로 합니다. `in_proj_weight`·`in_proj_bias`를 `chunk(3)`으로 질의·키·값 순서로 나누고 `X @ W.T + b`, 헤드 나누기, 점수 `/ √d`, `hide`(True = 가림, `(B, h, L, S)`에 브로드캐스팅)를 `-inf`로, 소프트맥스, 가중합, 헤드 잇기 `(B, L, E)`, `out_proj`. `(출력 (B, L, E), 헤드별 가중치 (B, h, L, S))`를 돌려줍니다.
3. `mha_params(E)`: `nn.MultiheadAttention(E, h)`의 매개변수 수를 정수로 돌려줍니다(헤드 수 h와 무관).
4. `nn.MultiheadAttention(8, 2, batch_first=True)`에 `(3, 5, 8)`을 넣고 `average_attn_weights=False`로 받은 가중치의 shape을 튜플로 `q5`에 적으세요.

<details><summary>힌트</summary>

1. `B, L, E = M.shape`, `return M.reshape(B, L, h, E // h).transpose(0, 2, 1, 3)`. NumPy `transpose`는 **새 축의 순서 전체**를 받는다(torch의 `transpose(1, 2)`는 두 축만 맞바꾼다).
2. `Wq, Wk, Wv = [w.detach().numpy() for w in layer.in_proj_weight.chunk(3)]`, 점수 `Q @ K.transpose(0, 1, 3, 2)`, 잇기 `(A @ V).transpose(0, 2, 1, 3).reshape(B, L, E)`, 헤드 수는 `layer.num_heads`.
3. 질의·키·값·출력 투영이 각각 `(E, E)` 가중치와 `(E,)` 절편이다.
</details>
"""),
("todo", """
def split_heads(M, h):
    pass   # 작성

def mha_numpy(X, layer, hide=None):
    pass   # 작성

def mha_params(E):
    pass   # 작성

q5 = None
""", """
def split_heads(M, h):
    B, L, E = M.shape
    return M.reshape(B, L, h, E // h).transpose(0, 2, 1, 3)   # cut each position, then move the head axis

def mha_numpy(X, layer, hide=None):
    B, L, E = X.shape
    h = layer.num_heads
    Wq, Wk, Wv = [w.detach().numpy() for w in layer.in_proj_weight.chunk(3)]   # q, k, v order, each (E, E)
    bq, bk, bv = [b.detach().numpy() for b in layer.in_proj_bias.chunk(3)]
    Q = split_heads(X @ Wq.T + bq, h)                   # (out, in) weights -> .T
    K = split_heads(X @ Wk.T + bk, h)
    V = split_heads(X @ Wv.T + bv, h)
    S = Q @ K.transpose(0, 1, 3, 2) / np.sqrt(E // h)   # (B, h, L, L)
    if hide is not None:
        S = np.where(hide, -np.inf, S)
    A = softmax(S)
    heads = (A @ V).transpose(0, 2, 1, 3).reshape(B, L, E)   # concatenate heads
    Wo, bo = layer.out_proj.weight.detach().numpy(), layer.out_proj.bias.detach().numpy()
    return heads @ Wo.T + bo, A

def mha_params(E):
    return 4 * E * E + 4 * E                            # in_proj (3E, E) + (3E,), out_proj (E, E) + (E,)

q5 = (3, 2, 5, 5)                                       # (B, h, L, S)
"""),
("run", """
Mn = np.arange(12).reshape(1, 3, 4)
sh = split_heads(Mn, 2)
assert sh is not None, "split_heads: 결과를 return 하세요"
assert sh.shape == (1, 2, 3, 2), f"shape이 {sh.shape}입니다. (B, h, L, d)"
assert sh[0, 0].tolist() == [[0, 1], [4, 5], [8, 9]], f"헤드 0이 {sh[0, 0].tolist()}입니다. 위치마다 앞 d칸이 헤드 0입니다(reshape(B, L, h, d) 다음 축 순서 바꾸기)"
torch.manual_seed(0)
mha5 = nn.MultiheadAttention(8, 2, batch_first=True).eval()
with torch.no_grad():
    mha5.in_proj_bias.normal_(); mha5.out_proj.bias.normal_()   # nonzero biases so that forgetting them shows up
pad5 = torch.tensor([[False, False, False, True, True], [False] * 5, [False, False, True, True, True]])
causal5 = torch.triu(torch.ones(5, 5, dtype=torch.bool), diagonal=1)
for shape, kw, hide in [((3, 5, 8), {}, None),
                        ((3, 5, 8), {"key_padding_mask": pad5}, pad5.numpy()[:, None, None, :]),
                        ((3, 5, 8), {"attn_mask": causal5}, causal5.numpy()),
                        ((5, 5, 8), {}, None)]:                # B = L: catches mixing the batch and length axes
    X5 = torch.randn(*shape, generator=torch.Generator().manual_seed(1))
    X5_np = X5.numpy().copy()
    with torch.no_grad():
        ref_out, ref_w = mha5(X5, X5, X5, average_attn_weights=False, **kw)
    r5 = mha_numpy(X5.numpy(), mha5, hide=hide)
    assert r5 is not None and len(r5) == 2, "mha_numpy: (출력, 헤드별 가중치) 두 개를 return 하세요"
    o5, a5 = r5
    assert np.array_equal(X5.numpy(), X5_np), "입력 배열이 바뀌었습니다"
    assert a5.shape == tuple(ref_w.shape), f"가중치 shape {a5.shape} ≠ {tuple(ref_w.shape)}. (B, h, L, S)"
    assert np.allclose(a5, ref_w.numpy(), atol=1e-6), f"{shape} {list(kw)}: 헤드별 가중치가 MHA와 다릅니다(chunk 순서 q·k·v, √d의 d = E/h)"
    assert np.allclose(o5, ref_out.numpy(), atol=1e-6), f"{shape} {list(kw)}: 출력이 MHA와 다릅니다(헤드 잇기, out_proj의 .T와 절편)"
for E_, h_ in [(8, 1), (8, 8), (12, 3), (64, 4)]:
    want = sum(p.numel() for p in nn.MultiheadAttention(E_, h_).parameters())
    assert mha_params(E_) == want, f"nn.MultiheadAttention({E_}, {h_})의 매개변수 수 {want} ≠ {mha_params(E_)}"
print("헤드 0:", sh[0, 0].tolist(), "/ MHA(8, 2) 매개변수", mha_params(8), "/ MHA(12, 3)", mha_params(12))
assert q5 is not None, "q5: 답을 적으세요"
""" + f"""check("q5", tuple(q5), "{H((3, 2, 5, 5))}")
"""),
("sol", """
1. `(B, L, E)`의 위치마다 길이 E인 벡터를 앞에서부터 d칸씩 자른 것이 헤드 0, 1, …이다. `reshape(B, L, h, d)`가 그 자르기이고, 헤드마다 따로 계산하려고 헤드 축을 앞으로 옮긴다. `reshape(B, h, L, d)`로 바로 자르면 shape은 맞지만 위치와 헤드가 섞인다(점검의 `[[0, 1], [4, 5], [8, 9]]`).
2. `in_proj_weight (3E, E)`는 W_Q·W_K·W_V를 세로로 이어 붙인 것이고 PyTorch 가중치는 `(출력, 입력)` 방향이라 `.T`를 곱한다. 점수는 헤드 길이 d = E/h의 제곱근으로 나눈다. 점검에는 B = L인 입력 `(5, 5, 8)`을 넣어, 배치 축과 길이 축을 바꿔 써도 shape만으로는 드러나지 않는 실수를 값으로 잡았다.
3. 4E² + 4E. 헤드는 같은 행렬을 잘라 나눠 쓸 뿐이라 h가 식에 없다(E = 8이면 288).
4. `average_attn_weights=False`면 헤드별 `(B, h, L, S) = (3, 2, 5, 5)`, 기본값이면 헤드 평균 `(3, 5, 5)`다.
"""),

("md", """
## 문제 6. 사인·코사인 위치 인코딩 (코드)

`sinusoid_pe(max_len, d)`를 torch로 쓰세요(d는 짝수). 위치 번호 pos는 **0부터**, 열 번호의 절반 k에 대해 짝수 열 `2k`는 `sin(pos / 10000^(2k/d))`, 홀수 열 `2k+1`은 `cos(pos / 10000^(2k/d))`인 `(max_len, d)` float32 텐서를 돌려줍니다.

점검 셀은 shape, 위치 0이 `[0, 1, 0, 1, …]`인지, 값이 −1~1인지, 원고 14-8절의 위치 1 값과 같은지 본 뒤, 위치 정보 없는 `nn.MultiheadAttention`은 순서만 바꾼 두 문장("철수 가 영희 를 도왔다", "영희 가 철수 를 도왔다")에 같은 평균 요약을 내고, 위치 인코딩을 더하면 달라지는지 확인합니다.

<details><summary>힌트</summary>

`pos = torch.arange(max_len)[:, None].float()`, `two_k = torch.arange(0, d, 2).float()`, `angle = pos / 10000 ** (two_k / d)`, `pe = torch.zeros(max_len, d)`, `pe[:, 0::2] = torch.sin(angle)`, `pe[:, 1::2] = torch.cos(angle)`.
</details>
"""),
("todo", """
def sinusoid_pe(max_len, d):
    pass   # 작성
""", """
def sinusoid_pe(max_len, d):
    pos = torch.arange(max_len)[:, None].float()        # positions from 0, (max_len, 1)
    two_k = torch.arange(0, d, 2).float()               # even column numbers 0, 2, 4, ...
    angle = pos / 10000 ** (two_k / d)                  # (max_len, d/2)
    pe = torch.zeros(max_len, d)
    pe[:, 0::2] = torch.sin(angle)
    pe[:, 1::2] = torch.cos(angle)
    return pe
"""),
("run", """
pe6 = sinusoid_pe(64, 8)
assert pe6 is not None, "sinusoid_pe: 결과를 return 하세요"
assert tuple(pe6.shape) == (64, 8) and pe6.dtype == torch.float32, f"(max_len, d) float32여야 합니다(지금 {tuple(pe6.shape)} {pe6.dtype})"
assert pe6[0].tolist() == [0.0, 1.0] * 4, f"위치 0은 [0, 1, 0, 1, …]입니다(지금 {pe6[0].tolist()}). 위치 번호는 0부터"
assert np.allclose(pe6[1].numpy(), [0.841, 0.54, 0.1, 0.995, 0.01, 1.0, 0.001, 1.0], atol=1e-3), f"원고 14-8절의 위치 1과 다릅니다: {np.round(pe6[1].numpy(), 3).tolist()}"
assert pe6.min() >= -1 and pe6.max() <= 1, "값은 -1~1이어야 합니다"
pe16 = sinusoid_pe(64, 16)
assert np.isclose(pe16[37, 6].item(), math.sin(37 / 10000 ** (6 / 16)), atol=1e-6) and np.isclose(pe16[37, 7].item(), math.cos(37 / 10000 ** (6 / 16)), atol=1e-6), "짝수 열 sin, 홀수 열 cos, 지수는 2k/d입니다"
assert tuple(sinusoid_pe(1, 4).shape) == (1, 4), "max_len = 1도 됩니다"
# order check (14-8): ids for 철수=1, 가=2, 영희=3, 를=4, 도왔다=5
torch.manual_seed(0)
emb6 = nn.Embedding(6, 8, padding_idx=0)
mha6 = nn.MultiheadAttention(8, 2, batch_first=True).eval()
a6, b6 = torch.tensor([[1, 2, 3, 4, 5]]), torch.tensor([[3, 2, 1, 4, 5]])
with torch.no_grad():
    ea, eb = emb6(a6), emb6(b6)
    same_no_pos = torch.allclose(mha6(ea, ea, ea)[0].mean(1), mha6(eb, eb, eb)[0].mean(1), atol=1e-6)
    pa, pb = ea + pe6[:5], eb + pe6[:5]
    same_pos = torch.allclose(mha6(pa, pa, pa)[0].mean(1), mha6(pb, pb, pb)[0].mean(1), atol=1e-6)
assert same_no_pos and not same_pos, "위치 정보가 없으면 요약이 같고(True), 위치 인코딩을 더하면 달라져야(False) 합니다"
print("위치 1:", [round(v, 3) for v in pe6[1].tolist()])
print("요약이 같은가: 위치 정보 없음", same_no_pos, "/ 위치 인코딩을 더함", same_pos)
print("통과")
"""),
("sol", """
어텐션의 점수는 질의와 키의 내용으로만 정해지므로, 위치 정보가 없으면 입력 순서를 섞어도 출력이 같은 순서로 섞일 뿐이고 위치 평균은 같다(순열 등변). 그래서 "철수 가 영희 를 도왔다"와 "영희 가 철수 를 도왔다"의 요약이 같다. 위치마다 정해진 벡터를 더하면 같은 단어라도 자리에 따라 다른 입력이 되어 요약이 달라진다. 앞쪽 열은 위치에 따라 빠르게, 뒤쪽 열은 느리게 변하고 값은 늘 −1~1이다. 모델 안에서는 학습하지 않는 값이므로 `register_buffer`로 둔다(문제 9).
"""),

("md", """
## 문제 7. 레이어 정규화 (코드)

두 함수를 쓰세요.

1. `layer_norm(x, w, b, eps=1e-5)`: NumPy 배열 `x`(…, E)의 **마지막 축(특성)**으로 평균과 분산(E로 나눔)을 구해 `(x − 평균) / √(분산 + eps)`로 표준화한 뒤 `w`를 곱하고 `b`를 더합니다.
2. `bn_on_features(bn, x)`: `nn.BatchNorm1d(E)` 층 `bn`과 텐서 `x`(B, L, E)를 받아 **특성 축 E마다** 배치 정규화한 `(B, L, E)`를 돌려줍니다. `BatchNorm1d`는 채널(특성) 축이 1번 축인 `(N, C, L)`을 받으므로 축을 바꿔 넣고 되돌립니다.

점검 셀은 `nn.LayerNorm`(γ·β에 1·0이 아닌 값)과 `allclose(atol=1e-6)`인지, `[1, 2, 3, 6]`이 `[-1.069, -0.535, 0.0, 1.604]`가 되는지, 값이 모두 같은 행(분산 0)에서도 유한한지, 그리고 다른 표본만 바꿨을 때 레이어 정규화의 표본 0 결과는 그대로(True)이고 배치 정규화는 달라지는지(False) 봅니다.

<details><summary>힌트</summary>

1. `mu = x.mean(axis=-1, keepdims=True)`, `var = ((x - mu) ** 2).mean(axis=-1, keepdims=True)`, `return (x - mu) / np.sqrt(var + eps) * w + b`.
2. `return bn(x.transpose(1, 2)).transpose(1, 2)`(torch의 `transpose`는 두 축 맞바꾸기).
</details>
"""),
("todo", """
def layer_norm(x, w, b, eps=1e-5):
    pass   # 작성

def bn_on_features(bn, x):
    pass   # 작성
""", """
def layer_norm(x, w, b, eps=1e-5):
    mu = x.mean(axis=-1, keepdims=True)                 # mean over the E features of one position
    var = ((x - mu) ** 2).mean(axis=-1, keepdims=True)  # biased variance (divide by E)
    return (x - mu) / np.sqrt(var + eps) * w + b

def bn_on_features(bn, x):
    return bn(x.transpose(1, 2)).transpose(1, 2)        # (B, L, E) -> (B, E, L) -> back
"""),
("run", """
r7 = layer_norm(np.array([[1.0, 2.0, 3.0, 6.0]]), np.ones(4), np.zeros(4))
assert r7 is not None, "layer_norm: 결과를 return 하세요"
assert np.allclose(r7, [[-1.069, -0.535, 0.0, 1.604]], atol=1e-3), f"[1, 2, 3, 6]의 결과가 {np.round(r7, 3).tolist()}입니다. 분산은 E로 나눕니다"
ln8 = nn.LayerNorm(8)
with torch.no_grad():
    ln8.weight.copy_(torch.randn(8, generator=torch.Generator().manual_seed(3)))
    ln8.bias.copy_(torch.randn(8, generator=torch.Generator().manual_seed(4)))
xr = torch.randn(3, 5, 8, generator=torch.Generator().manual_seed(5))
xr_np = xr.numpy().copy()
with torch.no_grad():
    ref7 = ln8(xr)
mine7 = layer_norm(xr.numpy(), ln8.weight.detach().numpy(), ln8.bias.detach().numpy())
assert np.array_equal(xr.numpy(), xr_np), "입력 배열이 바뀌었습니다"
assert np.allclose(mine7, ref7.numpy(), atol=1e-6), "nn.LayerNorm과 다릅니다. 마지막 축으로 평균·분산을 구하고 w를 곱한 뒤 b를 더합니다"
flat = layer_norm(np.full((2, 4), 3.0), np.ones(4), np.arange(4.0))
assert np.isfinite(flat).all() and np.allclose(flat, np.arange(4.0)), "값이 모두 같은 행(분산 0)에서는 eps 덕분에 결과가 b여야 합니다"
bn7 = nn.BatchNorm1d(8)
y_bn = bn_on_features(bn7, xr)
assert y_bn is not None, "bn_on_features: 결과를 return 하세요"
assert tuple(y_bn.shape) == (3, 5, 8), f"shape이 {tuple(y_bn.shape)}입니다. (B, L, E)로 되돌립니다"
assert np.allclose(y_bn.detach().numpy().mean(axis=(0, 1)), 0, atol=1e-6), "특성(E)마다 B·L개 값의 평균이 0이어야 합니다. 특성 축을 1번으로 옮겨 넣었는지 확인하세요"
x_other = xr.clone(); x_other[1:] = 5.0                 # change the other samples only
ln_t, bn_t = nn.LayerNorm(8), nn.BatchNorm1d(8)
with torch.no_grad():
    ln_same = torch.allclose(ln_t(xr)[0], ln_t(x_other)[0])
    bn_same = torch.allclose(bn_on_features(bn_t, xr)[0], bn_on_features(bn_t, x_other)[0])
assert ln_same and not bn_same, "레이어 정규화는 다른 표본과 무관(True), 배치 정규화(훈련 모드)는 달라져야(False) 합니다"
print([round(v, 3) for v in r7[0].tolist()], "/ 다른 표본을 바꿔도 표본 0이 같은가: LN", ln_same, "/ BN", bn_same)
print("통과")
"""),
("sol", """
두 정규화는 같은 표준화 식을 쓰고, 평균 내는 축만 다르다. 레이어 정규화는 위치 하나의 특성 E개로, 배치 정규화는 특성 하나에 대해 배치의 모든 표본·모든 위치(B × L개)로 평균을 낸다. 그래서 `[1, 2, 3, 6]`의 결과가 11-9절 `BatchNorm1d(1)`의 훈련 출력과 숫자까지 같다(네 값이 표본 넷인지 특성 넷인지만 다르다). 레이어 정규화는 다른 표본의 영향을 받지 않고, 누적 통계가 없어 `train()`·`eval()` 출력이 같으며, 표본이 하나여도 계산된다. `BatchNorm1d`에 `(B, L, E)`를 그대로 넣으면 길이 L 축을 채널로 보므로 `transpose(1, 2)`로 특성 축을 옮긴다.
"""),

("md", """
## 문제 8. 인코더 블록 조립 (코드)

두 모델 클래스를 쓰세요.

1. `EncoderBlock(d, h, ff)`: post-norm 인코더 블록. `__init__`에서 `self.self_attn = nn.MultiheadAttention(d, h, batch_first=True)`, `self.linear1 = nn.Linear(d, ff)`, `self.linear2 = nn.Linear(ff, d)`, `self.norm1`, `self.norm2`(`nn.LayerNorm(d)`)를 **이 이름 그대로** 만듭니다. `forward(x, pad=None)`은 `x = norm1(x + 어텐션(x))`, `x = norm2(x + linear2(relu(linear1(x))))`이고, `pad`(B, L)(True = 패딩)를 어텐션의 `key_padding_mask`로 넘깁니다.
2. `Stack(n, d, h, ff)`: `EncoderBlock` n개를 **`nn.ModuleList`**로 `self.blocks`에 담고, `forward(x, pad=None)`에서 차례로 통과시킵니다.

점검 셀은 `nn.TransformerEncoderLayer(16, 2, 32, dropout=0.0, batch_first=True)`의 `state_dict`를 그대로 옮겨 넣고(이름이 같아야 한다) 평가 모드에서 패딩 마스크와 함께 `allclose(atol=1e-6)`인지, 매개변수 수(블록 하나 2,224개), `Stack`의 매개변수가 등록되었는지 봅니다.

<details><summary>힌트</summary>

1. `a = self.self_attn(x, x, x, key_padding_mask=pad, need_weights=False)[0]`, `x = self.norm1(x + a)`, `return self.norm2(x + self.linear2(torch.relu(self.linear1(x))))`.
2. `self.blocks = nn.ModuleList([EncoderBlock(d, h, ff) for _ in range(n)])`, `for block in self.blocks: x = block(x, pad)`.
</details>
"""),
("todo", """
class EncoderBlock(nn.Module):
    pass   # 작성

class Stack(nn.Module):
    pass   # 작성
""", """
class EncoderBlock(nn.Module):
    # post-norm: x = LN1(x + MHA(x)), x = LN2(x + FFN(x)); names match nn.TransformerEncoderLayer
    def __init__(self, d, h, ff):
        super().__init__()
        self.self_attn = nn.MultiheadAttention(d, h, batch_first=True)
        self.linear1 = nn.Linear(d, ff)
        self.linear2 = nn.Linear(ff, d)
        self.norm1 = nn.LayerNorm(d)
        self.norm2 = nn.LayerNorm(d)

    def forward(self, x, pad=None):
        a = self.self_attn(x, x, x, key_padding_mask=pad, need_weights=False)[0]
        x = self.norm1(x + a)                           # residual + layer normalization
        f = self.linear2(torch.relu(self.linear1(x)))   # feed-forward layer, the same MLP at every position
        return self.norm2(x + f)

class Stack(nn.Module):
    def __init__(self, n, d, h, ff):
        super().__init__()
        self.blocks = nn.ModuleList([EncoderBlock(d, h, ff) for _ in range(n)])   # registered, unlike a list

    def forward(self, x, pad=None):
        for block in self.blocks:
            x = block(x, pad)
        return x
"""),
("run", """
torch.manual_seed(0)
ref8 = nn.TransformerEncoderLayer(16, 2, 32, dropout=0.0, batch_first=True)
block8 = EncoderBlock(16, 2, 32)
assert sum(p.numel() for p in block8.parameters()) == 2224, f"매개변수 수가 {sum(p.numel() for p in block8.parameters())}입니다. 층을 self.이름에 저장했는지 확인하세요(2,224개)"
res8 = block8.load_state_dict(ref8.state_dict())
print(res8)
pad8 = torch.tensor([[False, False, False, True, True], [False] * 5, [False, False, True, True, True]])
x8 = torch.randn(3, 5, 16, generator=torch.Generator().manual_seed(7))
ref8.eval(); block8.eval()
with torch.no_grad():
    y_ref, y_me = ref8(x8, src_key_padding_mask=pad8), block8(x8, pad8)
    y_ref0, y_me0 = ref8(x8), block8(x8)
    y_sq_ref = ref8(torch.randn(5, 5, 16, generator=torch.Generator().manual_seed(8)))     # B = L
    y_sq_me = block8(torch.randn(5, 5, 16, generator=torch.Generator().manual_seed(8)))
assert y_me is not None and tuple(y_me.shape) == (3, 5, 16), "forward: (B, L, d)를 return 하세요"
assert torch.allclose(y_ref0, y_me0, atol=1e-6), "마스크 없이도 nn.TransformerEncoderLayer와 다릅니다. post-norm 순서: norm1(x + 어텐션), norm2(x + 피드포워드)"
assert torch.allclose(y_ref, y_me, atol=1e-6), "패딩 마스크를 주면 다릅니다. pad를 key_padding_mask로 넘겼는지 확인하세요"
assert torch.allclose(y_sq_ref, y_sq_me, atol=1e-6), "B = L인 입력에서 다릅니다. batch_first=True인지 확인하세요"
stack8 = Stack(2, 16, 2, 32)
names8 = [n for n, _ in stack8.named_parameters()]
assert len(names8) > 0 and sum(p.numel() for p in stack8.parameters()) == 2 * 2224, "Stack의 매개변수가 2 × 2,224개여야 합니다. 블록을 nn.ModuleList에 담으세요"
assert names8[0] == "blocks.0.self_attn.in_proj_weight", f"첫 매개변수 이름이 {names8[0]}입니다. self.blocks에 담으세요"
stack8.eval()
with torch.no_grad():
    want8 = stack8.blocks[1](stack8.blocks[0](x8, pad8), pad8)
    assert torch.allclose(stack8(x8, pad8), want8, atol=1e-6), "Stack.forward는 블록을 차례로 통과시키고 pad를 넘깁니다"
print("블록 매개변수", sum(p.numel() for p in block8.parameters()), "/ Stack(2)", sum(p.numel() for p in stack8.parameters()), "/", names8[0])
print("패딩 위치에도 값이 나온다:", bool(y_me[0, 3:].abs().sum() > 0))
print("통과")
"""),
("sol", """
층 이름을 `nn.TransformerEncoderLayer`와 같게 지으면 `load_state_dict`로 가중치를 그대로 옮겨 계산을 비교할 수 있다. 손계산과 맞출 때는 `dropout=0.0`(기본 0.1이면 훈련 모드에서 같은 입력에 매번 다른 출력)과 `eval()`을 쓴다. 매개변수는 어텐션 4d² + 4d = 1,088, 피드포워드 층 2df + f + d = 1,072, 레이어 정규화 두 개 4d = 64, 합 2,224개다. 블록을 파이썬 리스트에 담으면 매개변수가 0개로 등록되고, `nn.ModuleList`에 담으면 `blocks.0.…`처럼 등록된다. `forward`에서 블록마다 패딩 마스크를 넘겨야 하므로 `nn.Sequential` 대신 `ModuleList`를 쓴다. 패딩 위치의 출력도 계산되므로 문장 요약은 유효 위치만 평균한다(문제 9).
"""),

("md", """
## 문제 9. 기억 과제: 트랜스포머 (코드)

`TfClassifier(vocab_size, d, h, ff, n_out, use_pos=True, max_len=64)`를 쓰세요. 원고 14-12절의 모델입니다.

- `__init__`: `self.emb = nn.Embedding(vocab_size, d, padding_idx=0)`, `self.use_pos = use_pos`, 문제 6의 `sinusoid_pe(max_len, d)`를 **`register_buffer`**로 `"pe"`라는 이름에 등록, `self.blocks = nn.ModuleList([nn.TransformerEncoderLayer(d, h, ff, dropout=0.0, batch_first=True)])`, 출력 층 `self.out = nn.Linear(d, n_out)`.
- `forward(ids)`: `pad = ids == 0`(True = 패딩), 임베딩, `use_pos`면 `self.pe[:L]`을 더함, 블록마다 `block(x, src_key_padding_mask=pad)`, **유효 위치만 평균**(패딩 위치를 빼고 실제 길이로 나눔), `self.out`. 점수 `(B, n_out)`을 돌려줍니다.

점검 셀은 매개변수 수(2,570, 위치 인코딩은 버퍼라 세지 않음), `state_dict`에 `pe`가 있는지, 출력 shape, 패딩 칸을 더 붙여도 점수가 같은지, 배치로 넣은 결과와 한 문장씩 넣은 결과가 같은지(B = L인 입력) 본 뒤, 길이 `NB_T`의 첫 숫자 기억을 위치 정보 있음·없음 두 모델로 `NB_STEPS`스텝 학습해 손실이 유한한지, 첫 손실이 균등 예측 기준(log 10 ≈ 2.303) 부근인지, 위치 정보 있는 모델의 평가 정확도가 찍기 수준 0.1보다 높은지 봅니다. 학습은 CPU에서 수 초~수십 초 걸립니다.

<details><summary>힌트</summary>

`self.register_buffer("pe", sinusoid_pe(max_len, d))`. 유효 위치 평균: `valid = (~pad).float()[:, :, None]`, `(x * valid).sum(1) / valid.sum(1)`.
</details>
"""),
("todo", """
class TfClassifier(nn.Module):
    pass   # 작성
""", """
class TfClassifier(nn.Module):
    # Embedding (+ positional encoding) -> encoder block -> mean over real positions -> Linear
    def __init__(self, vocab_size, d, h, ff, n_out, use_pos=True, max_len=64):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, d, padding_idx=0)
        self.use_pos = use_pos
        self.register_buffer("pe", sinusoid_pe(max_len, d))      # not a parameter, but saved with the model
        self.blocks = nn.ModuleList([nn.TransformerEncoderLayer(d, h, ff, dropout=0.0, batch_first=True)])
        self.out = nn.Linear(d, n_out)

    def forward(self, ids):
        pad = ids == 0                                  # True = padding key (ignored)
        x = self.emb(ids)
        if self.use_pos:
            x = x + self.pe[:ids.shape[1]]
        for block in self.blocks:
            x = block(x, src_key_padding_mask=pad)
        valid = (~pad).float()[:, :, None]              # (B, L, 1): real 1, padding 0
        return self.out((x * valid).sum(1) / valid.sum(1))
"""),
("run", """
torch.manual_seed(0)
m9 = TfClassifier(11, 16, 2, 32, 10)
assert sum(p.numel() for p in m9.parameters()) == 2570, f"매개변수 수가 {sum(p.numel() for p in m9.parameters())}입니다. 임베딩 176 + 블록 2,224 + Linear 170 = 2,570(위치 인코딩은 버퍼)"
assert "pe" in m9.state_dict() and tuple(m9.pe.shape) == (64, 16), "위치 인코딩을 register_buffer로 'pe'에 등록하세요"
assert any(n.startswith("blocks.0.") for n, _ in m9.named_parameters()), "블록을 nn.ModuleList에 담아 self.blocks로 두세요"
m9.eval()
ids9 = torch.tensor([[3, 1, 4, 1, 5], [2, 7, 0, 0, 0], [9, 9, 9, 2, 0], [1, 0, 0, 0, 0], [6, 5, 4, 3, 2]])   # B = L = 5
longer9 = torch.cat([ids9, torch.zeros(5, 3, dtype=torch.int64)], dim=1)
with torch.no_grad():
    z9 = m9(ids9)
    assert z9 is not None and tuple(z9.shape) == (5, 10), "forward: (B, n_out) 점수를 return 하세요"
    assert torch.allclose(z9, m9(longer9), atol=1e-5), "패딩 칸을 더 붙이면 점수가 달라집니다. 패딩 마스크를 넘기고 유효 위치만 평균하세요"
    one_by_one = torch.cat([m9(ids9[i:i + 1, :int((ids9[i] != 0).sum())]) for i in range(5)])
    assert torch.allclose(z9, one_by_one, atol=1e-5), "배치로 넣은 결과와 한 문장씩(패딩 없이) 넣은 결과가 다릅니다. batch_first와 유효 위치 평균을 확인하세요"
    m9n = TfClassifier(11, 16, 2, 32, 10, use_pos=False).eval()
    perm9 = torch.tensor([4, 2, 0, 3, 1])
    assert torch.allclose(m9n(ids9[4:5]), m9n(ids9[4:5, perm9]), atol=1e-5), "use_pos=False면 순서를 섞어도 점수가 같아야 합니다"

def make_memory_data(n, T, gen):
    ids = torch.randint(1, 11, (n, T), generator=gen)   # digits 1-10, 0 is reserved for padding
    return ids, ids[:, 0] - 1                           # label: first digit - 1

def train_memory(make_model, T, seed, steps=NB_STEPS, n_train=20_000, batch=64):
    X, y = make_memory_data(n_train, T, torch.Generator().manual_seed(0))   # training data (seed 0)
    torch.manual_seed(seed)                                                 # model init
    model = make_model()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    g_shuffle = torch.Generator().manual_seed(seed)                         # batch order
    loss_fn = nn.CrossEntropyLoss()
    losses = []
    model.train()
    while len(losses) < steps:
        perm = torch.randperm(n_train, generator=g_shuffle)
        for k in range(0, n_train - batch + 1, batch):
            idx = perm[k:k + batch]
            optimizer.zero_grad()
            loss = loss_fn(model(X[idx]), y[idx])
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            losses.append(loss.item())
            if len(losses) == steps:
                break
    return model, losses

X_ev, y_ev = make_memory_data(2_000, NB_T, torch.Generator().manual_seed(1))   # shared evaluation data (seed 1)
mem9 = {}
t0 = time.perf_counter()
for name, use_pos in [("트랜스포머", True), ("위치 없음", False)]:
    model, losses = train_memory(lambda: TfClassifier(11, 16, 2, 32, 10, use_pos=use_pos), NB_T, NB_SEED)
    model.eval()
    with torch.no_grad():
        z = model(X_ev)
    mem9[name] = dict(first=losses[0], last=float(np.mean(losses[-50:])), eval_loss=nn.functional.cross_entropy(z, y_ev).item(),
                      acc=(z.argmax(dim=1) == y_ev).float().mean().item())
print(f"T={NB_T}, 시드 {NB_SEED}, {NB_STEPS}스텝, 학습 {len(mem9)}회, {time.perf_counter() - t0:.0f}초")
for name, r in mem9.items():
    print(f"{name}: 평가 정확도 {r['acc']:.3f}, 평가 손실 {r['eval_loss']:.2f}, 첫 손실 {r['first']:.2f}, 마지막 50스텝 평균 손실 {r['last']:.2f}")
print(f"균등 예측 기준 손실 {math.log(10):.3f}, 찍기 수준 정확도 0.1")
assert all(math.isfinite(r["eval_loss"]) and math.isfinite(r["last"]) for r in mem9.values()), "손실에 inf·nan이 있습니다"
assert all(1.5 < r["first"] < 3.5 for r in mem9.values()), "첫 손실이 log 10(2.303)에서 너무 멉니다. 출력·정답 형식을 확인하세요"
assert mem9["트랜스포머"]["acc"] > 0.1, "위치 정보 있는 모델이 찍기 수준(0.1)을 넘지 못했습니다. 학습 루프와 forward를 확인하세요"
print("통과")
"""),
("md", """
결과를 원고 14-12절과 비교해 본다. 원고(1,500스텝, 시드 3개)에서 길이 20의 트랜스포머는 세 시드 모두 1.0, 위치 없음은 0.221~0.229였고, 순서를 모르는 모델이 얻을 수 있는 최대(평가셋 기대값)는 0.222였다. 위치 없음이 이 값 근처에서 멈췄다면 학습 실패가 아니라 **구조상 풀 수 없는 부분**이다. 스텝이 적은 이 노트북에서는 트랜스포머의 정확도가 1.0보다 낮을 수 있다. 시드 하나로는 모델 사이의 우열을 말하지 않는다.
"""),
("sol", """
위치 인코딩은 학습하지 않지만 모델과 함께 저장·이동되어야 하므로 버퍼로 등록한다(매개변수 수에는 들어가지 않고 `state_dict`에는 들어간다). 패딩 위치의 출력도 계산되므로 유효 위치만 평균해야 패딩 칸 수와 무관해진다(점검의 "패딩을 더 붙여도 같다"). 위치 정보가 없으면 순서를 섞어도 점수가 같아, 첫 숫자 기억에서 쓸 수 있는 정보는 숫자별 개수뿐이다. 그때 최선은 가장 많이 나온 숫자를 고르는 것이고 정확도는 (가장 많은 개수) / T 근처에서 멈춘다(원고 14-12절 "위치 없음은 어디까지 맞힐 수 있나"). 학습 함수는 훈련 데이터(시드 0)·초기화(`torch.manual_seed`)·배치 섞기(전용 생성기) 세 난수를 함수 안에서 모두 다시 설정하므로 실행 순서와 무관하게 같은 결과가 나온다.
"""),

("md", """
## 문제 10. 비용 계산과 선택 기준 (코드 + 사례)

1. `score_elems(B, h, L)`: 배치 B, 헤드 h, 길이 L일 때 자기 어텐션 점수 텐서의 원소 수를 정수로 돌려줍니다. `score_mb(B, h, L)`: 그 텐서를 float32(원소당 4바이트)로 둘 때의 크기(MB, 1MB = 10⁶바이트)를 `float`로 돌려줍니다.
2. 원고 14-12절의 패리티 결과(길이 20, 시드 0·1·2)는 RNN 0.513·0.487·0.486, LSTM 0.513·0.487·0.513, 트랜스포머 0.487·0.997·0.998이었습니다. 가장 알맞은 해석의 번호를 `q10a`에 적으세요.
   1. 트랜스포머는 패리티를 푼다. RNN·LSTM보다 낫다.
   2. 트랜스포머도 패리티를 풀지 못한다. 시드 0의 결과가 기준이다.
   3. 이 구성에서 RNN·LSTM은 세 시드 모두 찍기 수준이었고, 트랜스포머는 시드에 따라 성공과 실패가 갈렸다. 시드 하나로 결론을 내리지 않는다.
   4. 세 시드의 평균(약 0.83)이 트랜스포머의 실력이므로 평균만 보고하면 된다.
3. 각 상황에 가장 알맞은 선택을 고르세요. (a)~(d) 순서대로 이어 쓴 문자열을 `q10b`에 적으세요(원고 14-13절 표).
   - `A`: 임베딩 + 위치 정보 + 트랜스포머 블록. 순환 층·단어 주머니 기준선과 같은 조건으로, 시드 여러 개로 비교한다
   - `D`: 길이를 자르거나 나누는 방법을 먼저 검토하고, 순환 층과 시간·메모리를 재서 고른다
   - `B`: 평균 임베딩·단어 주머니 같은 순서 없는 기준선
   - `T`: 트리 앙상블(07·09장)

   (a) 길이 100 안팎의 기호열에서 멀리 떨어진 두 위치의 관계가 정답을 정한다.
   (b) 수만 토큰 길이의 기록 전체를 한 번에 넣으려 한다. 메모리가 빠듯하다.
   (c) 사용자가 고른 상품들의 집합으로 다음 구매 범주를 맞힌다. 어떤 상품이 몇 번 있었는지가 핵심이고 고른 순서에는 뜻이 없다.
   (d) 매장 표(면적, 직원 수, 지역 코드 등 15개 열)로 월매출을 예측한다.
4. `my_note`에 "트랜스포머를 고를 때 확인할 것"을 두세 줄로 적으세요(점검하지 않는다. 해설과 비교한다).

<details><summary>힌트</summary>

1. 표본·헤드마다 점수가 L × L개다. MB는 원소 수 × 4 / 1e6.
2. 원고 14-12절 "패리티: 트랜스포머도 갈린다"의 마지막 두 줄.
3. 원고 14-13절 "순환 층과 트랜스포머 고르기" 표.
</details>
"""),
("todo", """
def score_elems(B, h, L):
    pass   # 작성

def score_mb(B, h, L):
    pass   # 작성

q10a = None
q10b = None
my_note = ""
""", """
def score_elems(B, h, L):
    return B * h * L * L                                # L x L scores per sample and head

def score_mb(B, h, L):
    return score_elems(B, h, L) * 4 / 1e6               # float32 = 4 bytes, 1 MB = 1e6 bytes

q10a = 3
q10b = "ADBT"
my_note = \"\"\"길이가 수백 이하이고 먼 위치의 관계가 중요한가. 길이가 두 배면 점수는 네 배다.
위치 정보가 필요한 과제인가. 패딩 마스크 방향(True = 무시)과 길이 0 문장 점검.
순환 층·단어 주머니 기준선과 같은 조건, 시드 여러 개로 비교했는가.\"\"\"
"""),
("run", """
assert score_elems(1, 1, 5) is not None and score_mb(1, 1, 5) is not None, "결과를 return 하세요"
for B_, h_, L_ in [(1, 1, 5), (1, 1, 500), (8, 4, 128), (8, 4, 1024), (2, 3, 0), (3, 2, 1)]:
    assert score_elems(B_, h_, L_) == B_ * h_ * L_ ** 2, f"score_elems({B_}, {h_}, {L_}) = {score_elems(B_, h_, L_)}. 표본·헤드마다 L × L개"
assert isinstance(score_elems(8, 4, 128), int), "원소 수는 정수로 돌려주세요"
assert np.isclose(score_mb(8, 4, 1024), 134.217728), f"score_mb(8, 4, 1024) = {score_mb(8, 4, 1024)}. 원소 수 × 4바이트 / 1e6"
for L_ in [128, 512, 1024, 2048]:
    print(f"L={L_}: 표본·헤드당 {score_elems(1, 1, L_):,}개, 배치 8·헤드 4의 점수 텐서 {score_mb(8, 4, L_):.1f}MB")
print("길이 두 배 → 원소 수", score_elems(1, 1, 256) // score_elems(1, 1, 128), "배")
assert q10a is not None and q10b is not None, "q10a, q10b: 답을 적으세요"
""" + f"""check("q10a", q10a, "{H(3)}")
check("q10b", q10b, "{H('ADBT')}")
print("내 메모:", my_note.strip() or "(비어 있음)")
"""),
("sol", """
1. 점수는 표본·헤드마다 L × L개라 길이가 두 배면 네 배다. 배치 8·헤드 4·길이 1024의 점수 텐서는 약 134.2MB다. 실제 구현은 점수 행렬을 통째로 만들지 않고 나눠 계산하기도 하므로 메모리 사용량이 이 값과 같다는 뜻은 아니다. 시간은 PC·구현·스레드 수마다 다르다(원고 14-13절).
2. **3.** 같은 모델·같은 데이터에서 초기화와 섞는 순서만 달랐는데 0.487과 0.997·0.998로 갈렸다. 시드 하나만 보면 1(시드 1·2)이나 2(시드 0)처럼 정반대 결론이 나온다. 평균 하나(4)는 "늘 0.83쯤 맞힌다"로 오해하게 만든다. 시드별 값을 그대로 보고하고 "이 구성에서"를 붙인다.
3. (a) 수백 이하 길이에서 먼 위치의 관계 → `A`(기준선과 함께). (b) 수만 토큰이면 점수가 L²개라 시간·메모리가 길이의 제곱으로 는다 → `D`. (c) 순서에 뜻이 없고 개수·종류가 핵심 → `B`(14-12절의 숫자 1의 개수처럼 순서 없는 모델로도 된다). (d) 열의 순서에 뜻이 없는 표 데이터 → `T`.
4. 예: 길이와 L² 비용, 위치 정보가 필요한 과제인지, 패딩 마스크 방향(True = 무시)과 길이 0 문장, `batch_first=True`·`dropout`, 같은 조건의 기준선과 시드 여러 개. 실제 글·적은 데이터에서 트랜스포머가 낫다는 보장은 없다(13-10절).
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 3의 `padding_mask`를 `ids != 0`으로 바꾸고 점검 셀이 실패하는 것을 확인했다.
- [ ] 문제 5의 `split_heads`를 `reshape(B, h, L, d)`로 바꾸고 점검 셀이 실패하는 것을 확인했다.
- [ ] 문제 9의 위치 없음 정확도를 원고 14-12절의 "순서 없는 최대"와 비교했다.
- [ ] 원고 14-15절 선택 기준표의 네 줄을 내 말로 다시 적어 두었다.

다음 장(15장)에서는 큰 데이터로 미리 학습한 모델을 가져와 쓰는 사전학습·전이학습을 다룬다.
"""),
]
