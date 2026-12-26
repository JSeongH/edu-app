---
title: 시퀀스와 RNN
description: 단어를 ID와 임베딩으로 바꾸고, 순환 층과 LSTM을 손계산으로 PyTorch와 맞추며, 시간 방향 기울기와 패딩 함정을 확인한 뒤, 합성 기억 과제와 영화 리뷰(NSMC)에서 기준선과 같은 조건으로 비교한다.
chapter: 13
order: 13
minutes:
  read: 130
  practice: 90
resources: [nsmc-train, nsmc-test]
objectives:
  - text: "단어를 ID와 임베딩 벡터로 바꾼다"
    check: quiz
  - text: "순환 층의 한 시점을 손으로 계산한다"
    check: quiz
  - text: "시간 방향 기울기를 설명한다"
    check: quiz
  - text: "길이가 다른 문장을 다룬다"
    check: quiz
  - text: "LSTM을 계산하고 구분해서 읽는다"
    check: quiz
  - text: "모델을 조립하고 같은 조건에서 비교한다"
    check: quiz
  - text: "실제 글(NSMC)에서 기준선과 비교한다"
    check: quiz
  - text: "선택 기준표에 줄을 더한다"
    check: quiz
  - text: "실습 노트북 13을 끝낸다"
    check: notebook
prerequisites: [0, 2, 3, 5, 6, 8, 10, 11, 12]
---

02장에서 문장을 정수 ID 배열로 바꾸고, 단어 개수를 센 단어 주머니로 표를 만들었다. 단어 주머니는 순서를 버리므로 "철수 가 영희 를 도왔다"와 "영희 가 철수 를 도왔다"를 구분하지 못한다. 이 장은 단어를 왼쪽부터 하나씩 읽으며 "지금까지 읽은 것의 요약"을 갱신하는 **순환 층**을 만든다. 먼저 단어 ID를 학습되는 벡터(임베딩)로 바꾸고, 순환 층이 한 시점에 하는 계산을 NumPy로 손계산해 PyTorch `nn.RNN`과 맞춘다. 10장의 기울기 소실이 시간 방향으로 어떻게 나타나는지 재고, 길이가 다른 문장을 패딩으로 묶을 때의 함정을 확인한 뒤, LSTM을 같은 방식으로 계산한다. 마지막으로 모델 클래스를 직접 만들어 합성 기억 과제와 영화 리뷰 감정 분류(NSMC)에서 기준선과 같은 조건으로 비교한다. 이 장의 핵심 그림은 13-5절의 "시간축으로 펼친 순환 층"이다. 같은 가중치가 시점마다 다시 쓰인다는 한 가지 사실에서 이 장의 계산과 한계가 대부분 나온다.

## 13-1. 이 장의 목표와 완료 기준

| 목표 | 완료 기준 |
|---|---|
| 단어를 ID와 임베딩 벡터로 바꾼다 | `nn.Embedding(V, E)` 조회가 "원-핫 × 가중치 행렬"과 같음을 확인하고, `(B, L)` ID 배열이 `(B, L, E)`가 되는 shape을 추적한다 |
| 순환 층의 한 시점을 손으로 계산한다 | $h_0 = 0$에서 시작해 $h_t = \tanh(x_t W_x + h_{t-1} W_h + b)$를 NumPy로 구현해 `nn.RNN`과 맞추고, 매개변수 수 $EH + H^2 + 2H$와 `output (B, L, H)`·`h_n (1, B, H)`를 구한다 |
| 시간 방향 기울기를 설명한다 | 같은 가중치를 시점마다 쓰므로 가중치 기울기가 시점마다 더해진다는 것과, 미분의 반복 곱이 기울기를 줄이거나 키울 수 있음을 설명하고, 이 장의 조건에서 관측한 첫 입력 기울기의 감소를 표로 읽는다 |
| 길이가 다른 문장을 다룬다 | `lengths = (ids != 0).sum(1)`로 실제 길이를 구하고 `output[arange(B), lengths - 1]`로 마지막 **실제** 시점을 고른다. 패딩 시점도 계산되며 `output[:, -1]`이 패딩 시점이라는 함정을 보인다 |
| LSTM을 계산하고 구분해서 읽는다 | 세 게이트·후보·셀 상태·은닉 상태를 계산해 `nn.LSTM`과 맞추고, 이상화 실험에서는 첫 입력 기울기가 길이와 무관하지만 기본 초기화 LSTM은 여전히 줄어듦을 구분한다 |
| 모델을 조립하고 같은 조건에서 비교한다 | `nn.Module`을 상속한 모델 클래스로 `Embedding → 순환 층 → Linear`를 조립하고, 합성 기억 과제에서 RNN·LSTM을 같은 조건으로 학습해 길이별 정확도를 시드 사이 흔들림과 함께 해석한다 |
| 실제 글(NSMC)에서 기준선과 비교한다 | 결측·빈 문장 처리, 훈련 데이터로만 만든 어휘, `<unk>`, 길이 30 패딩을 거쳐 기준선들과 임베딩 + LSTM의 검증 정확도를 같은 분할로 비교하고 해석한다 |
| 선택 기준표에 줄을 더한다 | 순서가 뜻을 바꾸는 입력일 때 순환 층을 고르는 기준과 한계를 쓴다 |
| 실습 노트북 13을 끝낸다 | [실습/문제/ch13_시퀀스와_RNN.ipynb](/notebooks/ai/문제/ch13_시퀀스와_RNN.ipynb)의 점검 셀이 모두 "통과"를 출력한다(승패가 아니라 shape·일치·계약 조건) |

예상 시간: 원고 2시간 10분, 실습 1시간 30분. 13-9절부터는 영화 리뷰 데이터 NSMC(약 19.5MB)를 한 번 내려받아 두어야 실행된다. 작성 PC(CPU)에서 이 장의 코드를 처음부터 끝까지 실행하는 데 약 1분 30초가 걸렸고, 그중 1분 남짓이 13-8절의 기억 과제 비교다.

## 13-2. 왜 순서를 따로 다루나

**세 번에 나눠 읽기.** 13-3~6절에서는 패딩을 제외한 마지막 단어를 짚고, 시점 하나의 입력과 출력을 그려 본다. 13-7~8절에서는 LSTM이 이전 정보를 얼마나 남기는지 설명하고 기억 과제 결과와 연결한다. 13-9~11절에서는 단어 순서를 섞었을 때 어떤 모델의 점수가 달라질지 먼저 예상하고 실제 리뷰 결과와 비교한다. 13-12절은 계산을 다시 유도할 때 참고한다.

02장 2-7절의 두 문장을 다시 본다. 단어 주머니는 단어마다 개수만 세므로, 단어 목록을 정렬해 같으면 단어 주머니도 같다.

```python
import copy
import csv
import math
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

a = "철수 가 영희 를 도왔다".split()
b = "영희 가 철수 를 도왔다".split()
print(sorted(a) == sorted(b), a == b)               # 단어 주머니는 같고, 순서까지 보면 다르다
```

```output
True False
```

- 두 문장은 단어 주머니로는 같은 벡터다. 그러나 돕는 사람과 도움을 받는 사람이 바뀌었다. 이런 과제에서는 **순서가 뜻을 바꾼다.**
- 예문은 02장처럼 조사를 띄어 쓴 표기다. 원리를 보려고 단어를 나눠 둔 것이다. 13-9절의 실제 리뷰는 띄어쓰기대로 나누므로 "철수가"처럼 조사가 붙은 채로 한 단어가 된다.

순서를 쓰려면 두 번째 문제도 풀어야 한다. 문장마다 단어 수가 다르다. 10장의 MLP는 입력 길이가 정해져 있어야 하고, 단어 주머니는 길이를 어휘 크기로 맞추는 대신 순서를 버렸다.

순서가 있는 값의 나열을 **시퀀스**(sequence)라 한다. 문장(단어의 나열), 하루 동안의 센서 값, 주가가 모두 시퀀스다. 시퀀스를 다루는 고전적인 방법은 사람이 글을 읽는 방식을 흉내 낸다. 왼쪽부터 단어를 하나씩 읽으면서, 지금까지 읽은 내용을 길이가 정해진 벡터 하나로 요약해 들고 간다. 새 단어를 읽을 때마다 "이전 요약 + 새 단어"로 요약을 갱신한다. 이 갱신을 단어마다 **같은 계산**(같은 가중치)으로 반복하므로, 문장이 길든 짧든 같은 층으로 처리할 수 있고 단어의 순서가 요약에 반영된다. 이것이 순환 층의 아이디어다.

![단어를 왼쪽부터 하나씩 읽으며 같은 상자가 요약 벡터를 갱신하고, 마지막 요약이 문장 전체를 대표한다](/figures/ai/ch13_오른쪽읽기.svg)

**그림 설명.** 위쪽 줄에 단어 "철수", "가", "영희", "를", "도왔다"가 왼쪽부터 놓여 있다. 각 단어 아래에 똑같은 모양의 상자("같은 가중치")가 하나씩 있고, 왼쪽 상자에서 오른쪽 상자로 화살표가 이어진다. 화살표 위의 작은 벡터가 요약(은닉 상태)이며, 맨 왼쪽은 0벡터에서 시작한다. 상자는 "이전 요약 + 지금 단어"를 받아 새 요약을 낸다. 맨 오른쪽 상자가 낸 마지막 요약이 문장 전체를 대표하고, 그 위의 `Linear`가 분류 점수를 낸다. 같은 단어가 다른 자리에 오면 그때까지의 요약이 다르므로 결과가 달라질 수 있다.

::quiz{id="ch13-i01"}

## 13-3. 단어를 숫자로: ID와 임베딩

### 원-핫에 가중치 행렬을 곱하면 행 하나를 고른다

02장에서 단어는 어휘 사전의 정수 ID가 되었고, ID는 이름표일 뿐 크기에 뜻이 없어 원-핫으로 바꿨다. 원-핫은 어휘 수 V만큼 길고 거의 모두 0이다. 이 원-핫 `(L, V)`에 가중치 행렬 `(V, E)`를 곱하면 무슨 일이 생기는지 본다. 02장의 어휘(단어 6개 + 패딩 0, V = 7)와 첫 문장 "나는 사과 를 먹었다"(ID `[1, 5, 2, 3]`)를 쓴다.

```python
torch.manual_seed(0)
V, E = 7, 4                                          # 어휘 7개(패딩 0 포함), 단어마다 길이 4인 벡터
W = torch.randn(V, E)                                # (V, E): 단어마다 행 하나
ids = torch.tensor([1, 5, 2, 3])                     # "나는 사과 를 먹었다"
onehot = torch.eye(V)[ids]                           # 단위행렬의 행을 ID로 고른다 → (L, V) = (4, 7)
print(tuple(onehot.shape), "@", tuple(W.shape), "→", tuple((onehot @ W).shape))
print(torch.equal(onehot @ W, W[ids]))               # 원-핫 × 행렬 = ID 번째 행을 고른 것
```

```output
(4, 7) @ (7, 4) → (4, 4)
True
```

원-핫 행 하나는 ID 위치만 1이므로, 행렬곱의 결과는 `W`의 그 ID 번째 행이다. 0을 곱한 나머지 행은 모두 사라진다. 그래서 큰 원-핫 행렬을 만들어 곱할 필요 없이 **행을 바로 골라 오면** 같은 결과다.

단어마다 길이 E인 벡터를 하나씩 두고, 이 벡터를 학습으로 정하는 방법을 **임베딩**(embedding)이라 한다. 02장에서 "단어마다 학습된 벡터"라고 짧게 소개한 것이다. 원-핫(길이 V, 거의 모두 0)과 달리 길이 E(보통 수십~수백)의 값이 모두 쓰이는 짧은 벡터다.

![원-핫 행 하나에 가중치 행렬을 곱하면 그 ID 번째 행이 그대로 나온다](/figures/ai/ch13_임베딩조회.svg)

**그림 설명.** 왼쪽은 "사과"(ID 5)의 원-핫 벡터로, 길이 7 중 5번 칸만 1이다. 가운데는 7×4 가중치 행렬이고 5번 행이 강조되어 있다. 곱하면 오른쪽의 길이 4 벡터가 나오는데, 가중치 행렬의 5번 행과 같다. 아래쪽에 같은 결과를 "ID 5로 5번 행을 바로 조회"하는 화살표로 다시 그렸다. 원-핫 × 행렬은 행 하나를 고르는 것과 같다.

### `nn.Embedding`: 학습되는 조회 표

`nn.Embedding(V, E)`는 `(V, E)` 가중치를 매개변수로 갖고, ID 텐서를 받아 해당 행을 골라 주는 층이다. 가중치의 기본 초기화는 표준정규분포 $N(0, 1)$이다(공식 문서). 값을 위의 `W`로 바꿔 넣고(10장의 `copy_`) 결과를 비교한다.

```python
emb = nn.Embedding(V, E)                             # 가중치 (V, E)
with torch.no_grad():
    emb.weight.copy_(W)                              # 10장처럼 값을 넣어 비교한다
print(torch.equal(emb(ids), onehot @ W))
batch = torch.tensor([[1, 5, 2, 3],
                      [1, 4, 2, 6],
                      [5, 2, 6, 0]])                 # 02장의 (N, L) = (3, 4) ID 배열
print(tuple(batch.shape), "→", tuple(emb(batch).shape))
print("매개변수 수", sum(p.numel() for p in emb.parameters()))
```

```output
True
(3, 4) → (3, 4, 4)
매개변수 수 28
```

- 조회 결과가 원-핫 × 행렬과 정확히 같다.
- ID 배열 `(B, L)`의 원소 하나가 길이 E인 벡터로 바뀌어 `(B, L, E)`가 된다. 02장의 원-핫이 `(N, L, V)`였던 것과 마지막 축만 다르다(V 대신 E).
- 매개변수는 $V \times E = 7 \times 4 = 28$개다. 어휘가 3,000개이고 E가 32면 96,000개다. 임베딩 표는 다른 층처럼 역전파로 학습된다.

### 패딩 행: `padding_idx`

02장에서 짧은 문장 뒤를 패딩 ID 0으로 채웠다. 패딩은 단어가 아니므로 의미 있는 벡터를 배울 필요가 없다. `padding_idx=0`을 주면 0번 행을 0벡터로 만들고, 그 행은 기울기를 받지 않아 학습 중에 바뀌지 않는다(새로 만든 기본 임베딩 기준, 공식 문서).

```python
torch.manual_seed(0)
emb_pad = nn.Embedding(V, E, padding_idx=0)
print(emb_pad.weight[0].tolist(), emb_pad(batch)[2, 3].tolist())   # 0번 행, 세 번째 문장의 패딩 칸
for name, layer in [("padding_idx 없음", nn.Embedding(V, E)), ("padding_idx=0", emb_pad)]:
    layer(batch).sum().backward()                    # 모든 출력의 합에서 역전파
    print(name, "→ 0번 행의 기울기:", layer.weight.grad[0].tolist())
```

```output
[0.0, 0.0, 0.0, 0.0] [0.0, 0.0, 0.0, 0.0]
padding_idx 없음 → 0번 행의 기울기: [1.0, 1.0, 1.0, 1.0]
padding_idx=0 → 0번 행의 기울기: [0.0, 0.0, 0.0, 0.0]
```

- 출력의 합을 미분하면 각 행의 기울기는 그 ID가 배치에 나온 횟수다. 패딩 0은 한 번 나왔으므로 `padding_idx`가 없으면 0번 행도 기울기 1을 받아 학습된다.
- `padding_idx=0`이면 0번 행의 기울기가 0이라 옵티마이저가 바꾸지 않는다.
- `padding_idx`는 패딩 칸의 **입력 벡터**를 0으로 두는 옵션일 뿐이다. 순환 층이 패딩 칸에서도 계산을 하는 문제는 막지 못한다(13-6절).

::quiz{id="ch13-i02"}

### 어휘에 없는 단어: `<unk>`

어휘 사전은 훈련 데이터에서 만든다. 그러면 검증·테스트 문장에는 사전에 없는 단어가 나온다. 03장 3-8절에서 처음 보는 범주를 만났을 때는 범주 목록을 훈련 데이터로 정하고, 처음 보는 범주는 모든 열을 0으로 두었다. 텍스트에서는 보통 **어휘에 없는 단어 전용 ID**를 하나 따로 두고 `<unk>`(unknown)라 부른다. 이 장은 ID 0을 패딩, ID 1을 `<unk>`로 예약하고 실제 단어는 2부터 번호를 준다. 패딩은 "단어가 없는 자리", `<unk>`는 "단어는 있지만 어휘에 없는 자리"라 뜻이 다르다.

파이썬 딕셔너리의 `d.get(키, 기본값)`은 키가 있으면 그 값을, 없으면 기본값을 돌려준다.

```python
word_to_id = {"<pad>": 0, "<unk>": 1, "나는": 2, "사과": 3, "를": 4, "먹었다": 5}
new = "나는 바나나 를 먹었다".split()
print([word_to_id.get(w, 1) for w in new])           # 어휘에 없는 "바나나"는 <unk>(1)
```

```output
[2, 1, 4, 5]
```

"바나나"는 어휘에 없어 1이 되었다. `<unk>`도 임베딩 표의 한 행이므로 학습된다. 다만 모르는 단어가 모두 같은 벡터를 쓰므로, `<unk>`가 많을수록 모델이 볼 수 있는 정보가 줄어든다. 13-9절의 실제 리뷰에서 이 비율을 잰다.

::quiz{id="ch13-i03"}

## 13-4. 순환 층의 한 시점

### 은닉 상태와 갱신 식

13-2절의 "지금까지 읽은 것의 요약"을 **은닉 상태**(hidden state)라 한다. 10장 은닉층의 출력처럼 모델 안에서만 쓰이는 중간 값이라 "은닉"이다. 길이 H인 벡터이고 보통 $h$로 쓴다. 은닉 상태를 시점마다 같은 식으로 갱신하는 층을 **순환 층**(recurrent layer)이라 하고, 순환 층을 쓰는 신경망을 **순환 신경망**(recurrent neural network, RNN)이라 한다. 가장 단순한 순환 층의 갱신 식은 다음과 같다.

$$
h_t = \tanh(x_t W_x + h_{t-1} W_h + b)
$$

- $x_t$: t번째 단어의 벡터(임베딩, 길이 E). $h_{t-1}$: 바로 앞까지의 요약(길이 H).
- $W_x$ `(E, H)`, $W_h$ `(H, H)`, $b$ `(H,)`: **모든 시점이 같은 값을 쓴다.** 시점마다 새 가중치를 두지 않고 하나를 함께 쓰는 것을 **가중치 공유**(weight sharing)라 한다. 12장 CNN이 같은 커널을 모든 위치에 쓴 것과 같은 생각을 시간축에 쓴다.
- 수식의 번호는 1부터 센다. $x_1$이 첫 단어이고, 첫 단어를 읽기 전의 상태 $h_0$은 0벡터다(PyTorch 기본값도 0). 코드의 배열 번호는 0부터 세므로 `x_seq[0]`이 $x_1$이다. 이 장은 둘을 구분하려고, "시점 1·2·3"은 수식처럼 1부터 센 번호로 쓰고, 0부터 센 배열 번호는 "인덱스 t"라고 쓴다. 인덱스 0인 시점이 시점 1이다.
- $\tanh$(10장)는 값을 −1~1로 눌러, 같은 계산을 여러 번 반복해도 상태가 한없이 커지지 않게 한다.

여기서 "상태"는 입력 문장마다 달라지는 계산 중간값이다. 11장 11-8절의 `state_dict`(저장해 두는 매개변수·버퍼 묶음)와는 다른 것이다.

### 손계산: E = 2, H = 3, 단어 3개

소수 한 자리의 작은 가중치로 세 시점을 계산한다.

```python
Wx = np.array([[0.5, -0.3, 0.1],
               [0.2, 0.4, -0.5]])                    # (E, H) = (2, 3)
Wh = np.array([[0.1, 0.2, 0.0],
               [0.0, 0.3, -0.2],
               [0.4, 0.0, 0.1]])                     # (H, H) = (3, 3)
b = np.array([0.0, 0.1, -0.1])                       # (H,)
x_seq = np.array([[1.0, 0.0],
                  [0.0, 1.0],
                  [1.0, 1.0]])                       # 단어 3개, 단어마다 길이 2인 벡터 (L, E)
h = np.zeros(3)                                      # h₀ = 0
for t in range(3):
    z = x_seq[t] @ Wx + h @ Wh + b                   # 지금 단어 + 이전 요약 + 절편
    h = np.tanh(z)
    print(f"시점 {t + 1}: z = {z.round(4)}, h = {h.round(4)}")
```

```output
시점 1: z = [ 0.5 -0.2  0. ], h = [ 0.4621 -0.1974  0.    ]
시점 2: z = [ 0.2462  0.5332 -0.5605], h = [ 0.2414  0.4878 -0.5084]
시점 3: z = [ 0.5208  0.3946 -0.6484], h = [ 0.4783  0.3753 -0.5706]
```

- 시점 1: $h_0 = 0$이라 $h_0 W_h$가 0이다. $x_1 W_x$는 `Wx`의 첫 행 `[0.5, -0.3, 0.1]`이고 절편을 더하면 `[0.5, -0.2, 0.0]`, tanh를 거쳐 `[0.4621, -0.1974, 0.0]`이다.
- 시점 2부터는 앞 상태 $h_{t-1} W_h$가 더해진다. 같은 단어 벡터라도 앞에 무엇을 읽었는지에 따라 $z$가 달라진다. 이것이 순서가 결과에 들어가는 길이다.

### 배치로: `X[:, t, :]`

실제로는 문장 B개를 한꺼번에 계산한다. 입력 `X`는 `(B, L, E)`이고, `X[:, t, :]`(02장 슬라이싱)는 모든 문장에서 인덱스 t인 시점의 단어 벡터 `(B, E)`다. 상태도 `(B, H)`로 문장마다 하나씩 들고 간다.

```python
def rnn_numpy(X, Wx, Wh, b):
    """X (B, L, E) → 시점별 상태 (B, L, H)와 마지막 상태 (B, H)."""
    B, L, _ = X.shape
    h = np.zeros((B, Wh.shape[0]))                   # h₀ = 0, 문장마다 하나
    outs = []
    for t in range(L):
        h = np.tanh(X[:, t, :] @ Wx + h @ Wh + b)    # X[:, t, :]는 인덱스 t인 시점의 (B, E)
        outs.append(h)
    return np.stack(outs, axis=1), h                 # 시점 축(1)으로 쌓는다 → (B, L, H)

out_hand, h_hand = rnn_numpy(x_seq[None], Wx, Wh, b)  # 문장 하나에 배치 축을 붙인다 (1, 3, 2)
print(out_hand.shape, h_hand.shape, np.allclose(h_hand[0], h))
```

```output
(1, 3, 3) (1, 3) True
```

`np.stack(..., axis=1)`은 시점마다 나온 `(B, H)` 배열을 1번 축으로 쌓아 `(B, L, H)`를 만든다. 문장 하나를 배치 축을 붙여 넣으면 손계산의 마지막 상태와 같다.

### `nn.RNN`의 가중치 읽기

PyTorch의 `nn.RNN(E, H)`도 같은 계산을 한다. 가중치 이름과 shape을 본다.

```python
torch.manual_seed(0)
rnn = nn.RNN(2, 3, batch_first=True)                 # 입력 길이 E = 2, 은닉 상태 길이 H = 3
for name, prm in rnn.named_parameters():
    print(name, tuple(prm.shape))
```

```output
weight_ih_l0 (3, 2)
weight_hh_l0 (3, 3)
bias_ih_l0 (3,)
bias_hh_l0 (3,)
```

- `ih`는 입력(input)→은닉(hidden), `hh`는 은닉→은닉, `l0`은 0번 층이다.
- 10장 10-10절의 `nn.Linear`처럼 가중치가 `(출력, 입력)` 방향이다. 그래서 이 장의 $W_x$ `(E, H)`는 `weight_ih_l0.T`, $W_h$는 `weight_hh_l0.T`다.
- 절편이 두 개(`bias_ih_l0`, `bias_hh_l0`)다. 공식 문서의 식은 $\tanh(x_t W_{ih}^\top + b_{ih} + h_{t-1} W_{hh}^\top + b_{hh})$이고, 두 절편은 늘 더해져 쓰이므로 이 장의 $b$는 두 절편의 합이다.

### NumPy와 `nn.RNN` 맞추기

```python
Wx_t = rnn.weight_ih_l0.detach().numpy().T           # (H, E) → (E, H)
Wh_t = rnn.weight_hh_l0.detach().numpy().T           # (H, H) → 전치
b_t = (rnn.bias_ih_l0 + rnn.bias_hh_l0).detach().numpy()   # 절편 두 개의 합
torch.manual_seed(1)
Xb = torch.randn(4, 5, 2)                            # (B, L, E) = (4, 5, 2)
out_np, h_np = rnn_numpy(Xb.numpy(), Wx_t, Wh_t, b_t)
output, h_n = rnn(Xb)                                # 반환값 두 개: 시점별 상태, 마지막 상태
print(tuple(output.shape), tuple(h_n.shape))
print(np.allclose(output.detach().numpy(), out_np, atol=1e-6), np.allclose(h_n[0].detach().numpy(), h_np, atol=1e-6))
print(torch.equal(output[:, -1, :], h_n[0]))
```

```output
(4, 5, 3) (1, 4, 3)
True True
True
```

- NumPy 반복문과 `nn.RNN`이 float32 반올림 차이(허용 오차 `atol=1e-6`) 안에서 같다.
- `nn.RNN`은 두 값을 돌려준다. **`output`은 모든 시점의 상태 `(B, L, H)`**, **`h_n`은 마지막 시점의 상태** `(1, B, H)`다. 맨 앞 축 1은 "층 수 × 방향 수"로, 이 장처럼 한 층·한 방향이면 1이다.
- 한 층·한 방향에서는 `output[:, -1, :]`와 `h_n[0]`이 같다. 둘 다 마지막 시점의 상태다.

### `batch_first`를 빠뜨리면

`nn.RNN`의 기본값은 `batch_first=False`다. 이때는 입력을 `(L, B, E)`, 곧 시점 축이 앞에 오는 모양으로 읽는다. 이 장은 `(B, L, E)`로 통일하므로 `batch_first=True`를 늘 준다. 빠뜨리면 오류가 나지 않는 것이 함정이다.

```python
rnn_tf = nn.RNN(2, 3)                                # batch_first를 빠뜨림
out_tf, h_tf = rnn_tf(Xb)                            # (4, 5, 2)를 (L=4, B=5, E=2)로 읽는다
print(tuple(out_tf.shape), tuple(h_tf.shape))
```

```output
(4, 5, 3) (1, 5, 3)
```

문장 4개를 넣었는데 `h_n`에는 "문장 5개"의 상태가 나왔다. 시점 축과 배치 축이 바뀌어, 길이 5인 문장 4개 대신 길이 4인 시퀀스 5개를 계산한 것이다. shape만 보아도 배치 축이 4가 아니라는 것을 알 수 있으므로, 층을 지날 때마다 shape을 확인한다. 다만 문장 수와 길이가 같으면(B = L) 축이 바뀌어도 shape이 똑같아 이 점검으로는 잡히지 않는다. 그래서 층을 만드는 줄에 `batch_first=True`가 있는지도 직접 확인한다.

### 매개변수 수

$W_x$가 $E \times H$, $W_h$가 $H \times H$, 절편 두 개가 $2H$이므로 매개변수 수는 $EH + H^2 + 2H$다. **문장 길이 L은 식에 없다.** 같은 가중치를 모든 시점에 쓰기 때문이다.

```python
for E_, H_ in [(2, 3), (16, 32), (32, 64)]:
    layer = nn.RNN(E_, H_, batch_first=True)
    print(E_, H_, sum(p.numel() for p in layer.parameters()), E_ * H_ + H_ * H_ + 2 * H_)
```

```output
2 3 21 21
16 32 1600 1600
32 64 6272 6272
```

::quiz{id="ch13-i04"}

::quiz{id="ch13-i05"}

## 13-5. 시간축으로 펼치기와 기울기

### 펼친 계산 그래프

순환 층은 같은 상자를 시점마다 다시 쓰는 반복문이다. 반복을 시점 수만큼 옆으로 풀어 그리면, 층이 L개인 깊은 신경망처럼 보인다. 다른 점은 **모든 층이 같은 가중치($W_x$, $W_h$, $b$)를 쓴다**는 것이다.

![순환 층을 시간축으로 펼치면 같은 W_x·W_h를 쓰는 상자가 L개 이어진 깊은 그래프가 된다](/figures/ai/ch13_시간펼치기.svg)

**그림 설명.** 왼쪽은 상자 하나와 자기 자신으로 돌아오는 화살표(순환)로 그린 순환 층이다. 오른쪽은 같은 층을 시점 1~4로 펼친 그림이다. 아래에서 입력 $x_1, \dots, x_4$가 각 상자로 들어가고, 상자 사이를 $h_0 = 0 \to h_1 \to h_2 \to h_3 \to h_4$ 화살표가 잇는다. 모든 상자에 같은 이름표 $W_x$, $W_h$, $b$가 붙어 있고, 점선으로 이 이름표들이 한 벌의 가중치를 가리킨다. 위쪽에는 역전파가 오른쪽에서 왼쪽으로 상자를 하나씩 거슬러 가는 화살표가 있다. 같은 가중치가 L번 쓰이고, 기울기는 L개 상자를 거쳐 돌아온다.

펼친 그래프에서 역전파는 10장과 똑같이 연쇄 법칙을 출력 쪽부터 적용한다. 시점을 거슬러 올라가므로 **시간 방향 역전파**(backpropagation through time, BPTT)라 부른다. 따로 구현할 것은 없다. `backward()`가 펼친 그래프를 그대로 거슬러 간다.

### 가중치 공유: 기울기는 시점마다 더한다

10장 10-11절 수학 상자에서 "한 변수에서 여러 길로 갈라지면 길마다의 곱을 더한다"고 했다. 순환 가중치 $W_h$는 시점마다 한 번씩, 모두 L번 쓰인다. 그러면 $W_h$의 기울기는 **시점마다 생긴 기울기의 합**이다. 스칼라 순환 $h_t = \tanh(w \, h_{t-1} + x_t)$로 확인한다. 하나의 `w`를 세 시점이 함께 쓰는 경우와, 값은 같지만 시점마다 따로 둔 복사본 세 개를 쓰는 경우를 비교한다.

```python
x_s = [1.0, 0.5, -1.0]                               # 입력 3개(스칼라)
w = torch.tensor(0.5, requires_grad=True)            # 세 시점이 함께 쓰는 가중치
h = torch.tensor(0.0)                                # h₀ = 0
for x in x_s:
    h = torch.tanh(w * h + x)
h.backward()

ws = [torch.tensor(0.5, requires_grad=True) for _ in x_s]   # 값은 같고 시점마다 따로 둔 복사본
h2 = torch.tensor(0.0)
for w_t, x in zip(ws, x_s):
    h2 = torch.tanh(w_t * h2 + x)
h2.backward()
print("함께 쓴 w의 기울기:", round(w.grad.item(), 4))
print("시점별 복사본의 기울기:", [round(w_t.grad.item(), 4) for w_t in ws],
      "합:", round(sum(w_t.grad.item() for w_t in ws), 4))
```

```output
함께 쓴 w의 기울기: 0.6065
시점별 복사본의 기울기: [0.0, 0.1288, 0.4777] 합: 0.6065
```

- 함께 쓴 `w`의 기울기가 시점별 기울기의 합과 같다. `backward()`는 같은 텐서로 여러 길이 모이면 기울기를 더한다(10장 10-3절의 "기울기는 쌓인다"와 같은 원리).
- 시점 1의 기울기는 0이다. $h_0 = 0$이라 $w \, h_0$이 $w$에 따라 변하지 않기 때문이다.

### 한 시점 거슬러 갈 때마다 곱해지는 것

입력 쪽 기울기가 시점을 거슬러 어떻게 전달되는지 식으로 따라간다. 손실(여기서는 마지막 상태의 합)을 $S$라 하고, 시점 $t$ 상태에 대한 기울기를 `g`라 하자. $h_t = \tanh(z_t)$이므로 $z_t$로 가면 tanh 미분 $1 - h_t^2$가 원소별로 곱해지고(10장), $z_t = x_t W_x + h_{t-1} W_h + b$이므로 $h_{t-1}$로 가면 $W_h^\top$이 곱해진다(10장 10-11절의 $\partial L / \partial X = (\partial L / \partial Z) W^\top$). 코드로 쓰면 한 시점 앞으로 넘기는 식은 다음 한 줄이다.

`g_prev = (g * (1 - h_t**2)) @ W_h.T`

같은 방식으로 입력 $x_t$ 쪽 기울기는 `(g * (1 - h_t**2)) @ W_x.T`다. 13-4절의 `nn.RNN`에서 마지막 두 시점에 이 식을 적용하고 autograd와 비교한다. `clone().requires_grad_()`(11장)는 이미 만든 텐서를 복사해 기울기 기록을 켠다.

```python
Xg = Xb.clone().requires_grad_()
output, h_n = rnn(Xg)
output[:, -1, :].sum().backward()                    # S = 마지막 시점 상태의 합

g = np.ones((4, 3))                                  # ∂S/∂h(마지막) = 1
grads = {}
for t in [4, 3]:                                     # 인덱스 4(마지막 시점), 3 순서로 거슬러 간다
    a = g * (1 - out_np[:, t, :] ** 2)               # tanh 미분을 원소별로 곱한다
    grads[t] = a @ Wx_t.T                            # 입력 x_t 쪽 기울기 (B, E)
    g = a @ Wh_t.T                                   # g_prev: 한 시점 앞 상태로 넘긴다
print([np.allclose(grads[t], Xg.grad[:, t, :].numpy(), atol=1e-6) for t in [4, 3]])
```

```output
[True, True]
```

손으로 쓴 두 줄이 autograd와 같다. 한 시점 거슬러 갈 때마다 **(1 − h²)를 원소별로 곱하고 $W_h^\top$을 곱하는 일**이 반복된다. 첫 단어까지 가려면 이 곱을 L − 1번 거친다. $1 - h^2$는 1 이하이고, 곱해지는 행렬이 벡터를 줄이는 쪽이면 기울기는 시점마다 일정 비율로 작아져 거의 0이 될 수 있다. 반대로 키우는 쪽이면 커질 수 있다. 10장 10-11절에서 층을 깊게 쌓을 때 본 기울기 소실과 **기울기 폭발**이 시간 방향으로 나타나는 것이다. 폭발에 대응하는 방법(기울기 클리핑)은 13-8절에서 쓴다.

### 첫 입력의 기울기를 재 본다

정말 줄어드는지 잰다. 측정 방법은 다음과 같이 정한다.

- 입력 `X`는 `(B, T, E) = (64, T, 16)` 실수 텐서이고 기울기 기록을 켠 잎 텐서다. 순환 층은 은닉 32, 한 층·한 방향, `batch_first=True`, 기본 초기화다.
- 마지막 시점 출력의 합 `output[:, -1, :].sum()`에서 `backward()`하고, 시점별 입력 기울기 `X.grad[:, t, :]`의 L2 노름(02장)을 문장마다 구해 배치 평균을 낸다. 첫 입력은 인덱스 `t = 0`, 마지막 입력은 인덱스 `t = T - 1`이다.
- 입력은 층 초기화와 다른 생성기로 길이 40짜리를 한 번 만들고 앞 T개 시점만 쓴다. 그래서 길이만 다르고 첫 입력들은 같다. 같은 시드라면 RNN과 13-7절의 LSTM도 같은 입력을 받는다.
- 정수 ID에서는 이렇게 재지 않는다. ID는 미분할 수 없고, 임베딩 출력은 중간 텐서라 기울기를 보려면 `retain_grad()`(10장)를 따로 불러야 한다. 여기서는 실수 입력을 바로 넣는다.

```python
def first_last_grad(layer_type, T, seed):
    """첫 입력(t=0)과 마지막 입력(t=T-1)의 기울기 크기(배치 평균 L2 노름)."""
    torch.manual_seed(seed)                          # 층 초기화
    layer = layer_type(16, 32, batch_first=True)
    X = torch.randn(64, 40, 16, generator=torch.Generator().manual_seed(seed))[:, :T]   # 입력은 따로 만든다
    X.requires_grad_(True)
    out = layer(X)[0]                                # 반환 묶음의 첫 값 output (64, T, 32)
    out[:, -1, :].sum().backward()
    norms = X.grad.norm(dim=2).mean(dim=0)           # 시점마다 (64,)개 노름의 평균 → (T,)
    return norms[0].item(), norms[-1].item()

for seed in [0, 1, 2]:
    cells = [first_last_grad(nn.RNN, T, seed) for T in [5, 10, 20, 40]]
    print(f"RNN 시드 {seed}: " + ", ".join(f"T={T} {f:.1e}/{l:.1e}" for T, (f, l) in zip([5, 10, 20, 40], cells)))
```

```sample
RNN 시드 0: T=5 1.2e-01/1.9e+00, T=10 2.9e-03/1.9e+00, T=20 5.8e-06/1.9e+00, T=40 3.3e-11/1.8e+00
RNN 시드 1: T=5 2.0e-01/1.8e+00, T=10 6.5e-03/1.8e+00, T=20 7.0e-06/1.8e+00, T=40 3.4e-11/1.8e+00
RNN 시드 2: T=5 9.1e-02/1.7e+00, T=10 5.2e-03/1.8e+00, T=20 4.2e-06/1.8e+00, T=40 6.9e-12/1.8e+00
```

값은 "첫 입력 기울기 / 마지막 입력 기울기"다.

- 작성 PC에서 마지막 입력의 기울기는 길이와 관계없이 약 1.7~1.9로 거의 같았다.
- 첫 입력의 기울기는 길이가 늘수록 급격히 작아졌다. T = 5에서 약 0.09~0.2, T = 10에서 약 0.003~0.007, T = 20에서 약 0.000004~0.000007, T = 40에서 약 $10^{-11}$ 수준이었다. 세 시드 모두 방향이 같았다.
- T = 40에서 첫 입력의 기울기는 마지막 입력의 수백억~수천억 분의 1이다.
- 이 표는 **입력**에 대한 기울기다. 가중치의 기울기는 시점마다 생긴 항의 합인데(13-12절), 앞 시점의 항에는 이렇게 작아진 기울기가 곱해진다. 그래서 첫 단어와 정답을 잇는 방향으로 가중치를 바꾸는 신호가 거의 0이다. 학습 신호가 첫 단어까지 거의 오지 않는다는 말은 이 뜻이다.
- 이 표는 **이 조건(은닉 32, 기본 초기화, 이 입력 생성 규칙)에서 관측한 값**이다. 모든 RNN과 초기화에서 기울기가 꼭 이렇게 줄어든다는 보장은 아니다. 가중치가 크면 반대로 커질 수도 있다.

::quiz{id="ch13-i06"}

::quiz{id="ch13-i07"}

## 13-6. 길이와 패딩

### 실제 길이와 마지막 실제 시점

문장을 배치로 묶으려면 02장처럼 짧은 문장의 오른쪽을 0으로 채운다. 그러면 `(B, L)` 배열에서 **마지막 칸(`[:, -1]`)이 실제 단어가 아닌 문장이 생긴다.** 각 문장의 실제 길이는 0이 아닌 칸의 개수다. 02장의 불리언 마스크를 만들고, 05장처럼 `sum`으로 True의 개수를 센다(10장의 `dim`·`axis` 대응).

```python
ids = torch.tensor([[3, 5, 2, 0, 0],
                    [4, 1, 6, 2, 7],
                    [5, 2, 0, 0, 0]])                # 오른쪽 0 패딩, (B, L) = (3, 5)
valid = ids != 0                                     # 유효 위치 표시 (B, L): True = 실제 단어
lengths = valid.sum(1)                               # 문장마다 실제 길이
print(valid)
print(lengths, lengths - 1)
```

```output
tensor([[ True,  True,  True, False, False],
        [ True,  True,  True,  True,  True],
        [ True,  True, False, False, False]])
tensor([3, 5, 2]) tensor([2, 4, 1])
```

`valid`는 실제 단어 자리를 True로 표시한 `(B, L)` 불리언 배열이다. 이 장은 이것을 **유효 위치 표시**라 부른다(True가 "유효"라는 뜻임을 기억해 둔다). 마지막 실제 단어의 번호는 0부터 세므로 `lengths - 1`이다. 두 번째 문장의 ID 1(`<unk>`)은 어휘에 없을 뿐 실제 단어이므로 길이에 센다.

이제 문장마다 다른 시점을 골라야 한다. 08장의 `[np.arange(len(X)), labels]`와 12장의 `p[torch.arange(2), y]`처럼, 행 번호 배열과 열 번호 배열을 함께 넣으면 짝지어 하나씩 고른다. 3차원 `(B, L, H)`에 `[행 번호, 시점 인덱스]`를 넣으면 짝마다 길이 H인 벡터 하나가 나와 `(B, H)`가 된다. 값이 어디서 왔는지 보이도록 0부터 번호를 채운 배열로 확인한다.

```python
out_toy = torch.arange(3 * 5 * 2).reshape(3, 5, 2)   # (B, L, H) 자리마다 번호
print(out_toy[torch.arange(3), lengths - 1])         # 문장 0의 인덱스 2, 문장 1의 인덱스 4, 문장 2의 인덱스 1
print(out_toy[:, -1])                                # 모든 문장의 인덱스 4(마지막 칸)
```

```output
tensor([[ 4,  5],
        [18, 19],
        [22, 23]])
tensor([[ 8,  9],
        [18, 19],
        [28, 29]])
```

- 첫 결과는 문장마다 마지막 **실제** 시점의 벡터다. 문장 0은 `out_toy[0, 2]`, 문장 2는 `out_toy[2, 1]`이다.
- `[:, -1]`은 모든 문장의 4번 칸을 고른다. 문장 0과 2에서는 패딩 칸이다.

### 순환 층은 패딩 칸도 계산한다

패딩 칸의 입력은 `padding_idx=0` 덕분에 0벡터다. 그래도 순환 층은 그 칸에서 계산을 멈추지 않는다. 식 $h_t = \tanh(0 \cdot W_x + h_{t-1} W_h + b)$에 앞 상태와 절편이 남아 있어서 상태가 계속 바뀐다.

```python
torch.manual_seed(0)
emb8 = nn.Embedding(8, 4, padding_idx=0)
rnn8 = nn.RNN(4, 6, batch_first=True)
with torch.no_grad():
    x8 = emb8(ids)                                   # (3, 5, 4)
    out8, _ = rnn8(x8)                               # (3, 5, 6)
print(torch.equal(x8[0, 3], torch.zeros(4)))         # 문장 0의 인덱스 3: 입력은 0벡터
print(torch.allclose(out8[0, 2], out8[0, 3]), torch.allclose(out8[0, 3], out8[0, 4]))   # 상태는 계속 바뀐다
```

```output
True
False False
```

패딩 칸 입력이 0인데도 문장 0의 상태가 인덱스 2→3→4에서 계속 바뀌었다. 그래서 `output[:, -1]`을 문장의 요약으로 쓰면, 짧은 문장일수록 패딩을 여러 번 더 거친 상태를 쓰게 된다.

### 패딩 길이를 바꿔도 같아야 한다

같은 문장을 길이 5와 길이 8로 패딩해 넣어 본다. 문장의 뜻은 같으므로 요약도 같아야 한다.

```python
def summaries(ids):
    """(마지막 실제 시점의 상태, 마지막 칸의 상태)."""
    with torch.no_grad():
        out, _ = rnn8(emb8(ids))
    lengths = (ids != 0).sum(1)
    return out[torch.arange(len(ids)), lengths - 1], out[:, -1]

real5, last5 = summaries(torch.tensor([[3, 5, 2, 0, 0]]))
real8, last8 = summaries(torch.tensor([[3, 5, 2, 0, 0, 0, 0, 0]]))
print("lengths - 1:", torch.allclose(real5, real8), "/ [:, -1]:", torch.allclose(last5, last8))
```

```output
lengths - 1: True / [:, -1]: False
```

`lengths - 1`로 고르면 패딩을 얼마나 붙였는지와 관계없이 같은 요약이 나온다. `[:, -1]`로 고르면 패딩 길이에 따라 요약이 달라진다. 배치를 어떻게 묶었는지가 예측을 바꾸는 셈이다.

![오른쪽 패딩 문장에서 [:, -1]은 패딩 칸을 가리키고, lengths - 1은 마지막 실제 단어를 가리킨다](/figures/ai/ch13_패딩_함정.svg)

**그림 설명.** 길이 5인 칸 세 줄이 위아래로 있다. 위 줄은 ID `3 5 2 0 0`, 가운데 `4 1 6 2 7`, 아래 `5 2 0 0 0`이고, 0인 칸은 회색이다. 각 칸 위에 은닉 상태를 뜻하는 작은 동그라미가 있으며, 회색 칸 위의 동그라미도 색이 바뀌어 "패딩 칸에서도 상태가 갱신됨"을 나타낸다. 맨 오른쪽 열 전체를 가리키는 빨간 화살표에 `[:, -1]`, 줄마다 마지막 실제 칸(0부터 센 인덱스 2, 4, 1)을 가리키는 초록 화살표에 `lengths - 1`이 붙어 있다. 위·아래 줄에서 두 화살표가 서로 다른 칸을 가리킨다.

### 길이 0인 문장

실제 길이가 0인 문장(모든 칸이 패딩)이 섞이면 어떻게 될까.

```python
empty = torch.tensor([[0, 0, 0, 0, 0]])
n = (empty != 0).sum(1)
print(n, n - 1, torch.equal(out_toy[torch.arange(1), n - 1], out_toy[:1, -1]))
```

```output
tensor([0]) tensor([-1]) True
```

`lengths - 1`이 −1이 되고, −1은 파이썬 인덱싱에서 마지막 칸이므로 **오류 없이 패딩 칸을 고른다.** 그래서 13-9절에서 빈 문장을 미리 빼고 `1 ≤ lengths ≤ 30`을 `assert`로 점검한다.

패딩 칸의 계산 자체를 건너뛰게 하는 PyTorch 기능(`pack_padded_sequence`)도 있다. 이 장은 쓰지 않고, 마지막 실제 시점을 고르는 방법으로 다룬다. 오른쪽 패딩에서 마지막 실제 시점까지의 계산은 패딩의 영향을 받지 않으므로 같은 결과를 얻는다.

::quiz{id="ch13-i08"}

## 13-7. LSTM

### 보존량을 조절하는 곱: 스칼라부터

13-5절에서 기울기가 줄어든 이유는 상태를 매번 $\tanh$와 $W_h$로 **새로 만들기** 때문이었다. 다른 방법을 생각해 본다. 상태를 새로 만들지 않고, "이전 값을 얼마나 남길지"와 "새 값을 얼마나 더할지"만 정하면 어떨까.

$c = f \cdot c_{\text{prev}} + i \cdot g$

$f$와 $i$는 0~1 사이 수다. $f = 1$, $i = 0$이면 이전 값을 그대로 남기고, $f = 0$, $i = 1$이면 새 값 $g$로 바꾼다.

```python
c_prev = 2.0
for f, i, g in [(0.9, 0.1, 0.5), (1.0, 0.0, -0.7), (0.0, 1.0, -0.7)]:
    print(f"f={f}, i={i}, g={g}: c = {f}×{c_prev} + {i}×{g} = {f * c_prev + i * g:.2f}")
```

```output
f=0.9, i=0.1, g=0.5: c = 0.9×2.0 + 0.1×0.5 = 1.85
f=1.0, i=0.0, g=-0.7: c = 1.0×2.0 + 0.0×-0.7 = 2.00
f=0.0, i=1.0, g=-0.7: c = 0.0×2.0 + 1.0×-0.7 = -0.70
```

둘째 줄처럼 $f = 1$, $i = 0$이면 $c$는 그대로 2.00이다. 이 경우 $\partial c / \partial c_{\text{prev}} = f = 1$이라, 이 길을 따라 거슬러 가는 기울기에는 1이 곱해질 뿐 줄지 않는다. 0~1 사이 수를 곱해 통과시키는 양을 조절하는 장치를 **게이트**(gate)라 한다. 문처럼 열고 닫는 두 상태만 있는 것이 아니라, 0~1 사이 값으로 얼마나 통과시킬지를 정한다.

### 벡터에서는 원소별 곱

실제 상태는 벡터이므로 게이트도 벡터이고, 원소마다 따로 곱한다. 10장 10-7절에서 본 원소별 곱 `*`(수식 ⊙)이다. 행렬곱 `@`와 다르다.

```python
f_vec = np.array([1.0, 0.5, 0.0])                    # 원소마다 남길 비율
c_vec = np.array([2.0, 2.0, 2.0])
print(f_vec * c_vec, f_vec @ c_vec)                  # 원소별 곱 (3,) / 내적 (스칼라)
```

```output
[2. 1. 0.] 3.0
```

첫 원소는 그대로, 둘째는 절반, 셋째는 지운다. 원소마다 다른 비율로 남길 수 있다.

### LSTM의 식: 세 게이트와 후보

**장단기 메모리**(long short-term memory, LSTM)는 이 생각을 순환 층에 넣은 구조다. 은닉 상태 $h$ 외에 **셀 상태**(cell state) $c$를 하나 더 들고 다니며, 셀 상태는 위의 덧셈 식으로 갱신한다. 시점마다 다음을 계산한다. $\sigma$는 시그모이드(06장)로 값을 0~1로 만든다.

- 입력 게이트(input gate) $i_t = \sigma(x_t W_{xi} + h_{t-1} W_{hi} + b_i)$: 새 후보를 얼마나 더할지
- 망각 게이트(forget gate) $f_t = \sigma(x_t W_{xf} + h_{t-1} W_{hf} + b_f)$: 이전 셀 상태를 얼마나 남길지
- 후보 $g_t = \tanh(x_t W_{xg} + h_{t-1} W_{hg} + b_g)$: 더할 새 내용(−1~1). 공식 문서는 이것을 cell gate라 부르지만, 0~1 비율을 곱하는 게이트가 아니라 더할 값이다
- 출력 게이트(output gate) $o_t = \sigma(x_t W_{xo} + h_{t-1} W_{ho} + b_o)$: 셀 상태를 얼마나 내보낼지

$$
c_t = f_t \odot c_{t-1} + i_t \odot g_t, \qquad h_t = o_t \odot \tanh(c_t)
$$

- 게이트는 **세 개**(입력·망각·출력)이고, 후보 $g_t$는 게이트가 아니라 더할 내용이다. 네 가지 모두 "입력 + 이전 은닉 상태"의 선형 계산을 거치므로 **가중치 묶음은 네 개**다.
- $h_0$과 $c_0$은 0벡터에서 시작한다.
- 출력과 다음 시점으로 넘기는 상태는 $h_t$다. $c_t$는 LSTM 안에서만 이어진다.

![셀 상태가 위쪽 수평선을 따라 곱(망각 게이트)과 덧셈(입력 게이트 × 후보)만 거쳐 흐르고, 출력 게이트가 h를 만든다](/figures/ai/ch13_LSTM_셀.svg)

**그림 설명.** 상자 하나가 LSTM의 한 시점이다. 위쪽을 가로지르는 굵은 선이 셀 상태 $c_{t-1} \to c_t$의 길이고, 이 선 위에는 원소별 곱(⊙, 망각 게이트 $f_t$)과 덧셈(+, $i_t \odot g_t$) 두 개만 있다. 아래쪽에서 $x_t$와 $h_{t-1}$이 들어와 네 갈래로 나뉘어 σ(망각 게이트 $f_t$), σ(입력 게이트 $i_t$), tanh(후보 $g_t$), σ(출력 게이트 $o_t$)를 만든다. 오른쪽에서 $c_t$가 tanh를 거쳐 $o_t$와 원소별로 곱해져 $h_t$가 된다. 셀 상태의 길에는 $W_h$ 곱과 tanh가 없다는 점이 13-5절의 순환 층과 다르다.

### `nn.LSTM`의 가중치: 네 묶음, 저장 순서 i·f·g·o

```python
torch.manual_seed(0)
lstm = nn.LSTM(2, 3, batch_first=True)               # E = 2, H = 3
for name, prm in lstm.named_parameters():
    print(name, tuple(prm.shape))
print("매개변수 수", sum(p.numel() for p in lstm.parameters()), "=", 4 * (2 * 3 + 3 * 3 + 2 * 3))
print("GRU weight_ih_l0", tuple(nn.GRU(2, 3).weight_ih_l0.shape))
```

```output
weight_ih_l0 (12, 2)
weight_hh_l0 (12, 3)
bias_ih_l0 (12,)
bias_hh_l0 (12,)
매개변수 수 84 = 84
GRU weight_ih_l0 (9, 2)
```

- 가중치의 첫 축이 $4H = 12$다. 네 묶음을 세로로 이어 붙여 한 번에 계산한다. 공식 문서의 저장 순서는 **i, f, g, o**(입력 게이트, 망각 게이트, 후보, 출력 게이트)다. 위에서 설명한 i·f·g·o 순서 그대로 이어 붙어 있으므로, 잘라 쓸 때 이 순서대로 H행씩 나눈다.

| 묶음 | 행 범위(H = 3) | 활성화 |
|---|---|---|
| i 입력 게이트 | 0~2 (`0:H`) | 시그모이드 |
| f 망각 게이트 | 3~5 (`H:2H`) | 시그모이드 |
| g 후보 | 6~8 (`2H:3H`) | tanh |
| o 출력 게이트 | 9~11 (`3H:4H`) | 시그모이드 |

- 매개변수 수는 순환 층의 네 배, $4(EH + H^2 + 2H)$다. `nn.LSTM(32, 64)`이면 $4 \times 6{,}272 = 25{,}088$개다.
- (선택) **GRU**(gated recurrent unit)는 게이트를 둘로 줄이고 셀 상태를 은닉 상태와 합친 변형이다. 묶음이 세 개라 `weight_ih_l0`이 `(3H, E)`다. 이 장은 LSTM만 다룬다.

### NumPy와 `nn.LSTM` 맞추기

```python
def sigmoid(z):
    return 1 / (1 + np.exp(-z))

def lstm_numpy(X, Wx, Wh, b):
    """X (B, L, E) → 시점별 h (B, L, H), 마지막 h, 마지막 c."""
    B, L, _ = X.shape
    H = Wh.shape[0]
    h, c = np.zeros((B, H)), np.zeros((B, H))        # h₀ = c₀ = 0
    outs = []
    for t in range(L):
        z = X[:, t, :] @ Wx + h @ Wh + b             # (B, 4H): i·f·g·o 네 묶음을 한 번에
        i = sigmoid(z[:, 0:H])                       # 입력 게이트
        f = sigmoid(z[:, H:2 * H])                   # 망각 게이트
        g = np.tanh(z[:, 2 * H:3 * H])               # 후보
        o = sigmoid(z[:, 3 * H:4 * H])               # 출력 게이트
        c = f * c + i * g                            # 셀 상태: 원소별 곱과 덧셈
        h = o * np.tanh(c)
        outs.append(h)
    return np.stack(outs, axis=1), h, c

Wx_l = lstm.weight_ih_l0.detach().numpy().T          # (4H, E) → (E, 4H)
Wh_l = lstm.weight_hh_l0.detach().numpy().T
b_l = (lstm.bias_ih_l0 + lstm.bias_hh_l0).detach().numpy()
out_l, h_l, c_l = lstm_numpy(Xb.numpy(), Wx_l, Wh_l, b_l)
output, (h_n, c_n) = lstm(Xb)                        # LSTM은 (output, (h_n, c_n))을 돌려준다
print(tuple(output.shape), tuple(h_n.shape), tuple(c_n.shape))
print(np.allclose(output.detach().numpy(), out_l, atol=1e-6), np.allclose(h_n[0].detach().numpy(), h_l, atol=1e-6),
      np.allclose(c_n[0].detach().numpy(), c_l, atol=1e-6))
```

```output
(4, 5, 3) (1, 4, 3) (1, 4, 3)
True True True
```

- 세 결과 모두 허용 오차 안에서 같다. 가중치를 전치하고 절편 두 개를 더하는 규칙은 13-4절 순환 층과 같고, 네 묶음을 i·f·g·o 순서로 잘랐다.
- `nn.LSTM`은 `(output, (h_n, c_n))`을 돌려준다. 마지막 은닉 상태와 마지막 셀 상태가 괄호로 한 번 더 묶여 있다.

::quiz{id="ch13-i09"}

### 이상화 실험: 게이트를 고정하면

셀 상태의 덧셈 길이 정말 기울기를 지키는지 확인한다. 실제 게이트 대신 숫자를 넣는다. 첫 시점에는 $i = 1$, $f = 0$으로 후보 $g_1$을 셀 상태에 **기록**하고, 그 뒤 모든 시점에는 $f = 1$, $i = 0$, $o = 1$로 고정한다. 그러면 $c_T = c_1 = g_1$이고 $h_T = \tanh(g_1)$이라, 길이 T와 관계없이 마지막 상태가 첫 입력에서 바로 정해진다. 처음부터 $i = 0$으로 두면 첫 입력이 기록조차 되지 않아 기울기가 0이 되므로, 첫 시점의 기록 단계가 필요하다.

시그모이드의 출력은 정확히 0이나 1이 될 수 없으므로 이것은 **실제 LSTM이 아니라 이상화한 계산**이다. 셀 상태의 덧셈 길이 무엇을 할 수 있는지 보여 주는 실험이다. 가중치는 기본 초기화 `nn.LSTM`의 후보 묶음(g)을 그대로 쓰고, 측정 방법은 13-5절과 같다.

```python
def ideal_first_grad(T, seed=0):
    """첫 시점에 g를 기록(i=1, f=0)하고 이후 f=1, i=0, o=1로 고정한 이상화 LSTM의 첫 입력 기울기."""
    torch.manual_seed(seed)
    layer = nn.LSTM(16, 32, batch_first=True)
    H = 32
    Wx, Wh = layer.weight_ih_l0.T, layer.weight_hh_l0.T
    b = layer.bias_ih_l0 + layer.bias_hh_l0
    X = torch.randn(64, 40, 16, generator=torch.Generator().manual_seed(seed))[:, :T]
    X.requires_grad_(True)
    h, c = torch.zeros(64, H), torch.zeros(64, H)
    for t in range(T):
        z = X[:, t, :] @ Wx + h @ Wh + b
        g = torch.tanh(z[:, 2 * H:3 * H])            # 후보 묶음만 쓴다
        f, i, o = (0.0, 1.0, 1.0) if t == 0 else (1.0, 0.0, 1.0)   # 게이트를 숫자로 고정
        c = f * c + i * g
        h = o * torch.tanh(c)
    h.sum().backward()                               # S = 마지막 상태의 합
    return X.grad[:, 0, :].norm(dim=1).mean().item()

ideal = [ideal_first_grad(T) for T in [5, 10, 20, 40]]
print("이상화 LSTM 첫 입력:", [f"{v:.4f}" for v in ideal])
```

```sample
이상화 LSTM 첫 입력: ['1.7334', '1.7334', '1.7334', '1.7334']
```

작성 PC에서 첫 입력의 기울기가 T = 5, 10, 20, 40 모두 같은 값이었다. 셀 상태의 길에서는 $\partial c_T / \partial c_1 = f_T \cdots f_2 = 1$이라, 시점을 거슬러 가며 줄어드는 곱이 없다. 값이 1인 것은 아니다. 첫 시점의 $\tanh$ 두 번과 $W_x$가 정한 값이 길이와 관계없이 그대로 전달될 뿐이다.

### 기본 초기화 LSTM은 여전히 줄어든다

그러면 실제 `nn.LSTM`도 기울기가 줄지 않을까? 13-5절의 측정을 그대로 LSTM에 적용한다.

```python
for seed in [0, 1, 2]:
    cells = [first_last_grad(nn.LSTM, T, seed) for T in [5, 10, 20, 40]]
    print(f"LSTM 시드 {seed}: " + ", ".join(f"T={T} {f:.1e}/{l:.1e}" for T, (f, l) in zip([5, 10, 20, 40], cells)))
```

```sample
LSTM 시드 0: T=5 4.0e-02/5.1e-01, T=10 3.2e-03/5.0e-01, T=20 1.7e-05/5.1e-01, T=40 8.5e-10/5.0e-01
LSTM 시드 1: T=5 6.4e-02/4.3e-01, T=10 7.9e-03/4.3e-01, T=20 7.7e-05/4.1e-01, T=40 9.2e-09/4.2e-01
LSTM 시드 2: T=5 6.1e-02/5.1e-01, T=10 4.9e-03/5.4e-01, T=20 4.6e-05/5.2e-01, T=40 6.7e-09/5.3e-01
```

- 작성 PC에서 기본 초기화 LSTM의 첫 입력 기울기도 길이가 늘수록 크게 줄었다. T = 40에서 $10^{-9}$~$10^{-8}$ 수준이다. 마지막 입력의 기울기(약 0.4~0.5)와 비교하면 약 1천만 분의 1 이하다(시드에 따라 수천만~수억 분의 1). RNN(약 $10^{-11}$)보다는 덜 줄었지만 여전히 거의 0이다.
- 같은 시드끼리는 RNN과 LSTM이 같은 입력을 받으므로(13-5절) 짝지어 비교할 수 있다. T = 5에서는 LSTM이 RNN의 약 0.3~0.7배로 작았고, T = 10에서는 약 0.9~1.2배로 비슷했으며, T = 20에서는 약 3~11배, T = 40에서는 약 26~970배 컸다. 길이가 길수록 LSTM이 덜 줄었다.
- 이유는 게이트 값이다. 기본 초기화에서 게이트의 선형 계산 값은 대체로 0 주변에 흩어져 있고, 시그모이드(0) = 0.5다. 망각 게이트가 0.5 안팎이면 셀 상태의 길에서도 시점마다 0.5 안팎이 곱해진다. 0.5를 39번 곱하면 약 $2 \times 10^{-12}$이다(실제 게이트 값은 0.5 주변에 흩어지고 다른 길도 있으므로 측정값과 똑같지는 않다).
- 정리하면 셀 상태의 덧셈 길은 기울기를 **보존할 수 있는 구조**다. 실제로 보존하려면 망각 게이트가 1 가까이 열려야 하고, 그것은 학습으로 얻어야 하는 능력이다. LSTM이라고 해서 기울기 소실이 저절로 사라지지는 않는다.
- 그래서 실무에서는 망각 게이트의 절편을 1로 초기화해 학습 초기부터 게이트를 열어 두는 처방을 쓴다(Jozefowicz 외 2015). 시그모이드(1)은 약 0.73이다. PyTorch는 이렇게 초기화하지 않으므로, 쓰려면 두 절편의 망각 게이트 구간(`H:2H`)의 합이 1이 되게 직접 채운다(예: `bias_ih_l0[H:2H]`을 1, `bias_hh_l0[H:2H]`을 0으로).

![첫 입력의 기울기 크기가 길이에 따라 RNN과 기본 LSTM은 급격히 줄고, 이상화 LSTM은 일정하다](/figures/ai/ch13_기울기_길이.svg)

**그림 설명.** 가로축은 길이 T(5, 10, 20, 40), 세로축은 첫 입력 기울기의 크기(배치 평균 L2 노름)이고 로그 눈금이다($10^{-12}$~$10^{1}$). 세 선은 작성 PC의 시드 0 결과다. RNN(파랑)은 약 0.12, 0.0029, $5.8 \times 10^{-6}$, $3.3 \times 10^{-11}$로 거의 직선으로 내려간다. 기본 초기화 LSTM(빨강)은 약 0.040, 0.0032, $1.7 \times 10^{-5}$, $8.5 \times 10^{-10}$로 역시 내려간다. 이상화 LSTM(초록 점선, "이상화: 실제 LSTM 아님" 표시)은 네 길이 모두 약 1.73으로 수평선이다. 시드 1·2의 RNN·LSTM 값은 같은 색의 옅은 점으로 함께 찍었다. 이 장의 조건에서 관측한 값이다.

::quiz{id="ch13-i10"}

## 13-8. 모델 조립과 기억 과제

### 모델 클래스: 튜플을 돌려주는 층을 잇는다

임베딩 → 순환 층 → `Linear`를 이어 분류 모델을 만들려 한다. 10~12장처럼 `nn.Sequential`에 넣어 본다.

```python
seq_model = nn.Sequential(nn.Embedding(11, 16), nn.RNN(16, 32, batch_first=True), nn.Linear(32, 10))
try:
    seq_model(torch.tensor([[3, 1, 4, 1, 5]]))
except TypeError as e:
    print("오류:", e)
```

```output
오류: linear(): argument 'input' (position 1) must be Tensor, not tuple
```

`nn.Sequential`은 앞 층의 출력을 그대로 다음 층에 넘긴다. 그런데 순환 층은 `(output, h_n)` **튜플**을 돌려주므로 `Linear`가 텐서 대신 튜플을 받아 오류가 났다. 튜플을 풀고, 마지막 실제 시점을 고르는 일을 층 사이에 넣어야 한다. 그럴 때는 모델을 클래스로 직접 만든다.

11장 11-4절에서 `Dataset`을 상속해 클래스를 만들었다. 모델도 같은 방법으로 `nn.Module`을 상속해 만든다. 두 메서드를 쓴다.

- `__init__`: 쓸 층을 만들어 `self.이름`에 저장한다. 맨 처음에 `super().__init__()`을 부른다. `super()`는 물려준 클래스(`nn.Module`)를 가리키고, 그 `__init__`이 매개변수를 등록할 준비를 한다.
- `forward`: 입력을 받아 출력을 계산하는 순서를 쓴다. `model(ids)`처럼 모델을 함수처럼 부르면 `forward`가 실행된다.

```python
class SeqClassifier(nn.Module):
    """Embedding → 순환 층 → 마지막 실제 시점 → Linear."""
    def __init__(self, rnn_type, vocab_size, emb_dim, hidden, n_out):
        super().__init__()                           # nn.Module의 준비를 먼저 한다
        self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.rnn = rnn_type(emb_dim, hidden, batch_first=True)    # nn.RNN 또는 nn.LSTM
        self.head = nn.Linear(hidden, n_out)

    def forward(self, ids):                          # ids: (B, L) 정수
        output, _ = self.rnn(self.emb(ids))          # 튜플을 푼다(RNN의 h_n, LSTM의 (h_n, c_n)은 버린다)
        lengths = (ids != 0).sum(1)
        last = output[torch.arange(len(ids)), lengths - 1]       # 마지막 실제 시점 (B, H)
        return self.head(last)                       # 점수 (B, n_out)

torch.manual_seed(0)
model = SeqClassifier(nn.RNN, 11, 16, 32, 10)
for name, prm in model.named_parameters():
    print(name, tuple(prm.shape))
print("매개변수 수", sum(p.numel() for p in model.parameters()),
      "/ LSTM이면", sum(p.numel() for p in SeqClassifier(nn.LSTM, 11, 16, 32, 10).parameters()))
print(tuple(model(torch.tensor([[3, 1, 4, 1, 5], [2, 7, 0, 0, 0]])).shape))
```

```output
emb.weight (11, 16)
rnn.weight_ih_l0 (32, 16)
rnn.weight_hh_l0 (32, 32)
rnn.bias_ih_l0 (32,)
rnn.bias_hh_l0 (32,)
head.weight (10, 32)
head.bias (10,)
매개변수 수 2106 / LSTM이면 6906
(2, 10)
```

- `self.emb`, `self.rnn`, `self.head`에 저장한 층의 매개변수가 `emb.weight`, `rnn.weight_ih_l0`처럼 이름이 붙어 모두 등록되었다. 그래서 `model.parameters()`를 옵티마이저에 넘기면 세 층이 함께 학습된다.
- `forward`에서 13-4절의 튜플 풀기와 13-6절의 마지막 실제 시점 고르기를 한다. 패딩이 섞인 둘째 문장도 실제 길이 2의 마지막 시점을 쓴다.
- 같은 클래스에 `nn.LSTM`을 넘기면 LSTM 모델이 된다. LSTM의 반환값 `(output, (h_n, c_n))`도 첫 값이 `output`이라 같은 코드로 풀린다.

층을 `self`에 저장하는 이유와 `super().__init__()`이 필요한 이유를 반대 경우로 확인한다.

```python
class InList(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = [nn.Linear(2, 3)]              # 파이썬 리스트에 담으면 등록되지 않는다

class NoSuper(nn.Module):
    def __init__(self):
        self.lin = nn.Linear(2, 3)                   # super().__init__()을 빠뜨림

print("리스트에 담은 층의 매개변수 수:", sum(p.numel() for p in InList().parameters()))
try:
    NoSuper()
except AttributeError as e:
    print("오류:", e)
```

```output
리스트에 담은 층의 매개변수 수: 0
오류: cannot assign module before Module.__init__() call
```

- `Linear(2, 3)`에는 매개변수가 9개 있지만, 파이썬 리스트에 담으면 `nn.Module`이 찾지 못해 0개로 센다. 옵티마이저에 넘어가지 않으므로, 오류는 나지 않지만 그 층은 **학습되지 않는다**. 층은 `self.이름`에 하나씩 저장한다.
- `super().__init__()`을 빠뜨리면 층을 저장하는 순간 오류가 난다.

### 합성 기억 과제: 규칙과 계약

순환 층이 먼 과거를 기억할 수 있는지 보려고, 정답이 **첫 단어에만** 달린 과제를 만든다. 규칙은 이렇다.

- 입력은 길이 T인 숫자열이고, 각 칸은 숫자 1~10 중 하나를 같은 확률로 뽑는다. **0은 패딩용으로 비워 둔다.** 이 과제의 숫자열은 길이가 모두 같아 패딩이 나타나지 않는다.
- 정답은 **첫 숫자 − 1**(0~9)이다. 나머지 T − 1개 숫자는 정답과 관계없다.
- 모델은 `SeqClassifier(…, vocab_size=11, emb_dim=16, hidden=32, n_out=10)`이다. 임베딩은 ID 0~10을 받으므로 11행이다. 출력은 범주 10개의 점수 `(B, 10)`, 정답은 `(B,)` long, 손실은 12장의 `CrossEntropyLoss`다.

마지막 상태로 첫 숫자를 맞히려면 T − 1번의 갱신을 거치는 동안 첫 숫자를 지켜야 한다. 13-5절의 표에서 첫 입력의 기울기가 길이에 따라 급격히 줄었으므로, 길이가 길수록 어려울 것이라 예상할 수 있다.

`torch.randint(낮은 값, 높은 값, shape)`은 낮은 값 이상, 높은 값 **미만**의 정수 난수를 만든다.

```python
def make_memory_data(n, T, gen):
    ids = torch.randint(1, 11, (n, T), generator=gen)   # 숫자 1~10, 0은 패딩 몫
    return ids, ids[:, 0] - 1                           # 정답: 첫 숫자 − 1 (0~9)

ids_demo, y_demo = make_memory_data(4, 6, torch.Generator().manual_seed(0))
print(ids_demo)
print(y_demo, y_demo.dtype)
X_chk, y_chk = make_memory_data(20_000, 10, torch.Generator().manual_seed(0))
print(int(X_chk.min()), int(X_chk.max()), torch.equal(y_chk, X_chk[:, 0] - 1), torch.bincount(y_chk).tolist())
```

```output
tensor([[ 5, 10,  4,  1,  4, 10],
        [ 8,  4,  8,  4,  2,  7],
        [ 7, 10,  9,  7,  7,  9],
        [ 5,  4,  7, 10,  2,  5]])
tensor([4, 7, 6, 4]) torch.int64
1 10 True [2042, 2004, 2003, 1990, 1969, 1992, 1934, 2036, 2010, 2020]
```

- 정답이 첫 열 − 1과 같고, 입력은 1~10만 나온다(0이 없다).
- 정답 10개가 거의 같은 비율이다. 그래서 찍기 수준의 정확도는 0.1, 아무것도 모를 때의 손실은 12장의 $\log 10 \approx 2.303$이다.

### 고정 미니배치 하나로 학습이 되는지, 그리고 기울기 클리핑

긴 실험 전에, 같은 미니배치 64개를 반복해서 학습해 손실이 내려가는지 본다. 미니배치 하나도 외우지 못하면 학습 코드(기울기 비우기, 옵티마이저에 넘긴 매개변수, 학습률)부터 의심한다.

이때 **기울기 클리핑**(gradient clipping)을 함께 쓴다. 13-5절에서 순환 층의 기울기는 반복 곱 때문에 갑자기 커질 수 있다고 했다. `nn.utils.clip_grad_norm_(매개변수, max_norm)`은 모든 매개변수의 기울기를 이어 붙인 전체 L2 노름이 `max_norm`보다 크면, 모든 기울기에 같은 비율을 곱해 전체 노름을 `max_norm`으로 줄인다. 기울기를 **제자리에서** 바꾸고, 줄이기 **전**의 전체 노름을 돌려준다. 원소마다 ±값으로 자르는 `clip_grad_value_`와는 다르다. 작은 예로 비교한다. 매개변수의 `.grad`에 값을 직접 넣어 확인한다.

```python
p = torch.zeros(2, requires_grad=True)
p.grad = torch.tensor([3.0, 4.0])                    # 노름 5인 기울기를 직접 넣는다
total = nn.utils.clip_grad_norm_([p], max_norm=1.0)  # 전체 노름을 1로
print(total.item(), [round(v, 4) for v in p.grad.tolist()])
q = torch.zeros(2, requires_grad=True)
q.grad = torch.tensor([3.0, 4.0])
nn.utils.clip_grad_value_([q], clip_value=1.0)       # 원소마다 −1~1로 자른다
print(q.grad.tolist())
```

```output
5.0 [0.6, 0.8]
[1.0, 1.0]
```

- 전체 노름 클리핑은 [3, 4]를 [0.6, 0.8]로 줄였다. 방향(3 : 4)은 그대로이고 길이만 1이 되었다.
- 원소별 자르기는 [1, 1]로 방향이 바뀌었다. 이 장은 전체 노름 클리핑을 쓴다.
- 클리핑은 **유한하지만 큰** 기울기에 쓰는 장치다. 손실이 이미 `nan`이나 `inf`라면 클리핑으로 고쳐지지 않는다. 그때는 먼저 손실·입력·기울기가 유한한지와 학습률을 확인한다(11장 11-7절 표).

학습 루프에서 클리핑은 기울기가 만들어진 뒤, 갱신하기 전에 해야 하므로 **`backward()`와 `step()` 사이**에 넣는다.

```python
loss_fn = nn.CrossEntropyLoss()
xb, yb = make_memory_data(64, 5, torch.Generator().manual_seed(0))
torch.manual_seed(0)
model = SeqClassifier(nn.RNN, 11, 16, 32, 10)
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
norms = []
for step in range(1, 201):
    optimizer.zero_grad()
    loss = loss_fn(model(xb), yb)
    loss.backward()
    norm = nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)   # backward()와 step() 사이
    optimizer.step()
    norms.append(norm.item())
    if step in (1, 20, 50, 200):
        print(f"스텝 {step}: 손실 {loss.item():.3f}, 자르기 전 전체 노름 {norm.item():.2f}")
print(f"200스텝 중 자르기 전 전체 노름 최댓값 {max(norms):.2f}, 1을 넘은 스텝 {sum(v > 1.0 for v in norms)}개")
print(f"균등 예측 기준 손실 {math.log(10):.3f}")
```

```sample
스텝 1: 손실 2.297, 자르기 전 전체 노름 0.48
스텝 20: 손실 0.333, 자르기 전 전체 노름 0.29
스텝 50: 손실 0.010, 자르기 전 전체 노름 0.02
스텝 200: 손실 0.001, 자르기 전 전체 노름 0.00
200스텝 중 자르기 전 전체 노름 최댓값 0.52, 1을 넘은 스텝 0개
균등 예측 기준 손실 2.303
```

- 작성 PC에서 첫 손실은 균등 예측 기준(2.303) 부근이었고, 같은 64개를 반복하자 손실이 0 가까이 내려갔다. 학습 코드가 동작한다는 최소한의 확인이다.
- 이 확인에서는 200스텝 내내 자르기 전 노름이 1보다 작았다(최대 약 0.52). `max_norm`보다 작은 기울기는 그대로 두므로 클리핑이 기울기를 실제로 줄인 스텝은 없었다. 출력한 네 스텝만 보고 판단하지 않으려고 모든 스텝의 노름을 모아 최댓값을 확인했다. 아래 비교에서는 클리핑이 실제로 작동한 스텝의 비율도 함께 센다.

### 같은 조건에서 RNN과 LSTM 비교

공정하게 비교하려면 모델 외에는 모두 같아야 한다(12장 12-7절). 순환 층에서는 하나를 더 챙긴다. **RNN과 LSTM은 초기화에서 쓰는 난수의 개수가 다르다**(LSTM 매개변수가 네 배). 전역 난수 하나로 초기화·데이터·섞기를 모두 정하면, 모델을 만드는 순간 그 뒤 데이터와 섞는 순서까지 달라진다. 그래서 난수를 세 갈래로 나눈다.

| 난수 | 정하는 방법 | 두 모델에서 |
|---|---|---|
| 훈련 데이터 생성 | 전용 생성기, 시드 0 고정 | 같다(길이마다 한 번 만든 20,000개) |
| 모델 초기화 | `torch.manual_seed(seed)` | 시드는 같고, 구조가 달라 값은 다르다 |
| 배치 섞기 | 전용 생성기, `seed` | 같다(같은 순서로 같은 배치) |
| 평가 데이터 | 전용 생성기, 시드 1(훈련과 독립) | 같다(길이마다 2,000개를 한 번 만들어 공통으로) |

학습 구성은 두 모델 모두 Adam(학습률 0.01), 배치 64, 1,500스텝, 전체 노름 클리핑 1.0이다. 훈련 데이터 20,000개를 섞어 64개씩 나누고(끝의 32개는 버린다), 한 바퀴를 다 쓰면 다시 섞는다. 1,500스텝은 약 4.8에폭이다. 각 함수 안에서 세 난수를 모두 다시 설정하므로, 어떤 순서로 실행해도 결과가 같다. 한 가지 한계가 있다. T = 5에서는 가능한 숫자열이 $10^5$개뿐이라, 평가 숫자열 2,000개 중 335개(약 17%)가 훈련 숫자열에도 있다(작성 PC에서 따로 센 값이고, T = 10·20에서는 0개였다). 규칙이 단순해 결론은 같지만, T = 5의 평가 정확도에는 훈련에서 본 열이 일부 섞여 있다.

```python
N_TRAIN, N_EVAL, STEPS, BATCH = 20_000, 2_000, 1_500, 64

def train_memory(rnn_type, T, seed):
    X, y = make_memory_data(N_TRAIN, T, torch.Generator().manual_seed(0))     # 훈련 데이터: 길이마다 고정
    torch.manual_seed(seed)                                                   # 모델 초기화
    model = SeqClassifier(rnn_type, 11, 16, 32, 10)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    g_shuffle = torch.Generator().manual_seed(seed)                           # 배치 섞기
    losses, clipped, step = [], [], 0
    while step < STEPS:
        perm = torch.randperm(N_TRAIN, generator=g_shuffle)                   # 한 바퀴마다 새로 섞는다
        for k in range(0, N_TRAIN - BATCH + 1, BATCH):
            idx = perm[k:k + BATCH]
            optimizer.zero_grad()
            loss = loss_fn(model(X[idx]), y[idx])
            loss.backward()
            norm = nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            losses.append(loss.item())
            clipped.append(norm.item() > 1.0)                                 # 클리핑이 실제로 줄였나
            step += 1
            if step == STEPS:
                break
    return model, losses, float(np.mean(clipped))

def eval_memory(model, X, y):
    model.eval()
    with torch.no_grad():
        z = model(X)
    return loss_fn(z, y).item(), (z.argmax(dim=1) == y).float().mean().item()

mem = {}
t0 = time.perf_counter()
for T in [5, 10, 20]:
    X_ev, y_ev = make_memory_data(N_EVAL, T, torch.Generator().manual_seed(1))   # 평가 데이터: 두 모델 공통
    for name, rnn_type in [("RNN", nn.RNN), ("LSTM", nn.LSTM)]:
        for seed in [0, 1, 2]:
            model, losses, clip_rate = train_memory(rnn_type, T, seed)
            ev_loss, ev_acc = eval_memory(model, X_ev, y_ev)
            mem[(T, name, seed)] = (losses[0], clip_rate, ev_loss, ev_acc)
print(f"학습 18회, {time.perf_counter() - t0:.0f}초")
for T in [5, 10, 20]:
    for name in ["RNN", "LSTM"]:
        r = [mem[(T, name, s)] for s in [0, 1, 2]]
        print(f"T={T:2d} {name:4s} 평가 정확도 {[round(x[3], 2) for x in r]}, 평가 손실 {[round(x[2], 2) for x in r]}, "
              f"첫 손실 {[round(x[0], 2) for x in r]}, 클리핑 비율 {[round(x[1], 2) for x in r]}")
```

```sample
학습 18회, 68초
T= 5 RNN  평가 정확도 [1.0, 1.0, 1.0], 평가 손실 [0.0, 0.0, 0.0], 첫 손실 [2.31, 2.34, 2.33], 클리핑 비율 [0.01, 0.0, 0.01]
T= 5 LSTM 평가 정확도 [1.0, 1.0, 1.0], 평가 손실 [0.0, 0.0, 0.0], 첫 손실 [2.32, 2.31, 2.3], 클리핑 비율 [0.0, 0.0, 0.01]
T=10 RNN  평가 정확도 [0.2, 0.9, 1.0], 평가 손실 [1.83, 0.15, 0.0], 첫 손실 [2.29, 2.33, 2.32], 클리핑 비율 [0.07, 0.11, 0.09]
T=10 LSTM 평가 정확도 [1.0, 1.0, 1.0], 평가 손실 [0.0, 0.0, 0.0], 첫 손실 [2.28, 2.31, 2.3], 클리핑 비율 [0.03, 0.03, 0.02]
T=20 RNN  평가 정확도 [0.56, 0.66, 0.19], 평가 손실 [0.87, 0.66, 2.16], 첫 손실 [2.32, 2.35, 2.35], 클리핑 비율 [0.03, 0.06, 0.03]
T=20 LSTM 평가 정확도 [0.1, 0.1, 0.09], 평가 손실 [2.31, 2.31, 2.31], 첫 손실 [2.32, 2.33, 2.3], 클리핑 비율 [0.0, 0.0, 0.0]
```

시드 0·1·2의 결과를 순서대로 적었다. "클리핑 비율"은 1,500스텝 중 자르기 전 전체 노름이 1을 넘어 클리핑이 실제로 기울기를 줄인 스텝의 비율이다. 작성 PC의 결과를 길이별로 읽는다.

- **T = 5**: 두 모델 모두 세 시드에서 정확도 1.00이었다. 짧은 길이에서는 둘 다 규칙을 완전히 배웠다. 데이터·손실·학습 루프가 제대로 동작한다는 확인이기도 하다.
- **T = 10**: LSTM은 세 시드 모두 1.00이었다. RNN은 시드에 따라 0.20, 0.90, 1.00으로 크게 흔들렸다. 같은 구조·같은 데이터인데 초기화와 섞는 순서만으로 결과가 이만큼 달라졌다.
- **T = 20**: 결과가 뒤집혔다. LSTM은 세 시드 모두 정확도 0.1 안팎, 평가 손실 2.31로 **균등 예측 기준($\log 10 \approx 2.303$)에서 거의 움직이지 못했다.** RNN은 0.19~0.66으로 시드마다 달랐지만 일부는 배웠다.
- 클리핑이 실제로 작동한 스텝은 0~11%였다. 대부분의 스텝에서 기울기 노름은 1보다 작았고, 가끔 튀는 스텝에서만 줄였다. 학습하지 못한 T = 20 LSTM은 0%였다. 기울기가 커서 생긴 실패는 아니라는 뜻이다.

![길이 5에서는 두 모델 모두 1.0, 길이 10에서는 LSTM이 1.0이고 RNN이 흔들리며, 길이 20에서는 LSTM이 0.1에 머문다](/figures/ai/ch13_기억과제.svg)

**그림 설명.** 가로축은 길이 T(5, 10, 20)이고, 길이마다 RNN(파랑)과 LSTM(빨강)을 나란히 놓았다. 세로축은 평가 정확도(0~1)다. 시드 0·1·2의 결과를 점 세 개로 찍고, 점 사이 가로 막대로 평균을 표시했다. 0.1 높이에 "찍기 수준" 점선이 있다. T = 5는 여섯 점이 모두 1.0에 겹친다. T = 10은 LSTM 세 점이 1.0, RNN 점이 0.20·0.90·1.00으로 흩어진다. T = 20은 LSTM 세 점이 0.1 점선 위에 붙어 있고(학습 실패), RNN 점은 0.19·0.56·0.66 근처다. 작성 PC의 관측을 그대로 그렸다.

이 결과로 "LSTM이 RNN보다 낫다" 또는 그 반대를 말할 수 없다. 승패가 **길이와 시드에 따라 바뀌었고**, 스텝 수나 학습률을 바꾸면 또 달라질 수 있다(이 장에서는 시험하지 않았다). 이 실험에서 말할 수 있는 것은 이렇다.

- 길이가 늘수록 두 모델 모두 어려워졌다. 13-5·13-7절에서 잰 첫 입력 기울기의 감소와 같은 방향이다.
- 다만 학습 전 첫 입력 기울기의 크기로 어느 모델이 배울지를 예측할 수는 없었다. 기본 초기화 LSTM은 T = 20에서 RNN보다 첫 입력 기울기가 컸는데도(시드 0 기준 약 $1.7 \times 10^{-5}$ 대 $5.8 \times 10^{-6}$) 학습에 실패했다. 초기 기울기는 학습이 시작되는 지점의 한 단면일 뿐이고, 학습 중 게이트와 가중치가 어떻게 바뀌는지는 따로 재지 않았다.
- 시드 하나만 돌렸다면 T = 10에서 "RNN 0.20 대 LSTM 1.00"(시드 0)과 "둘 다 1.00"(시드 2) 중 무엇을 보았느냐에 따라 결론이 달라졌을 것이다. 시드 사이 흔들림을 함께 보아야 한다.

**학습 실패를 진단하는 순서.** T = 20의 LSTM처럼 손실이 균등 예측 기준 근처에서 멈추면 이렇게 확인한다.

1. 정답을 규칙대로 만들었는가(위의 `torch.equal(y_chk, X_chk[:, 0] - 1)` 점검), 그리고 첫 손실이 기준(2.303) 부근인가: 첫 손실이 기준 부근이면 처음 출력이 거의 균등하다는 뜻이라, 출력 개수와 손실의 조합(12장)이 크게 틀리지 않았을 가능성이 높다. 정답이 맞는지까지 보여 주지는 않으므로 정답 점검을 따로 한다.
2. 같은 코드가 짧은 길이(T = 5)에서는 학습되는가: 그렇다면 학습 루프·기울기 비우기·옵티마이저 설정의 버그는 아닐 가능성이 크다.
3. 고정 미니배치 하나를 외울 수 있는가(위의 고정 미니배치 확인).
4. 손실·기울기가 유한한가, 클리핑 전 노름이 어떤가. 그다음 학습률·스텝 수를 바꿔 본다.

이 장의 T = 20 LSTM은 1·2를 통과했으므로 코드 문제보다 "긴 의존성을 이 조건에서 배우지 못했다"로 읽는다.

::quiz{id="ch13-i11"}

::quiz{id="ch13-i12"}

## 13-9. 실제 글(1): NSMC 준비와 기준선

### 데이터 받기와 읽기

**NSMC**(Naver sentiment movie corpus)는 네이버 영화 리뷰 20만 건에 긍정(1)·부정(0) 라벨을 붙인 공개 데이터다. 데이터 저장소 README가 CC0 1.0(저작권 포기)으로 공개한다고 밝힌다. 훈련 파일 `ratings_train.txt`(15만 건, 약 14.6MB)와 테스트 파일 `ratings_test.txt`(5만 건, 약 4.9MB)를 처음 한 번 터미널에서 내려받는다. 12장과 같이 `EDU_DATA_DIR`가 있으면 그 폴더를, 없으면 `~/.cache/edu-app/data`를 쓴다.

```bash
python -c "import os, urllib.request; from pathlib import Path; d = Path(os.environ.get('EDU_DATA_DIR', str(Path.home() / '.cache' / 'edu-app' / 'data'))) / 'nsmc'; d.mkdir(parents=True, exist_ok=True); [urllib.request.urlretrieve('https://raw.githubusercontent.com/e9t/nsmc/master/' + f, d / f) for f in ['ratings_train.txt', 'ratings_test.txt']]"
```

파일은 탭으로 구분한 `id`, `document`(리뷰 글), `label` 세 열이다. 03장의 `pd.read_csv`에 `sep="\t"`(탭 구분)와 `quoting=csv.QUOTE_NONE`을 준다. `csv.QUOTE_NONE`은 값이 3인 상수로, 큰따옴표를 특별한 기호로 해석하지 말고 글자 그대로 읽으라는 설정이다(`quoting=3`과 같다).

```python
DATA = os.environ.get("EDU_DATA_DIR", str(Path.home() / ".cache" / "edu-app" / "data"))
PATH_TR = os.path.join(DATA, "nsmc", "ratings_train.txt")
PATH_TE = os.path.join(DATA, "nsmc", "ratings_test.txt")
raw = pd.read_csv(PATH_TR, sep="\t", quoting=csv.QUOTE_NONE)
print(raw.shape, raw.columns.tolist(), csv.QUOTE_NONE)
print(raw["label"].value_counts().to_dict(), "결측", int(raw["document"].isna().sum()))
default = pd.read_csv(PATH_TR, sep="\t")             # 큰따옴표를 해석하는 기본 설정
print(default.shape, "글이 달라진 행", int((default["document"].fillna("") != raw["document"].fillna("")).sum()))
```

```output
(150000, 3) ['id', 'document', 'label'] 3
{0: 75173, 1: 74827} 결측 5
(150000, 3) 글이 달라진 행 623
```

- 15만 건 중 부정(0)과 긍정(1)이 거의 반반이다. 리뷰 글이 비어 있는(결측) 행이 5개 있다.
- 작성 PC에서 확인하니 이 파일은 `quoting`을 주지 않아도 오류 없이 읽히고 행 수도 같았다. 차이는 큰따옴표가 든 리뷰 623건의 **글자**다. 파일에는 `"""아놀드 나이 55세에 … """"슈퍼스타""""는 …"""`처럼 따옴표가 겹쳐 들어 있는데, 기본 설정은 이것을 따옴표 규칙으로 해석해 일부를 지운다. 이 장은 파일의 글자를 그대로 쓰려고 `quoting=csv.QUOTE_NONE`을 쓴다.

### 모집단 정하기: 결측과 빈 문장 빼기

리뷰를 띄어쓰기로 나눈다. 02장처럼 파이썬 문자열의 `split()`을 리스트 컴프리헨션으로 쓴다. 인자 없는 `split()`은 공백이 여러 개여도 한 번으로 보고, 공백뿐인 글은 빈 리스트 `[]`가 된다. 글이 없는(결측) 리뷰와 단어가 하나도 없는 리뷰는 분류할 글이 없으므로, **각 원본 파일에서 먼저 빼고** 남은 리뷰를 이 장의 모집단으로 삼는다. 03장 3-6절에서 "테스트·제출 행은 지울 수 없다"고 했는데, 여기서 테스트는 제출할 행이 아니라 "글이 있는 리뷰" 모집단에서 뽑는 평가 표본이라 모집단 정의 단계에서 뺀다. 뺀 수는 기록해 둔다.

```python
def load_population(path):
    """결측과 빈 토큰열을 뺀 모집단: (단어 리스트들, 라벨 배열, (원본, 결측 제거 후, 빈 문장 제거 후) 건수)."""
    df = pd.read_csv(path, sep="\t", quoting=csv.QUOTE_NONE)
    n_raw = len(df)
    df = df.dropna(subset=["document"])
    tokens = [s.split() for s in df["document"]]
    keep = np.array([len(t) > 0 for t in tokens])
    tokens = [t for t, k in zip(tokens, keep) if k]
    labels = df["label"].to_numpy()[keep]
    return tokens, labels, (n_raw, len(df), len(tokens))

tok_pool, y_pool, n_tr = load_population(PATH_TR)
tok_pool_te, y_pool_te, n_te = load_population(PATH_TE)
print("훈련 파일", n_tr, "/ 테스트 파일", n_te)
print(tok_pool[0], y_pool[0])
```

```output
훈련 파일 (150000, 149995, 149995) / 테스트 파일 (50000, 49997, 49997)
['아', '더빙..', '진짜', '짜증나네요', '목소리'] 0
```

훈련 파일에서 결측 5건, 테스트 파일에서 결측 3건을 뺐다. 공백만 있는 리뷰는 두 파일 모두 없었지만, 이 점검이 있어야 13-6절의 "길이 0" 문제가 생기지 않는다는 것을 보장할 수 있다.

### 분할: 층화 8,000 → 훈련 6,000 / 검증 2,000, 테스트 10,000

CPU에서 여러 모델을 비교하려고 12장처럼 일부만 쓴다. 훈련 파일의 모집단에서 **층화 추출**(05장 `stratify`)로 8,000건을 뽑고, 다시 층화해 훈련 6,000건과 검증 2,000건으로 나눈다. 테스트는 테스트 파일의 모집단에서 층화로 10,000건을 뽑아 두고 **마지막 보고에 한 번만** 쓴다.

```python
from sklearn.model_selection import train_test_split

idx_8k, _ = train_test_split(np.arange(len(y_pool)), train_size=8_000, stratify=y_pool, random_state=0)
idx_tr, idx_va = train_test_split(idx_8k, test_size=2_000, stratify=y_pool[idx_8k], random_state=0)
idx_te, _ = train_test_split(np.arange(len(y_pool_te)), train_size=10_000, stratify=y_pool_te, random_state=0)
tok_tr, y_tr = [tok_pool[i] for i in idx_tr], y_pool[idx_tr]
tok_va, y_va = [tok_pool[i] for i in idx_va], y_pool[idx_va]
tok_te, y_te = [tok_pool_te[i] for i in idx_te], y_pool_te[idx_te]
print(len(tok_tr), len(tok_va), len(tok_te), "훈련·검증 겹치는 인덱스", len(set(idx_tr) & set(idx_va)))
print("긍정 비율", round(y_tr.mean(), 3), round(y_va.mean(), 3), round(y_te.mean(), 3))
```

```output
6000 2000 10000 훈련·검증 겹치는 인덱스 0
긍정 비율 0.499 0.499 0.503
```

훈련·검증은 같은 8,000건에서 겹치지 않게 나뉘었고, 세 묶음의 긍정 비율이 거의 0.5로 같다. 테스트는 다른 파일에서 뽑았으므로 훈련과 같은 행은 없다. 다만 짧은 리뷰는 두 파일에 글자가 똑같은 것이 일부 있다.

### 어휘: 훈련 6,000건만으로

어휘 사전은 **훈련 6,000건만으로** 만든다. 검증·테스트 문장까지 넣어 만들면 평가할 문장의 단어 정보가 전처리에 새어 들어간다(05장 5-9절 데이터 누수). 단어마다 등장 횟수를 세고, 많이 나온 순서로 3,000개를 고른다. 횟수가 같으면 단어의 사전순으로 정해 실행마다 같은 어휘가 나오게 한다. `sorted`의 `key`에 `(-횟수, 단어)` 튜플을 주면 횟수 내림차순, 같으면 단어 오름차순으로 정렬된다. ID는 0 패딩, 1 `<unk>`, 실제 단어는 2부터다.

```python
counts = {}
for toks in tok_tr:                                  # 훈련 6,000건만
    for w in toks:
        counts[w] = counts.get(w, 0) + 1
top = sorted(counts, key=lambda w: (-counts[w], w))[:3000]
vocab = {"<pad>": 0, "<unk>": 1}
for w in top:
    vocab[w] = len(vocab)                            # 2, 3, 4, …
V = len(vocab)
print("훈련 데이터의 서로 다른 단어", len(counts), "/ 어휘 크기 V", V)
print(top[:8], counts[top[0]], "/ 3,000번째 단어의 등장 횟수", counts[top[-1]])
print({w: counts.get(w, 0) for w in ["영화", "영화가", "영화는", "영화를", "영화.", "영화다"]})
```

```output
훈련 데이터의 서로 다른 단어 25946 / 어휘 크기 V 3002
['영화', '너무', '정말', '진짜', '이', '영화.', '왜', '잘'] 434 / 3,000번째 단어의 등장 횟수 2
{'영화': 434, '영화가': 99, '영화는': 107, '영화를': 105, '영화.': 136, '영화다': 20}
```

- 훈련 6,000건에 서로 다른 단어가 약 2만 6천 개 있지만 어휘는 3,000개만 남겼다. 3,000번째 단어도 두 번만 나왔다. 대부분의 단어는 한두 번 나온다.
- "영화", "영화가", "영화는", "영화를", "영화."가 모두 다른 단어로 세어졌다. 08장 8-7절에서 본, "배송은"과 "배송"이 다른 단어가 되는 문제와 같다. 띄어쓰기로 나누면 조사·문장 부호가 붙은 형태마다 따로 세어져 어휘가 빨리 커지고, 같은 뜻의 단어가 서로 다른 ID를 받는다. 단어보다 작은 조각으로 나누는 방법은 서브워드 토크나이저(16장)다.

### 앞 30단어 자르기, 오른쪽 패딩, 길이 점검

리뷰를 앞 30단어까지만 쓰고(절단), 짧은 리뷰는 오른쪽을 0으로 채운다. 각 묶음에서 `1 ≤ lengths ≤ 30`을 `assert`로 점검하고, 길이의 중앙값과 `<unk>` 비율, 잘린 비율을 본다. `np.median`은 배열의 중앙값을 구한다(03장 pandas의 `median`과 같다).

```python
L = 30

def encode(token_lists):
    ids = np.zeros((len(token_lists), L), dtype=np.int64)
    for i, toks in enumerate(token_lists):
        seq = [vocab.get(w, 1) for w in toks[:L]]    # 앞 30단어, 어휘에 없으면 <unk>(1)
        ids[i, :len(seq)] = seq                      # 오른쪽은 0 패딩
    return ids

ids_tr, ids_va, ids_te = encode(tok_tr), encode(tok_va), encode(tok_te)
for name, ids, toks in [("훈련", ids_tr, tok_tr), ("검증", ids_va, tok_va), ("테스트", ids_te, tok_te)]:
    lengths = (ids != 0).sum(1)
    assert 1 <= lengths.min() and lengths.max() <= L, "길이가 0이거나 30을 넘는다"
    unk = (ids == 1).sum() / (ids != 0).sum()        # 실제 단어 칸 중 <unk>의 비율
    cut = np.mean([len(t) > L for t in toks])        # 30단어를 넘어 잘린 리뷰의 비율
    print(f"{name} {ids.shape}: 길이 중앙값 {np.median(lengths):.0f}, <unk> 비율 {unk:.3f}, 잘린 비율 {cut:.3f}")
```

```output
훈련 (6000, 30): 길이 중앙값 6, <unk> 비율 0.530, 잘린 비율 0.011
검증 (2000, 30): 길이 중앙값 6, <unk> 비율 0.590, 잘린 비율 0.017
테스트 (10000, 30): 길이 중앙값 6, <unk> 비율 0.598, 잘린 비율 0.014
```

- 세 묶음 모두 `1 ≤ lengths ≤ 30`을 통과했다. 길이 0인 리뷰가 있었다면 `assert`가 멈춘다.
- 리뷰의 단어 수 중앙값은 6이고, 30단어를 넘어 잘린 리뷰는 1~2% 정도다. 길이 30이면 대부분을 그대로 담는다.
- **`<unk>` 비율이 높다.** 어휘를 만든 훈련 데이터에서도 실제 단어 칸의 53%가 `<unk>`이고, 검증·테스트는 약 60%다. 어휘를 훈련 데이터로만, 3,000개로 제한했기 때문이다. 모델은 리뷰 단어의 절반 정도만 구분해서 보는 셈이다. 이 장의 모든 모델이 같은 어휘를 쓰므로 비교는 공정하지만, 점수의 상한을 낮추는 조건이다.

### 기준선 1·2: 최빈 라벨, 단어 주머니 + 로지스틱 회귀

가장 단순한 기준선은 훈련 데이터에서 가장 흔한 라벨 하나만 예측하는 것이다. 다음은 02장의 단어 주머니에 06장의 로지스틱 회귀를 쓰는 기준선이다.

단어 주머니를 02장처럼 원-핫 `(N, L, V)`를 만든 뒤 더하면, 훈련 6,000건만으로 6,000 × 30 × 3,002개, float32로 약 2.16GB가 필요하다. 그래서 ID에서 개수를 **바로 누적**한다. `np.repeat(a, k)`는 원소마다 k번 반복한 배열을, `np.add.at(X, (행, 열), 1)`은 (행, 열) 짝마다 1씩 더한다(같은 칸이 여러 번 나오면 그만큼 더한다).

```python
def bag_of_words(ids):
    X = np.zeros((len(ids), V), dtype=np.float32)
    rows = np.repeat(np.arange(len(ids)), L)         # 각 ID가 속한 문장 번호 (N·L,)
    np.add.at(X, (rows, ids.reshape(-1)), 1)         # (문장, 단어 ID) 칸에 1씩 누적
    X[:, 0] = 0                                      # 패딩 개수는 지운다
    return X

print(np.repeat(np.arange(2), 3), bag_of_words(np.array([[2, 3, 2] + [0] * 27]))[0, :5])
X_tr_bow, X_va_bow = bag_of_words(ids_tr), bag_of_words(ids_va)
print(X_tr_bow.shape, round(X_tr_bow.nbytes / 1e6, 1), "MB", np.array_equal(X_tr_bow.sum(1), (ids_tr != 0).sum(1)))
```

```output
[0 0 0 1 1 1] [0. 0. 2. 1. 0.]
(6000, 3002) 72.0 MB True
```

작은 예에서 ID 2가 두 번, 3이 한 번 나온 문장은 2번 칸 2, 3번 칸 1이 되었다. 훈련 데이터의 단어 주머니는 `(6000, 3002)` float32로 약 72MB이고, 행마다 합이 실제 길이와 같다.

로지스틱 회귀의 정규화 강도의 역수 `C`(06장, 작을수록 정규화가 강하다)는 {0.1, 1, 10} 중 검증 정확도가 가장 높은 값을 고른다.

```python
from sklearn.linear_model import LogisticRegression

majority = np.bincount(y_tr).argmax()                # 훈련에서 가장 흔한 라벨
print("최빈 라벨", majority, "검증 정확도", round((y_va == majority).mean(), 3))
bow_models, bow_acc = {}, {}
for C in [0.1, 1, 10]:
    bow_models[C] = LogisticRegression(C=C, max_iter=1000).fit(X_tr_bow, y_tr)
    bow_acc[C] = bow_models[C].score(X_va_bow, y_va)
best_C = max(bow_acc, key=bow_acc.get)
print({C: round(a, 3) for C, a in bow_acc.items()}, "→ C =", best_C)
```

```sample
최빈 라벨 0 검증 정확도 0.501
{0.1: 0.683, 1: 0.689, 10: 0.685} → C = 1
```

작성 PC에서 최빈 라벨은 0.50으로 찍기 수준이었고, 단어 주머니 + 로지스틱은 세 `C` 모두 0.68~0.69로 비슷했다. `C = 1`을 골랐다.

### 기준선 3: 패딩을 뺀 평균 임베딩 + `Linear`

신경망 쪽 기준선으로, 임베딩은 쓰되 순서는 쓰지 않는 모델을 만든다. 리뷰의 단어 벡터를 평균 내 `Linear`에 넣는다. 평균은 **실제 단어 칸만** 더해 실제 길이로 나눈다. 패딩 칸까지 평균에 넣으면 같은 리뷰라도 패딩을 몇 칸 붙였느냐에 따라 값이 달라진다. 유효 위치 표시 `(B, L)`에 `[:, :, None]`(02장의 새 축)으로 축을 붙여 `(B, L, 1)`로 만들면, 임베딩 `(B, L, E)`에 브로드캐스팅으로 곱해 패딩 칸을 0으로 만든다.

```python
class MeanEmbedding(nn.Module):
    """패딩을 뺀 평균 임베딩 + Linear: 순서를 쓰지 않는 신경망 기준선."""
    def __init__(self, vocab_size, emb_dim):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.head = nn.Linear(emb_dim, 1)

    def forward(self, ids):
        valid = (ids != 0).float()                           # (B, L): 실제 단어 1, 패딩 0
        total = (self.emb(ids) * valid[:, :, None]).sum(1)   # 실제 단어 벡터의 합 (B, E)
        return self.head(total / valid.sum(1)[:, None])      # 실제 길이로 나눈 평균 → 점수 (B, 1)

torch.manual_seed(0)
mean_model = MeanEmbedding(V, 32)
a30 = torch.tensor(ids_va[:3])                       # 검증 리뷰 3개, 길이 30
a40 = torch.zeros(3, 40, dtype=torch.int64)
a40[:, :30] = a30                                    # 같은 리뷰에 패딩 10칸을 더 붙인다
with torch.no_grad():
    print(tuple(mean_model(a30).shape), torch.allclose(mean_model(a30), mean_model(a40)),
          torch.allclose(mean_model.emb(a30).mean(1), mean_model.emb(a40).mean(1)))
```

```output
(3, 1) True False
```

패딩을 뺀 평균은 패딩 길이와 관계없이 같고(`True`), 패딩까지 넣은 단순 평균은 달라진다(`False`). 평균 임베딩 모델의 학습은 13-10절에서 LSTM과 같은 루프로 한다.

::quiz{id="ch13-i13"}

## 13-10. 실제 글(2): 임베딩 + LSTM과 비교

### Dataset의 반환 계약

11장 11-4절의 `Dataset`은 입력이 float, 정답이 `(1,)`였고, 12장은 정답이 범주 번호(스칼라 정수)였다. 이번에는 입력이 **정수 ID**다. 반환 규칙을 먼저 정하고 한 표본과 한 배치로 확인한다.

- 표본 하나: ID `(30,)` long, 정답 `(1,)` float(0.0·1.0)
- `DataLoader`가 쌓은 배치: ID `(B, 30)` long, 정답 `(B, 1)` float. 이진 분류의 `BCEWithLogitsLoss`(11장)와 모델 출력 `(B, 1)`에 바로 맞는다.

```python
from torch.utils.data import Dataset, DataLoader

class ReviewDataset(Dataset):
    def __init__(self, ids, labels):
        self.ids = torch.tensor(ids)                                         # (N, 30) int64
        self.labels = torch.tensor(labels, dtype=torch.float32).reshape(-1, 1)   # (N, 1) float32

    def __len__(self):
        return len(self.ids)

    def __getitem__(self, i):
        return self.ids[i], self.labels[i]          # (30,) long, (1,) float

ds_tr, ds_va, ds_te = ReviewDataset(ids_tr, y_tr), ReviewDataset(ids_va, y_va), ReviewDataset(ids_te, y_te)
x0, y0 = ds_tr[0]
print(tuple(x0.shape), x0.dtype, tuple(y0.shape), y0.dtype)
xb, yb = next(iter(DataLoader(ds_tr, batch_size=64)))
print(tuple(xb.shape), xb.dtype, tuple(yb.shape), yb.dtype)
```

```output
(30,) torch.int64 (1,) torch.float32
(64, 30) torch.int64 (64, 1) torch.float32
```

### 모델과 학습 함수

LSTM 모델은 13-8절의 `SeqClassifier`를 그대로 쓴다. 출력은 점수 1개다. 구성은 `Embedding(3002, 32, padding_idx=0)` → `LSTM(32, 64)` → 마지막 실제 시점 → `Linear(64, 1)`이다.

```python
lstm_clf = SeqClassifier(nn.LSTM, V, 32, 64, 1)
for name, layer in [("임베딩", lstm_clf.emb), ("LSTM", lstm_clf.rnn), ("Linear", lstm_clf.head)]:
    print(name, sum(p.numel() for p in layer.parameters()))
print("전체", sum(p.numel() for p in lstm_clf.parameters()), "/ 평균 임베딩 모델", sum(p.numel() for p in MeanEmbedding(V, 32).parameters()))
print(tuple(lstm_clf(xb).shape))
```

```output
임베딩 96064
LSTM 25088
Linear 65
전체 121217 / 평균 임베딩 모델 96097
(64, 1)
```

매개변수의 약 80%가 임베딩 표($3{,}002 \times 32 = 96{,}064$)다. LSTM은 $4 \times (32 \times 64 + 64 \times 64 + 2 \times 64) = 25{,}088$개다.

학습 함수는 12장의 `fit`과 같은 틀에서 세 가지를 바꾼다. 손실은 `BCEWithLogitsLoss`로 바꾸고, 예측은 `z > 0`(11장)으로 바꾸고, `backward()`와 `step()` 사이에 클리핑을 넣는다. 매 에폭 훈련 손실의 평균과 검증 손실을 함께 기록하고, 검증 손실이 가장 낮았던 에폭의 `state_dict`를 보관하며, 2에폭(인내) 동안 나아지지 않으면 멈추고, 최대 8에폭이다. 평가는 배치 단위로 하고 마지막 배치 크기를 반영해 평균한다(12장).

```python
bce = nn.BCEWithLogitsLoss()
va_loader = DataLoader(ds_va, batch_size=256)        # 검증·테스트는 섞지 않는다
te_loader = DataLoader(ds_te, batch_size=256)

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

def fit_text(make_model, lr, seed=0, max_epochs=8, patience=2):
    torch.manual_seed(seed)                          # 초기화
    model = make_model()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    loader = DataLoader(ds_tr, batch_size=64, shuffle=True, generator=torch.Generator().manual_seed(seed))   # 섞는 순서
    best, wait, history, t0 = {"loss": math.inf}, 0, [], time.perf_counter()
    for epoch in range(1, max_epochs + 1):
        model.train()
        total, n = 0.0, 0
        for xb, yb in loader:
            optimizer.zero_grad()
            loss = bce(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            total += loss.item() * len(xb)              # 에폭 동안의 훈련 손실(표본 수로 평균)
            n += len(xb)
        va_loss, va_acc = evaluate_bin(model, va_loader)
        history.append((total / n, va_loss, va_acc))
        if va_loss < best["loss"]:
            best, wait = {"loss": va_loss, "acc": va_acc, "epoch": epoch, "state": copy.deepcopy(model.state_dict())}, 0
        else:
            wait += 1
            if wait >= patience:                     # 인내 2에폭
                break
    model.load_state_dict(best["state"])             # 가장 좋았던 에폭으로
    return {"model": model, "history": history, "best": best["epoch"], "acc": best["acc"],
            "seconds": time.perf_counter() - t0}
```

### 학습률 고르기와 시드 세 개

학습률은 {0.003, 0.01} 중 시드 0의 검증 정확도로 모델마다 고른다. 고른 뒤에는 고정하고 시드 1·2를 더 학습한다.

```python
makers = {"평균 임베딩": lambda: MeanEmbedding(V, 32),
          "LSTM": lambda: SeqClassifier(nn.LSTM, V, 32, 64, 1)}
text_runs, best_lr = {}, {}
for name, make in makers.items():
    trial = {lr: fit_text(make, lr, seed=0) for lr in [0.003, 0.01]}
    best_lr[name] = max(trial, key=lambda lr: trial[lr]["acc"])
    for lr, r in trial.items():
        print(f"{name} 학습률 {lr}: 가장 좋은 에폭 {r['best']}/{len(r['history'])}, 검증 정확도 {r['acc']:.3f}, {r['seconds']:.1f}초")
        print("   훈련 손실", [round(h[0], 3) for h in r["history"]], "/ 검증 손실", [round(h[1], 3) for h in r["history"]])
    text_runs[name] = [trial[best_lr[name]]] + [fit_text(make, best_lr[name], seed=s) for s in [1, 2]]
print("고른 학습률", best_lr)
```

```sample
평균 임베딩 학습률 0.003: 가장 좋은 에폭 7/8, 검증 정확도 0.686, 1.5초
   훈련 손실 [0.693, 0.67, 0.636, 0.583, 0.528, 0.482, 0.444, 0.414] / 검증 손실 [0.683, 0.669, 0.64, 0.612, 0.595, 0.586, 0.583, 0.587]
평균 임베딩 학습률 0.01: 가장 좋은 에폭 2/4, 검증 정확도 0.678, 0.7초
   훈련 손실 [0.675, 0.563, 0.451, 0.388] / 검증 손실 [0.644, 0.586, 0.612, 0.615]
LSTM 학습률 0.003: 가장 좋은 에폭 3/5, 검증 정확도 0.640, 2.7초
   훈련 손실 [0.687, 0.634, 0.549, 0.468, 0.402] / 검증 손실 [0.683, 0.638, 0.628, 0.63, 0.677]
LSTM 학습률 0.01: 가장 좋은 에폭 2/4, 검증 정확도 0.652, 2.1초
   훈련 손실 [0.676, 0.542, 0.402, 0.31] / 검증 손실 [0.641, 0.614, 0.637, 0.724]
고른 학습률 {'평균 임베딩': 0.003, 'LSTM': 0.01}
```

- 작성 PC에서 평균 임베딩은 학습률 0.003, LSTM은 0.01을 골랐다. 두 학습률의 검증 정확도 차이는 0.01 안팎으로 작았다.
- 네 실행 가운데 세 실행은 2~3에폭에서 검증 손실이 가장 낮았고, 그 뒤 2에폭 동안 나아지지 않아 멈췄다. 그동안 훈련 손실은 계속 내려갔다. 예를 들어 LSTM(학습률 0.01)은 2에폭에 검증 손실 0.614로 가장 낮았고, 4에폭에는 훈련 손실 0.31, 검증 손실 0.724였다. 훈련 6,000건에 매개변수가 12만 개라 몇 에폭 만에 훈련 데이터에 맞춰진 것이다(11장 11-7절의 과적합 신호). 평균 임베딩(학습률 0.003)만 최대 8에폭을 다 돌았고 가장 좋은 에폭은 7이었다. 네 실행 모두 가장 좋았던 에폭의 가중치로 되돌렸다.
- 한 번 학습에 몇 초밖에 걸리지 않는다. 데이터가 작고 문장이 짧기 때문이다.

### 같은 분할·어휘·절단에서 비교

```python
summary = {"최빈 라벨": [float((y_va == majority).mean())], f"단어 주머니 + 로지스틱(C={best_C})": [bow_acc[best_C]]}
for name in makers:
    summary[name] = [r["acc"] for r in text_runs[name]]
for name, accs in summary.items():
    print(f"{name}: 검증 정확도 {[round(a, 3) for a in accs]}" + (f", 평균 {np.mean(accs):.3f}" if len(accs) > 1 else ""))
```

```sample
최빈 라벨: 검증 정확도 [0.501]
단어 주머니 + 로지스틱(C=1): 검증 정확도 [0.689]
평균 임베딩: 검증 정확도 [0.686, 0.689, 0.69], 평균 0.688
LSTM: 검증 정확도 [0.652, 0.664, 0.678], 평균 0.665
```

![NSMC 검증 정확도: 최빈 라벨 0.50, 단어 주머니 + 로지스틱과 평균 임베딩은 약 0.69, LSTM은 약 0.67](/figures/ai/ch13_NSMC비교.svg)

**그림 설명.** 가로축에 네 모델(최빈 라벨, 단어 주머니 + 로지스틱, 평균 임베딩, 임베딩 + LSTM)을 놓은 막대그래프이고, 세로축은 검증 정확도(0.4~0.75)다. 최빈 라벨은 0.501, 단어 주머니 + 로지스틱(`C = 1`)은 0.689다. 평균 임베딩은 시드 0·1·2가 0.686·0.689·0.690(평균 0.688), LSTM은 0.652·0.664·0.678(평균 0.665)이다. 평균 임베딩과 LSTM은 막대 높이가 세 시드의 평균이고, 각 시드의 값을 막대 위의 점 세 개로 함께 찍었다. 0.5 높이에 "찍기 수준" 점선이 있다. 같은 분할(훈련 6,000 / 검증 2,000), 같은 어휘(3,002), 같은 절단(30단어)에서 작성 PC가 관측한 값이다.

작성 PC의 결과를 읽는다.

- 세 모델 모두 최빈 라벨(0.50)보다 확실히 높았다. 리뷰 글에서 감정을 어느 정도 읽어 냈다.
- **단어 주머니 + 로지스틱(0.689)과 평균 임베딩(세 시드 0.686~0.690)은 거의 같았다.** 둘 다 순서를 쓰지 않는 모델이다. 검증 정확도는 표본 2,000개마다 맞힘 1·틀림 0을 평균한 값이다. 0과 1로 된 값의 표준편차는 $s = \sqrt{p(1 - p)} \approx \sqrt{0.69 \times 0.31} \approx 0.46$이고, 05장의 표준오차 $s / \sqrt{k}$에 $k = 2{,}000$을 넣으면 약 0.01이다. 0.003 차이는 이 흔들림 안에 있다.
- **LSTM은 세 시드 평균 0.665로 두 기준선보다 약 0.02 낮았다.** 시드 사이 흔들림(0.652~0.678)이 차이와 비슷한 크기이긴 하지만, 가장 좋은 시드도 두 기준선에 못 미쳤다. 이 조건에서는 순서를 쓰는 LSTM이 기준선보다 나아지지 않았다.
- 모두 0.7에 못 미친다. 훈련 데이터가 6,000건뿐이고, 실제 단어 칸의 절반 이상이 `<unk>`인 조건이기 때문으로 보인다(어휘 크기·데이터 수를 늘린 비교는 이 장에서 하지 않았다).

LSTM이 낮거나 비슷하다고 해서 **"이 데이터에서 순서는 필요 없다"거나 "LSTM이 순서를 쓰지 못한다"는 뜻은 아니다.** 감정 분류는 "최고", "지루" 같은 단어 자체가 강한 신호라서, 순서를 버리는 모델도 대부분 맞힌다. 순서가 정말 중요한 표현("재미없지 않다")은 6,000건 안에 드물 수 있다. 데이터가 적을 때는 매개변수가 많고 순서까지 맞춰야 하는 LSTM이 오히려 불리할 수도 있다. 그래서 선택 기준은 두 가지를 구분한다.

- **구조로서 순서를 표현할 수 있는가**: 단어 주머니·평균 임베딩은 구조상 순서를 쓸 수 없다. LSTM은 쓸 수 있다.
- **이번 과제에서 그것이 점수로 이어졌는가**: 이 조건에서는 그렇지 않았다. 기준선을 먼저 돌려 두지 않았다면 LSTM의 0.67을 좋은 결과로 오해했을 것이다.

### 순서만 바꾼 검산

구조의 차이는 같은 리뷰의 **단어 순서만 바꿔** 넣어 확인할 수 있다. 검증 리뷰 중 단어가 6개 이상인 첫 리뷰를 뒤집는다(배열의 `[::-1]`은 거꾸로 읽는 슬라이싱이다). 이 리뷰를 찾는 데는 불리언 배열의 `argmax`를 쓴다. True는 1, False는 0으로 계산되어 최댓값이 1이고, 최댓값이 여럿이면 `argmax`는 먼저 나온 번호를 돌려주므로(03장), 결과는 처음으로 True인 위치다.

```python
k = int(np.argmax((ids_va != 0).sum(1) >= 6))        # 단어가 6개 이상인 첫 검증 리뷰
n = int((ids_va[k] != 0).sum())
rev = np.zeros((1, L), dtype=np.int64)
rev[0, :n] = ids_va[k, :n][::-1]                     # 실제 단어만 뒤집고 패딩은 오른쪽에 그대로
pair = torch.tensor(np.vstack([ids_va[k:k + 1], rev]))   # (2, 30): 원래, 뒤집은 것
print("원래:", tok_va[k][:n])
print("단어 주머니 같음:", np.array_equal(bag_of_words(pair.numpy())[0], bag_of_words(pair.numpy())[1]))
with torch.no_grad():
    for name in makers:
        p = torch.sigmoid(text_runs[name][0]["model"](pair)).flatten()
        print(f"{name} 긍정 확률: 원래 {p[0]:.3f}, 뒤집음 {p[1]:.3f}")
```

```sample
원래: ['그냥', '이', '영화는', '심형래', '3류', '공룡', '영화를', '보는', '재미로', '봐야', '함.']
단어 주머니 같음: True
평균 임베딩 긍정 확률: 원래 0.333, 뒤집음 0.333
LSTM 긍정 확률: 원래 0.085, 뒤집음 0.473
```

- 단어 주머니는 두 문장이 같다. 평균 임베딩도 같은 단어를 평균하므로 확률이 같다.
- LSTM은 같은 단어를 다른 순서로 읽었으므로 확률이 다르다. LSTM은 순서를 **표현할 수 있는** 구조다. 이 차이가 정확도를 올리는지는 과제와 데이터가 정한다.

### 테스트: 선택이 끝난 뒤 한 번

모델과 설정 선택은 모두 검증 데이터로 끝냈다. 테스트 10,000건으로 한 번씩 평가해 보고한다. 이 숫자를 보고 다시 고르지 않는다.

```python
X_te_bow = bag_of_words(ids_te)
print("최빈 라벨", round((y_te == majority).mean(), 3))
print(f"단어 주머니 + 로지스틱(C={best_C})", round(bow_models[best_C].score(X_te_bow, y_te), 3))
for name in makers:
    print(name, "(시드 0)", round(evaluate_bin(text_runs[name][0]["model"], te_loader)[1], 3))
```

```sample
최빈 라벨 0.496
단어 주머니 + 로지스틱(C=1) 0.682
평균 임베딩 (시드 0) 0.676
LSTM (시드 0) 0.661
```

작성 PC에서 테스트 정확도는 검증과 비슷한 수준(0.66~0.68)이었고, 순서는 단어 주머니 + 로지스틱, 평균 임베딩, LSTM이었다. 검증에서 본 결론과 같다.

::quiz{id="ch13-i14"}

## 13-11. 언제 순환 층을 쓰나

| 상황 | 순환 층(LSTM 등) | 다른 선택 |
|---|---|---|
| 순서가 뜻을 바꾸는 짧은 시퀀스(문장, 센서 시계열) | 임베딩 + 순환 층, 마지막 실제 시점의 상태로 예측 | 단어 주머니 + 로지스틱을 기준선으로 먼저 |
| 주제·감정처럼 어떤 단어가 나왔는지가 핵심 | 써 볼 수 있지만 기준선보다 낫다는 보장이 없다 | 단어 주머니 + 로지스틱, 평균 임베딩 |
| 아주 긴 시퀀스, 먼 과거가 중요 | 기울기가 첫 입력까지 잘 오지 않고(13-5·13-7절) 학습이 실패할 수 있다 | 어텐션(14장) 기반 모델 |
| 큰 데이터를 빠르게 학습 | 시점마다 앞 상태를 기다리는 순차 계산이라 시점 방향으로 병렬화가 어렵다 | 어텐션 기반 모델 |
| 표 데이터, 열의 순서에 뜻이 없다 | 맞지 않는다. 열 순서를 시점으로 읽으면 뜻 없는 순서를 모델에 넣는다 | 트리 앙상블(07·09장) |

순환 층의 장점은 길이가 다른 시퀀스를 같은 가중치로 순서대로 요약한다는 것이고, 한계도 같은 곳에서 나온다. 시점마다 앞 상태가 있어야 다음을 계산할 수 있어 느리고, 첫 입력의 정보는 많은 갱신을 거치며 흐려지기 쉽다.

11장에서 "시계열처럼 순서 자체를 지켜야 하는 학습은 13장에서 따로 다룬다"고 했다. 이 장의 원칙으로 정리하면 이렇다. 시퀀스 **안의** 순서는 모델의 입력이므로 절대 섞지 않는다. 시퀀스(표본) **끼리는** 이 장처럼 섞어 미니배치를 만든다. 다만 한 시계열을 여러 구간으로 잘라 표본을 만든 경우에는, 훈련·검증을 시간 순서로 나눠 과거 구간으로 학습하고 미래 구간으로 검증한다(05장의 "시간 누수"와 `TimeSeriesSplit`). 무작위로 나누면 미래 구간으로 학습하고 과거를 맞히는 누수가 생긴다.

## 13-12. 수학 상자: 순환 층, 시간 방향 기울기, LSTM, 매개변수 수

**순환 층.** 입력 $x_t$(행 벡터, 길이 $E$), 은닉 상태 $h_t$(길이 $H$)에 대해

$$
h_t = \tanh(x_t W_x + h_{t-1} W_h + b), \qquad h_0 = 0
$$

이다. PyTorch의 표기로는 $h_t = \tanh(x_t W_{ih}^\top + b_{ih} + h_{t-1} W_{hh}^\top + b_{hh})$이므로 $W_x = W_{ih}^\top$, $W_h = W_{hh}^\top$, $b = b_{ih} + b_{hh}$다.

**시간 방향 기울기.** 손실을 $S$, $g_t = \partial S / \partial h_t$(행 벡터)라 하자. $S$가 마지막 상태 $h_T$에만 달려 있으면

$$
g_{t-1} = (g_t \odot (1 - h_t^2)) \, W_h^\top
$$

이다. 13-5절 코드의 `g_prev = (g * (1 - h_t**2)) @ W_h.T`와 같다. 벡터 $v$를 대각선에 놓고 나머지는 0인 정사각 행렬을 $\operatorname{diag}(v)$라 쓰면, 행 벡터에 $\operatorname{diag}(v)$를 곱하는 것은 $v$를 원소별로 곱하는 것과 같다. $D_t = \operatorname{diag}(1 - h_t^2)$로 두면 첫 입력까지의 기울기는

$$
\frac{\partial S}{\partial x_1} = g_T \, D_T W_h^\top \, D_{T-1} W_h^\top \cdots D_2 W_h^\top \, D_1 W_x^\top
$$

로, $D_t W_h^\top$ 꼴의 행렬이 $T - 1$번 곱해진다. 이 곱이 벡터를 대체로 줄이면 기울기는 $T$에 대해 지수적으로 작아지고(소실), 키우면 커진다(폭발). $1 - h_t^2 \le 1$이므로 $\tanh$가 포화될수록 더 줄어든다.

**가중치 공유의 기울기.** $a_t = g_t \odot (1 - h_t^2)$로 두면, 같은 $W_h$가 시점마다 쓰였으므로

$$
\frac{\partial S}{\partial W_h} = \sum_{t=1}^{T} h_{t-1}^\top a_t
$$

이다(여기서 $g_t$는 이후 시점에서 돌아온 기울기를 모두 담은 값). 시점마다 생긴 기울기의 합이다. $h_0 = 0$이라 $t = 1$ 항은 0이다.

**LSTM.** $\sigma$는 시그모이드, $\odot$는 원소별 곱이다.

$$
\begin{aligned}
i_t &= \sigma(x_t W_{xi} + h_{t-1} W_{hi} + b_i), & f_t &= \sigma(x_t W_{xf} + h_{t-1} W_{hf} + b_f), \\
g_t &= \tanh(x_t W_{xg} + h_{t-1} W_{hg} + b_g), & o_t &= \sigma(x_t W_{xo} + h_{t-1} W_{ho} + b_o), \\
c_t &= f_t \odot c_{t-1} + i_t \odot g_t, & h_t &= o_t \odot \tanh(c_t).
\end{aligned}
$$

셀 상태의 길만 따라가면 $\partial c_t / \partial c_{t-1} = \operatorname{diag}(f_t)$다. $f_t$가 1에 가까우면 이 길의 기울기는 줄지 않는다. 13-7절의 이상화 실험은 $f_t = 1$($t \ge 2$)로 고정해 $\partial c_T / \partial c_1 = I$(단위행렬)가 되게 한 것이다. 기본 초기화에서는 $f_t \approx \sigma(0) = 0.5$ 근처라 이 길에서도 시점마다 약 0.5가 곱해진다.

**매개변수 수.** 임베딩 $VE$, 순환 층 $EH + H^2 + 2H$, LSTM $4(EH + H^2 + 2H)$, GRU $3(EH + H^2 + 2H)$다. 모두 시퀀스 길이 $L$과 무관하다.

## 13-13. 선택 기준표에 추가

| 상황 | 고를 것 | 이유 | 장 |
|---|---|---|---|
| 입력이 순서가 뜻을 바꾸는 짧은 시퀀스(문장, 센서 시계열)다 | 임베딩 + 순환 층(LSTM)을 쓰되, 단어 주머니 + 로지스틱을 기준선으로 먼저 돌린다 | 순서를 상태로 요약할 수 있다. 다만 이 장의 NSMC 조건(훈련 6,000건, 어휘 3,000개)에서는 단어 주머니 + 로지스틱이 LSTM과 비슷하거나 나았다 | 13 |
| 길이가 다른 문장을 묶는다 | 오른쪽 0 패딩과 `lengths`를 쓰고 마지막 실제 시점의 출력을 고른다 | `output[:, -1]`은 패딩 시점이다. 순환 층은 패딩 칸도 계산한다 | 13 |
| 순환 모델 학습이 요동치거나 손실이 비정상이다 | 먼저 손실·입력·기울기가 유한한지와 학습률을 확인하고, 기울기가 크면 클리핑(`clip_grad_norm_`) | 클리핑은 유한하지만 큰 기울기에 쓴다 | 13 |
| 아주 긴 시퀀스·병렬 학습이 필요하다 | 순환 층 대신 어텐션 기반 모델 | 순차 계산이라 느리고 먼 과거를 잊기 쉽다 | 13 |

## 13-14. 실습과 문제

[실습/문제/ch13_시퀀스와_RNN.ipynb](/notebooks/ai/문제/ch13_시퀀스와_RNN.ipynb)를 `.venv` 커널로 열고 위에서부터 푼다. 13-9절의 명령으로 NSMC를 먼저 내려받아 둔다. 다 푼 뒤 [해설 노트북](/notebooks/ai/해설/ch13_시퀀스와_RNN.ipynb)과 비교한다. 실습은 원고와 같은 분할·어휘를 쓰고, 시간을 줄이려고 기억 과제는 시드 하나·짧은 길이·적은 스텝으로 돌린다. 시드 사이 흔들림은 13-8절의 세 시드 결과를 읽는 활동으로 다룬다. 점검 셀은 승패가 아니라 shape, NumPy와 PyTorch 계산의 일치, 데이터 계약(길이·dtype)을 확인한다.

| 번호 | 유형 | 내용 |
|---|---|---|
| 1 | 코드 | 어휘 사전·ID·패딩 만들기 |
| 2 | 코드 | 원-핫 × 행렬 = `nn.Embedding` 확인 |
| 3 | 코드 | 순환 층 한 시점 계산 NumPy 구현(`nn.RNN`과 허용 오차 비교) |
| 4 | 코드 | 매개변수 수·shape 추적 |
| 5 | 코드 | 첫 입력 기울기 측정 함수 |
| 6 | 코드 | 실제 길이·유효 위치 표시·마지막 실제 시점 |
| 7 | 코드 | LSTM 한 시점 계산 NumPy 구현(`nn.LSTM`과 허용 오차 비교) |
| 8 | 코드 | 모델 클래스와 기억 과제 학습·평가(시드 1개) |
| 9 | 코드 | NSMC 전처리와 기준선 |
| 10 | 사례 | 임베딩 + LSTM 학습과 선택 기준 사례 |

## 13-15. 공식 문서와 참고 자료

- `nn.RNN`(식, `batch_first`, 반환값 `output`·`h_n`): <https://docs.pytorch.org/docs/stable/generated/torch.nn.RNN.html>
- `nn.LSTM`(식, 가중치 저장 순서 i·f·g·o): <https://docs.pytorch.org/docs/stable/generated/torch.nn.LSTM.html>
- `nn.GRU`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.GRU.html>
- `nn.Embedding`(`padding_idx`, 기본 초기화 $N(0, 1)$): <https://docs.pytorch.org/docs/stable/generated/torch.nn.Embedding.html>
- `nn.Module`(모델 클래스 만들기): <https://docs.pytorch.org/docs/stable/generated/torch.nn.Module.html>
- `clip_grad_norm_`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.utils.clip_grad_norm_.html>
- `clip_grad_value_`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.utils.clip_grad_value_.html>
- `pack_padded_sequence`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.utils.rnn.pack_padded_sequence.html>
- `nn.BCEWithLogitsLoss`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.BCEWithLogitsLoss.html>
- `torch.randint`: <https://docs.pytorch.org/docs/stable/generated/torch.randint.html>
- 재현성(난수 고정, PyTorch 노트): <https://docs.pytorch.org/docs/stable/notes/randomness.html>
- `pandas.read_csv`(`sep`, `quoting`): <https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html>
- 파이썬 `csv.QUOTE_NONE`: <https://docs.python.org/3/library/csv.html#csv.QUOTE_NONE>
- `numpy.add.at`: <https://numpy.org/doc/stable/reference/generated/numpy.ufunc.at.html>
- `sklearn.linear_model.LogisticRegression`: <https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html>
- NSMC 저장소(데이터 설명·CC0 1.0): <https://github.com/e9t/nsmc>
- Jozefowicz 외(2015), "An Empirical Exploration of Recurrent Network Architectures"(망각 게이트 절편 1 초기화): <https://proceedings.mlr.press/v37/jozefowicz15.html>
