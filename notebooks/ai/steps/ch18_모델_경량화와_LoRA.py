Q10_ANSWER = "ABAB"   # shown only in the solution notebook; the check cell does not compare against it

CELLS = [
("md", """
# 18장 실습. 모델 경량화와 LoRA

**목표:** 모델 메모리를 매개변수 수 × 바이트로 계산하고, float16·bfloat16의 범위를 확인하고, 대칭 absmax 양자화와 역양자화를 직접 구현해 텐서 스케일과 행별 스케일을 비교한다. 작은 행렬에 저랭크 근사를 적용하고, LoRA Linear를 직접 구현해 시작 출력·학습 가능 수·동결·어댑터 저장을 확인한 뒤, 원고 18-8절의 형식 평가 표를 읽는다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 점검 셀은 **shape·dtype·학습 가능 수·동결 불변·`B = 0` 시작 출력 일치·유한한 값·저장 후 재로딩 일치·양자화 왕복 오차 상한(스케일/2)** 만 본다. 퍼플렉시티·정확도·LoRA 전후 점수는 보지 않는다(시드·PC에 따라 달라진다). 결과 읽기는 문제 10에서 한다.
- 함수 문제는 **입력 텐서를 바꾸지 않는다.**
- 뒤 문제가 앞 문제의 함수를 쓴다. 순서대로 푼다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

**노트북 전용 설정:** 원고는 Qwen2.5-0.5B-Instruct를 여러 번 불러와 양자화·LoRA 학습·생성 평가를 했다(실행 PC에서 처음부터 끝까지 한 번에 2시간 넘게 걸렸다). 노트북은 Qwen을 불러오지 않고 **작은 층과 작은 모델만** 쓴다. Qwen의 수(매개변수 수, LoRA 학습 가능 수)는 설정값으로 계산만 한다. peft도 쓰지 않고 LoRA를 직접 구현한다. 새로 내려받을 것은 없다.

권장 시간: 1시간 20분. 해설 노트북 전체 실행은 CPU에서 몇 초면 끝난다.
"""),
("run", """
import math, os, tempfile
import torch
from torch import nn

# 원고 18-2절의 Qwen2.5-0.5B-Instruct 값(설정과 실측)
N_PARAMS = 494_032_768
QWEN = dict(hidden=896, kv_dim=128, layers=24)      # q_proj (896→896), v_proj (896→128)
torch.manual_seed(0)
print("준비 완료", torch.__version__)
"""),

("md", """
## 문제 1. 매개변수 × 바이트 (코드)

1. `param_bytes(n, dtype)`를 쓰세요. 매개변수 `n`개를 자료형 `dtype`(`"float32"`, `"float16"`, `"bfloat16"`, `"int8"`, `"int4"` 중 하나)으로 저장할 때의 바이트 수를 돌려줍니다. int4는 원소 하나에 0.5바이트로 칩니다(반환값은 `int`).
2. `train_bytes(n_total, n_trainable)`를 쓰세요. float32로 학습할 때 **가중치 전부 + 학습 대상의 기울기(1배) + Adam 상태(이동 평균 2개, 2배)** 의 바이트 수입니다. 활성값은 넣지 않습니다(원고 18-2절).

<details><summary>힌트</summary>

1. 바이트 수 표 `{"float32": 4, "float16": 2, "bfloat16": 2, "int8": 1, "int4": 0.5}`에서 찾아 `int(n * b)`.
2. `n_total * 4 + n_trainable * 4 * 3`.
</details>
"""),
("todo", """
def param_bytes(n, dtype):
    pass   # 작성

def train_bytes(n_total, n_trainable):
    pass   # 작성
""", """
BYTES = {"float32": 4, "float16": 2, "bfloat16": 2, "int8": 1, "int4": 0.5}

def param_bytes(n, dtype):
    return int(n * BYTES[dtype])

def train_bytes(n_total, n_trainable):
    return n_total * 4 + n_trainable * 4 * 3          # weights + grad (1x) + Adam m, v (2x)
"""),
("run", """
assert param_bytes(N_PARAMS, "float32") == 1_976_131_072, "float32는 4바이트"
assert param_bytes(N_PARAMS, "float16") == param_bytes(N_PARAMS, "bfloat16") == 988_065_536, "16비트는 2바이트"
assert param_bytes(N_PARAMS, "int8") == N_PARAMS and param_bytes(N_PARAMS, "int4") == N_PARAMS // 2
small = nn.Linear(10, 3)
n_small = sum(p.numel() for p in small.parameters())
assert n_small == 33 and param_bytes(n_small, "float32") == sum(p.numel() * p.element_size() for p in small.parameters())
assert train_bytes(N_PARAMS, N_PARAMS) == 4 * param_bytes(N_PARAMS, "float32"), "전체 미세조정은 가중치의 약 4배"
assert train_bytes(N_PARAMS, 0) == param_bytes(N_PARAMS, "float32")
print(f"전체 미세조정 {train_bytes(N_PARAMS, N_PARAMS) / 1e9:.2f}GB, LoRA(540,672개) {train_bytes(N_PARAMS, 540_672) / 1e9:.2f}GB")
print("통과")
"""),
("sol", """
가중치만 올리는 추론은 매개변수 × 바이트이고, float32로 전체를 학습하면 기울기 1배와 Adam의 이동 평균 2개(2배)가 더해져 약 4배(7.9GB)가 된다. LoRA는 학습 대상이 0.1% 남짓이라 기울기·Adam 상태가 몇 MB로 줄지만, 원래 가중치는 그대로 메모리에 있고 순전파·역전파 계산은 원래 층을 모두 지난다. 활성값(중간 계산 결과)은 이 계산에 넣지 않았다.
"""),

("md", """
## 문제 2. float16의 범위와 언더플로 (코드)

1. `to_half_and_back(x, dtype)`를 쓰세요. float32 텐서 `x`를 `dtype`(`torch.float16` 또는 `torch.bfloat16`)으로 바꿨다가 다시 float32로 바꾼 텐서를 돌려줍니다.
2. `x = torch.tensor([70000.0, 1e-8, 1.001])`을 두 자료형으로 바꿔 본 뒤, 아래 세 변수에 `True`·`False`를 적으세요.
   - `fp16_overflow`: float16에서 70000이 `inf`가 되는가
   - `fp16_underflow`: float16에서 1e-8이 0이 되는가
   - `bf16_keeps_1001`: bfloat16에서 1.001이 1.001에 가깝게(차이 1e-4 미만) 남는가

<details><summary>힌트</summary>

1. `x.to(dtype).float()`.
2. `torch.finfo(torch.float16).max`는 65504, 가장 작은 정규수는 약 6.1e-5다. bfloat16은 범위는 float32와 같지만 가수(소수 부분)가 7비트라 `eps`가 0.0078이다.
</details>
"""),
("todo", """
def to_half_and_back(x, dtype):
    pass   # 작성

fp16_overflow = None     # True 또는 False
fp16_underflow = None
bf16_keeps_1001 = None
""", """
def to_half_and_back(x, dtype):
    return x.to(dtype).float()

fp16_overflow = True
fp16_underflow = True
bf16_keeps_1001 = False
"""),
("run", """
x2 = torch.tensor([70000.0, 1e-8, 1.001])
x2_before = x2.clone()
h16, b16 = to_half_and_back(x2, torch.float16), to_half_and_back(x2, torch.bfloat16)
assert h16 is not None and b16 is not None, "결과를 return 하세요"
assert torch.equal(x2, x2_before), "입력 텐서가 바뀌었습니다"
assert h16.dtype == b16.dtype == torch.float32 and h16.shape == x2.shape, "float32로 되돌려 같은 shape으로"
print("float16 ", h16.tolist())
print("bfloat16", b16.tolist())
truth = (bool(torch.isinf(h16[0])), bool(h16[1] == 0), bool(abs(b16[2] - 1.001) < 1e-4))
assert None not in (fp16_overflow, fp16_underflow, bf16_keeps_1001), "세 변수에 True·False를 적으세요"
assert (fp16_overflow, fp16_underflow, bf16_keeps_1001) == truth, "출력한 값을 다시 보세요"
assert torch.isfinite(b16[:2]).all() and b16[1] > 0, "bfloat16은 범위가 float32와 같습니다"
print("통과")
"""),
("sol", """
float16은 지수 5비트라 65504보다 큰 값은 `inf`(오버플로), 아주 작은 값은 0(언더플로)이 된다. bfloat16은 지수가 float32와 같은 8비트라 70000도 1e-8도 담지만, 가수가 7비트뿐이라 1.001처럼 1에 가까운 값의 작은 차이를 잃는다(1.0이 된다). 범위를 지키느냐(bfloat16), 정밀도를 지키느냐(float16)의 차이다. 메모리는 둘 다 float32의 절반이다.
"""),

("md", """
## 문제 3. 양자화와 역양자화 (코드)

`quantize(x, bits=8, per_row=False)`와 `dequantize(q, s)`를 쓰세요(원고 18-4절).

- `qmax = 2 ** (bits - 1) - 1`(int8 127, int4 7).
- 텐서 전체 또는 행의 절댓값 최댓값이 0이면 해당 스케일은 1로 둡니다. 정수 코드와 복원값은 모두 0입니다.
- 그 밖의 스케일 `s`: `per_row=False`면 텐서 전체 절댓값 최댓값 / `qmax`(원소 하나짜리 텐서), `per_row=True`면 행(마지막 축)마다 최댓값 / `qmax`로 shape `(행 수, 1)`.
- 정수: `x / s`를 반올림하고 `[-qmax, qmax]`로 자른 뒤 `torch.int8`로.
- `dequantize`는 `q.float() * s`.

<details><summary>힌트</summary>

`amax = x.abs().amax(dim=-1, keepdim=True) if per_row else x.abs().max()`, `s = amax / qmax` 뒤 `torch.where`로 최댓값이 0인 곳만 1로 바꿉니다. 이어서 `q = (x / s).round().clamp(-qmax, qmax).to(torch.int8)`.
</details>
"""),
("todo", """
def quantize(x, bits=8, per_row=False):
    pass   # 작성: (q, s)

def dequantize(q, s):
    pass   # 작성
""", """
def quantize(x, bits=8, per_row=False):
    qmax = 2 ** (bits - 1) - 1
    amax = x.abs().amax(dim=-1, keepdim=True) if per_row else x.abs().max()
    s = amax / qmax                                  # scale: real size of one integer step
    s = torch.where(amax == 0, torch.ones_like(s), s)  # 모두 0이면 스케일 1로 0 나눗셈을 피한다
    q = (x / s).round().clamp(-qmax, qmax)
    return q.to(torch.int8), s

def dequantize(q, s):
    return q.float() * s
"""),
("run", """
torch.manual_seed(3)
W3 = torch.randn(6, 10) * torch.linspace(0.1, 3.0, 6)[:, None]   # rows with different ranges
W3_before = W3.clone()
for by_row in (False, True):
    zero_case = torch.zeros(2, 3)
    if by_row:
        zero_case[1, 0] = 7
    q0, s0 = quantize(zero_case, 4, by_row)
    assert s0.reshape(-1)[0].item() == 1 and torch.equal(q0[0], torch.zeros_like(q0[0]))
    assert torch.equal(dequantize(q0, s0), zero_case)
for bits in (8, 4):
    for per_row in (False, True):
        out = quantize(W3, bits, per_row)
        assert out is not None, "quantize가 (q, s)를 return 하세요"
        q, s = out
        assert torch.equal(W3, W3_before), "입력 텐서가 바뀌었습니다"
        assert q.dtype == torch.int8 and q.shape == W3.shape, f"q는 int8, shape {tuple(W3.shape)}"
        qmax = 2 ** (bits - 1) - 1
        assert int(q.abs().max()) == qmax, f"int{bits}의 절댓값 최댓값은 {qmax}이어야 합니다(absmax)"
        assert tuple(s.shape) == ((6, 1) if per_row else ()), f"스케일 shape {tuple(s.shape)}"
        W_hat = dequantize(q, s)
        assert W_hat.dtype == torch.float32 and torch.isfinite(W_hat).all()
        assert ((W3 - W_hat).abs() <= s / 2 + 1e-6).all(), "왕복 오차는 스케일/2 이하여야 합니다"
print("통과")
"""),
("sol", """
absmax는 가장 큰 절댓값이 정확히 ±qmax에 오게 스케일을 정하므로 잘리는 값이 없고, 반올림 오차만 남는다. 반올림은 가장 가까운 정수로 보내므로 한 원소의 오차는 정수 반 칸, 곧 스케일/2 이하다. int4도 담는 그릇은 int8 텐서이고 값만 -7~7이다(실제로 4비트에 두 개씩 묶어 저장하는 것은 이 장에서 하지 않았다).
"""),

("md", """
## 문제 4. 이상치와 스케일 (코드)

`rel_error(W, bits, per_row)`를 쓰세요. 문제 3의 함수로 양자화했다 되돌린 행렬의 상대 오차 `‖W − Ŵ‖ / ‖W‖`(float)를 돌려줍니다. 그다음 고정 시드 행렬 `W4`(한 행에만 큰 값이 있다)에서 int8과 int4 각각 텐서 스케일·행별 스케일의 오차를 `errs4[(bits, per_row)]`에 넣으세요.

<details><summary>힌트</summary>

`W_hat = dequantize(*quantize(W, bits, per_row))`, `((W - W_hat).norm() / W.norm()).item()`.
</details>
"""),
("run", """
torch.manual_seed(4)
W4 = torch.randn(8, 64) * 0.05
W4[2, 7] = 3.0                                       # an outlier in row 2
"""),
("todo", """
def rel_error(W, bits, per_row):
    pass   # 작성

errs4 = {}   # 작성: (8, False), (8, True), (4, False), (4, True)
""", """
def rel_error(W, bits, per_row):
    W_hat = dequantize(*quantize(W, bits, per_row))
    return ((W - W_hat).norm() / W.norm()).item()

errs4 = {(bits, per_row): rel_error(W4, bits, per_row) for bits in (8, 4) for per_row in (False, True)}
"""),
("run", """
assert set(errs4) == {(8, False), (8, True), (4, False), (4, True)}, "네 경우를 모두 넣으세요"
assert all(isinstance(v, float) and math.isfinite(v) for v in errs4.values()), "오차는 유한한 float"
for k, v in errs4.items():
    print(f"int{k[0]} {'행별' if k[1] else '텐서'}: 상대 오차 {v:.4f}")
assert errs4[8, True] < errs4[8, False] and errs4[4, True] < errs4[4, False], "이 행렬에서는 행별 스케일의 오차가 더 작아야 합니다"
assert errs4[8, True] < errs4[4, True], "같은 스케일 방식이면 int8이 int4보다 오차가 작습니다"
print("통과")
"""),
("sol", """
텐서 스케일 하나는 이상치(3.0) 때문에 커져서, 0.05 안팎인 나머지 값 대부분이 정수 0 근처의 몇 칸에 몰린다. 행별 스케일이면 이상치는 2번 행의 스케일만 키우고 다른 행은 자기 범위에 맞는 촘촘한 칸을 쓴다. 원고 18-4절의 Qwen에서도 텐서 하나에 스케일 하나는 퍼플렉시티를 크게 올렸고, int4 텐서 스케일은 모델이 무너졌다. 이 점검은 고정 시드 행렬 하나에서 순서만 보며, 모든 행렬에서 같은 크기의 차이가 난다는 뜻은 아니다.
"""),

("md", """
## 문제 5. 저랭크 근사의 오차 (코드)

`low_rank(W, r)`를 쓰세요. `torch.linalg.svd(W, full_matrices=False)`로 분해해 특잇값이 큰 쪽부터 `r`개만 남긴 랭크 `r` 근사를 돌려줍니다. 그다음 `W5`(12 × 8)에서 `r = 1, …, 8`의 상대 오차 목록 `errs5`(float 8개)를 만드세요.

<details><summary>힌트</summary>

`U, S, Vh = torch.linalg.svd(W, full_matrices=False)`, `(U[:, :r] * S[:r]) @ Vh[:r]`. `U[:, :r] * S[:r]`은 열마다 특잇값을 곱하는 브로드캐스팅이다.
</details>
"""),
("run", """
torch.manual_seed(5)
W5 = torch.randn(12, 3) @ torch.randn(3, 8) + 0.05 * torch.randn(12, 8)   # almost rank 3
"""),
("todo", """
def low_rank(W, r):
    pass   # 작성

errs5 = None   # 작성: r = 1..8의 상대 오차 목록
""", """
def low_rank(W, r):
    U, S, Vh = torch.linalg.svd(W, full_matrices=False)
    return (U[:, :r] * S[:r]) @ Vh[:r]

errs5 = [((W5 - low_rank(W5, r)).norm() / W5.norm()).item() for r in range(1, 9)]
"""),
("run", """
assert low_rank(W5, 3) is not None and low_rank(W5, 3).shape == W5.shape, "같은 shape의 근사를 return 하세요"
assert torch.linalg.matrix_rank(low_rank(W5, 3)).item() == 3, "랭크 r 근사의 랭크는 r"
assert errs5 is not None and len(errs5) == 8, "r = 1..8 여덟 개"
print([round(e, 4) for e in errs5])
assert all(a >= b - 1e-6 for a, b in zip(errs5, errs5[1:])), "r이 커질수록 오차는 줄거나 같아야 합니다"
assert abs(errs5[-1]) < 1e-4, "풀랭크(r = 8)에서는 0"
print("통과")
"""),
("sol", """
이 행렬은 랭크 3 행렬에 작은 잡음을 더해 만들었으므로 r = 3에서 오차가 크게 떨어지고 그 뒤로는 잡음만 남는다. 원고 18-5절의 Qwen 가중치는 이렇게 떨어지는 지점이 뚜렷하지 않았다(`up_proj`는 r = 256에서도 상대 오차 0.7 안팎). 그래서 LoRA는 가중치 자체를 저랭크로 근사하지 않고, 원래 가중치를 그대로 둔 채 **학습으로 더하는 변화량**만 저랭크로 제한한다.
"""),

("md", """
## 문제 6. LoRA Linear 직접 구현 (코드)

`LoRALinear(base, r, alpha)`를 완성하세요(원고 18-6절).

- `base`(원래 `nn.Linear`)는 `requires_grad_(False)`로 동결한다.
- `A`: `(r, in_features)` `nn.Parameter`, `nn.init.kaiming_uniform_(A, a=math.sqrt(5))`로 초기화.
- `B`: `(out_features, r)` `nn.Parameter`, 0으로 초기화.
- `forward(x) = base(x) + (alpha / r) · x Aᵀ Bᵀ`.

<details><summary>힌트</summary>

`self.A = nn.Parameter(torch.empty(r, base.in_features))` 다음 줄에서 초기화, `self.B = nn.Parameter(torch.zeros(base.out_features, r))`, `self.scale = alpha / r`, `return self.base(x) + self.scale * (x @ self.A.T @ self.B.T)`.
</details>
"""),
("todo", """
class LoRALinear(nn.Module):
    def __init__(self, base, r=4, alpha=8):
        super().__init__()
        pass   # 작성

    def forward(self, x):
        pass   # 작성
""", """
class LoRALinear(nn.Module):
    def __init__(self, base, r=4, alpha=8):
        super().__init__()
        self.base = base.requires_grad_(False)                       # freeze W, b
        self.A = nn.Parameter(torch.empty(r, base.in_features))
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))
        self.B = nn.Parameter(torch.zeros(base.out_features, r))     # start from 0
        self.scale = alpha / r

    def forward(self, x):
        return self.base(x) + self.scale * (x @ self.A.T @ self.B.T)
"""),
("run", """
torch.manual_seed(6)
base6 = nn.Linear(12, 5)
lora6 = LoRALinear(base6, r=3, alpha=6)
x6 = torch.randn(4, 12)
assert hasattr(lora6, "A") and hasattr(lora6, "B"), "A, B를 만드세요"
assert tuple(lora6.A.shape) == (3, 12) and tuple(lora6.B.shape) == (5, 3), f"A {tuple(lora6.A.shape)}, B {tuple(lora6.B.shape)}"
assert not base6.weight.requires_grad and not base6.bias.requires_grad, "원래 Linear를 동결하세요"
assert lora6.A.requires_grad and lora6.B.requires_grad
assert lora6.A.abs().sum() > 0 and torch.equal(lora6.B, torch.zeros(5, 3)), "A는 작은 난수, B는 0"
y6 = lora6(x6)
assert y6 is not None and y6.shape == (4, 5), "forward가 (배치, out)을 return 하세요"
assert torch.equal(y6, base6(x6)), "B = 0이면 시작 출력이 원래 Linear와 같아야 합니다"
with torch.no_grad():
    lora6.B.fill_(0.1)
assert torch.allclose(lora6(x6), base6(x6) + 2.0 * x6 @ lora6.A.T @ lora6.B.T, atol=1e-6), "scale = alpha / r을 곱하세요"
with torch.no_grad():
    lora6.B.zero_()
print("통과")
"""),
("sol", """
`B`를 0으로 두면 `x Aᵀ Bᵀ`가 정확히 0이라 학습을 시작할 때 모델의 출력이 원래와 같다. 그래서 LoRA를 붙인 직후의 퍼플렉시티가 원래 모델과 같았다(원고 18-7절). `A`까지 0이면 `B`의 기울기도 0이 되어 학습이 시작되지 않으므로 `A`는 작은 난수로 둔다. `alpha / r`은 LoRA 논문이 둔 배율로, r을 바꿔도 학습률 등을 다시 맞추는 부담을 줄인다(원고 18-6·18-10절).
"""),

("md", """
## 문제 7. 학습 가능 매개변수 수 (코드)

`lora_count(shapes, r)`를 쓰세요. LoRA를 붙일 `Linear`들의 `(in_features, out_features)` 목록을 받아 학습 가능 수의 합 `Σ r·(in + out)`을 돌려줍니다. 그다음 Qwen의 q_proj·v_proj 24층에 r = 8을 붙일 때의 수 `n_qwen`을 `QWEN` 설정으로 계산하세요.

<details><summary>힌트</summary>

`sum(r * (i + o) for i, o in shapes)`. Qwen 한 층은 q_proj `(896, 896)`, v_proj `(896, 128)`이고 이것이 24층이다.
</details>
"""),
("todo", """
def lora_count(shapes, r):
    pass   # 작성

n_qwen = None   # 작성
""", """
def lora_count(shapes, r):
    return sum(r * (i + o) for i, o in shapes)

h = QWEN["hidden"]
n_qwen = lora_count([(h, h), (h, QWEN["kv_dim"])] * QWEN["layers"], r=8)
"""),
("run", """
assert lora_count([(12, 5)], 3) == sum(p.numel() for p in lora6.parameters() if p.requires_grad) == 51, "문제 6의 층과 같아야 합니다"
assert lora_count([(16, 8), (8, 4)], 2) == 2 * 24 + 2 * 12
assert n_qwen == 540_672, f"{n_qwen}. 원고 18-7절 peft 결과는 540,672"
print(f"Qwen q·v r=8: {n_qwen:,}개 ({n_qwen / N_PARAMS:.3%})")
print("통과")
"""),
("sol", """
`W`(out × in)를 통째로 학습하면 `in · out`개지만, LoRA는 `A`(r × in)와 `B`(out × r)만 학습해 `r · (in + out)`개다. Qwen에서는 0.109%다. 줄어드는 것은 학습 대상의 기울기와 옵티마이저 상태이고, 원래 가중치는 그대로 메모리에 있다.
"""),

("md", """
## 문제 8. 동결 확인 (코드)

작은 모델 `net8`의 두 `Linear`(0번, 2번)를 문제 6의 `LoRALinear`(r = 2, alpha = 4)로 바꾸고, **학습 대상만** Adam(학습률 0.01)에 넘겨 `X8, Y8`로 50스텝 학습하세요(손실은 `mse_loss`). 학습 전 원래 가중치를 복사해 두는 셀은 미리 만들어 두었습니다. 학습 뒤 `trainable8`에 학습 가능 매개변수 수를 넣으세요.

<details><summary>힌트</summary>

`net8[0] = LoRALinear(net8[0], r=2, alpha=4)`, `net8[2] = LoRALinear(net8[2], r=2, alpha=4)`, `opt = torch.optim.Adam([p for p in net8.parameters() if p.requires_grad], lr=0.01)`. 학습 루프는 15장과 같다.
</details>
"""),
("run", """
torch.manual_seed(8)
net8 = nn.Sequential(nn.Linear(6, 10), nn.ReLU(), nn.Linear(10, 3))     # "pretrained" small model
X8 = torch.randn(64, 6)
Y8 = torch.randn(64, 3)
frozen_before = {k: v.clone() for k, v in net8.state_dict().items()}   # 0.weight, 0.bias, 2.weight, 2.bias
"""),
("todo", """
# 작성: net8[0], net8[2]를 LoRALinear로 바꾸고 학습 대상만 50스텝 학습
trainable8 = None
""", """
net8[0] = LoRALinear(net8[0], r=2, alpha=4)
net8[2] = LoRALinear(net8[2], r=2, alpha=4)
opt8 = torch.optim.Adam([p for p in net8.parameters() if p.requires_grad], lr=0.01)
for _ in range(50):
    loss8 = nn.functional.mse_loss(net8(X8), Y8)
    opt8.zero_grad()
    loss8.backward()
    opt8.step()
trainable8 = sum(p.numel() for p in net8.parameters() if p.requires_grad)
"""),
("run", """
assert isinstance(net8[0], LoRALinear) and isinstance(net8[2], LoRALinear), "두 Linear를 LoRALinear로 바꾸세요"
assert trainable8 == 2 * (6 + 10) + 2 * (10 + 3) == 58, f"학습 가능 {trainable8}. r·(in + out)의 합은 58"
for k, v in frozen_before.items():
    i, pname = k.split(".")
    assert torch.equal(getattr(net8[int(i)].base, pname), v), f"{k}가 바뀌었습니다. 원래 가중치는 동결해야 합니다"
assert net8[0].base.weight.grad is None, "동결한 가중치에는 기울기가 생기지 않습니다"
assert net8[2].B.abs().sum() > 0, "B가 0 그대로입니다. 학습이 되었나요?"
assert torch.isfinite(net8(X8)).all()
print("통과")
"""),
("sol", """
원래 가중치는 `requires_grad=False`라 기울기가 생기지 않고(`None`), 옵티마이저에도 넘기지 않았으므로 값이 그대로다(15장 15-5절). 그래도 0번 층의 `A`·`B`가 학습되려면 손실의 기울기가 2번 층(동결)을 **거쳐** 0번 층까지 흘러와야 한다. 동결은 그 층의 가중치 기울기를 만들지 않을 뿐, 역전파가 그 층을 지나가는 것을 막지 않는다(15장 15-10절). 그래서 LoRA는 순전파·역전파 계산량을 크게 줄이지 못하고, 줄이는 것은 학습 대상의 기울기·옵티마이저 상태다.
"""),

("md", """
## 문제 9. 어댑터만 저장하고 다시 불러오기 (코드)

1. `adapter_state(model)`을 쓰세요. `model.state_dict()`에서 LoRA 행렬(이름이 `.A` 또는 `.B`로 끝나는 것)만 남긴 딕셔너리를 돌려줍니다.
2. 그 딕셔너리를 `ADAPTER8` 경로에 `torch.save`로 저장하세요.
3. `fresh8`(원래 작은 모델을 같은 시드로 다시 만들고 LoRALinear를 씌운 것, 아래 셀에서 만든다)에 `load_state_dict(…, strict=False)`로 불러오고, 반환값을 `result9`에 넣으세요.

<details><summary>힌트</summary>

1. `{k: v for k, v in model.state_dict().items() if k.endswith((".A", ".B"))}`
2. `torch.save(adapter_state(net8), ADAPTER8)`
3. `result9 = fresh8.load_state_dict(torch.load(ADAPTER8, weights_only=True), strict=False)`
</details>
"""),
("run", """
ADAPTER8 = os.path.join(tempfile.mkdtemp(), "adapter8.pt")
torch.manual_seed(8)
fresh8 = nn.Sequential(nn.Linear(6, 10), nn.ReLU(), nn.Linear(10, 3))   # same seed: same base weights
fresh8[0] = LoRALinear(fresh8[0], r=2, alpha=4)
fresh8[2] = LoRALinear(fresh8[2], r=2, alpha=4)
"""),
("todo", """
def adapter_state(model):
    pass   # 작성

# 작성: 저장하고 fresh8에 불러오기
result9 = None
""", """
def adapter_state(model):
    return {k: v for k, v in model.state_dict().items() if k.endswith((".A", ".B"))}

torch.save(adapter_state(net8), ADAPTER8)
result9 = fresh8.load_state_dict(torch.load(ADAPTER8, weights_only=True), strict=False)
"""),
("run", """
saved = torch.load(ADAPTER8, weights_only=True)
assert sorted(saved) == ["0.A", "0.B", "2.A", "2.B"], f"저장한 이름 {sorted(saved)}. LoRA 행렬 네 개만"
assert sum(v.numel() for v in saved.values()) == trainable8, "학습한 수만큼만 저장합니다"
assert result9 is not None and result9.unexpected_keys == [], "load_state_dict의 반환값을 result9에"
assert sorted(result9.missing_keys) == ["0.base.bias", "0.base.weight", "2.base.bias", "2.base.weight"], "빠진 것은 원래 가중치뿐이어야 합니다(15장)"
assert torch.equal(fresh8(X8), net8(X8)), "다시 불러온 모델의 출력이 학습한 모델과 같아야 합니다"
print(f"어댑터 {sum(v.numel() for v in saved.values())}개 / 원래 모델 {sum(p.numel() for p in fresh8.parameters() if not p.requires_grad)}개")
print("통과")
"""),
("sol", """
어댑터는 학습한 작은 행렬만 담는다. 원래 가중치는 저장하지 않으므로, 불러올 때는 **같은 원래 모델**을 먼저 만들고 그 위에 얹는다. 여기서는 같은 시드로 다시 만들었고, 원고 18-7절은 Qwen을 캐시에서 다시 불러와 `PeftModel.from_pretrained`로 얹었다. `strict=False`에서 `missing_keys`가 원래 가중치 네 개뿐인지 확인한 것은 15장의 습관이다. 원래 모델이 다르면 같은 어댑터를 얹어도 출력이 달라진다.
"""),

("md", """
## 문제 10. 형식 평가 표 읽기 (사례)

원고 18-8절 표의 일부다(이 PC, 그리디, 훈련 데이터 세트 1개, 세트마다 12~20문항). "답"은 답 있는 질문에서 정답 문자열을 포함한 수, "거절"은 자료에 없는 질문에 "자료에 없음"이라고 답한 수다. LoRA-A는 연도 질문(답 있음)과 "설계한 사람" 질문(자료에 없음)만으로, LoRA-B는 연도·제안자(답 있음)와 설계자·규모(자료에 없음)로 학습했다.

| 조건 | ID 답 | ID 거절 | OOD-Q 답 | OOD-Q 거절 | OOD-N 답 | OOD-N 거절 |
|---|---|---|---|---|---|---|
| 기본 + SYSTEM(지시만) | 8/14 | 0/6 | 10/10 | 0/4 | 6/8 | 0/4 |
| 기본 + 예시 2개 | 11/14 | 0/6 | 6/10 | 0/4 | 6/8 | 0/4 |
| int8 + SYSTEM | 10/14 | 0/6 | 10/10 | 0/4 | 7/8 | 0/4 |
| LoRA-A 시드 0·1·2 | 14/14 (세 시드) | 6/6 (세 시드) | 0/10 (10개 모두 거절, 세 시드) | 0/4 (세 시드) | 6/8·6/8·5/8 | 0/4 (세 시드) |
| LoRA-B 시드 0·1·2 | 14/14 (세 시드) | 0/6·2/6·6/6 | 9/10 (세 시드, 훈련에 있던 종류) | 3/4·3/4·4/4 | 6/8·5/8·5/8 | 0/4 (세 시드) |

OOD-Q는 제안자를 묻는 새 질문 종류(LoRA-B에게는 훈련에 있던 종류), OOD-N은 지명·층수를 묻는 세 번째 질문 종류다. LoRA-A는 OOD-Q·OOD-N의 자료에 없는 질문에 "1000개입니다. [3]", "4 층입니다. [1]"처럼 자료에 없는 값을 형식에 맞춰 답했다.

`q10`에 (a)~(d)의 답을 이어서 쓰세요(예: `"ABBA"`). 점검 셀은 네 칸이 모두 A·B 중 하나인지만 확인하고 정답을 맞춰 보지 않는다. 고른 이유를 해설 노트북과 비교한다.

(a) 기본 모델(지시만 준 것)과 비교해 LoRA-A를 ID 세트에서 보면
- `A`: 학습과 같은 질문 종류에서 답 형식(번호)과 거절이 크게 나아졌다
- `B`: 기본 모델도 거절을 잘했으므로 LoRA의 효과는 없다

(b) LoRA-A를 OOD-Q(처음 보는 질문 종류) 세트에서 보면
- `A`: ID에서 거의 완벽했으므로 새 질문 종류에서도 같은 성능을 기대할 수 있다
- `B`: 같은 질문 종류에서 잘 된 것이 새 질문 종류로 이어지지 않았다. 분포 밖 평가가 없었다면 이 실패를 몰랐다

(c) 이 표로 말할 수 있는 범위는
- `A`: 이 데이터 세트 1개·세트마다 12~20문항·시드 3개에서 관측한 방향이다
- `B`: LoRA는 어떤 과제에서든 새 질문 종류에 일반화하지 못한다

(d) 행별 int8 양자화 모델을 기본 모델과 비교하면
- `A`: 양자화가 형식 평가를 크게 망쳤다
- `B`: 이 과제에서 기본 모델과 비슷한 범위였다. 양자화는 메모리를 줄이는 방법이고 형식을 고치는 방법이 아니다

<details><summary>힌트</summary>

원고 18-8절 "이 결과로 말할 수 있는 것과 없는 것"과 18-9절. 같은 질문 종류(ID)와 새 질문 종류(OOD)를 나눠 읽고, 문항 수·시드 수의 한계를 함께 본다.
</details>
"""),
("todo", """
q10 = None
""", f"""
q10 = "{Q10_ANSWER}"
"""),
("run", """
CHOICES10 = {"A", "B"}                               # allowed codes for each of (a)-(d)
assert q10 is not None, "q10에 답을 적으세요"
ans10 = str(q10).strip().upper()
assert len(ans10) == 4 and set(ans10) <= CHOICES10, "(a)~(d) 각각 A·B 중 하나를 골라 네 글자로 적으세요"
print("선택:", dict(zip("abcd", ans10)))
print("통과 (형식만 확인했다. 고른 이유를 해설과 비교하세요)")
"""),
("sol", """
(a) `A`. 지시만 주거나 예시를 보여 준 기본 모델은 ID의 자료에 없는 질문 6개를 하나도 거절하지 못했고, LoRA-A는 세 시드 모두 6/6을 거절하고 번호도 14/14 붙였다. 학습과 같은 질문 종류에서는 형식이 크게 나아졌다. (b) `B`. 같은 LoRA-A가 새 질문 종류(OOD-Q)에서는 답할 수 있는 질문 10개를 모두 거절하고, 자료에 없는 질문에는 값을 지어냈다. ID 점수와 훈련 손실만 봤다면 이 실패를 몰랐다. (c) `A`. 훈련 데이터 세트 하나, r·학습률·에폭 한 설정, 세트마다 12~20문항, 시드 3개의 관측이다. 다른 데이터·설정에서도 같다는 일반 명제는 이 표로 말할 수 없다. 원인(질문 종류를 외웠는지, 거절 여부가 질문 표면의 어떤 단서에 묶였는지)도 이 실험으로 가릴 수 없다. 단서 하나로는 설명되지 않는다: "사람은 누구야" 같은 단서가 없는 운영 주체·이용자 수 질문은 거절했지만 층수 질문은 거절하지 않았다. (d) `B`. 행별 int8 모델은 정답 포함·거절 모두 기본 모델과 비슷한 범위였다(한두 문항 차이는 이 문항 수에서 잡음 범위). 양자화는 메모리를 줄이는 방법이고 답 형식을 바꾸지 않는다.
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 3에서 `round()`를 빼고(버림으로 바꾸고) 왕복 오차 점검이 실패하는 것을 확인했다.
- [ ] 문제 6에서 `B`를 0이 아닌 난수로 초기화하면 시작 출력 점검이 실패하는 것을 확인했다.
- [ ] 문제 8에서 원래 가중치까지 옵티마이저에 넘기면(동결을 빼면) 어느 점검이 실패하는지 확인했다.
- [ ] 원고 18-9절 선택 기준표의 두 줄을 내 말로 다시 적어 두었다.

다음 장(19장)에서는 지금까지의 방법을 골라 쓰는 기준을 정리하고 총정리 과제를 한다.
"""),
]
