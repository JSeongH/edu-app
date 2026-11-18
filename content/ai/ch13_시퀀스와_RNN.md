---
title: 시퀀스와 RNN
description: 단어를 ID와 임베딩으로 바꾸고, 순환 층의 한 시점 계산과 시간 방향 기울기, 패딩과 유효 길이, LSTM의 게이트를 작은 수로 계산한 뒤, 모델 클래스로 조립해 기억 과제와 영화 리뷰 감정 분류에서 비교한다.
chapter: 13
order: 13
minutes:
  read: 130
  practice: 90
resources: [nsmc-train, nsmc-test]
objectives:
  - text: "단어를 ID와 임베딩으로 바꾼다"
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
  - text: "실제 글에서 기준선과 비교한다"
    check: quiz
  - text: "선택 기준표에 줄을 더한다"
    check: quiz
  - text: "실습 노트북 13을 끝낸다"
    check: notebook
prerequisites: [0, 2, 3, 5, 8, 10, 11, 12]
---

02장 2-7절에서 문장을 단어로 자르고 정수 ID로 바꾼 뒤, 원-핫과 단어 주머니로 모델에 넣었다. 단어 주머니는 순서를 버린다. 이 장은 단어를 **순서대로** 읽는 모델을 만든다. 먼저 단어 ID를 학습되는 벡터(임베딩)로 바꾸고, 순환 층이 단어를 하나씩 읽으며 요약을 갱신하는 계산을 작은 수로 손계산해 PyTorch와 맞춘다. 그다음 시간 방향으로 기울기가 어떻게 흐르는지 재고, 길이가 다른 문장을 패딩으로 묶을 때 생기는 함정을 확인한 뒤, LSTM의 셀 상태와 게이트를 계산한다. 마지막으로 모델 클래스를 직접 만들어, 규칙이 공개된 합성 기억 과제와 한국어 영화 리뷰(NSMC) 감정 분류에서 단순한 기준선들과 같은 조건으로 비교한다. 이 장의 핵심 그림은 13-2절의 "오른쪽으로 읽기" 그림이다. 같은 상자가 단어를 하나씩 읽으며 요약을 오른쪽으로 넘기는 모양을 먼저 머리에 넣어 두면 뒤의 계산이 모두 그 그림의 한 부분이 된다.

## 13-1. 이 장의 목표와 완료 기준

| 목표 | 완료 기준 |
|---|---|
| 단어를 ID와 임베딩 벡터로 바꾼다 | `nn.Embedding(V, E)` 조회가 "원-핫 × 가중치 행렬"과 같음을 확인하고 `(B, L)` → `(B, L, E)` shape을 추적한다 |
| 순환 층의 한 시점을 손으로 계산한다 | `h₀=0`에서 시작해 `h_t = tanh(x_t W_x + h_{t-1} W_h + b)`를 NumPy로 구현해 `nn.RNN`과 맞추고(`W_x = weight_ih_l0.T`, `W_h = weight_hh_l0.T`, `b = bias_ih_l0 + bias_hh_l0`), 매개변수 수 `E·H + H·H + 2H`와 출력 shape `output (B,L,H)`·`h_n (1,B,H)`를 구한다 |
| 시간 방향 기울기를 설명한다 | 같은 가중치를 매 시점 쓰므로 가중치 기울기가 시점마다 더해진다는 것과, 미분의 반복 곱이 기울기를 줄이거나 키울 수 있음을 설명하고, 이번 조건에서 관측한 첫 입력 기울기의 감소를 표로 읽는다 |
| 길이가 다른 문장을 다룬다 | `lengths = (ids != 0).sum(1)`로 유효 길이를 구하고 `output[arange(B), lengths-1]`로 마지막 **실제** 시점을 고른다. 패딩 시점도 계산되며 `output[:, -1]`은 패딩 시점이라는 함정을 보인다 |
| LSTM을 계산하고 구분해서 읽는다 | 세 게이트·후보·`c_t`·`h_t`를 작은 수로 계산해 `nn.LSTM`과 맞추고, 이상화 실험(첫 입력을 기록한 뒤 `f=1, i=0`)에서 첫 입력 기울기가 T와 무관함을 보며, 기본 초기화 LSTM은 여전히 줄어듦을 구분한다 |
| 모델을 조립하고 같은 조건에서 비교한다 | `nn.Module` 모델 클래스(`__init__`·`forward`)로 `Embedding → 순환 층 → Linear`를 조립하고, 합성 기억 과제를 같은 데이터·초기화 조건으로 RNN·LSTM에 학습해 길이별 정확도를 시드 사이 흔들림과 함께 해석한다 |
| 실제 글에서 기준선과 비교한다 | 결측·빈 문장 처리, 훈련 데이터로만 만든 어휘, `<unk>`, 길이 30 패딩 후 기준선들과 임베딩+LSTM의 검증 정확도를 같은 분할로 비교하고, 비슷할 때의 해석을 쓴다 |
| 선택 기준표에 줄을 더한다 | 순서가 뜻을 바꾸는 입력일 때 순환 층을 고르는 기준과 한계를 쓴다 |
| 실습 노트북 13을 끝낸다 | [실습/문제/ch13_시퀀스와_RNN.ipynb](/notebooks/ai/문제/ch13_시퀀스와_RNN.ipynb)의 점검 셀이 모두 "통과"를 출력한다(승패가 아니라 shape·일치·계약 조건) |

예상 시간: 원고 2시간 10분, 실습 1시간 30분. 13-9절부터는 NSMC 리뷰 파일 두 개(약 19.5MB)를 한 번 내려받아 두어야 실행된다. 13-8절까지의 합성 데이터는 내려받을 것이 없다.

## 13-2. 왜 순서를 따로 다루나

02장의 두 문장을 다시 본다. 단어 개수가 같으면 단어 주머니도 같다.

```python
import copy
import math
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader, TensorDataset

a = "철수 가 영희 를 도왔다".split()
b = "영희 가 철수 를 도왔다".split()
print(sorted(a) == sorted(b), a == b)               # 단어 개수는 같고, 순서는 다르다
```

```output
True False
```
두 문장은 누가 누구를 도왔는지가 반대다. 그런데 정렬한 단어 목록이 같으므로 단어 주머니 벡터도 같다. **단어 주머니는 순서만 다른 두 문장을 구분하지 못한다.** 예문은 02장처럼 조사를 띄어 쓴 표기다. 조사를 붙여 쓰면 "철수가"와 "철수를"이 서로 다른 단어가 되어 `.split()` 결과부터 달라진다. 이 예문은 원리를 보기 위한 표기이고, 13-9절의 실제 리뷰는 띄어쓰기 그대로 자른다.

두 번째 문제는 **길이가 제각각**이라는 것이다.

```python
reviews = ["재미 있다", "배우 연기 가 정말 좋았 다", "끝 까지 보기 힘들 었 다 시간 아깝 다"]
print([len(s.split()) for s in reviews])
```

```output
[2, 6, 9]
```
10장의 MLP와 12장의 CNN은 입력 크기가 정해져 있었다. 문장은 단어 2개일 수도 9개일 수도 있다. 단어 주머니는 길이를 어휘 크기 V로 맞추는 대신 순서를 버렸다.

**순환 층**의 아이디어는 사람이 글을 읽는 방식과 비슷하다. 왼쪽에서 오른쪽으로 단어를 하나씩 읽으며, "지금까지 읽은 것의 요약"을 길이가 정해진 벡터 하나로 들고 다닌다. 새 단어를 읽을 때마다 요약을 갱신하고, 마지막 단어까지 읽은 요약으로 판단한다. 갱신 규칙(가중치)은 모든 시점에서 같다. 그래서 문장 길이가 달라도 같은 모델이 읽을 수 있고, 같은 단어라도 앞에 무엇이 왔는지에 따라 요약이 달라지므로 순서가 결과에 들어간다. 01장에서 소개한 **순환 신경망**(RNN)이 이 방식이다. 이 장에서 순서대로 늘어선 입력을 **시퀀스**(sequence)라 부른다. 문장은 단어의 시퀀스이고, 센서 측정값을 시간 순서로 늘어놓은 시계열도 시퀀스다.

![단어 다섯 개를 왼쪽부터 하나씩 읽으며 같은 상자가 은닉 상태를 갱신하고, 마지막 상태로 판단한다](/figures/ai/ch13_오른쪽읽기.svg)

**그림 설명.** 아래 줄에 단어 "철수", "가", "영희", "를", "도왔다"가 왼쪽부터 놓여 있다. 단어마다 위에 같은 모양의 상자가 하나씩 있고, 상자는 그 단어와 왼쪽 상자에서 넘어온 화살표(이전 요약)를 받아 오른쪽으로 새 요약을 넘긴다. 다섯 상자는 모두 같은 가중치를 쓴다는 뜻으로 같은 색이다. 맨 오른쪽 상자의 요약이 판단(분류)으로 이어진다.

::quiz{id="ch13-i01"}

## 13-3. 단어를 숫자로: ID와 임베딩

### 원-핫 × 가중치 행렬 = 행 하나 고르기

02장에서 정수 ID는 이름표일 뿐 크기에 뜻이 없었다. 원-핫은 이 문제를 피하지만, 어휘가 V개면 단어 하나가 길이 V인 벡터가 되고 그 벡터는 "어느 단어인가" 말고는 아무것도 담지 않는다. 대신 단어마다 길이 E(보통 V보다 훨씬 작다)인 **학습되는** 벡터를 두는 방법이 있다. 이것이 02장에서 이름만 소개한 **임베딩**(embedding)이다. 단어마다 행 하나씩, `(V, E)` 크기의 표를 두고 ID로 그 행을 꺼내 쓴다.

원-핫 `(L, V)`에 가중치 행렬 `(V, E)`를 곱하면(02장 행렬곱 규칙) 각 원-핫 행의 1이 있는 자리의 가중치 행만 남는다. 곱셈이 결국 "ID 번째 행 고르기"다. PyTorch의 `nn.Embedding(V, E)`은 이 표를 매개변수로 들고, 곱셈 없이 행을 바로 꺼낸다. 02장의 문장 세 개로 확인한다. `torch.eye(V)`는 NumPy `np.eye`와 같은 단위행렬이고, `dtype=torch.long`은 64비트 정수(10장에서 본 `torch.int64`)다.

```python
sentences = ["나는 사과 를 먹었다", "나는 바나나 를 샀다", "사과 를 샀다"]
vocab = sorted({w for s in sentences for w in s.split()})
word_to_id = {w: i + 1 for i, w in enumerate(vocab)}            # 0은 패딩용으로 비워 둔다
ids = torch.zeros(3, 4, dtype=torch.long)                       # (B, L) = (3, 4)
for i, s in enumerate(sentences):
    seq = [word_to_id[w] for w in s.split()]
    ids[i, :len(seq)] = torch.tensor(seq)
print(ids)

V, E = len(vocab) + 1, 3                                         # 패딩 0 포함 7, 벡터 길이 3
torch.manual_seed(0)
emb = nn.Embedding(V, E)
print("가중치", tuple(emb.weight.shape), "매개변수 수", emb.weight.numel())
onehot = torch.eye(V)[ids]                                       # (3, 4) ID로 행을 고름 → (3, 4, 7)
via_matmul = onehot @ emb.weight                                 # (3, 4, 7) @ (7, 3) → (3, 4, 3)
lookup = emb(ids)                                                # 행을 바로 꺼낸다 → (3, 4, 3)
print(tuple(onehot.shape), tuple(via_matmul.shape), tuple(lookup.shape))
print(torch.equal(via_matmul, lookup), torch.equal(lookup[0, 1], emb.weight[5]))
```

```output
tensor([[1, 5, 2, 3],
        [1, 4, 2, 6],
        [5, 2, 6, 0]])
가중치 (7, 3) 매개변수 수 21
(3, 4, 7) (3, 4, 3) (3, 4, 3)
True True
```
- `emb(ids)`는 `(B, L)` 정수 배열을 `(B, L, E)` 실수 배열로 바꾼다. 위치마다 그 단어의 행(길이 E)이 들어간다. 첫 문장 두 번째 단어 "사과"(ID 5)의 벡터는 가중치의 5번 행 그대로다.
- **`nn.Embedding` 조회는 원-핫에 가중치 행렬을 곱한 것과 같다.** 결과가 원소 하나까지 같다. 원-핫 행렬을 만들지 않으니 메모리와 계산이 훨씬 적다.
- 매개변수 수는 V × E다. 이 예에서는 7 × 3 = 21개다. 이 표는 처음에 난수(표준정규분포)로 채워지고, 다른 가중치처럼 손실을 줄이는 방향으로 학습된다. 학습이 끝나면 비슷하게 쓰이는 단어의 벡터가 비슷해지는 경향이 있지만, 그것은 과제와 데이터에 달린 결과다.

![원-핫 행렬에 가중치 행렬을 곱하면 각 원-핫 행의 1이 있는 자리의 가중치 행이 그대로 나온다](/figures/ai/ch13_임베딩조회.svg)

**그림 설명.** 왼쪽은 문장 "나는 사과 를 먹었다"의 원-핫 행렬(4행 × 7열)로, 행마다 칸 하나만 1이다. 가운데는 7행 × 3열 가중치 행렬이고, 0번 행(패딩)부터 6번 행까지 행마다 다른 색이다. 오른쪽 결과(4행 × 3열)의 각 행은 원-핫의 1이 가리키는 가중치 행과 같은 색이다. 원-핫 곱셈은 행 하나를 고르는 것과 같다.

### 패딩 행: `padding_idx`

패딩 ID 0도 표의 한 행이다. `padding_idx=0`을 주면 그 행을 0으로 채워 두고, 학습 때 그 행의 기울기를 만들지 않는다.

```python
torch.manual_seed(0)
emb_pad = nn.Embedding(V, E, padding_idx=0)
print("0번 행:", emb_pad.weight[0].tolist())
emb_pad(ids).sum().backward()                                    # 손실 대신 합으로 기울기를 본다
print("padding_idx 있음: 0번 행 기울기", emb_pad.weight.grad[0].tolist(), "/ 5번(사과) 행", emb_pad.weight.grad[5].tolist())
emb(ids).sum().backward()
print("padding_idx 없음: 0번 행 기울기", emb.weight.grad[0].tolist())
```

```output
0번 행: [0.0, 0.0, 0.0]
padding_idx 있음: 0번 행 기울기 [0.0, 0.0, 0.0] / 5번(사과) 행 [2.0, 2.0, 2.0]
padding_idx 없음: 0번 행 기울기 [1.0, 1.0, 1.0]
```
- `padding_idx`가 있으면 0번 행이 0이고 기울기도 0이다. 학습해도 그대로 0으로 남는다.
- "사과"는 세 문장에 두 번 나와서 5번 행 기울기가 2다. 같은 행을 두 번 쓰면 기울기가 두 번 더해진다. 이 원리는 13-5절에서 다시 나온다.
- `padding_idx`가 없으면 패딩 행도 기울기를 받는다(패딩이 한 번 나와 1). 패딩 행이 학습되어 "문장 끝에 빈칸이 있다"는 정보가 모델 입력에 섞인다. 의도한 것이 아니면 `padding_idx=0`을 준다.
- 이 성질은 새로 만든 임베딩에 `padding_idx`를 준 경우의 이야기다. 13-6절에서 보듯 이것만으로 순환 층이 패딩 시점을 계산하지 않게 되지는 않는다.

### 어휘에 없는 단어: `<unk>`

어휘 사전은 훈련 데이터로 만든다. 그러면 검증·테스트 문장에 사전에 없는 단어가 나온다. 03장 3-8절은 원-핫 인코딩에서 처음 보는 범주를 모두 0으로 두었다(`handle_unknown="ignore"`). 텍스트에서는 보통 처음 보는 단어 전용 ID를 하나 따로 둔다. 이것을 **`<unk>`**(unknown)라 부른다. 이 장은 0을 패딩, 1을 `<unk>`, 실제 단어를 2부터 쓴다. `dict.get(키, 기본값)`은 키가 사전에 없으면 기본값을 돌려준다.

```python
PAD, UNK = 0, 1
train_docs = ["배우 연기 가 좋다", "연기 가 별로 다"]
words = sorted({w for s in train_docs for w in s.split()})
w2i = {w: i + 2 for i, w in enumerate(words)}                   # 실제 단어는 2부터
print(w2i)
print([w2i.get(w, UNK) for w in "배우 연기 가 최고 다".split()])   # "최고"는 훈련 문장에 없다
```

```output
{'가': 2, '다': 3, '배우': 4, '별로': 5, '연기': 6, '좋다': 7}
[4, 6, 2, 1, 3]
```
"최고"는 훈련 문장에 없어서 1(`<unk>`)이 되었다. 패딩 0은 "여기에는 단어가 없다", `<unk>` 1은 "단어가 있지만 사전에 없다"로 뜻이 다르다. 그래서 둘을 다른 ID로 둔다. `<unk>`는 한 행을 가진 보통 단어처럼 학습되고, 패딩처럼 지우지 않는다.

::quiz{id="ch13-i02"}

::quiz{id="ch13-i03"}

## 13-4. 순환 층의 한 시점

### ① 은닉 상태: 지금까지 읽은 것의 요약

시점 t의 입력 벡터(단어 임베딩) $x_t$(길이 E)와 바로 전 시점의 요약 $h_{t-1}$(길이 H)로 새 요약 $h_t$를 만든다.

$$
h_t = \tanh(x_t W_x + h_{t-1} W_h + b)
$$

이 요약 $h_t$를 **은닉 상태**(hidden state)라 한다. 모델 안에서만 쓰이고 정답과 직접 비교하지 않는 값이라 "은닉"이다. $W_x$는 `(E, H)`, $W_h$는 `(H, H)`, $b$는 `(H,)`이고, 10장의 선형 층 `x W + b` 두 개를 더한 뒤 `tanh`(10장)를 씌운 꼴이다. 처음 상태 $h_0$은 0 벡터로 둔다. **같은 $W_x$, $W_h$, $b$를 모든 시점에서 쓴다.** 이것을 시점 사이의 **가중치 공유**라 한다. 이 식을 시점마다 반복하는 층이 **순환 층**이다.

여기서 "상태"는 입력 문장마다 계산되어 달라지는 값이다. 11장 11-8절의 `state_dict`(저장해 두는 매개변수와 버퍼 묶음)와는 이름만 비슷한 다른 것이다.

### ② 손계산: E=2, H=3

첫 단어 벡터 $x_1 = (1, 2)$와 작은 가중치로 두 시점을 계산한다.

```python
x1 = np.array([1.0, 2.0])                            # 첫 단어 벡터 (E,) = (2,)
W_x = np.array([[0.5, -1.0, 0.0],
                [0.0,  0.5, 1.0]])                   # (E, H) = (2, 3)
W_h = np.array([[0.5, 0.0,  0.0],
                [0.0, 0.5,  0.0],
                [1.0, 0.0, -0.5]])                   # (H, H) = (3, 3)
b = np.array([0.0, 0.5, -1.0])                       # (H,)
h0 = np.zeros(3)                                     # 처음 상태는 0
a1 = x1 @ W_x + h0 @ W_h + b
h1 = np.tanh(a1)
print(a1, h1.round(4))
x2 = np.array([0.0, 1.0])                            # 두 번째 단어 벡터
a2 = x2 @ W_x + h1 @ W_h + b
h2 = np.tanh(a2)
print(a2.round(4), h2.round(4))
```

```output
[0.5 0.5 1. ] [0.4621 0.4621 0.7616]
[ 0.9927  1.2311 -0.3808] [ 0.7585  0.8429 -0.3634]
```
- 첫 시점은 $h_0 = 0$이라 $h_0 W_h$가 0이다. $x_1 W_x = (1 \cdot 0.5,\ 1 \cdot (-1) + 2 \cdot 0.5,\ 2 \cdot 1) = (0.5, 0, 2)$에 $b$를 더하면 $(0.5, 0.5, 1)$이고, `tanh`를 씌우면 $h_1$이다.
- 둘째 시점은 $x_2 W_x = (0, 0.5, 1)$에 $h_1 W_h$와 $b$를 더한다. $h_1 W_h$의 첫 칸은 $0.4621 \times 0.5 + 0.7616 \times 1 = 0.9927$이다. 첫 단어가 $h_1$을 거쳐 $h_2$에 들어갔다. 이것이 "요약을 들고 다닌다"는 뜻이다.

### ③ 시점마다 반복: `X[:, t, :]`

문장 B개를 한꺼번에 처리하면 입력은 `(B, L, E)`다. `X[:, t, :]`는 02장 슬라이싱으로 "모든 문장의 t번째 단어"를 꺼낸 `(B, E)`다. 이것에 `(E, H)`를 곱하면 `(B, H)`가 되어 문장마다 상태가 하나씩 나온다. 시점마다 나온 `(B, H)`를 `np.stack(…, axis=1)`로 1번 축에 쌓으면 `(B, L, H)`다.

```python
def rnn_numpy(X, W_x, W_h, b):
    B, L, E = X.shape
    h = np.zeros((B, W_h.shape[0]))                  # h_0 = 0, (B, H)
    outs = []
    for t in range(L):
        h = np.tanh(X[:, t, :] @ W_x + h @ W_h + b)  # (B, E) @ (E, H) + (B, H) @ (H, H) + (H,)
        outs.append(h)
    return np.stack(outs, axis=1)                    # 시점 축을 1번에 쌓는다 → (B, L, H)

rng = np.random.default_rng(0)
X = rng.normal(size=(2, 4, 2))                       # 문장 2개, 길이 4, 벡터 길이 2
H_np = rnn_numpy(X, W_x, W_h, b)
print(X[:, 0, :].shape, H_np.shape)
print(np.allclose(H_np[:, 0, :], np.tanh(X[:, 0, :] @ W_x + b)))   # 첫 시점은 h_0 = 0이라 이 식과 같다
```

```output
(2, 2) (2, 4, 3)
True
```

### ④ `nn.RNN`의 가중치 읽기

`nn.RNN(input_size=E, hidden_size=H)`이 같은 계산을 한다. 10장 10-10절처럼 `named_parameters()`로 매개변수 이름과 shape을 본다.

```python
torch.manual_seed(0)
rnn = nn.RNN(input_size=2, hidden_size=3, batch_first=True)
for name, prm in rnn.named_parameters():
    print(name, tuple(prm.shape))
P = {name: prm.detach().numpy().astype(np.float64) for name, prm in rnn.named_parameters()}
W_x_rnn = P["weight_ih_l0"].T                        # (H, E) → (E, H)
W_h_rnn = P["weight_hh_l0"].T                        # (H, H)를 전치
b_rnn = P["bias_ih_l0"] + P["bias_hh_l0"]            # 절편 둘을 더한다
print(W_x_rnn.shape, W_h_rnn.shape, b_rnn.shape)
```

```output
weight_ih_l0 (3, 2)
weight_hh_l0 (3, 3)
bias_ih_l0 (3,)
bias_hh_l0 (3,)
(2, 3) (3, 3) (3,)
```
- 이름의 `ih`는 입력→은닉, `hh`는 은닉→은닉, `l0`은 첫 층(layer 0)이다.
- 10장 `nn.Linear`처럼 가중치가 `(출력 수, 입력 수)` 모양이다. 이 장의 식은 `x W` 꼴이므로 **전치해서** $W_x$, $W_h$로 쓴다.
- PyTorch 식은 $h_t = \tanh(x_t W_{ih}^\top + b_{ih} + h_{t-1} W_{hh}^\top + b_{hh})$이다(공식 문서). 절편이 둘이지만 늘 더해지므로 합이 우리 식의 $b$다. 비선형 함수는 기본값이 `tanh`이고, 처음 상태를 넘기지 않으면 0으로 시작한다.

### ⑤ NumPy와 `nn.RNN` 일치

```python
Xt = torch.tensor(X, dtype=torch.float32)            # (B, L, E) = (2, 4, 2)
out, h_n = rnn(Xt)                                   # 출력은 두 값의 튜플
print(np.allclose(out.detach().numpy(), rnn_numpy(X, W_x_rnn, W_h_rnn, b_rnn), atol=1e-6))
print(torch.equal(out[:, -1, :], h_n[0]))
```

```output
True
True
```
- 같은 가중치를 넣은 NumPy 반복문과 `nn.RNN`의 출력이 float32 반올림 차이(허용 오차 `atol=1e-6`) 안에서 같다.
- `out`은 모든 시점의 은닉 상태, `h_n`은 마지막 시점의 은닉 상태다. 단층·단방향이면 `out[:, -1, :]`과 `h_n[0]`이 같다.

### ⑥ shape: `output (B, L, H)`, `h_n (1, B, H)`

```python
print("output", tuple(out.shape), "/ h_n", tuple(h_n.shape))
out_wrong, h_wrong = nn.RNN(2, 3)(Xt)                # (d) batch_first를 빠뜨림
print("batch_first 없음: output", tuple(out_wrong.shape), "/ h_n", tuple(h_wrong.shape))
```

```output
output (2, 4, 3) / h_n (1, 2, 3)
batch_first 없음: output (2, 4, 3) / h_n (1, 4, 3)
```
- `batch_first=True`이면 입력이 `(B, L, E)`, `output`이 `(B, L, H)`다. `h_n`의 첫 축 1은 층 수 × 방향 수다. 단층·단방향이라 1이다.
- **`batch_first`의 기본값은 `False`다.** 빠뜨리면 같은 `(2, 4, 2)`를 "길이 2, 문장 4개"로 읽는다. 오류 없이 돌지만 `h_n`이 `(1, 4, 3)`, 즉 문장이 4개인 것처럼 나온다. 문장 수와 길이가 다르면 `h_n`의 가운데 축이 B인지로 잡아낼 수 있다. 둘이 같으면 shape으로는 들키지 않으므로 층을 만드는 줄에 `batch_first=True`가 있는지 직접 확인한다.

### ⑦ 매개변수 수

$W_x$가 E·H개, $W_h$가 H·H개, 절편 두 개가 2H개라 합은 $E \cdot H + H \cdot H + 2H$다. **입력 길이 L은 식에 없다.** 모든 시점이 같은 가중치를 쓰기 때문이다.

```python
def rnn_params(E, H):
    return E * H + H * H + 2 * H

for E_, H_ in [(2, 3), (16, 32), (32, 64)]:
    print(E_, H_, rnn_params(E_, H_), sum(p.numel() for p in nn.RNN(E_, H_).parameters()))
```

```output
2 3 21 21
16 32 1600 1600
32 64 6272 6272
```
식과 실제 매개변수 수가 같다. 예를 들어 `nn.RNN(16, 32)`는 16 × 32 + 32 × 32 + 2 × 32 = 1,600개다.

::quiz{id="ch13-i04"}

::quiz{id="ch13-i05"}

## 13-5. 시간축으로 펼치기와 기울기

### 펼친 계산 그래프

순환 층을 시점마다 한 칸씩 옆으로 늘어놓으면, 길이 L인 문장은 L층짜리 신경망처럼 보인다. 다른 점은 **L개 칸이 모두 같은 $W_h$(와 $W_x$, $b$)를 쓴다**는 것이다. 이렇게 시간축으로 펼친 그래프에서 10장의 역전파를 그대로 하는 것을 **시간 방향 역전파**(backpropagation through time, BPTT)라 한다. PyTorch의 `backward()`가 알아서 한다.

![순환 층을 네 시점으로 펼치면 같은 W_h가 시점 사이 화살표마다 네 번 쓰인다](/figures/ai/ch13_시간펼치기.svg)

**그림 설명.** 왼쪽은 상자 하나에 자기 자신으로 돌아가는 화살표(W_h)가 달린 순환 층이다. 오른쪽은 같은 층을 h_1부터 h_4까지 네 칸으로 펼친 모습이다. 아래에서 x_1~x_4가 W_x로 각 칸에 들어가고, 칸 사이의 가로 화살표에는 모두 같은 이름 W_h가 붙어 있다. 오른쪽 끝 h_4에서 손실로 이어지고, 역전파는 가로 화살표를 거꾸로 따라 왼쪽 칸으로 간다.

### 같은 가중치의 기울기는 시점마다 더한다

10장 10-11절 수학 상자의 연쇄 법칙은 "한 변수에서 여러 길로 갈라지면 길마다의 곱을 더한다"였다. $W_h$는 네 시점에서 쓰이므로 네 길로 갈라진 변수다. 그래서 **같은 가중치의 기울기는 시점마다 생긴 기울기를 모두 더한 것이다.** 13-3절에서 같은 단어 행의 기울기가 두 번 더해진 것과 같은 원리다.

확인하는 방법이 있다. 시점마다 값은 같지만 **서로 다른 잎 텐서** 네 개를 만들어 각 시점에 하나씩 쓰면, 시점별 기울기를 따로 받을 수 있다. 그 넷의 합이 공유한 $W_h$ 하나의 기울기와 같아야 한다. 아래에서는 ②의 $W_x$, $W_h$, $b$를 텐서로 바꿔 ③의 `X`를 넣는다. `retain_grad()`는 10장 10-3절에서 말한 "중간 텐서의 `.grad`도 채워 달라"는 요청이다. 다음 코드 셀에서 쓰려고 지금 걸어 둔다.

```python
Xs = torch.tensor(X, dtype=torch.float32)            # (2, 4, 2)
Wx_t = torch.tensor(W_x, dtype=torch.float32)
b_t = torch.tensor(b, dtype=torch.float32)

def unroll(Wh_per_step):                             # 시점 t에서 Wh_per_step[t]를 쓴다
    h, hs = torch.zeros(2, 3), []
    for t in range(4):
        h = torch.tanh(Xs[:, t, :] @ Wx_t + h @ Wh_per_step[t] + b_t)
        hs.append(h)
    return hs                                        # [h_1, h_2, h_3, h_4]

Wh = torch.tensor(W_h, dtype=torch.float32, requires_grad=True)
hs = unroll([Wh] * 4)                                # 같은 Wh 하나를 네 시점에
for h in hs:
    h.retain_grad()                                  # 중간 상태의 기울기도 남긴다
hs[-1].sum().backward()                              # 스칼라: 마지막 상태의 합

copies = [torch.tensor(W_h, dtype=torch.float32, requires_grad=True) for _ in range(4)]
unroll(copies)[-1].sum().backward()                  # 값은 같고 잎 텐서는 시점마다 따로
print(torch.allclose(Wh.grad, sum(c.grad for c in copies)))
```

```output
True
```
공유한 $W_h$의 기울기가 시점별 기울기 네 개의 합과 같다.

### 시간 방향의 곱

이번에는 상태에 대한 기울기가 한 시점씩 뒤로 갈 때 무엇이 곱해지는지 본다. $h_t = \tanh(a_t)$, $a_t = x_t W_x + h_{t-1} W_h + b$이다. 10장의 두 규칙(원소별 함수는 미분을 원소별로 곱하고, `Z = X W`이면 `∂L/∂X = (∂L/∂Z) Wᵀ`)과 $\tanh'(a) = 1 - \tanh^2(a)$를 쓰면, $h_t$의 기울기 `g`에서 $h_{t-1}$의 기울기는 코드로 이렇게 쓴다.

`g_prev = (g * (1 - h_t**2)) @ W_h.T`

위 셀에서 손실은 `h_4`의 합이므로 `h_4`의 기울기는 모두 1이다. 이 식을 두 번 적용해 `h_3`, `h_2`의 기울기를 구하고 PyTorch가 남긴 값과 비교한다.

```python
g = torch.ones(2, 3)                                 # ∂(h_4의 합)/∂h_4
Wh_T = Wh.detach().T
for t in [4, 3]:                                     # h_4 → h_3, h_3 → h_2
    h_t = hs[t - 1].detach()                         # hs[0]이 h_1이다
    g = (g * (1 - h_t ** 2)) @ Wh_T
    print(f"h_{t - 1} 기울기 일치:", torch.allclose(g, hs[t - 2].grad))
```

```output
h_3 기울기 일치: True
h_2 기울기 일치: True
```
한 시점 뒤로 갈 때마다 `(1 - h²)`(0~1 사이)를 원소별로 곱하고 `W_h.T`를 곱한다. 첫 시점까지 가려면 이 곱이 L − 1번 반복된다. 곱해지는 값이 대체로 1보다 작으면 기울기가 점점 작아지고(**기울기 소실**), 1보다 크면 점점 커질 수 있다(**기울기 폭발**, 10장 용어). 10장에서 층이 깊어질 때 생긴 일이 이번에는 시간 방향으로 생긴다.

### 측정: 첫 입력의 기울기는 길이에 따라 어떻게 되나

측정 방법을 먼저 정한다.

- 입력은 실수 잎 텐서 `X`(B=64, 길이 T, E=16)다. 정수 ID는 미분할 수 없고, 임베딩 출력은 중간 텐서라 `retain_grad()`가 필요하다. 순환 층만 보려고 실수 입력을 직접 넣는다.
- 순환 층은 은닉 32, 단층·단방향, `batch_first=True`, 기본 초기화다.
- 스칼라는 마지막 시점 출력의 합 `output[:, -1, :].sum()`이다. `backward()` 뒤 `X.grad[:, t, :]`는 시점 t 입력의 기울기 `(64, 16)`이다. 표본마다 L2 노름(02장)을 구하고(`.norm(dim=2)`) 배치 평균을 낸다. 첫 입력은 `t=0`, 마지막 입력은 `t=T-1`이다.
- 입력은 모델 초기화와 따로, 시드마다 전용 생성기(`torch.Generator`, 11장)로 `(64, 40, 16)` 난수를 한 번 만들고 앞에서 T개만 잘라 쓴다. 그래서 길이가 달라도 첫 입력이 같고, 같은 시드의 RNN과 LSTM(13-7절)은 같은 입력을 받는다. `.clone()`은 복사본을 만들고, `requires_grad_()`는 그 텐서의 기울기 기록을 켠다(끝의 밑줄은 10장 `zero_()`처럼 제자리에서 바꾼다는 뜻이다).

```python
TS, SEEDS = [5, 10, 20, 40], [0, 1, 2]

def first_last_grad(make_layer, T, seed):
    torch.manual_seed(seed)
    layer = make_layer()                                         # 기본 초기화
    X_all = torch.randn(64, 40, 16, generator=torch.Generator().manual_seed(seed))   # 입력은 따로
    X = X_all[:, :T, :].clone().requires_grad_()                 # 앞 T개 시점, 잎 텐서
    out, _ = layer(X)
    out[:, -1, :].sum().backward()
    per_t = X.grad.norm(dim=2).mean(dim=0)                       # 시점별 노름의 배치 평균 (T,)
    return per_t[0].item(), per_t[-1].item()

grad_table = {"RNN": {T: [first_last_grad(lambda: nn.RNN(16, 32, batch_first=True), T, s) for s in SEEDS]
                      for T in TS}}
for T in TS:
    rows = grad_table["RNN"][T]
    print(f"T={T:2d}  첫 입력 " + " ".join(f"{f:.1e}" for f, _ in rows)
          + "  /  마지막 입력 " + " ".join(f"{l:.1e}" for _, l in rows))
```

```sample
T= 5  첫 입력 1.2e-01 2.0e-01 9.1e-02  /  마지막 입력 1.9e+00 1.8e+00 1.7e+00
T=10  첫 입력 2.9e-03 6.5e-03 5.2e-03  /  마지막 입력 1.9e+00 1.8e+00 1.8e+00
T=20  첫 입력 5.8e-06 7.0e-06 4.2e-06  /  마지막 입력 1.9e+00 1.8e+00 1.8e+00
T=40  첫 입력 3.3e-11 3.4e-11 6.9e-12  /  마지막 입력 1.8e+00 1.8e+00 1.8e+00
```
- 한 줄에 시드 0·1·2의 값이 차례로 있다. 마지막 입력의 기울기는 길이와 상관없이 약 1.7~1.9다. 마지막 입력은 `tanh` 한 번만 거쳐 손실에 닿기 때문이다.
- 첫 입력의 기울기는 T=5에서 약 0.1~0.2, T=10에서 약 3~7 × 10⁻³, T=20에서 약 4~7 × 10⁻⁶, T=40에서 약 10⁻¹¹까지 내려갔다. 길이가 두 배가 될 때마다 자릿수가 몇 개씩 줄어들어, T=40에서는 마지막 입력의 약 10¹¹분의 1이다. 시드 세 개 모두 방향이 같았다.
- 이 표는 입력에 대한 기울기다. 가중치의 기울기는 시점마다 생긴 항의 합인데(13-12절), 앞 시점의 항에는 같은 방식으로 작아진 상태 기울기($\delta_t$)가 곱해진다. 그래서 첫 단어와 정답을 잇는 방향으로 가중치를 바꾸는 신호는 거의 0이다. **먼 과거의 입력일수록 학습 신호가 약해진다.**
- 이 표는 기본 초기화·이 입력 분포·은닉 32라는 **한 조건에서 관측한 값**이다. $W_h$가 크면 반대로 기울기가 커질 수도 있다(기울기 폭발). 순환 층이면 언제나 이만큼 줄어든다는 법칙으로 읽지 않는다.

::quiz{id="ch13-i06"}

::quiz{id="ch13-i07"}

## 13-6. 길이와 패딩

### 유효 길이와 마지막 실제 시점

길이가 다른 문장을 `(B, L)`로 묶으려고 짧은 문장 오른쪽을 패딩 0으로 채웠다(02장). 그러면 짧은 문장의 마지막 시점 `[:, -1]`은 단어가 아니라 패딩이다. 실제 단어가 있는 위치는 `ids != 0`(유효 위치 표시, True가 실제 단어)이고, 행마다 더하면 실제 길이다(05장 불리언 합). `.int()`는 True·False를 1·0 정수로 바꿔 보기 쉽게 출력한다.

```python
ids_pad = torch.tensor([[3, 5, 2, 0, 0],
                        [4, 1, 0, 0, 0],
                        [2, 2, 6, 1, 3]])               # (B, L) = (3, 5), 오른쪽 패딩
valid = ids_pad != 0                                  # (3, 5) True = 실제 단어
lengths = valid.sum(dim=1)                            # 유효 길이 (3,)
print(valid.int())
print(lengths.tolist(), (lengths - 1).tolist())
```

```output
tensor([[1, 1, 1, 0, 0],
        [1, 1, 0, 0, 0],
        [1, 1, 1, 1, 1]], dtype=torch.int32)
[3, 2, 5] [2, 1, 4]
```
마지막 실제 시점의 번호는 `lengths - 1`이다(번호가 0부터라서). 두 번째 문장은 ID 1(`<unk>`)이 있어도 실제 단어이므로 길이 2다.

표본마다 다른 시점을 고르는 것은 08장 8-5절의 `[np.arange(len(X)), labels]`, 12장 12-5절의 `p[torch.arange(2), y]`와 같은 인덱싱이다. 그때는 2차원에서 표본마다 열 하나를 골랐고, 지금은 `(B, L, H)`에서 표본마다 시점 하나를 고른다. 결과는 표본마다 길이 H 벡터 하나인 `(B, H)`다. 값을 알아보기 쉬운 작은 배열로 본다.

```python
out_demo = torch.arange(3 * 5 * 2).reshape(3, 5, 2)   # (B, L, H) = (3, 5, 2), 값 = 위치 번호
picked = out_demo[torch.arange(3), lengths - 1]       # 표본 b에서 시점 lengths[b]-1
print(tuple(picked.shape), picked.tolist())
print("[:, -1] →", out_demo[:, -1].tolist())
```

```output
(3, 2) [[4, 5], [12, 13], [28, 29]]
[:, -1] → [[8, 9], [18, 19], [28, 29]]
```
`torch.arange(3)`이 표본 번호 [0, 1, 2], `lengths - 1`이 시점 번호 [2, 1, 4]라서, (0, 2), (1, 1), (2, 4) 위치의 벡터를 하나씩 꺼냈다. `[:, -1]`은 모든 표본에서 시점 4를 꺼내므로, 앞의 두 문장에서는 패딩 시점의 값이다.

### 순환 층은 패딩 시점도 계산한다

`padding_idx=0`으로 패딩의 임베딩을 0 벡터로 만들어도, 순환 층은 그 시점을 건너뛰지 않는다. 입력 $x_t$가 0이어도 $h_t = \tanh(h_{t-1} W_h + b)$로 상태가 계속 바뀐다. 같은 문장 `[3, 5, 2]`를 길이 3, 5, 8로 패딩해 넣어 본다. 텐서의 `.all()`은 원소가 모두 True인지를 하나의 참·거짓으로 돌려준다.

```python
torch.manual_seed(0)
emb_d = nn.Embedding(7, 2, padding_idx=0)
rnn_d = nn.RNN(2, 3, batch_first=True)
outs = {}
for L in [3, 5, 8]:
    ids_one = torch.zeros(1, L, dtype=torch.long)
    ids_one[0, :3] = torch.tensor([3, 5, 2])
    with torch.no_grad():
        outs[L], _ = rnn_d(emb_d(ids_one))
    print(f"길이 {L}: 패딩 임베딩이 0", bool((emb_d(ids_one)[0, 3:] == 0).all()))
real_last = [outs[L][0, 2] for L in [3, 5, 8]]        # 마지막 실제 시점(번호 2)
pad_last = [outs[L][0, -1] for L in [3, 5, 8]]        # [:, -1]
print("lengths-1로 고름: 모두 같다", all(torch.allclose(real_last[0], v, atol=1e-6) for v in real_last))
print("[:, -1]로 고름: 길이 3과 같다", [torch.allclose(pad_last[0], v, atol=1e-6) for v in pad_last])
```

```output
길이 3: 패딩 임베딩이 0 True
길이 5: 패딩 임베딩이 0 True
길이 8: 패딩 임베딩이 0 True
lengths-1로 고름: 모두 같다 True
[:, -1]로 고름: 길이 3과 같다 [True, False, False]
```
- 패딩 위치의 임베딩은 0인데도, 패딩 길이에 따라 `[:, -1]`의 값이 달라졌다. **패딩 시점에서도 이전 상태와 절편으로 상태가 갱신되기 때문이다.**
- `lengths - 1`로 고른 마지막 실제 시점의 값은 패딩 길이와 상관없이 같다. 그 시점까지의 계산이 같기 때문이다.
- 그래서 **오른쪽 패딩에서 `output[:, -1]`을 쓰면 짧은 문장일수록 패딩 시점의 상태를 쓰게 된다.** 오류는 나지 않아서 알아채기 어렵다.

길이가 0인 문장이 섞이면 또 다른 함정이 생긴다.

```python
empty = torch.tensor([[0, 0, 0, 0, 0]])               # (f) 단어가 하나도 없는 문장
len0 = (empty != 0).sum(dim=1)
print(len0.tolist(), (len0 - 1).tolist(), tuple(out_demo[torch.arange(1), len0 - 1].shape))
```

```output
[0] [-1] (1, 2)
```
길이 0이면 `lengths - 1`이 −1이고, 파이썬 인덱스에서 −1은 "마지막"이라 **오류 없이 마지막 패딩 시점을 조용히 고른다.** 그래서 13-9절은 빈 문장을 먼저 지우고 `1 ≤ lengths`를 `assert`로 점검한다.

PyTorch에는 패딩 시점을 아예 계산하지 않게 묶어 넘기는 `torch.nn.utils.rnn.pack_padded_sequence`가 있다. 이 장은 원리가 드러나는 `lengths - 1` 방식만 쓴다.

![오른쪽 패딩된 짧은 문장에서 마지막 열은 패딩 시점이고, 마지막 실제 시점은 그보다 앞에 있다](/figures/ai/ch13_패딩_함정.svg)

**그림 설명.** 세 줄짜리 격자가 있고 각 줄은 문장 하나, 각 칸은 시점 하나다. 실제 단어 칸은 진하게, 패딩 칸은 빗금으로 표시했다. 줄마다 마지막 실제 칸(시점 2, 1, 4)에 초록 테두리가 있고, 맨 오른쪽 열(시점 4)에는 빨간 테두리가 있다. 첫째·둘째 줄에서 빨간 테두리는 빗금 칸 위에 있다. 빗금 칸 위의 작은 화살표는 패딩 시점에서도 상태가 갱신된다는 뜻이다.

::quiz{id="ch13-i08"}

## 13-7. LSTM

순환 층에서 먼 과거의 정보는 매 시점 `W_h`와 `tanh`를 거치며 바뀐다. **LSTM**(Long Short-Term Memory)은 은닉 상태와 별도로 **셀 상태**(cell state)라는 두 번째 상태를 두고, 셀 상태는 곱하고 더하는 단순한 경로로만 갱신한다.

### ① 스칼라로 본 보존량

셀 상태 하나를 숫자로 생각한다. 이전 값 $c_{t-1}$에서 얼마를 남기고(망각 비율 $f$), 새 후보 $g$를 얼마나 더할지(입력 비율 $i$)를 0~1 값으로 정한다.

$$
c_t = f \cdot c_{t-1} + i \cdot g
$$

```python
c_prev, g_new = 2.0, -1.0
for f_, i_ in [(0.9, 0.1), (1.0, 0.0), (0.0, 1.0)]:
    print(f"f={f_}, i={i_}: c = {f_ * c_prev + i_ * g_new:.2f}")
```

```output
f=0.9, i=0.1: c = 1.70
f=1.0, i=0.0: c = 2.00
f=0.0, i=1.0: c = -1.00
```
$f=1, i=0$이면 이전 값이 그대로 남고, $f=0, i=1$이면 이전 값을 버리고 새 후보로 바뀐다. 0~1 사이 값을 곱해 얼마나 통과시킬지 조절하는 장치를 **게이트**(gate)라 한다. 문처럼 열고 닫는 둘 중 하나가 아니라, 0~1 사이 비율을 곱하는 것이다.

### ② 벡터에서는 원소별 곱

실제 셀 상태는 길이 H 벡터이고, 게이트도 길이 H 벡터다. 칸마다 다른 비율을 곱하므로 원소별 곱 `*`(10장 10-7절의 ⊙)를 쓴다. 행렬곱 `@`과 구분한다.

```python
f_vec = np.array([1.0, 0.5, 0.0])
c_vec = np.array([2.0, 2.0, 2.0])
print(f_vec * c_vec, f_vec @ c_vec)                  # 원소별 곱 (H,) / 내적(스칼라)
```

```output
[2. 1. 0.] 3.0
```
첫 칸은 모두 남기고, 둘째 칸은 절반, 셋째 칸은 모두 지운다. `@`은 세 칸을 곱해 더한 스칼라라서 게이트에 맞지 않는다.

### ③ 세 게이트와 후보

LSTM은 시점마다 $x_t$와 $h_{t-1}$로 네 묶음을 계산한다. 세 게이트는 시그모이드(0~1, 10장)를, 후보는 `tanh`(−1~1)를 쓴다.

| 이름 | 식(활성화 전은 모두 $x_t W_x + h_{t-1} W_h + b$ 꼴) | 하는 일 |
|---|---|---|
| 입력 게이트 $i_t$ | 시그모이드 | 새 후보를 얼마나 더할지 |
| 망각 게이트 $f_t$ | 시그모이드 | 이전 셀 상태를 얼마나 남길지 |
| 후보 $g_t$(공식 문서의 cell gate) | `tanh` | 새로 더할 내용 |
| 출력 게이트 $o_t$ | 시그모이드 | 셀 상태를 은닉 상태로 얼마나 내보낼지 |

그래서 LSTM은 "게이트 네 개"가 아니라 **세 게이트와 후보, 네 가중치 묶음**이다. 묶음마다 자기 $W_x$, $W_h$, $b$를 따로 갖는다.

### ④ 셀 상태와 은닉 상태

$$
c_t = f_t \odot c_{t-1} + i_t \odot g_t
$$

$$
h_t = o_t \odot \tanh(c_t)
$$

셀 상태 $c_t$는 이전 셀 상태에 게이트를 원소별로 곱하고 더하는 것으로만 바뀐다. `W_h`를 곱하거나 `tanh`를 씌우는 단계가 이 경로에는 없다. 은닉 상태 $h_t$는 셀 상태를 `tanh`로 −1~1에 맞추고 출력 게이트를 곱한 것이며, 다음 시점의 게이트 계산과 이 층의 출력에 쓰인다. 처음 상태 $h_0$, $c_0$은 0이다.

![셀 상태가 위쪽 가로선을 따라 곱하기와 더하기만 거쳐 지나가고, 아래에서 세 게이트와 후보가 그 선에 들어온다](/figures/ai/ch13_LSTM_셀.svg)

**그림 설명.** 상자 위쪽을 가로지르는 굵은 선이 셀 상태 경로다. 왼쪽에서 c_{t-1}이 들어와 ⊙(망각 게이트 f)를 지나고, ⊕에서 i ⊙ g를 더한 뒤 오른쪽으로 c_t가 나간다. 상자 아래에서는 h_{t-1}과 x_t가 합쳐져 네 갈래(시그모이드 f, i, o와 tanh g)로 나뉜다. 오른쪽 위에서 c_t가 tanh를 거쳐 o와 곱해져 h_t가 된다. 셀 상태 경로에는 곱하기와 더하기만 있다.

### ⑤ 네 묶음의 저장 순서: i·f·g·o

`nn.LSTM`은 네 묶음의 가중치를 세로로 이어 붙여 하나의 행렬로 저장한다. 그래서 `weight_ih_l0`이 `(4H, E)`다. **저장 순서는 i, f, g, o다**(공식 문서). ④의 식에서는 f가 먼저 나오지만 저장은 i가 먼저이니 행 번호로 나눌 때 조심한다.

| 행 범위 | 묶음 |
|---|---|
| `0 : H` | 입력 게이트 i |
| `H : 2H` | 망각 게이트 f |
| `2H : 3H` | 후보 g |
| `3H : 4H` | 출력 게이트 o |

```python
torch.manual_seed(0)
lstm = nn.LSTM(input_size=2, hidden_size=3, batch_first=True)
for name, prm in lstm.named_parameters():
    print(name, tuple(prm.shape))
print("LSTM(32, 64):", tuple(nn.LSTM(32, 64).weight_ih_l0.shape), sum(p.numel() for p in nn.LSTM(32, 64).parameters()),
      "/ RNN(32, 64):", tuple(nn.RNN(32, 64).weight_ih_l0.shape), sum(p.numel() for p in nn.RNN(32, 64).parameters()))
```

```output
weight_ih_l0 (12, 2)
weight_hh_l0 (12, 3)
bias_ih_l0 (12,)
bias_hh_l0 (12,)
LSTM(32, 64): (256, 32) 25088 / RNN(32, 64): (64, 32) 6272
```
`(12, 2)`는 4 × 3 = 12행이다. 매개변수 수는 순환 층 식의 4배인 $4(E \cdot H + H \cdot H + 2H)$다. `LSTM(32, 64)`는 25,088개로 `RNN(32, 64)`의 6,272개의 4배다.

### ⑥ NumPy와 `nn.LSTM` 일치

```python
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

Q = {name: prm.detach().numpy().astype(np.float64) for name, prm in lstm.named_parameters()}
H_l, h_last, c_last = lstm_numpy(X, Q["weight_ih_l0"], Q["weight_hh_l0"], Q["bias_ih_l0"], Q["bias_hh_l0"])
out_l, (h_n_l, c_n_l) = lstm(Xs)                      # 두 번째 값이 (h_n, c_n) 튜플이다
print(tuple(out_l.shape), tuple(h_n_l.shape), tuple(c_n_l.shape))
print(np.allclose(out_l.detach().numpy(), H_l, atol=1e-6), np.allclose(c_n_l[0].detach().numpy(), c_last, atol=1e-6))
```

```output
(2, 4, 3) (1, 2, 3) (1, 2, 3)
True True
```
- 출력과 마지막 셀 상태가 허용 오차 `atol=1e-6` 안에서 같다. 행 순서를 i·f·g·o로 나눈 것이 맞았다는 뜻이다.
- `nn.LSTM`은 `(output, (h_n, c_n))`을 돌려준다. 두 번째 값이 상태 두 개를 담은 튜플이다.

### ⑦ 이상화 실험: 게이트를 고정하면

셀 상태의 덧셈 경로가 무엇을 가능하게 하는지 보려고, 게이트를 사람이 고정한 **이상화** 실험을 한다. 첫 시점에는 $i=1, f=0$으로 후보 $g_1$(첫 입력의 정보)을 셀 상태에 기록한다. 그 뒤로는 $f=1, i=0, o=1$로 고정한다. 그러면 $c_t = 1 \cdot c_{t-1} + 0 \cdot g_t = c_{t-1}$이라 셀 상태가 그대로 전달되고, $\partial c_T / \partial c_1 = 1$이다. 처음부터 $i=0$이면 첫 입력이 아예 기록되지 않아 기울기가 0이 되므로, 첫 시점은 기록용으로 따로 둔다.

시그모이드의 출력은 정확히 0이나 1이 될 수 없다. 이 실험은 학습된 LSTM이 아니라, 게이트가 이상적으로 열리고 닫혔을 때의 경로를 보는 것이다. 경로만 보면 되므로 셀 상태 하나, 첫 입력 $x_1$ 하나(스칼라 0.5)로 계산한다. 후보는 $g_1 = \tanh(x_1)$로 두고, 뒤 시점의 후보는 아무 값이나 넣는다. 스칼라 `x1`을 `requires_grad=True`로 만들고 마지막 은닉 상태 $h_T$에서 `backward()`하면 `x1.grad`가 $\partial h_T / \partial x_1$이다(10장 10-3절). 끝의 `math.isclose`는 두 실수가 반올림 오차 안에서 같은지 본다.

```python
def ideal_grad(T):
    x1 = torch.tensor(0.5, dtype=torch.float64, requires_grad=True)   # 첫 입력(스칼라)
    c = 1.0 * torch.tanh(x1)                                 # 첫 시점 f=0, i=1: c_1 = 0·c_0 + 1·g_1
    for t in range(2, T + 1):
        c = 1.0 * c + 0.0 * torch.tanh(torch.tensor(0.3 * t))   # 이후 f=1, i=0: 이전 값을 그대로 넘긴다
    (1.0 * torch.tanh(c)).backward()                         # h_T = o * tanh(c_T), o=1
    return x1.grad.item()

vals = [ideal_grad(T) for T in TS]                           # T = 5, 10, 20, 40
by_hand = (1 - math.tanh(0.5) ** 2) * (1 - math.tanh(math.tanh(0.5)) ** 2)   # 두 tanh의 미분의 곱
print(len(set(vals)) == 1, math.isclose(vals[0], by_hand))
```

```output
True True
```
네 길이의 기울기가 모두 같은 값이고, 손으로 구한 미분과도 같다. 게이트를 이렇게 고정하면 $c_T = c_1 = g_1$이고 $h_T = \tanh(g_1)$이라 첫 입력의 기울기가 **T와 무관하다.** 셀 상태끼리의 미분 $\partial c_T / \partial c_1$은 1이지만, T와 무관하다는 것이 첫 입력의 기울기가 1이라는 뜻은 아니다. 크기는 $g_1$을 만든 `tanh`와 출력의 `tanh`의 미분이 정한다. 여기서는 $(1 - \tanh^2(0.5)) \times (1 - \tanh^2(\tanh 0.5)) \approx 0.786 \times 0.814 \approx 0.640$이다.

### ⑧ 기본 초기화 LSTM은 여전히 줄어든다

이상화 실험은 셀 상태 경로가 정보를 보존할 **수 있다**는 것을 보여 줄 뿐이다. 실제 LSTM의 게이트는 학습으로 정해지는 시그모이드 값이고, 기본 초기화에서는 망각 게이트가 0.5 근처라 셀 상태도 매 시점 줄어든다. 13-5절과 같은 측정을 기본 초기화 `nn.LSTM`으로 해서 표에 열을 더한다.

```python
grad_table["LSTM"] = {T: [first_last_grad(lambda: nn.LSTM(16, 32, batch_first=True), T, s) for s in SEEDS] for T in TS}
print("첫 입력 기울기(시드 0·1·2)")
for T in TS:
    rnn_f = " ".join(f"{f:.1e}" for f, _ in grad_table["RNN"][T])
    lstm_f = " ".join(f"{f:.1e}" for f, _ in grad_table["LSTM"][T])
    print(f"T={T:2d}  RNN {rnn_f}  |  LSTM {lstm_f}")
```

```sample
첫 입력 기울기(시드 0·1·2)
T= 5  RNN 1.2e-01 2.0e-01 9.1e-02  |  LSTM 4.0e-02 6.4e-02 6.1e-02
T=10  RNN 2.9e-03 6.5e-03 5.2e-03  |  LSTM 3.2e-03 7.9e-03 4.9e-03
T=20  RNN 5.8e-06 7.0e-06 4.2e-06  |  LSTM 1.7e-05 7.7e-05 4.6e-05
T=40  RNN 3.3e-11 3.4e-11 6.9e-12  |  LSTM 8.5e-10 9.2e-09 6.7e-09
```
- 기본 초기화 LSTM도 길이가 길수록 첫 입력의 기울기가 줄었다. T=5에서 약 0.04~0.06이던 값이 T=40에서는 약 10⁻⁹~10⁻⁸이다. 시드 세 개 모두 같은 방향이다.
- 줄어드는 속도는 달랐다. 같은 시드끼리는 RNN과 LSTM이 같은 입력을 받으므로 짝지어 비교할 수 있다. T=5에서는 LSTM이 RNN의 약 0.3~0.7배로 작았고, T=10에서는 약 0.9~1.2배로 비슷했으며, T=20에서는 약 3~11배, T=40에서는 약 26~970배 컸다. 그래도 T=40의 LSTM 값은 이상화 실험의 약 0.64와 비교하면 0에 가깝다.
- 망각 게이트가 1이 아니라 0.5 근처인 시그모이드 값이라, 셀 상태 경로에서도 시점마다 곱해져 줄어든다. 이것도 기본 초기화라는 한 조건의 관측이다.

![첫 입력 기울기 크기를 로그 축에 그리면 RNN과 기본 초기화 LSTM 모두 길이가 길수록 내려가고, 긴 길이에서 LSTM이 RNN보다 덜 내려간다](/figures/ai/ch13_기울기_길이.svg)

**그림 설명.** 가로축은 길이 T(5, 10, 20, 40), 세로축은 첫 입력 기울기 노름의 배치 평균(로그 축, 10⁻¹²~1)이다. RNN(파랑)과 기본 초기화 LSTM(빨강) 두 계열을 시드 0·1·2의 점으로 찍고 시드 평균을 선으로 이었다. 두 계열 모두 오른쪽으로 갈수록 내려간다. RNN은 약 0.14(T=5)에서 약 2.5 × 10⁻¹¹(T=40)까지, LSTM은 약 0.055에서 약 6 × 10⁻⁹까지 내려간다. 두 선은 T=10 근처에서 만나고, 그보다 길면 LSTM이 위에 있다. 이상화 실험의 값(약 0.64, T와 무관)은 그림에 넣지 않았다.

**셀 상태의 덧셈 경로는 먼 과거의 정보를 보존할 가능성을 열어 줄 뿐이고, 게이트를 그렇게 여는 것은 학습으로 얻어야 하는 능력이다.** "LSTM은 기울기 소실이 없다"는 틀린 말이다. 13-8절에서 실제로 학습시켜 보면 LSTM도 긴 길이에서 학습에 실패할 수 있음을 본다.

### ⑨ GRU(선택)

**GRU**(Gated Recurrent Unit)는 게이트를 둘로 줄이고 셀 상태를 따로 두지 않는 순환 층이다. PyTorch에서는 `nn.GRU`이고, 가중치 묶음이 셋(게이트 둘과 후보)이라 `weight_ih_l0`이 `(3H, E)`다. 예를 들어 `nn.GRU(32, 64)`의 `weight_ih_l0`은 `(192, 32)`이고, 매개변수 수는 순환 층 식의 3배다. 이 장의 실험은 RNN과 LSTM만 쓴다.

::quiz{id="ch13-i09"}

::quiz{id="ch13-i10"}

## 13-8. 모델 조립과 기억 과제

이 절은 세 단계로 진행한다. 먼저 학습 없이 모델을 만들어 forward와 매개변수 등록을 확인한다. 다음으로 고정한 미니배치 하나로 학습이 되는지와 클리핑을 확인한다. 마지막으로 난수를 분리한 같은 조건에서 RNN과 LSTM을 비교한다.

### ① 순환 층은 튜플을 돌려준다

`nn.Sequential`은 앞 층의 출력을 다음 층에 그대로 넘긴다. 그런데 순환 층의 출력은 `(output, h_n)` 튜플이다.

```python
torch.manual_seed(0)
naive = nn.Sequential(nn.Embedding(11, 16, padding_idx=0), nn.RNN(16, 32, batch_first=True), nn.Linear(32, 10))
ids4 = torch.tensor([[3, 1, 4, 1, 5],
                     [9, 2, 6, 5, 3],
                     [5, 8, 9, 7, 9],
                     [3, 2, 3, 8, 4]])               # (B, L) = (4, 5)
try:
    naive(ids4)                                      # (e) 튜플을 Linear에 넘긴다
except TypeError as e:
    print("(e) 오류:", e)
res = naive[1](naive[0](ids4))
print(type(res).__name__, len(res), tuple(res[0].shape), tuple(res[1].shape))
```

```output
(e) 오류: linear(): argument 'input' (position 1) must be Tensor, not tuple
tuple 2 (4, 5, 32) (1, 4, 32)
```
`Linear`는 텐서를 기대하는데 튜플을 받아 `TypeError`가 났다. **순환 층 출력은 튜플이라 `Linear`에 바로 넣을 수 없고, 튜플을 풀어 마지막 실제 시점의 상태를 골라 넘겨야 한다.** 이 일을 `nn.Sequential`은 못 한다. 그래서 모델을 직접 클래스로 만든다.

### ② 모델 클래스: `nn.Module`

11장 11-4절에서 `Dataset`을 상속한 클래스를 만들었다. 모델도 같은 방식으로 `nn.Module`을 상속해 만든다. 정할 것은 두 가지다.

- `__init__`: 쓸 층을 만들어 `self.이름 = 층`으로 붙여 둔다. 맨 앞의 `super().__init__()`은 물려받은 `nn.Module`의 준비 작업(매개변수를 모아 둘 자리 만들기 등)을 먼저 실행한다. 이것을 빼면 층을 붙이는 줄에서 오류가 난다.
- `forward`: 입력을 받아 출력을 계산하는 순서를 쓴다. `model(ids)`처럼 객체를 함수처럼 부르면 `forward`가 실행된다. `ds[i]`가 `__getitem__`을 부른 것과 같은 방식이다.

```python
class SeqClassifier(nn.Module):
    def __init__(self, cell, vocab_size, emb_dim, hidden, n_out):
        super().__init__()                                   # nn.Module의 준비 작업을 먼저
        self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.rnn = cell(emb_dim, hidden, batch_first=True)   # cell 자리에 nn.RNN 또는 nn.LSTM
        self.head = nn.Linear(hidden, n_out)

    def forward(self, ids):                                  # ids: (B, L) long, 패딩 0
        out, _ = self.rnn(self.emb(ids))                     # 튜플을 푼다. out (B, L, H)
        lengths = (ids != 0).sum(dim=1)                      # 유효 길이 (B,)
        last = out[torch.arange(len(ids)), lengths - 1]      # 마지막 실제 시점 (B, H)
        return self.head(last)                               # 점수 (B, n_out)

torch.manual_seed(0)
model = SeqClassifier(nn.RNN, 11, 16, 32, 10)
for name, prm in model.named_parameters():
    print(name, tuple(prm.shape))
print("출력", tuple(model(ids4).shape))
for cell in [nn.RNN, nn.LSTM]:
    print(cell.__name__, "매개변수 수", sum(p.numel() for p in SeqClassifier(cell, 11, 16, 32, 10).parameters()))
```

```output
emb.weight (11, 16)
rnn.weight_ih_l0 (32, 16)
rnn.weight_hh_l0 (32, 32)
rnn.bias_ih_l0 (32,)
rnn.bias_hh_l0 (32,)
head.weight (10, 32)
head.bias (10,)
출력 (4, 10)
RNN 매개변수 수 2106
LSTM 매개변수 수 6906
```
- `cell`에는 층을 만드는 클래스 자체(`nn.RNN`이나 `nn.LSTM`)를 넘긴다. 괄호를 붙이지 않았으므로 아직 층이 아니고, `__init__` 안에서 `cell(emb_dim, hidden, batch_first=True)`로 만든다. 그래서 같은 클래스로 두 모델을 만든다.
- `out, _ = …`는 튜플의 첫 값만 받고 두 번째 값(RNN은 `h_n`, LSTM은 `(h_n, c_n)`)은 버린다. 패딩이 있을 수 있으므로 `h_n` 대신 13-6절의 `lengths - 1`로 마지막 실제 시점을 고른다.
- `named_parameters()`가 `emb.`, `rnn.`, `head.`로 시작하는 이름으로 모든 매개변수를 찾았다. `self`에 붙인 층의 매개변수가 자동으로 등록되기 때문이다. RNN 모델은 임베딩 176 + 순환 층 1,600 + `Linear` 330 = 2,106개, LSTM 모델은 순환 층이 4배(6,400)라 6,906개다.

층을 `self`에 바로 붙여야 하는 이유를 확인한다. 파이썬 리스트에 담아 붙이면 등록되지 않는다.

```python
class Registered(nn.Module):
    def __init__(self):
        super().__init__()
        self.layer = nn.Linear(4, 2)                 # 층을 self에 바로 붙인다

class NotRegistered(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = [nn.Linear(4, 2)]              # 파이썬 리스트에 담아 붙인다

print(sum(p.numel() for p in Registered().parameters()), sum(p.numel() for p in NotRegistered().parameters()))
```

```output
10 0
```
리스트 안의 층은 `parameters()`에 나오지 않는다. 옵티마이저에 넘어가지 않으므로, 오류는 나지 않지만 그 층은 학습되지 않는다. 층을 `self.이름`으로 하나씩 붙인다.

::quiz{id="ch13-i11"}

### ③ 합성 기억 과제와 계약

순서를 기억해야만 풀리는 과제를 만든다. **규칙은 공개되어 있다.** 길이 T인 숫자열의 정답은 **첫 숫자**다. 모델은 맨 마지막 시점에서 판단하므로, 첫 숫자를 T − 1 시점 동안 상태에 들고 있어야 맞힌다.

계약은 이렇다.

| 항목 | 정한 값 |
|---|---|
| 입력 ID | 1~10의 정수, `(B, T)` long. 0은 패딩에 예약(이 과제는 모든 열의 길이가 같아 패딩이 없다) |
| 임베딩 | `Embedding(11, 16, padding_idx=0)` |
| 정답 | `y = 첫 ID − 1`(0~9), `(B,)` long |
| 출력·손실 | 점수 `(B, 10)`, `CrossEntropyLoss`(12장) |

`torch.randint(낮은 값, 높은 값, shape, generator=…)`는 낮은 값 이상 높은 값 **미만**의 정수 난수다(NumPy의 정수 난수와 같은 규칙). `torch.bincount`는 `np.bincount`와 같다.

```python
def make_memory(n, T, gen):
    X = torch.randint(1, 11, (n, T), generator=gen)  # ID 1~10, 0은 쓰지 않는다
    return X, X[:, 0] - 1                            # 정답: 첫 ID − 1 (0~9)

Xm, ym = make_memory(4, 6, torch.Generator().manual_seed(0))
print(Xm)
print(ym, ym.dtype)
Xc, yc = make_memory(19_200, 10, torch.Generator().manual_seed(1))
print(Xc.min().item(), Xc.max().item(), torch.equal(yc, Xc[:, 0] - 1), torch.bincount(yc).tolist())
```

```output
tensor([[ 5, 10,  4,  1,  4, 10],
        [ 8,  4,  8,  4,  2,  7],
        [ 7, 10,  9,  7,  7,  9],
        [ 5,  4,  7, 10,  2,  5]])
tensor([4, 7, 6, 4]) torch.int64
1 10 True [1971, 1934, 1917, 1877, 1904, 1972, 1961, 1876, 1935, 1853]
```
정답이 규칙대로 만들어졌고(점검 결과 `True`), 정답 10개 범주가 고르게 섞여 있다. 아무것도 기억하지 못하는 모델의 정확도는 0.1 근처, 손실은 균등 예측 기준 $\log 10 \approx 2.303$(12장) 근처다.

### ④ 난수 분리 계약

RNN과 LSTM을 공정하게 비교하려면 모델 말고는 모두 같아야 한다. 이 절은 난수를 세 갈래로 나눈다.

- **데이터 생성**: 훈련 숫자열은 전용 생성기(`torch.Generator`)로 만든다. 평가 숫자열은 훈련과 독립인 다른 생성기로 한 번 만들어 고정하고, 두 모델이 같은 평가 자료를 쓴다.
- **모델 초기화**: `torch.manual_seed(seed)` 바로 뒤에 모델을 만든다.
- **배치 섞기**: `DataLoader`에 시드를 준 생성기를 따로 넘긴다(11장).

RNN과 LSTM은 초기화에서 쓰는 난수 개수가 달라서, 전역 난수 하나로 이어서 돌리면 뒤 모델의 데이터나 섞는 순서가 달라진다. 그래서 **학습 함수 맨 앞에서 세 가지를 모두 다시 설정한다.** 시드가 같으면 RNN과 LSTM은 같은 훈련 데이터를 같은 순서로 본다. 한 가지 한계가 있다. T=5에서는 가능한 숫자열이 10⁵개뿐이라 평가 숫자열 2,000개 가운데 약 17%가 훈련 숫자열에도 나온다. 규칙이 단순해 결론은 같지만, T=5의 평가 정확도에는 외운 열이 일부 섞여 있다.

### ⑤ 고정 미니배치로 학습 확인과 기울기 클리핑

큰 비교를 돌리기 전에, 표본 64개짜리 미니배치 하나만 반복 학습해 손실이 내려가는지 본다. 이것도 안 내려가면 데이터·모델·루프 어딘가가 틀린 것이다.

학습 루프에는 **기울기 클리핑**(gradient clipping)을 넣는다. `nn.utils.clip_grad_norm_(매개변수, max_norm)`은 모든 매개변수의 기울기를 한 벡터로 이어 본 전체 L2 노름이 `max_norm`보다 크면, 모든 기울기에 같은 비율을 곱해 전체 노름을 `max_norm`으로 줄인다. 방향은 그대로다. 반환값은 줄이기 **전**의 전체 노름이다. 기울기를 바꾸는 일이므로 **`backward()`로 기울기를 만든 뒤, `step()`으로 쓰기 전**에 부른다. 원소마다 ±1로 자르는 방식(`clamp(-1, 1)`, 범위 밖 값을 경계값으로 바꾼다)과 비교한다. `p.grad`에 텐서를 직접 넣어 기울기를 흉내 낸다.

```python
p = torch.zeros(2, requires_grad=True)
p.grad = torch.tensor([3.0, 4.0])                    # 기울기를 직접 넣는다 (노름 5)
total = nn.utils.clip_grad_norm_([p], max_norm=1.0)
print("클리핑 전 노름", total, "→ 클리핑 뒤", p.grad)
print("원소별 ±1 자르기", torch.tensor([3.0, 4.0]).clamp(-1.0, 1.0))
```

```output
클리핑 전 노름 tensor(5.) → 클리핑 뒤 tensor([0.6000, 0.8000])
원소별 ±1 자르기 tensor([1., 1.])
```
전체 노름 제한은 (3, 4)를 같은 방향의 (0.6, 0.8)로 줄였다. 원소별 자르기는 (1, 1)이 되어 방향이 바뀐다. 이 장은 전체 노름 제한을 쓴다.

```python
Xb, yb = make_memory(64, 5, torch.Generator().manual_seed(7))
loss_fn = nn.CrossEntropyLoss()
torch.manual_seed(0)
probe = SeqClassifier(nn.RNN, 11, 16, 32, 10)
opt = torch.optim.Adam(probe.parameters(), lr=0.01)
norms = []
for step in range(1, 61):
    opt.zero_grad()
    loss = loss_fn(probe(Xb), yb)
    loss.backward()
    norm = nn.utils.clip_grad_norm_(probe.parameters(), max_norm=1.0)   # backward()와 step() 사이
    opt.step()
    norms.append(norm.item())
    if step in (1, 20, 40, 60):
        print(f"스텝 {step}: 손실 {loss.item():.3f}, 클리핑 전 전체 노름 {norm.item():.2f}")
print(f"60스텝 중 클리핑 전 전체 노름 최댓값 {max(norms):.2f}, 1.0을 넘은 스텝 {sum(v > 1.0 for v in norms)}개")
print("균등 예측 기준 손실 log 10 =", round(math.log(10), 3))
```

```sample
스텝 1: 손실 2.320, 클리핑 전 전체 노름 0.40
스텝 20: 손실 0.331, 클리핑 전 전체 노름 0.29
스텝 40: 손실 0.014, 클리핑 전 전체 노름 0.02
스텝 60: 손실 0.004, 클리핑 전 전체 노름 0.01
60스텝 중 클리핑 전 전체 노름 최댓값 0.50, 1.0을 넘은 스텝 0개
균등 예측 기준 손실 log 10 = 2.303
```
- 첫 스텝의 손실 약 2.32는 균등 예측 기준 $\log 10 \approx 2.303$과 비슷하다. 아직 아무것도 모르는 모델이 정상적으로 시작했다는 뜻이다. 60스텝 만에 손실이 0.004 근처까지 내려갔다. 표본 64개를 외운 것일 뿐이라 일반화의 증거는 아니지만, 데이터·모델·루프가 연결되어 학습이 일어난다는 점검은 통과했다.
- 이번 실행에서는 60스텝 내내 클리핑 전 전체 노름이 1.0보다 작았다(최대 약 0.5). 클리핑은 노름이 기준을 넘을 때만 기울기를 줄이므로, 이 실행에서는 아무것도 바꾸지 않았다. 다음 비교에서는 클리핑이 실제로 작동한 실행이 있다.

손실이 `nan`이 되면 클리핑부터 넣지 않는다. 먼저 손실·입력·기울기가 유한한지(`torch.isfinite`)와 학습률을 확인한다. 클리핑은 **유한하지만 큰** 기울기에 쓰는 장치이고, 이미 `nan`인 기울기는 고쳐 주지 않는다.

### ⑥ 길이별 비교: T = 5, 10, 20, 시드 3개

훈련 숫자열 19,200개를 배치 64로 섞어 1,500스텝(5에폭) 학습한다. Adam 학습률 0.01, 임베딩 16, 은닉 32, 클리핑 1.0이다. 평가는 따로 만든 2,000개로 한다. 학습 함수는 시작할 때 ④의 세 난수를 다시 설정하고, 첫 스텝의 손실, 끝난 뒤 훈련 데이터 전체의 손실, 평가 손실과 정확도, 클리핑이 작동한 스텝 수(클리핑 전 전체 노름 > 1.0), 학습 시간을 돌려준다. 에폭 수가 아니라 스텝 수로 끝내려고 `while 조건:`(조건이 참인 동안 반복)으로 `DataLoader`를 여러 번 돌고, 스텝이 다 차면 `break`로 나온다.

```python
N_TRAIN, BATCH, STEPS, LR = 19_200, 64, 1_500, 0.01

def train_memory(cell, T, seed, steps=STEPS):
    X_tr, y_tr = make_memory(N_TRAIN, T, torch.Generator().manual_seed(100 + seed))   # 데이터 생성
    X_ev, y_ev = make_memory(2_000, T, torch.Generator().manual_seed(999))            # 평가: 고정, 공통
    torch.manual_seed(seed)                                                          # 모델 초기화
    model = SeqClassifier(cell, 11, 16, 32, 10)
    opt = torch.optim.Adam(model.parameters(), lr=LR)
    loader = DataLoader(TensorDataset(X_tr, y_tr), batch_size=BATCH, shuffle=True, num_workers=0,
                        generator=torch.Generator().manual_seed(seed))                # 배치 섞기
    step, first, clipped, t0 = 0, None, 0, time.perf_counter()
    model.train()
    while step < steps:
        for xb, yb in loader:
            opt.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            clipped += nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0).item() > 1.0   # 클리핑이 작동한 스텝
            opt.step()
            first = loss.item() if first is None else first
            step += 1
            if step == steps:
                break
    seconds = time.perf_counter() - t0
    model.eval()
    with torch.no_grad():
        tr_loss = loss_fn(model(X_tr), y_tr).item()
        z = model(X_ev)
        ev_loss = loss_fn(z, y_ev).item()
        ev_acc = (z.argmax(dim=1) == y_ev).float().mean().item()
    return {"acc": ev_acc, "first": first, "train": tr_loss, "eval": ev_loss, "clipped": clipped, "seconds": seconds}

mem = {}
for T in [5, 10, 20]:
    for name, cell in [("RNN", nn.RNN), ("LSTM", nn.LSTM)]:
        mem[(name, T)] = [train_memory(cell, T, s) for s in [0, 1, 2]]
        rs = mem[(name, T)]
        print(f"T={T:2d} {name:4s} 정확도 {[round(r['acc'], 3) for r in rs]} 평균 {np.mean([r['acc'] for r in rs]):.3f} | "
              f"첫 손실 {[round(r['first'], 2) for r in rs]} 훈련 손실 {[round(r['train'], 2) for r in rs]} "
              f"평가 손실 {[round(r['eval'], 2) for r in rs]} | 클리핑 {[r['clipped'] for r in rs]} | "
              f"{np.mean([r['seconds'] for r in rs]):.1f}초")
```

```sample
T= 5 RNN  정확도 [1.0, 1.0, 1.0] 평균 1.000 | 첫 손실 [2.32, 2.31, 2.28] 훈련 손실 [0.0, 0.0, 0.0] 평가 손실 [0.0, 0.0, 0.0] | 클리핑 [10, 11, 18] | 3.1초
T= 5 LSTM 정확도 [1.0, 1.0, 1.0] 평균 1.000 | 첫 손실 [2.3, 2.3, 2.32] 훈련 손실 [0.0, 0.0, 0.0] 평가 손실 [0.0, 0.0, 0.0] | 클리핑 [6, 4, 6] | 3.2초
T=10 RNN  정확도 [1.0, 0.771, 0.703] 평균 0.825 | 첫 손실 [2.33, 2.38, 2.32] 훈련 손실 [0.0, 0.41, 0.43] 평가 손실 [0.0, 0.42, 0.42] | 클리핑 [132, 170, 110] | 3.9초
T=10 LSTM 정확도 [0.694, 1.0, 1.0] 평균 0.898 | 첫 손실 [2.3, 2.3, 2.32] 훈련 손실 [0.58, 0.0, 0.0] 평가 손실 [0.59, 0.0, 0.0] | 클리핑 [22, 33, 35] | 3.6초
T=20 RNN  정확도 [0.828, 0.104, 0.808] 평균 0.580 | 첫 손실 [2.34, 2.3, 2.35] 훈련 손실 [0.36, 2.33, 0.43] 평가 손실 [0.37, 2.33, 0.44] | 클리핑 [133, 51, 56] | 5.4초
T=20 LSTM 정확도 [0.097, 0.11, 0.094] 평균 0.100 | 첫 손실 [2.31, 2.3, 2.32] 훈련 손실 [2.3, 2.3, 2.3] 평가 손실 [2.3, 2.31, 2.31] | 클리핑 [0, 0, 0] | 4.3초
```
결과를 길이별로 읽는다. 목록은 시드 0·1·2의 순서이고, 훈련 손실은 학습이 끝난 뒤 잰 값이다(학습 중 손실의 변화는 기록하지 않았다).

- **T=5**: 두 모델 모두 세 시드에서 평가 정확도 1.0이다. 짧은 길이에서는 둘 다 작동하므로 학습 코드 자체는 문제가 없다.
- **T=10**: RNN은 [1.0, 0.771, 0.703], LSTM은 [0.694, 1.0, 1.0]이다. 시드 0에서는 RNN이, 시드 1·2에서는 LSTM이 높았다. **어느 시드를 보느냐에 따라 승패가 뒤집힌다.** 정확도가 0.7 근처인 실행은 학습이 끝난 뒤의 훈련 손실도 0.4~0.6이었다.
- **T=20**: LSTM은 세 시드 모두 정확도 약 0.1(우연 수준)이고, 학습이 끝난 뒤의 훈련 손실도 약 2.30, 곧 $\log 10$이었다. **학습에 실패했다.** RNN은 두 시드에서 약 0.81~0.83이었지만 시드 1은 0.104로 역시 실패했다.
- **클리핑**: 1,500스텝 가운데 클리핑이 작동한(전체 노름 > 1.0) 스텝 수다. RNN은 T=10·20에서 실행마다 51~170스텝, LSTM은 0~35스텝이었다. ⑤의 고정 미니배치와 달리 이 비교에서는 클리핑이 실제로 기울기를 줄인 실행이 있다. T=20의 LSTM은 한 번도 작동하지 않았으므로, 이 실패는 클리핑이 기울기를 줄여서 생긴 것이 아니다.

T=20의 LSTM 실패를 진단 순서대로 본다. 첫 손실이 약 2.3으로 정상이고, 같은 코드가 T=5에서는 정확도 1.0에 도달했으므로 정답 생성이나 루프의 오류는 아니다. 최종 손실이 $\log 10$ 그대로인 것은 첫 숫자와 정답을 잇는 신호를 이 학습 예산(1,500스텝, 학습률 0.01) 안에서 찾지 못했다는 뜻이다. 13-7절에서는 초기화 직후 LSTM의 첫 입력 기울기가 T=20에서 RNN보다 컸는데도 학습은 LSTM이 실패했다. **초기화 시점의 기울기 크기만으로 학습 결과를 예측할 수 없다.** 학습률·스텝 수·초기화를 바꾸면 결과가 달라질 수 있지만, 이 장에서는 시험하지 않았다.

정리하면 이 조건에서 "LSTM이 RNN보다 낫다"고 말할 근거는 없다. 관측한 것은 길이가 길수록 두 모델 모두 실패할 수 있고, 성공과 실패가 시드에 따라 갈린다는 것이다. 비교 결과는 시드 하나가 아니라 여러 시드의 흔들림과 함께 읽는다.

![길이 5, 10, 20에서 RNN과 LSTM의 평가 정확도를 시드 셋의 점으로 찍었다](/figures/ai/ch13_기억과제.svg)

**그림 설명.** 가로축은 길이 T(5, 10, 20), 세로축은 평가 정확도(0~1)이고, 우연 수준 0.1에 회색 점선이 있다. 길이마다 RNN(파랑)과 LSTM(빨강)의 시드 0·1·2 결과를 점으로 찍고 시드 평균을 짧은 가로 막대로 표시했다. T=5에서는 여섯 점이 모두 1.0이다. T=10에서는 RNN이 1.0, 0.771, 0.703(평균 0.825), LSTM이 0.694, 1.0, 1.0(평균 0.898)이다. T=20에서는 RNN이 0.828, 0.104, 0.808(평균 0.580), LSTM 세 점(0.097, 0.110, 0.094)은 모두 0.1 점선 근처에 모여 있다. 점선 근처의 점은 학습에 실패한 실행이다.

::quiz{id="ch13-i12"}

## 13-9. 실제 글(1): NSMC 준비와 기준선

### 데이터 읽기

**NSMC**(Naver sentiment movie corpus)는 네이버 영화 리뷰 20만 건에 부정(0)·긍정(1) 라벨을 붙인 한국어 데이터다. 데이터 소유자 저장소(e9t/nsmc)가 훈련 파일 `ratings_train.txt`(15만 건)와 테스트 파일 `ratings_test.txt`(5만 건)를 합계 약 19.5MB로 공개하고, 저장소 README에 CC0(퍼블릭 도메인)로 명시했다. 처음 한 번 터미널에서 내려받는다. 이 명령도 12장처럼 `EDU_DATA_DIR`이 있으면 그 폴더를, 없으면 `~/.cache/edu-app/data`를 고르므로 읽는 코드와 경로가 같다.

```bash
python -c "import os, urllib.request; from pathlib import Path; d = Path(os.environ.get('EDU_DATA_DIR', str(Path.home() / '.cache' / 'edu-app' / 'data'))) / 'nsmc'; d.mkdir(parents=True, exist_ok=True); [urllib.request.urlretrieve('https://raw.githubusercontent.com/e9t/nsmc/master/' + n, str(d / n)) for n in ['ratings_train.txt', 'ratings_test.txt']]"
```

파일은 탭으로 나뉜 세 열(`id`, `document`, `label`)이다. `pd.read_csv`(03장)에 `sep="\t"`과 `quoting=3`을 준다. `quoting=3`(`csv.QUOTE_NONE`)은 큰따옴표를 특별하게 다루지 않고 글자 그대로 읽으라는 뜻이다. 리뷰 안에 큰따옴표가 들어 있어서, 기본값으로 읽으면 따옴표를 묶음 기호로 해석해 일부 리뷰의 글이 바뀐다. `value_counts()`(03장) 뒤의 `.sort_index()`는 결과를 라벨 순서(0, 1)로 정렬한다.

```python
DATA = os.environ.get("EDU_DATA_DIR", str(Path.home() / ".cache" / "edu-app" / "data"))
NSMC = Path(DATA) / "nsmc"
raw_tr = pd.read_csv(NSMC / "ratings_train.txt", sep="\t", quoting=3)
raw_te = pd.read_csv(NSMC / "ratings_test.txt", sep="\t", quoting=3)
print(raw_tr.shape, raw_te.shape, raw_tr.columns.tolist())
print("라벨 개수(0, 1):", raw_tr["label"].value_counts().sort_index().tolist(), raw_te["label"].value_counts().sort_index().tolist())
print("document 결측:", raw_tr["document"].isna().sum(), raw_te["document"].isna().sum())
print(raw_tr["document"].iloc[:3].tolist())
loose = pd.read_csv(NSMC / "ratings_train.txt", sep="\t")             # quoting 기본값
print("기본값으로 읽으면 글이 달라지는 리뷰:", (loose["document"].fillna("") != raw_tr["document"].fillna("")).sum())
```

```output
(150000, 3) (50000, 3) ['id', 'document', 'label']
라벨 개수(0, 1): [75173, 74827] [24827, 25173]
document 결측: 5 3
['아 더빙.. 진짜 짜증나네요 목소리', '흠...포스터보고 초딩영화줄....오버연기조차 가볍지 않구나', '너무재밓었다그래서보는것을추천한다']
기본값으로 읽으면 글이 달라지는 리뷰: 623
```
- 훈련 파일 15만 건, 테스트 파일 5만 건이고, 라벨은 두 파일 모두 거의 반반이다.
- 리뷰 글(`document`)이 빈 행이 훈련 5건, 테스트 3건 있다.
- 기본값으로 읽으면 오류는 나지 않지만, 큰따옴표가 든 리뷰 623건의 글이 바뀐다. 오류가 없다고 제대로 읽은 것은 아니다.

### 모집단 정하기: 결측과 빈 문장 제거

먼저 각 원본 파일에서 쓸 행을 정한다. 리뷰 글이 결측인 행(03장 `dropna`)과, 공백으로 잘랐을 때 단어가 하나도 없는 행을 지운다. 빈 문장은 13-6절에서 본 `lengths - 1 = -1` 함정을 만든다. 지우기 전후의 행 수를 기록한다.

```python
def population(df):
    df = df.dropna(subset=["document"])                                   # 결측 제거
    has_words = np.array([len(s.split()) > 0 for s in df["document"]])    # 공백만 있는 리뷰 제거
    return df[has_words]

pop_tr, pop_te = population(raw_tr), population(raw_te)
print("훈련 파일", len(raw_tr), "→", len(pop_tr), "/ 테스트 파일", len(raw_te), "→", len(pop_te))
```

```output
훈련 파일 150000 → 149995 / 테스트 파일 50000 → 49997
```
결측만 지워졌고, 이 데이터에는 공백만 있는 리뷰가 없었다. 그래도 점검은 남겨 둔다. 다른 데이터에서는 흔히 나온다.

### 분할: 훈련 6,000 / 검증 2,000, 테스트 10,000

CPU에서 여러 번 비교하려고 12장처럼 일부만 층화 추출한다(05장 `stratify`). 훈련 파일의 모집단에서 8,000건을 뽑아 다시 훈련 6,000건과 검증 2,000건으로 나누고, 테스트 파일의 모집단에서 10,000건을 뽑는다. **어휘·단어 빈도·최빈 라벨은 훈련 6,000건만으로 정한다.** 테스트는 모든 선택이 끝난 뒤 한 번만 쓴다.

```python
from sklearn.model_selection import train_test_split

lab_pool = pop_tr["label"].to_numpy()
idx_8k, _ = train_test_split(np.arange(len(pop_tr)), train_size=8_000, stratify=lab_pool, random_state=0)
idx_tr, idx_va = train_test_split(idx_8k, test_size=2_000, stratify=lab_pool[idx_8k], random_state=0)
idx_te, _ = train_test_split(np.arange(len(pop_te)), train_size=10_000, stratify=pop_te["label"].to_numpy(), random_state=0)

docs_tr, y_tr = pop_tr["document"].to_numpy()[idx_tr], lab_pool[idx_tr]
docs_va, y_va = pop_tr["document"].to_numpy()[idx_va], lab_pool[idx_va]
docs_te, y_te = pop_te["document"].to_numpy()[idx_te], pop_te["label"].to_numpy()[idx_te]
print(len(docs_tr), len(docs_va), len(docs_te), "훈련·검증 겹침", len(set(idx_tr) & set(idx_va)))
print("라벨 개수 훈련", np.bincount(y_tr), "검증", np.bincount(y_va), "테스트", np.bincount(y_te))
```

```output
6000 2000 10000 훈련·검증 겹침 0
라벨 개수 훈련 [3007 2993] 검증 [1002  998] 테스트 [4965 5035]
```
훈련·검증 인덱스가 겹치지 않고, 세 묶음 모두 라벨이 거의 반반이다.

### 어휘: 훈련 데이터로만

훈련 6,000건을 공백으로 잘라(02장 `.split()`) 단어마다 등장 횟수를 세고, 많이 나온 순서로 3,000개를 고른다. 횟수가 같으면 단어의 사전순(파이썬 문자열 정렬)으로 정해 실행마다 같은 어휘가 나오게 한다. `sorted(…, key=함수)`는 함수가 돌려준 값으로 정렬하고, 그 값이 `(-횟수, 단어)` 같은 튜플이면 앞 칸부터 비교한다(횟수에 −를 붙여 큰 순). 문자열의 `.startswith("영화")`는 "영화"로 시작하는지를 참·거짓으로 돌려준다. ID는 0 패딩, 1 `<unk>`, 실제 단어 2~3001이라 V = 3,002다.

**어휘를 검증·테스트 문장까지 넣어 만들면 안 된다.** 평가할 문장의 단어 정보가 전처리에 새어 들어가는 누수(05장)다. 평가 문장의 낯선 단어는 실제 쓰임에서처럼 `<unk>`가 되어야 한다.

```python
counts = {}
for s in docs_tr:                                       # 훈련 6,000건만
    for w in s.split():
        counts[w] = counts.get(w, 0) + 1
top = sorted(counts, key=lambda w: (-counts[w], w))[:3000]   # 횟수 큰 순, 같으면 사전순
word_to_id = {w: i + 2 for i, w in enumerate(top)}      # 0 패딩, 1 <unk>
V = len(word_to_id) + 2
print("훈련의 서로 다른 단어", len(counts), "/ 어휘 크기 V", V)
print(top[:10])
print("'영화'로 시작하는 어휘:", [w for w in top if w.startswith("영화")][:8])
```

```output
훈련의 서로 다른 단어 25946 / 어휘 크기 V 3002
['영화', '너무', '정말', '진짜', '이', '영화.', '왜', '잘', '이런', '더']
'영화'로 시작하는 어휘: ['영화', '영화.', '영화는', '영화를', '영화가', '영화의', '영화...', '영화에']
```
"영화"로 시작하는 단어가 조사·어미에 따라 서로 다른 어휘가 되었다. 08장 8-7절에서 본 "배송은"과 "배송"이 다른 단어가 되는 문제와 같다. 어휘 3,000개로는 이런 변형이 자리를 많이 차지하고, 나머지는 `<unk>`가 된다. 단어를 더 작은 조각으로 자르는 방법이 있다(→16장).

### 절단과 패딩: 앞 30단어

문장을 앞 30단어까지만 쓰고(절단), 짧은 문장은 오른쪽을 0으로 채운다. 각 묶음에서 `1 ≤ lengths ≤ 30`을 `assert`로 점검하고, 잘린 문장 수와 `<unk>` 비율을 본다. `np.median`은 중앙값이다(03장 pandas `median`과 같다).

```python
MAX_LEN = 30

def encode(docs):
    ids = np.zeros((len(docs), MAX_LEN), dtype=np.int64)
    n_cut = 0
    for r, s in enumerate(docs):
        words = s.split()
        n_cut += len(words) > MAX_LEN
        seq = [word_to_id.get(w, UNK) for w in words[:MAX_LEN]]   # 앞 30단어, 없는 단어는 <unk>
        ids[r, :len(seq)] = seq
    return ids, n_cut

enc = {name: encode(docs) for name, docs in [("훈련", docs_tr), ("검증", docs_va), ("테스트", docs_te)]}
for name, (ids_, n_cut) in enc.items():
    lens = (ids_ != PAD).sum(axis=1)
    assert lens.min() >= 1 and lens.max() <= MAX_LEN       # 길이 0 문장이 없어야 lengths-1이 안전하다
    print(f"{name}: {ids_.shape}, 길이 {lens.min()}~{lens.max()}, 중앙값 {int(np.median(lens))}, "
          f"잘린 문장 {n_cut}건, <unk> 비율 {(ids_ == UNK).sum() / (ids_ != PAD).sum():.3f}")
ids_tr, ids_va, ids_te = enc["훈련"][0], enc["검증"][0], enc["테스트"][0]
```

```output
훈련: (6000, 30), 길이 1~30, 중앙값 6, 잘린 문장 65건, <unk> 비율 0.530
검증: (2000, 30), 길이 1~30, 중앙값 6, 잘린 문장 34건, <unk> 비율 0.590
테스트: (10000, 30), 길이 1~30, 중앙값 6, 잘린 문장 138건, <unk> 비율 0.598
```
- 세 묶음 모두 길이가 1~30이라 `assert`를 통과했다. 길이 중앙값은 6단어다.
- 30단어를 넘어 잘린 문장은 훈련 65건(약 1.1%), 검증 34건(약 1.7%), 테스트 138건(약 1.4%)으로 적다. 길이 30은 대부분의 리뷰를 온전히 담는다.
- `<unk>` 비율은 실제 단어 가운데 `<unk>`가 된 단어의 비율이다. 훈련에서도 0.530, 곧 **단어의 절반이 넘는 수가 `<unk>`다.** 훈련의 서로 다른 단어 25,946개 가운데 3,000개만 어휘에 넣었고, 조사·어미·띄어쓰기가 붙은 변형이 대부분 한두 번만 나오기 때문이다. 어휘에 쓰이지 않은 검증·테스트는 0.59~0.60으로 더 높다. 어휘만 늘려서는 잘 풀리지 않는다. 같은 분할로 따로 재 보면(작성 PC, 검증 2,000건의 앞 30단어 기준) 훈련 6,000건으로 만든 어휘를 1만 개로 늘려도 검증 비율은 약 0.54, 훈련 파일에서 검증을 뺀 리뷰 가운데 10만 건의 모든 단어를 어휘에 넣어도 약 0.27이 남는다. 공백으로 자른 단어 단위 자체의 한계이고, 단어를 더 작은 조각으로 자르는 방법(위에서 말한 16장)이 이것을 줄인다. 이 장의 모델들은 모두 이 조건에서 비교한다.

### 기준선 1·2: 최빈 라벨, 단어 주머니+로지스틱

가장 단순한 기준선은 훈련에서 가장 많은 라벨 하나만 예측하는 것이다. 다음은 02장의 단어 주머니와 06장의 로지스틱 회귀다. 02장처럼 원-핫 `(6000, 30, 3002)`을 만들어 더하면 int64로 약 4.3GB라 쓰지 않는다. 대신 문장마다 ID의 등장 횟수를 `np.bincount(…, minlength=V)`로 바로 세어 `(N, V)` 표를 만든다. 패딩(0)의 개수는 지운다. 정규화 강도의 역수인 `C`(06장, 클수록 정규화가 약하다)는 {0.1, 1, 10} 중 검증 정확도가 가장 높은 값을 고른다.

```python
from sklearn.linear_model import LogisticRegression

def bag_of_words(ids):
    bow = np.zeros((len(ids), V), dtype=np.float32)
    for r, row in enumerate(ids):
        bow[r] = np.bincount(row, minlength=V)           # ID별 등장 횟수 (V,)
    bow[:, PAD] = 0                                      # 패딩 개수는 지운다
    return bow

most = np.bincount(y_tr).argmax()                        # 훈련의 최빈 라벨(동률이면 앞 번호)
print("최빈 라벨", most, "검증 정확도", (y_va == most).mean())
bow_tr, bow_va = bag_of_words(ids_tr), bag_of_words(ids_va)
print(bow_tr.shape, f"{bow_tr.nbytes / 1e6:.0f}MB", np.array_equal(bow_tr.sum(axis=1), (ids_tr != PAD).sum(axis=1)))
```

```output
최빈 라벨 0 검증 정확도 0.501
(6000, 3002) 72MB True
```
단어 주머니의 행 합이 문장의 실제 길이와 같다. 훈련 표는 float32로 약 72MB다.

```python
bow_runs = {}
for C in [0.1, 1, 10]:
    clf = LogisticRegression(C=C, max_iter=2000).fit(bow_tr, y_tr)
    bow_runs[C] = (clf, clf.score(bow_va, y_va))             # 검증 정확도
    print(f"C={C}: 훈련 정확도 {clf.score(bow_tr, y_tr):.3f}, 검증 정확도 {bow_runs[C][1]:.3f}")
best_C = max(bow_runs, key=lambda C: bow_runs[C][1])
print("고른 C:", best_C)
```

```sample
C=0.1: 훈련 정확도 0.773, 검증 정확도 0.683
C=1: 훈련 정확도 0.841, 검증 정확도 0.689
C=10: 훈련 정확도 0.878, 검증 정확도 0.685
고른 C: 1
```
세 `C`의 검증 정확도는 0.683~0.689로 차이가 0.006뿐이다. 가장 높은 `C=1`을 골랐다. 검증 2,000건에서 0.006은 12건 차이라, 세 값은 사실상 비슷하다. `C`가 클수록(정규화가 약할수록) 훈련 정확도가 0.773에서 0.878로 올라 훈련·검증 간격이 벌어졌다. 최빈 라벨(0.501)보다는 약 0.19 높다.

### 기준선 3: 패딩을 뺀 평균 임베딩 + `Linear`

순서를 쓰지 않는 신경망 기준선이다. 문장의 단어 임베딩을 평균 내 문장 벡터 하나를 만들고 `Linear`로 점수를 낸다. 평균은 **유효 위치의 합 ÷ 실제 길이**로 구한다. 패딩까지 넣어 30으로 나누면 짧은 문장일수록 평균이 0 쪽으로 끌려간다. `valid[:, :, None]`은 02장의 `None` 인덱싱으로 `(B, L)`을 `(B, L, 1)`로 만들어 `(B, L, E)`와 브로드캐스팅하게 한다.

```python
class MeanEmbed(nn.Module):
    def __init__(self, vocab_size, emb_dim):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.head = nn.Linear(emb_dim, 1)

    def forward(self, ids):                                  # ids: (B, L)
        valid = (ids != 0).float()                           # (B, L) 실제 단어 1, 패딩 0
        summed = (self.emb(ids) * valid[:, :, None]).sum(dim=1)            # 유효 위치만 더함 (B, E)
        return self.head(summed / valid.sum(dim=1, keepdim=True))          # 실제 길이로 나눔 → (B, 1)

torch.manual_seed(0)
mean_model = MeanEmbed(V, 32)
one = torch.tensor(ids_va[:1])                               # 검증 첫 문장 (1, 30)
longer = torch.zeros(1, 50, dtype=torch.long)
longer[0, :30] = one[0]                                      # 같은 문장을 길이 50으로 패딩
with torch.no_grad():
    print(tuple(mean_model(one).shape), torch.allclose(mean_model(one), mean_model(longer), atol=1e-6))
print("매개변수 수", sum(p.numel() for p in mean_model.parameters()))
```

```output
(1, 1) True
매개변수 수 96097
```
같은 문장을 패딩 길이만 바꿔 넣어도 점수가 같다. 이 모델은 13-10절에서 LSTM과 같은 학습 루프·같은 선택 규칙으로 학습한다.

::quiz{id="ch13-i13"}

## 13-10. 실제 글(2): 임베딩 + LSTM과 비교

### Dataset 반환 계약

11장 11-4절의 `Dataset` 틀을 쓴다. 이번 반환 규칙은 이렇다.

- `__getitem__`은 문장 하나의 ID `(L,)` long(L = 30)과, 정답 `(1,)` float을 돌려준다. ID는 임베딩이 받을 정수라 long이다.
- `DataLoader`가 64개를 쌓아 입력 `(64, 30)` long, 정답 `(64, 1)` float을 만든다. 이진 분류 손실 `BCEWithLogitsLoss`(11장)가 모델 출력 `(B, 1)`과 같은 shape의 float 정답을 받는다. 12장의 다중 분류(정답 `(B,)` long)와 다르다.

```python
class TextDataset(Dataset):
    def __init__(self, ids, labels):
        self.ids = torch.tensor(ids, dtype=torch.long)                       # (N, L)
        self.y = torch.tensor(labels, dtype=torch.float32).reshape(-1, 1)    # (N, 1)

    def __len__(self):
        return len(self.ids)

    def __getitem__(self, i):
        return self.ids[i], self.y[i]                                        # (L,) long, (1,) float

ds_tr, ds_va, ds_te = TextDataset(ids_tr, y_tr), TextDataset(ids_va, y_va), TextDataset(ids_te, y_te)
x0, y0 = ds_tr[0]
print(tuple(x0.shape), x0.dtype, tuple(y0.shape), y0.dtype)
xb, yb = next(iter(DataLoader(ds_tr, batch_size=64)))
print(tuple(xb.shape), xb.dtype, tuple(yb.shape), yb.dtype)
va_loader = DataLoader(ds_va, batch_size=256)                # 검증·테스트는 섞지 않는다
te_loader = DataLoader(ds_te, batch_size=256)
```

```output
(30,) torch.int64 (1,) torch.float32
(64, 30) torch.int64 (64, 1) torch.float32
```

### 모델: 임베딩 → LSTM → 마지막 실제 시점 → `Linear`

13-8절의 `SeqClassifier`를 그대로 쓴다. 어휘 3,002, 임베딩 32, 은닉 64, 출력 1이다.

```python
torch.manual_seed(0)
lstm_model = SeqClassifier(nn.LSTM, V, 32, 64, 1)
for name, layer in [("임베딩", lstm_model.emb), ("LSTM", lstm_model.rnn), ("Linear", lstm_model.head)]:
    print(name, sum(p.numel() for p in layer.parameters()))
print("합계", sum(p.numel() for p in lstm_model.parameters()), "/ 출력", tuple(lstm_model(xb).shape))
```

```output
임베딩 96064
LSTM 25088
Linear 65
합계 121217 / 출력 (64, 1)
```
임베딩 3,002 × 32 = 96,064개, LSTM 4 × (32 × 64 + 64 × 64 + 2 × 64) = 25,088개, `Linear` 64 + 1 = 65개로 합계 121,217개다. 매개변수 대부분이 임베딩 표에 있다.

### 학습 루프와 선택 규칙

두 신경망(평균 임베딩, LSTM)은 같은 학습 루프와 같은 선택 규칙을 쓴다.

| 모델 | 학습 | 선택 규칙 |
|---|---|---|
| 최빈 라벨 | 없음 | 해당 없음 |
| 단어 주머니+로지스틱 | sklearn `fit` | `C`를 검증 정확도로 {0.1, 1, 10} 중 선택(13-9절) |
| 패딩을 뺀 평균 임베딩 + `Linear` | 아래 루프, Adam | 검증 손실이 가장 낮은 에폭의 `state_dict` 복원, 인내 2 |
| 임베딩 + LSTM | 같은 루프 | 같은 규칙 |

공통: 배치 64, 최대 8에폭, 클리핑 1.0, 시드 0. 학습률은 {0.003, 0.01} 각각으로 한 번씩 학습해 검증 정확도가 높은 쪽을 고른다. 평가는 12장처럼 배치 단위로 돌고 표본 수로 나눈다.

```python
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
    torch.manual_seed(seed)                                                  # 모델 초기화
    model = make_model()
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loader = DataLoader(ds_tr, batch_size=64, shuffle=True, num_workers=0,
                        generator=torch.Generator().manual_seed(seed))       # 배치 섞기
    best, wait, history, t0 = {"loss": math.inf}, 0, [], time.perf_counter()
    for epoch in range(1, max_epochs + 1):
        model.train()
        total, n = 0.0, 0
        for xb, yb in loader:
            opt.zero_grad()
            loss = bce(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            opt.step()
            total += loss.item() * len(xb)
            n += len(xb)
        va_loss, va_acc = evaluate_text(model, va_loader)
        history.append((total / n, va_loss, va_acc))
        if va_loss < best["loss"]:
            best, wait = {"loss": va_loss, "acc": va_acc, "epoch": epoch, "state": copy.deepcopy(model.state_dict())}, 0
        else:
            wait += 1
            if wait >= patience:                                             # 인내 2에폭
                break
    model.load_state_dict(best["state"])                                     # 가장 좋았던 에폭으로
    return {"model": model, "history": history, "best": best, "seconds": time.perf_counter() - t0}

makers = {"평균 임베딩": lambda: MeanEmbed(V, 32), "LSTM": lambda: SeqClassifier(nn.LSTM, V, 32, 64, 1)}
nn_runs = {}
for name, make in makers.items():
    for lr in [0.003, 0.01]:
        r = fit_text(make, lr)
        nn_runs[(name, lr)] = r
        print(f"{name} lr={lr}: 가장 좋은 에폭 {r['best']['epoch']}/{len(r['history'])}, "
              f"검증 손실 {r['best']['loss']:.3f}, 검증 정확도 {r['best']['acc']:.3f}, {r['seconds']:.0f}초")
        print("   훈련 손실", [round(h[0], 3) for h in r["history"]], "검증 손실", [round(h[1], 3) for h in r["history"]])
chosen = {name: max([0.003, 0.01], key=lambda lr: nn_runs[(name, lr)]["best"]["acc"]) for name in makers}
print("고른 학습률:", chosen)
```

```sample
평균 임베딩 lr=0.003: 가장 좋은 에폭 7/8, 검증 손실 0.583, 검증 정확도 0.686, 1초
   훈련 손실 [0.693, 0.67, 0.636, 0.583, 0.528, 0.482, 0.444, 0.414] 검증 손실 [0.683, 0.669, 0.64, 0.612, 0.595, 0.586, 0.583, 0.587]
평균 임베딩 lr=0.01: 가장 좋은 에폭 2/4, 검증 손실 0.586, 검증 정확도 0.678, 1초
   훈련 손실 [0.675, 0.563, 0.451, 0.388] 검증 손실 [0.644, 0.586, 0.612, 0.615]
LSTM lr=0.003: 가장 좋은 에폭 3/5, 검증 손실 0.628, 검증 정확도 0.640, 3초
   훈련 손실 [0.687, 0.634, 0.549, 0.468, 0.402] 검증 손실 [0.683, 0.638, 0.628, 0.63, 0.677]
LSTM lr=0.01: 가장 좋은 에폭 2/4, 검증 손실 0.614, 검증 정확도 0.652, 2초
   훈련 손실 [0.676, 0.542, 0.402, 0.31] 검증 손실 [0.641, 0.614, 0.637, 0.724]
고른 학습률: {'평균 임베딩': 0.003, 'LSTM': 0.01}
```
- 네 실행 가운데 세 실행은 몇 에폭 만에 검증 손실이 가장 낮아진 뒤 다시 올라, 인내 2로 조기 종료했다. 그동안 훈련 손실은 계속 내려갔다. 예를 들어 LSTM(lr=0.01)은 2에폭에 검증 손실 0.614로 가장 낮았고, 4에폭에는 훈련 손실 0.31, 검증 손실 0.724였다. 훈련 6,000건에서 빠르게 과적합한 것이다. 평균 임베딩(lr=0.003)만 최대 8에폭을 다 돌았고 가장 좋은 에폭은 7이었다. 네 실행 모두 가장 좋았던 에폭의 가중치로 되돌렸다.
- 평균 임베딩은 lr=0.003에서 검증 정확도 0.686, lr=0.01에서 0.678이라 0.003을, LSTM은 0.640과 0.652라 0.01을 골랐다. 고른 기준은 표에 정한 대로 검증 정확도다.

### 같은 분할에서 비교하고, 테스트는 한 번

선택이 모두 끝났으므로 네 모델의 검증 정확도를 나란히 놓고, 테스트 10,000건으로 한 번씩 평가한다.

```python
bow_clf = bow_runs[best_C][0]
bow_te = bag_of_words(ids_te)
final = {
    "최빈 라벨": ((y_va == most).mean(), (y_te == most).mean()),
    f"단어 주머니+로지스틱(C={best_C})": (bow_runs[best_C][1], bow_clf.score(bow_te, y_te)),
}
for name in makers:
    r = nn_runs[(name, chosen[name])]
    final[f"{name}(lr={chosen[name]})"] = (r["best"]["acc"], evaluate_text(r["model"], te_loader)[1])
for name, (va, te) in final.items():
    print(f"{name:24s} 검증 {va:.3f}  테스트 {te:.3f}")
```

```sample
최빈 라벨                    검증 0.501  테스트 0.496
단어 주머니+로지스틱(C=1)         검증 0.689  테스트 0.682
평균 임베딩(lr=0.003)         검증 0.686  테스트 0.676
LSTM(lr=0.01)            검증 0.652  테스트 0.661
```
- 순서를 쓰지 않는 두 기준선(단어 주머니+로지스틱 0.689, 평균 임베딩 0.686)은 검증 정확도가 거의 같다. 정확도는 표본마다 맞힘 1·틀림 0을 평균한 값이다. 05장의 표준오차 $s / \sqrt{k}$에 $s \approx \sqrt{0.69 \times 0.31} \approx 0.46$, $k = 2{,}000$을 넣으면 약 0.01이라 0.003 차이는 구분되지 않는다.
- 순서를 읽는 LSTM은 검증 0.652, 테스트 0.661로 두 기준선보다 검증에서 약 0.03~0.04, 테스트에서 약 0.015~0.02 낮았다. 이번 조건(훈련 6,000건, 단어의 절반 이상이 `<unk>`, 시드 하나)에서는 **순서를 읽는 모델이 기준선을 넘지 못했다.** 시드 하나의 결과라 그 차이의 크기는 시드를 바꾸면 달라질 수 있다.
- 테스트 정확도는 검증과 0.01 안팎으로 비슷하다. 검증으로 고른 결과가 테스트에서도 크게 무너지지 않았다.
- 이 결과는 "감정 분류에 순서가 필요 없다"는 뜻이 아니다. 리뷰의 감정은 "최고", "별로" 같은 단어 자체가 많이 알려 주므로 단어 개수만으로도 상당 부분 맞힌다. 그 위에 순서까지 배우기에는 데이터가 적고 어휘가 거칠었을 수 있다. 실제 과제에서는 이렇게 **기준선을 먼저 돌리고, 순서를 읽는 모델이 그보다 나은지를 같은 분할에서 확인한다.**

![최빈 라벨, 단어 주머니+로지스틱, 평균 임베딩, LSTM의 검증 정확도 막대](/figures/ai/ch13_NSMC비교.svg)

**그림 설명.** 가로축에 모델 네 개(최빈 라벨, 단어 주머니+로지스틱 C=1, 평균 임베딩 lr=0.003, LSTM lr=0.01)를 놓고, 세로축(정확도, 0~1)에 검증 정확도를 막대로 그렸다. 각 막대 바로 오른쪽의 점은 테스트 정확도이고, 범례는 막대 색과 관계없이 막대·점·점선이 각각 무엇인지만 알려 준다. 검증은 0.501, 0.689, 0.686, 0.652이고 테스트는 0.496, 0.682, 0.676, 0.661이다. 0.5 높이에 우연 수준 점선이 있다. 두 기준선의 막대 높이가 거의 같고, LSTM 막대가 그보다 조금 낮다. 시드 0 한 번의 결과다.

### 순서를 바꾸면: 단어 주머니는 같고 LSTM은 다르다

점수가 비슷하거나 낮아도 두 모델이 같은 일을 하는 것은 아니다. 검증 문장 하나의 단어 순서만 거꾸로 바꿔(02장의 `[::-1]`) 넣는다. 단어 주머니는 같은 벡터를 받고, LSTM은 다른 입력을 받는다. `np.argmax`를 참·거짓 배열에 쓰면 처음 나오는 True의 위치를 돌려준다.

```python
lens_va = (ids_va != PAD).sum(axis=1)
k = int(np.argmax(lens_va >= 6))                             # 단어가 6개 이상인 첫 검증 문장
row = ids_va[k]
rev = row.copy()
rev[:lens_va[k]] = row[:lens_va[k]][::-1]                    # 실제 단어만 거꾸로, 패딩은 그대로
print(docs_va[k])
print("단어 주머니가 같다:", np.array_equal(bag_of_words(row[None]), bag_of_words(rev[None])))
lstm_final = nn_runs[("LSTM", chosen["LSTM"])]["model"]
lstm_final.eval()
with torch.no_grad():
    z = lstm_final(torch.tensor(np.stack([row, rev])))
print("LSTM 긍정 확률(원래, 거꾸로):", [round(p, 3) for p in torch.sigmoid(z).squeeze(1).tolist()])
```

```sample
그냥 이 영화는 심형래 3류 공룡 영화를 보는 재미로 봐야 함.
단어 주머니가 같다: True
LSTM 긍정 확률(원래, 거꾸로): [0.085, 0.473]
```
단어를 거꾸로 놓아도 단어 주머니 벡터는 그대로라 로지스틱 회귀의 점수도 그대로다. LSTM은 같은 단어를 다른 순서로 읽고, 이번 실행에서 긍정 확률이 약 0.09에서 약 0.47로 크게 바뀌었다. 거꾸로 놓은 문장이 사람에게 같은 뜻인지와는 별개로, **LSTM의 출력은 순서에 따라 달라질 수 있고 단어 주머니는 그럴 수 없다.** 이것이 "순서를 표현할 수 있는 구조"라는 말의 뜻이다. 다만 이번 감정 분류에서는 그 능력이 검증 정확도를 올리지 못했다. 구조가 순서를 표현할 수 있는가와, 이 과제에서 그것이 유리했는가는 따로 판단한다.

::quiz{id="ch13-i14"}

## 13-11. 언제 순환 층을 쓰나

| 상황 | 순환 층(RNN·LSTM) | 다른 선택 |
|---|---|---|
| 순서가 뜻을 바꾸는 짧은 시퀀스(문장, 센서 시계열) | 임베딩(또는 측정값) → 순환 층 → 마지막 실제 시점. 단, 단어 주머니 같은 순서 없는 기준선을 먼저 돌려 비교한다 | 이 장의 NSMC 조건(훈련 6,000건, 시드 하나)에서는 단어 주머니+로지스틱이 LSTM과 비슷하거나 나았다(13-10절) |
| 길이가 다른 입력을 묶는다 | 오른쪽 패딩 + `lengths - 1`(13-6절) | `pack_padded_sequence`(공식 문서) |
| 아주 긴 시퀀스, 먼 과거의 정보가 필요하다 | 시점마다 차례로 계산해야 해서 느리고, 기억 과제처럼 먼 과거를 잊거나 학습에 실패하기 쉽다(13-5·13-8절) | 모든 위치를 한 번에 보는 어텐션 기반 모델 (→14장) |
| 표 데이터, 순서에 뜻이 없다 | 맞지 않는다 | 트리 앙상블(07·09장) |

순환 층은 시점 t를 계산하려면 시점 t − 1의 상태가 있어야 해서, 한 문장 안의 시점들을 동시에 계산할 수 없다. 그래서 많은 계산을 한꺼번에 처리해 빨라지는 GPU의 장점을 살리기 어렵다. 그리고 13-5절의 표처럼 이번 조건에서 먼 입력의 기울기는 매우 작았다. 이 두 한계를 다른 방식으로 푸는 것이 14장의 어텐션이다.

시계열에 쓸 때는 나누는 방법도 지킨다. 11장에서 미니배치를 섞는다고 했는데, 순환 모델에서 섞는 단위는 시퀀스(한 문장, 또는 시계열에서 잘라 낸 한 구간)다. 한 시퀀스 안의 순서는 순환 층이 시점 순서대로 읽으며 지킨다. 그리고 한 시계열을 여러 구간으로 잘라 쓸 때는 훈련·검증을 시간순으로 나눈다. 과거 구간으로 학습하고 미래 구간으로 검증한다(05장 "시간 누수", `TimeSeriesSplit`). 무작위로 나누면 미래 구간으로 학습하고 과거를 맞히는 누수가 생긴다.

## 13-12. 수학 상자: 순환 층과 LSTM의 식

**순환 층.** 행 벡터 $x_t \in \mathbb{R}^{E}$, $h_t \in \mathbb{R}^{H}$, $h_0 = 0$에서 $h_t = \tanh(x_t W_x + h_{t-1} W_h + b)$ $(t = 1, \dots, L)$이고, `weight_ih_l0` $= W_x^\top$, `weight_hh_l0` $= W_h^\top$, $b =$ `bias_ih_l0 + bias_hh_l0`이다.

**기울기의 곱.** $\delta_t = \partial \mathcal{L} / \partial h_t$(행 벡터)라 하면 13-5절의 `g_prev = (g * (1 - h_t**2)) @ W_h.T`가 아래 왼쪽 식이다($\odot$는 원소별 곱, 손실이 $h_{t-1}$을 직접 쓰면 그 몫을 더한다). $v$를 대각선에 놓은 행렬 $\operatorname{diag}(v)$로 $u \odot v = u \operatorname{diag}(v)$라 쓰고 첫 시점까지 이으면 L − 1개 행렬의 곱(오른쪽 식)이 된다.

$$
\delta_{t-1} = \big(\delta_t \odot (1 - h_t^2)\big) W_h^\top, \qquad \delta_1 = \delta_L \prod_{t=L}^{2} \operatorname{diag}(1 - h_t^2)\, W_h^\top
$$

이 곱이 벡터를 줄이면 기울기 소실, 키우면 기울기 폭발이다. 공유한 가중치의 기울기는 시점마다 생긴 기울기의 합 $\partial \mathcal{L} / \partial W_h = \sum_{t=1}^{L} h_{t-1}^\top \big(\delta_t \odot (1 - h_t^2)\big)$이다(10-11절).

**LSTM.** $\sigma$는 시그모이드다. 게이트 $k_t = \sigma(x_t W_{xk} + h_{t-1} W_{hk} + b_k)$ $(k \in \{i, f, o\})$와 후보 $g_t = \tanh(x_t W_{xg} + h_{t-1} W_{hg} + b_g)$로 다음을 계산한다.

$$
c_t = f_t \odot c_{t-1} + i_t \odot g_t, \quad h_t = o_t \odot \tanh(c_t)
$$

셀 상태 경로만 보면 $\partial c_t / \partial c_{t-1} = \operatorname{diag}(f_t)$(게이트를 거치는 몫은 뺀다)라서, $f_t = 1$이면 줄지 않고(13-7절 ⑦) $f_t \approx 0.5$면 시점마다 절반쯤 준다.

**매개변수 수.** 순환 층 $EH + H^2 + 2H$, LSTM $4(EH + H^2 + 2H)$, GRU $3(EH + H^2 + 2H)$, 임베딩 $VE$. 길이 $L$은 어느 식에도 없다.

## 13-13. 선택 기준표에 추가

| 상황 | 고를 것 | 이유 | 장 |
|---|---|---|---|
| 입력이 순서가 뜻을 바꾸는 짧은 시퀀스(문장, 센서 시계열)다 | 임베딩 + 순환 층(LSTM)을 쓰되, 단어 주머니+로지스틱을 기준선으로 먼저 돌린다 | 순서를 상태로 요약할 수 있다. 이 장의 NSMC 조건(훈련 6,000건, 시드 하나)에서는 기준선이 비슷하거나 나았다 | 13 |
| 길이가 다른 문장을 묶는다 | 오른쪽 0 패딩과 `lengths`를 쓰고 마지막 실제 시점의 출력을 고른다 | `output[:, -1]`은 패딩 시점이다 | 13 |
| 순환 모델 학습이 요동치거나 손실이 비정상이다 | 먼저 손실·입력·기울기가 유한한지와 학습률을 확인하고, 기울기가 크면 클리핑(`clip_grad_norm_`) | 클리핑은 유한하지만 큰 기울기에 쓴다 | 13 |
| 아주 긴 시퀀스·병렬 학습이 필요하다 | 순환 층 대신 어텐션 기반 모델(14장) | 순차 계산이라 느리고 먼 과거를 잊기 쉽다 | 13 |

## 13-14. 실습과 문제

[실습/문제/ch13_시퀀스와_RNN.ipynb](/notebooks/ai/문제/ch13_시퀀스와_RNN.ipynb)를 `.venv` 커널로 열고 위에서부터 푼다. 13-9절의 명령으로 NSMC를 먼저 내려받아 둔다. 다 푼 뒤 [해설 노트북](/notebooks/ai/해설/ch13_시퀀스와_RNN.ipynb)과 비교한다. 실습은 원고와 같은 NSMC 분할·어휘를 쓰고, 시간을 줄이려고 기억 과제는 시드 하나·짧은 학습으로 돌린다. 그래서 시드 사이 흔들림은 13-8절의 시드 3개 결과를 읽고 해석한다. 점검 셀은 승패가 아니라 shape, NumPy와 내장 층의 일치, 데이터 계약 조건을 확인한다.

| 번호 | 유형 | 내용 |
|---|---|---|
| 1 | 코드 | 어휘 사전·ID·패딩 만들기 |
| 2 | 코드 | 원-핫 × 행렬 = `nn.Embedding` 확인 |
| 3 | 코드 | RNN 한 시점 계산 NumPy 구현(`nn.RNN`과 `allclose`, 허용 오차 명시) |
| 4 | 코드 | 매개변수 수·shape 추적 |
| 5 | 코드 | 첫 입력 기울기 측정 함수(13-5절의 측정 정의) |
| 6 | 코드 | 길이·유효 위치·마지막 실제 시점 |
| 7 | 코드 | LSTM 한 시점 계산 NumPy 구현(`nn.LSTM`과 `allclose`) |
| 8 | 코드 | 모델 클래스와 기억 과제 학습·평가(시드 1개) |
| 9 | 코드 | NSMC 전처리와 기준선 |
| 10 | 사례 | 임베딩 + LSTM 학습과 선택 기준 사례 |

## 13-15. 공식 문서와 참고 자료

- `nn.Embedding`(`padding_idx`, 초기화): <https://docs.pytorch.org/docs/stable/generated/torch.nn.Embedding.html>
- `nn.RNN`(식, 두 절편, `batch_first`, `h_n` shape): <https://docs.pytorch.org/docs/stable/generated/torch.nn.RNN.html>
- `nn.LSTM`(식, 가중치 `(4*hidden_size, input_size)`와 i·f·g·o 순서): <https://docs.pytorch.org/docs/stable/generated/torch.nn.LSTM.html>
- `nn.GRU`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.GRU.html>
- `nn.utils.clip_grad_norm_`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.utils.clip_grad_norm_.html>
- `nn.Module`(모델 클래스 만들기): <https://docs.pytorch.org/docs/stable/generated/torch.nn.Module.html>
- `torch.nn.utils.rnn.pack_padded_sequence`(이 장에서는 이름만): <https://docs.pytorch.org/docs/stable/generated/torch.nn.utils.rnn.pack_padded_sequence.html>
- 재현성(난수 고정, PyTorch 노트): <https://docs.pytorch.org/docs/stable/notes/randomness.html>
- `pandas.read_csv`(`quoting`): <https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html>
- NSMC 저장소(데이터 설명·라이선스): <https://github.com/e9t/nsmc>
