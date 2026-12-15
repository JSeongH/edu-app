---
title: CNN과 이미지
description: 합성곱·스트라이드·패딩·풀링을 작은 배열로 계산하고, 이진 분류에서 다중 분류로 넘어가 작은 CNN을 학습하며, MLP와 비교하고 데이터 증강과 오답을 읽는다.
chapter: 12
order: 12
minutes:
  read: 120
  practice: 90
resources: [fashion-mnist]
objectives:
  - text: "합성곱을 손으로 계산한다"
    check: quiz
  - text: "출력 크기와 매개변수 수를 구한다"
    check: quiz
  - text: "풀링과 shape 변화를 추적한다"
    check: quiz
  - text: "이진 분류에서 다중 분류로 넘어간다"
    check: quiz
  - text: "작은 CNN을 학습한다"
    check: quiz
  - text: "데이터 증강을 훈련에만 쓴다"
    check: quiz
  - text: "오답을 읽는다"
    check: quiz
  - text: "선택 기준표에 줄을 더한다"
    check: quiz
  - text: "실습 노트북 12를 끝낸다"
    check: notebook
prerequisites: [0, 2, 5, 6, 10, 11]
---

02장에서 이미지는 높이×너비 격자에 밝기를 담은 배열이고, 펴면 픽셀 하나가 특성 하나인 표가 된다고 했다. 그 표를 받는 모델은 "어느 픽셀이 이웃인가"를 따로 쓰지 않는다. 이 장은 이웃 관계를 구조로 쓰는 **합성곱 신경망**(CNN)을 만든다. 먼저 합성곱·스트라이드·패딩·풀링을 5×5 정수 배열로 손계산하고 PyTorch 결과와 맞춘다. 그다음 06장의 소프트맥스를 PyTorch의 다중 분류 손실로 옮기고, 옷 사진 10종(Fashion-MNIST)으로 작은 CNN을 11장 루프 그대로 학습한다. 같은 조건의 MLP와 비교하고, 이미지를 조금 옮기면 정확도가 어떻게 되는지 재고, 데이터 증강과 혼동행렬로 결과를 읽는다.

## 12-1. 이 장의 목표와 완료 기준

| 목표 | 완료 기준 |
|---|---|
| 합성곱을 손으로 계산한다 | 절편 없는 3×3 커널로 출력 한 칸을 정수로 계산한다. 입력 두 채널이면 채널별 곱의 합을 더한다 |
| 출력 크기와 매개변수 수를 구한다 | 입력·커널·패딩·스트라이드로 출력 크기와 `Conv2d` 가중치 shape `(C_out, C_in, k, k)`, 매개변수 수를 구한다 |
| 풀링과 shape 변화를 추적한다 | 층마다 `(B, C, H, W)`를 쓰고 `Flatten` 뒤 `Linear` 입력 수를 구한다 |
| 이진 분류에서 다중 분류로 넘어간다 | 정답 `(B, 1)` float·점수 1개·임계값에서 정답 `(B,)` long·점수 K개·`argmax`로 바뀌는 대응을 설명하고 `CrossEntropyLoss`를 쓴다 |
| 작은 CNN을 학습한다 | `nn.Sequential`로 CNN을 만들고 11장 루프(평가 함수는 다중 분류용으로 고침)로 학습해 MLP와 같은 조건에서 비교한다 |
| 데이터 증강을 훈련에만 쓴다 | 증강 유무 두 CNN을 같은 조건에서 비교하고, 검증·테스트에는 증강을 쓰지 않는 이유를 말한다 |
| 오답을 읽는다 | 10×10 혼동행렬에서 가장 헷갈리는 쌍을 찾는다 |
| 선택 기준표에 줄을 더한다 | 이미지 입력일 때 CNN을 고르는 기준을 쓴다 |
| 실습 노트북 12를 끝낸다 | [실습/문제/ch12_CNN과_이미지.ipynb](/notebooks/ai/문제/ch12_CNN과_이미지.ipynb)의 점검 셀이 모두 "통과"를 출력한다(승패가 아니라 shape·손실 유한·재로딩 같은 조건) |

예상 시간: 원고 2시간, 실습 1시간 30분. 이 장의 코드는 Fashion-MNIST(약 31MB)를 한 번 내려받아 두어야 실행된다(12-6절).

## 12-2. 왜 CNN인가

28×28 흑백 이미지를 펴면 784개 값이 된다. 10장의 MLP에 그대로 넣을 수 있다. 은닉층 128유닛, 출력 10개인 MLP의 매개변수를 센다.

```python
import copy
import math
import os
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

torch.manual_seed(0)
flat_mlp = nn.Sequential(nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))   # 편 784개를 받는다
for name, prm in flat_mlp.named_parameters():
    print(name, tuple(prm.shape), prm.numel())
print("매개변수 수", sum(prm.numel() for prm in flat_mlp.parameters()))
```

```output
0.weight (128, 784) 100352
0.bias (128,) 128
2.weight (10, 128) 1280
2.bias (10,) 10
매개변수 수 101770
```
펴서 MLP에 넣는 방법은 이 장의 **기준선**이다. 실제로 꽤 잘 된다(12-7절). 그래도 두 가지 약점이 있다.

- **이웃 관계를 모델 구조에 반영하지 않는다.** 편 배열도 너비(28)를 알면 원래 위치로 되돌릴 수 있다. 하지만 첫 층 `Linear(784, 128)`은 784개 입력을 모두 같은 자격으로 받는다. 어느 두 픽셀이 위아래로 붙어 있는지는 구조에 들어 있지 않다. 784개 픽셀의 순서를 모든 이미지에서 똑같이 섞어도 이 모델에게는 같은 문제다. 02장 2-7절의 "선형 모델은 어느 픽셀이 이웃인가를 따로 쓰지 않는다"와 같은 이야기다.
- **위치마다 따로 배운다.** 첫 층 가중치는 128×784 = 100,352개로 전체의 99%다. 절편 128개까지 더하면 첫 층 `Linear(784, 128)`의 매개변수는 784×128 + 128 = 100,480개다. 왼쪽 위에 있는 줄무늬와 오른쪽 아래에 있는 줄무늬를 알아보려면 서로 다른 가중치가 각각 배워야 한다. 같은 모양을 찾는 일인데도 위치마다 매개변수를 쓴다.

CNN은 두 약점을 한 가지 방법으로 다룬다. 3×3처럼 작은 창만 보는 가중치 묶음 하나를 이미지 전체에 밀면서 **같은 가중치를 모든 위치에** 쓴다. 작은 창은 이웃한 픽셀끼리만 묶으므로 이웃 관계가 구조에 들어가고, 가중치를 위치마다 새로 두지 않으므로 매개변수가 적다. 이 장의 CNN은 매개변수가 9,098개로 MLP의 10분의 1도 안 된다(12-6절).

::quiz{id="ch12-i01"}

## 12-3. 합성곱을 작은 배열로

### ① 출력 한 칸: 겹친 칸끼리 곱해 더한다

**합성곱**(convolution)은 작은 가중치 격자를 입력 위에 겹쳐 놓고, 겹친 칸끼리 곱해 모두 더한 값을 출력 한 칸으로 삼는 계산이다. 이 작은 가중치 격자를 **합성곱 커널**(convolution kernel)이라 한다. 00장의 Jupyter 커널(노트북 뒤에서 코드를 실행하는 프로세스)과는 이름만 같은 다른 것이다. 이 장에서 "커널"은 모두 합성곱 커널을 뜻한다. 커널을 **필터**(filter)라고도 부르며, 03장에서 조건으로 행을 걸러 낸 "필터"와는 다른 뜻이다.

5×5 정수 입력과 3×3 커널로 왼쪽 위 칸을 계산한다. 02장의 슬라이싱으로 3×3 구역을 잘라 내고, 원소별 곱의 합(`(a * b).sum()`)을 구한다.

```python
x = np.array([[1, 2, 0, 1, 3],
              [0, 1, 2, 3, 1],
              [1, 0, 1, 2, 2],
              [2, 1, 0, 1, 0],
              [0, 2, 1, 0, 1]])
kernel = np.array([[1, 0, -1],
                   [1, 0, -1],
                   [1, 0, -1]])
patch = x[0:3, 0:3]                                  # 커널이 덮는 구역
print(patch)
print(patch * kernel)                                # 겹친 칸끼리 곱한다
print("출력 한 칸:", (patch * kernel).sum())          # 9칸을 모두 더한다
```

```output
[[1 2 0]
 [0 1 2]
 [1 0 1]]
[[ 1  0  0]
 [ 0  0 -2]
 [ 1  0 -1]]
출력 한 칸: -1
```
- 왼쪽 열 (1 + 0 + 1) × 1 = 2, 가운데 열은 × 0, 오른쪽 열 (0 + 2 + 1) × (−1) = −3이라 합은 −1이다.
- 이 커널은 "왼쪽 열이 오른쪽 열보다 밝을수록" 큰 값을 낸다. 세로 경계를 찾는 커널이다. 실제 CNN에서는 커널 값을 사람이 정하지 않고 학습으로 정한다.

![5×5 입력의 왼쪽 위 3×3 구역에 커널을 겹쳐 9칸의 곱을 더하면 출력 한 칸이 된다](/figures/ai/ch12_합성곱_한칸.svg)

**그림 설명.** 왼쪽은 5×5 입력이고 왼쪽 위 3×3 구역이 강조되어 있다. 가운데는 3×3 커널(세 행 모두 1, 0, −1)이다. 겹친 9칸의 곱 1·1, 2·0, 0·(−1), 0·1, 1·0, 2·(−1), 1·1, 0·0, 1·(−1)을 더한 −1이 오른쪽 출력 격자의 왼쪽 위 칸에 들어간다. 커널이 덮은 9칸의 곱의 합이 출력 한 칸이다.

### ② 한 채널 전체: 커널을 밀며 반복한다

커널을 오른쪽으로 한 칸씩, 끝에 닿으면 아래로 한 칸 내려 같은 계산을 반복한다. 이중 반복문으로 쓴다.

```python
def conv_one(x, k):
    H, W = x.shape
    kh, kw = k.shape
    out = np.zeros((H - kh + 1, W - kw + 1), dtype=x.dtype)
    for i in range(out.shape[0]):                    # 아래로
        for j in range(out.shape[1]):                # 오른쪽으로
            out[i, j] = (x[i:i + kh, j:j + kw] * k).sum()
    return out

print(conv_one(x, kernel))
```

```output
[[-1 -3 -3]
 [ 0 -4  0]
 [ 1  0 -1]]
```
5×5 입력에서 3×3 창이 들어갈 자리는 가로·세로 각각 5 − 3 + 1 = 3곳이라 출력은 3×3이다. 출력의 모든 칸이 **같은 커널 9개 값**으로 계산되었다. 이것이 "같은 가중치를 위치마다 쓴다"는 뜻이다. 커널 결과를 모은 격자를 **특성 맵**(feature map)이라 한다. 커널이 찾는 모양이 입력의 어디에 얼마나 있는지를 담은 지도다.

::quiz{id="ch12-i02"}

### ③ 스트라이드·패딩과 출력 크기

- **스트라이드**(stride): 커널을 한 번에 몇 칸씩 옮기는가. 2면 한 칸씩 건너뛰어 출력이 대략 절반 크기가 된다.
- **패딩**(padding): 입력 가장자리에 0을 몇 줄씩 둘러 붙이는가. 02장에서 짧은 문장 끝을 0으로 채운 패딩과 같은 생각을 이미지 사방에 쓴다. 패딩이 없으면 가장자리 칸은 커널 중심에 오지 못하고 출력이 줄어든다.

입력 크기 $n$, 커널 크기 $k$, 패딩 $p$(양쪽 각각), 스트라이드 $s$이면 출력 크기는 다음과 같다(유도는 12-11절).

$$
n_{\text{out}} = \left\lfloor \frac{n + 2p - k}{s} \right\rfloor + 1
$$

```python
def conv2d_np(x, k, stride=1, padding=0):
    x = np.pad(x, padding)                           # 사방에 0을 padding줄씩 붙인다
    kh, kw = k.shape
    H_out = (x.shape[0] - kh) // stride + 1
    W_out = (x.shape[1] - kw) // stride + 1
    out = np.zeros((H_out, W_out), dtype=x.dtype)
    for i in range(H_out):
        for j in range(W_out):
            r, c = i * stride, j * stride            # 창의 왼쪽 위 칸
            out[i, j] = (x[r:r + kh, c:c + kw] * k).sum()
    return out

def out_size(n, k, stride=1, padding=0):
    return (n + 2 * padding - k) // stride + 1

for s, p in [(1, 0), (1, 1), (2, 0), (2, 1)]:
    print(f"stride {s}, padding {p}: 식 {out_size(5, 3, s, p)}, 실제 {conv2d_np(x, kernel, s, p).shape}")
print(np.array_equal(conv2d_np(x, kernel), conv_one(x, kernel)))
print(conv2d_np(x, kernel, stride=1, padding=1))
print("28×28, k=3:", out_size(28, 3, 1, 1), out_size(28, 3, 2, 1), out_size(28, 5, 1, 2))
```

```output
stride 1, padding 0: 식 3, 실제 (3, 3)
stride 1, padding 1: 식 5, 실제 (5, 5)
stride 2, padding 0: 식 2, 실제 (2, 2)
stride 2, padding 1: 식 3, 실제 (3, 3)
True
[[-3 -1 -1 -2  4]
 [-3 -1 -3 -3  6]
 [-2  0 -4  0  6]
 [-3  1  0 -1  3]
 [-3  1  2  0  1]]
28×28, k=3: 28 14 28
```
- 3×3 커널에 패딩 1, 스트라이드 1이면 출력이 입력과 같은 크기(5×5)다. 커널이 $k$(홀수)일 때 패딩 $(k - 1)/2$가 크기를 유지한다. 5×5 커널이면 패딩 2다.
- 패딩한 출력의 가운데 3×3은 ②의 결과와 같다. 가장자리 칸은 붙인 0을 함께 곱한 값이다.
- 스트라이드 2는 출력 칸 사이를 건너뛴다. 식의 내림($\lfloor \cdot \rfloor$) 때문에 마지막에 창이 다 들어가지 않는 자리는 버린다.

![스트라이드와 패딩에 따라 5×5 입력의 출력 크기가 3×3, 5×5, 2×2, 3×3으로 달라진다](/figures/ai/ch12_출력크기.svg)

**그림 설명.** 5×5 입력에 3×3 커널을 쓰는 네 경우를 나란히 놓았다. 패딩 0·스트라이드 1은 3×3, 패딩 1·스트라이드 1은 5×5, 패딩 0·스트라이드 2는 2×2, 패딩 1·스트라이드 2는 3×3 출력이다. 0을 둘러 붙인 칸은 점선으로 표시했다. 출력을 입력과 같은 크기로 유지하려면 패딩이 필요하다.

### ④ PyTorch로 같은 계산: `F.conv2d`

PyTorch는 이 계산을 `torch.nn.functional.conv2d`로 제공한다. `torch.nn.functional`은 층 객체를 만들지 않고 계산만 하는 함수 모음이고, 보통 `F`로 줄여 부른다(11장에서 `nn.functional.logsigmoid`를 한 번 썼다). 이 함수는 가중치를 직접 넘겨받는다. 지금은 학습할 매개변수 없이 손계산과 같은지만 확인하려는 것이라 함수가 알맞다.

`F.conv2d`의 입력은 4차원 `(B, C, H, W)`, 커널은 `(출력 채널 수, 입력 채널 수, kH, kW)`다. 02장의 `(C, H, W)` 앞에 배치 축 B를 붙인 모양이다. 지금은 이미지 1장, 채널 1개, 커널 1개라 앞의 두 축이 모두 1이다.

```python
import torch.nn.functional as F

xt = torch.tensor(x, dtype=torch.float32).reshape(1, 1, 5, 5)          # (B, C, H, W)
kt = torch.tensor(kernel, dtype=torch.float32).reshape(1, 1, 3, 3)     # (C_out, C_in, kH, kW)
for s, p in [(1, 0), (1, 1), (2, 1)]:
    yt = F.conv2d(xt, kt, stride=s, padding=p)
    print(tuple(yt.shape), np.array_equal(yt[0, 0].numpy(), conv2d_np(x, kernel, s, p)))
try:
    F.conv2d(torch.tensor(x).reshape(1, 1, 5, 5), kt)                  # int64 입력, float32 커널
except RuntimeError as e:
    print("오류:", type(e).__name__)
```

```output
(1, 1, 3, 3) True
(1, 1, 5, 5) True
(1, 1, 3, 3) True
오류: RuntimeError
```
- 세 경우 모두 NumPy 이중 반복문과 값이 같다. 출력도 `(B, C_out, H_out, W_out)` 4차원이다.
- 입력과 커널의 dtype이 다르면 오류가 난다(10장 `nn.Linear`와 같다). NumPy 정수 배열은 `dtype=torch.float32`로 바꿔 넣는다.
- 절편이 없는 계산이라 결과가 정수로 딱 맞는다. `F.conv2d`에 출력 채널마다 더하는 절편 `bias`를 넘기면, 04장의 절편처럼 출력 채널마다 상수 하나가 더해진다.

**수학 상자: 상관과 합성곱.** 수학과 신호처리에서 말하는 합성곱은 커널을 위아래·좌우로 뒤집은 뒤 겹쳐 곱해 더한다. 뒤집지 않고 그대로 겹치는 계산은 **상호상관**(cross-correlation)이라 한다. 딥러닝 라이브러리의 "합성곱"은 실제로는 상호상관이다(PyTorch `Conv2d` 문서도 그렇게 적는다). 커널 값은 학습으로 정해지므로, 뒤집힌 커널을 배우면 같은 결과가 나와 실용상 차이가 없다. 이 자료는 관례대로 둘 다 "합성곱"이라 부른다.

::quiz{id="ch12-i03"}

### ⑤ 입력 채널이 둘이면: 채널별 곱의 합을 더한다

컬러 이미지는 채널이 3개다(02장). 입력 채널이 여러 개면 커널도 채널마다 3×3 한 장씩 갖고, **채널마다 곱의 합을 구한 뒤 모두 더해** 출력 한 칸을 만든다. 출력은 여전히 한 장이다.

```python
x2 = np.array([[0, 1, 1, 0, 2],
               [1, 0, 0, 1, 1],
               [2, 1, 0, 0, 1],
               [0, 0, 1, 2, 1],
               [1, 1, 0, 1, 0]])
kernel2 = np.array([[0, 1, 0],
                    [1, -4, 1],
                    [0, 1, 0]])
c0 = (x[0:3, 0:3] * kernel).sum()                    # 채널 0
c1 = (x2[0:3, 0:3] * kernel2).sum()                  # 채널 1
print("채널 0:", c0, "/ 채널 1:", c1, "/ 출력 한 칸:", c0 + c1)

x_2ch = torch.tensor(np.stack([x, x2]), dtype=torch.float32).reshape(1, 2, 5, 5)          # (B, C_in=2, H, W)
k_2ch = torch.tensor(np.stack([kernel, kernel2]), dtype=torch.float32).reshape(1, 2, 3, 3)  # (C_out=1, C_in=2, 3, 3)
out = F.conv2d(x_2ch, k_2ch)
print(tuple(x_2ch.shape), tuple(k_2ch.shape), "→", tuple(out.shape))
print(out[0, 0, 0, 0].item(), np.array_equal(out[0, 0].numpy(), conv_one(x, kernel) + conv_one(x2, kernel2)))
```

```output
채널 0: -1 / 채널 1: 3 / 출력 한 칸: 2
(1, 2, 5, 5) (1, 2, 3, 3) → (1, 1, 3, 3)
2.0 True
```
- 채널 1의 커널은 가운데가 −4, 상하좌우가 1이다. 왼쪽 위 구역의 가운데(0)·위(1)·아래(1)·왼쪽(1)·오른쪽(0)을 곱해 더하면 3이다. 두 채널을 더한 −1 + 3 = 2가 출력 한 칸이다.
- `F.conv2d`의 출력 전체가 "채널마다 따로 합성곱한 결과의 합"과 같다.

![채널 0과 채널 1에서 각각 곱의 합을 구해 더한 값이 출력 한 칸이 된다](/figures/ai/ch12_두채널_합산.svg)

**그림 설명.** 위쪽 줄은 채널 0 입력의 왼쪽 위 3×3 구역과 채널 0 커널이고 곱의 합은 −1이다. 아래쪽 줄은 채널 1 입력의 같은 구역과 채널 1 커널(가운데 −4, 상하좌우 1)이고 곱의 합은 3이다. 두 값이 더하기 기호로 모여 출력 한 칸 2가 된다. 채널마다 계산해 더한 값이 출력 한 칸이다.

### ⑥ 커널이 여러 개면: 출력 채널이 여러 장

커널 하나는 특성 맵 한 장을 만든다. 서로 다른 커널을 여러 개 쓰면 특성 맵이 그 수만큼 생기고, 이것이 **출력 채널**(output channel)이다. 아래는 세로 경계(`kernel`), 가로 경계(`kernel.T`, 전치), 가운데가 주변과 다른 곳(`kernel2`)을 찾는 커널 3개다.

```python
k_many = torch.tensor(np.stack([kernel, kernel.T, kernel2]), dtype=torch.float32).reshape(3, 1, 3, 3)
out = F.conv2d(xt, k_many, padding=1)
print(tuple(xt.shape), "*", tuple(k_many.shape), "→", tuple(out.shape))
print(all(np.array_equal(out[0, c].numpy(), conv2d_np(x, k, 1, 1)) for c, k in enumerate([kernel, kernel.T, kernel2])))
```

```output
(1, 1, 5, 5) * (3, 1, 3, 3) → (1, 3, 5, 5)
True
```
커널 묶음의 첫 축(3)이 출력 채널 수가 된다. 출력 채널 하나하나는 ④에서 본 한 장짜리 합성곱과 같다. 다음 층은 이 3장을 "입력 채널 3개"로 받아 ⑤처럼 계산한다.

### ⑦ 학습하는 층: `nn.Conv2d`

`nn.Conv2d(입력 채널 수, 출력 채널 수, 커널 크기)`는 커널과 절편(`bias`)을 매개변수로 갖고, 만들 때 난수로 초기화하는 층이다(10장 `nn.Linear`와 같다). 가중치 shape은 `(C_out, C_in, k, k)`이고 절편은 출력 채널마다 하나다. 그래서 매개변수 수는 $C_{\text{out}} \times C_{\text{in}} \times k \times k + C_{\text{out}}$이다.

```python
torch.manual_seed(0)
conv1 = nn.Conv2d(1, 8, 3, padding=1)
conv2 = nn.Conv2d(8, 16, 3, padding=1)
for name, layer in [("conv1", conv1), ("conv2", conv2)]:
    print(name, tuple(layer.weight.shape), tuple(layer.bias.shape), sum(p.numel() for p in layer.parameters()))
print(tuple(conv1(torch.zeros(4, 1, 28, 28)).shape))
print(tuple(nn.Conv2d(1, 8, 3, padding="same")(torch.zeros(4, 1, 28, 28)).shape))
try:
    nn.Conv2d(1, 8, 3, stride=2, padding="same")
except ValueError as e:
    print("오류:", e)
```

```output
conv1 (8, 1, 3, 3) (8,) 80
conv2 (16, 8, 3, 3) (16,) 1168
(4, 8, 28, 28)
(4, 8, 28, 28)
오류: padding='same' is not supported for strided convolutions
```
- `conv1`은 8 × 1 × 3 × 3 + 8 = 80개, `conv2`는 16 × 8 × 3 × 3 + 16 = 1,168개다. **입력 크기(28×28)는 매개변수 수에 들어가지 않는다.** 같은 커널을 모든 위치에 쓰기 때문이다. MLP 첫 층이 입력 픽셀 수(784)에 비례했던 것과 다르다.
- `padding="same"`은 출력 크기를 입력과 같게 맞추는 패딩을 알아서 넣는다. 스트라이드가 1일 때만 쓸 수 있다.

## 12-4. 풀링과 특성 맵

### 최대 풀링

**풀링**(pooling)은 특성 맵을 작은 창으로 나눠 창마다 값 하나로 줄이는 계산이다. 창에서 가장 큰 값을 고르는 것을 **최대 풀링**(max pooling)이라 한다. 02장의 `max(axis=...)`처럼 집계하면 그만큼 크기가 줄어든다. `nn.MaxPool2d(2)`는 2×2 창을 겹치지 않게(스트라이드 기본값 = 창 크기) 옮기며 최댓값을 고른다.

```python
pool = nn.MaxPool2d(2)                               # 2×2 창, stride 기본값 2
a = torch.tensor([[1., 3, 2, 0],
                  [4, 2, 1, 1],
                  [0, 1, 5, 6],
                  [2, 2, 7, 0]]).reshape(1, 1, 4, 4)
print(pool(a)[0, 0])
print("학습 매개변수 수:", sum(p.numel() for p in pool.parameters()))
print(tuple(pool(torch.zeros(64, 8, 28, 28)).shape))
```

```output
tensor([[4., 2.],
        [2., 7.]])
학습 매개변수 수: 0
(64, 8, 14, 14)
```
- 왼쪽 위 창 {1, 3, 4, 2}의 최댓값이 4, 오른쪽 아래 창 {5, 6, 7, 0}의 최댓값이 7이다.
- **풀링에는 학습 매개변수가 없다.** 정해진 규칙(최댓값)만 적용한다.
- 채널마다 따로 적용하므로 채널 수(8)와 배치 수(64)는 그대로이고, 높이·너비만 절반(28 → 14)이 된다.

풀링의 득과 실은 이렇다.

- **득**: 높이와 너비가 각각 절반으로 줄어, 채널당 공간 위치 수가 4분의 1이 된다. 그만큼 다음 층의 계산이 가벼워진다. 다음 층의 3×3 커널은 원래 이미지에서 더 넓은 영역을 보게 된다. 창 안에서 최댓값이 어느 칸에 있었는지는 버리므로 창 안의 작은 위치 차이는 출력에 드러나지 않는다.
- **실**: 해상도가 줄어 세밀한 위치 정보는 거칠어진다. 그리고 다음 예처럼 **창의 경계를 넘는 이동**에는 오히려 민감할 수 있다.

### 1픽셀 이동의 반례

4×4 입력에 밝은 점 하나(9)만 있다. 이 점을 0열, 1열, 2열에 두고 최대 풀링한다.

```python
def one_dot(col):
    img = torch.zeros(1, 1, 4, 4)
    img[0, 0, 0, col] = 9.0                          # 맨 위 행, col열에 밝은 점
    return img

for col in [0, 1, 2]:
    print(f"점이 {col}열:", pool(one_dot(col))[0, 0].tolist())
```

```output
점이 0열: [[9.0, 0.0], [0.0, 0.0]]
점이 1열: [[9.0, 0.0], [0.0, 0.0]]
점이 2열: [[0.0, 9.0], [0.0, 0.0]]
```
- 0열 → 1열 이동은 같은 2×2 창 안이라 출력이 그대로다.
- 1열 → 2열 이동은 **1픽셀**인데 창의 경계를 넘어 출력의 9가 다른 칸으로 옮겨 갔다. 출력 4칸 중 2칸이 바뀌었다.
- 스트라이드 1 합성곱에서는 이미지 가장자리(잘림·패딩)의 영향을 받지 않는 영역에서 입력이 옮겨진 만큼 특성 맵도 같은 만큼 옮겨진다. 그러나 풀링·스트라이드처럼 칸을 건너뛰는 단계가 끼면, 입력을 1픽셀 옮긴 결과가 출력을 "1픽셀 옮긴 것"과 같지 않을 수 있다. 같은 커널을 위치마다 쓴다는 성질이 곧 "이미지를 옮겨도 최종 예측이 같다"는 보장은 아니다. 실제 CNN에서 이것이 얼마나 문제인지는 12-8절에서 잰다.

![밝은 점이 같은 풀링 창 안에서 움직이면 출력이 같고, 창 경계를 넘어 1픽셀 움직이면 출력이 바뀐다](/figures/ai/ch12_풀링_이동.svg)

**그림 설명.** 4×4 입력 세 개가 위아래로 있고, 각각 2×2 풀링 창 경계가 굵은 선으로 표시되어 있다. 점이 0열·1열에 있을 때 풀링 출력은 둘 다 왼쪽 위 칸만 9인 2×2다. 점이 2열에 있을 때는 오른쪽 위 칸이 9로 바뀐다. 작은 이동이 출력을 크게 바꾸는 경우를 보여 준다.

::quiz{id="ch12-i04"}

### 특성 맵과 shape 추적

이 장의 CNN(12-6절)은 합성곱 → ReLU → 풀링을 두 번 쌓는다. 각 층을 지나며 `(B, C, H, W)`가 이렇게 바뀐다.

| 층 | 출력 shape | 바뀐 것 |
|---|---|---|
| 입력 | `(B, 1, 28, 28)` | 흑백 1채널 |
| `Conv2d(1, 8, 3, padding=1)` + ReLU | `(B, 8, 28, 28)` | 채널 1 → 8, 크기 유지 |
| `MaxPool2d(2)` | `(B, 8, 14, 14)` | 크기 절반 |
| `Conv2d(8, 16, 3, padding=1)` + ReLU | `(B, 16, 14, 14)` | 채널 8 → 16 |
| `MaxPool2d(2)` | `(B, 16, 7, 7)` | 크기 절반 |
| `Flatten` | `(B, 784)` | 16 × 7 × 7 = 784 |
| `Linear(784, 10)` | `(B, 10)` | 범주 10개의 점수 |

![층을 지날 때마다 채널은 1, 8, 16으로 늘고 크기는 28, 14, 7로 줄어든다](/figures/ai/ch12_shape추적.svg)

**그림 설명.** 층을 왼쪽에서 오른쪽으로 놓고 각 출력을 상자로 그렸다. 상자의 두께는 채널 수(1, 8, 8, 16, 16), 앞면 크기는 높이·너비(28, 28, 14, 14, 7)다. 마지막에 `Flatten`이 16×7×7 상자를 길이 784 막대로 펴고, `Linear`가 길이 10 막대로 줄인다. 크기와 채널 변화를 한눈에 보여 준다.

![옷 사진 한 장이 첫 합성곱 층의 커널 8개를 지나 서로 다른 특성 맵 8장이 되고, 풀링 뒤 절반 크기가 된다](/figures/ai/ch12_특성맵.svg)

**그림 설명.** 12-6절에서 학습한 CNN에 검증 이미지 한 장을 넣었다. 왼쪽은 28×28 입력, 가운데는 첫 합성곱 층과 ReLU를 지난 특성 맵 8장(각 28×28), 오른쪽은 최대 풀링 뒤의 8장(각 14×14)이다. 밝을수록 큰 값이며, 맵마다 밝기의 범위를 따로 맞췄으므로 서로 다른 맵의 밝기를 값으로 직접 비교하지 않는다. 어떤 특성 맵은 옷의 윤곽선에서 밝고, 어떤 것은 넓은 면에서 밝다. 필터마다 반응하는 모양이 다르다. 이 그림은 한 모델·한 이미지의 예일 뿐이며, 깊은 층일수록 어떤 모양을 본다는 일반 법칙을 보여 주는 것은 아니다.

::quiz{id="ch12-i05"}

## 12-5. 이진에서 다중 분류로

11장까지의 신경망은 범주가 둘인 이진 분류였다. Fashion-MNIST는 범주가 10개다. 06장 6-6절에서 범주마다 점수를 내고 소프트맥스로 확률을 만들었다. PyTorch에서는 무엇이 바뀌는지 표로 대응시킨다.

| | 이진 분류(11장) | 다중 분류(이 장) |
|---|---|---|
| 모델 마지막 층 | `Linear(…, 1)`, 점수 1개 | `Linear(…, K)`, 범주마다 점수 K개 |
| 출력 shape | `(B, 1)` | `(B, K)` |
| 정답 shape·dtype | `(B, 1)` float(0.0·1.0) | `(B,)` long(int64, 범주 번호 0~K−1) |
| 확률로 바꾸기 | 시그모이드 | 소프트맥스(06장) |
| 손실 | `BCEWithLogitsLoss` | `CrossEntropyLoss` |
| 예측 | `(z > 0)` (확률 0.5 임계값) | `z.argmax(dim=1)` (점수가 가장 큰 범주) |
| 아무것도 모를 때의 손실 | $\log 2 \approx 0.693$ | $\log K$, $K = 10$이면 $\approx 2.303$ |

### 손실을 직접 계산하고 `CrossEntropyLoss`와 맞추기

06장 문장 그대로 손실은 **정답 범주 확률의 −log**다. 표본마다 정답 범주의 확률을 하나씩 골라낸 뒤 −log를 하고, 배치 평균을 낸다. 표본마다 다른 열을 고르는 것은 08장에서 쓴 `[np.arange(N), labels]` 인덱싱과 같다.

```python
z = torch.tensor([[2.0, 1.0, 0.1],
                  [0.5, 2.5, 0.3]])                  # 점수 (B=2, K=3)
y = torch.tensor([0, 2])                             # 정답 (B,): 표본 0은 범주 0, 표본 1은 범주 2
p = torch.softmax(z, dim=1)                          # 행마다 합이 1
picked = p[torch.arange(2), y]                       # 표본마다 정답 범주의 확률
print(p.round(decimals=3))
print("정답 확률:", picked.round(decimals=3), "직접 계산:", round(-torch.log(picked).mean().item(), 4))
print("CrossEntropyLoss:", round(nn.CrossEntropyLoss()(z, y).item(), 4), y.dtype, "예측:", z.argmax(dim=1))
```

```output
tensor([[0.6590, 0.2420, 0.0990],
        [0.1090, 0.8020, 0.0890]])
정답 확률: tensor([0.6590, 0.0890]) 직접 계산: 1.4185
CrossEntropyLoss: 1.4185 torch.int64 예측: tensor([0, 1])
```
- `nn.CrossEntropyLoss`는 **소프트맥스 전 점수**와 **범주 번호**를 받는다. 결과는 직접 계산과 같다. 수학적으로는 정답 확률의 −log를 배치 평균한 것과 같다. 다만 실제 손실 함수는 확률을 먼저 구한 뒤 로그를 취하지 않고, 점수에서 로그 확률을 직접 계산해 작은 확률이 0으로 반올림되는 문제도 피한다(11장 11-5절의 `BCEWithLogitsLoss`와 같은 방식).
- 표본 1은 범주 1의 점수가 가장 커서 1로 예측했지만 정답은 2다. 정답 확률이 0.1 근처로 작아 손실이 크다.

아무것도 배우지 않아 모든 범주에 같은 점수를 내는 모델은 확률이 모두 $1/K$이므로 손실이 $-\log(1/K) = \log K$다. 이 값이 **균등 예측의 기준 손실**이다.

```python
uniform = nn.CrossEntropyLoss()(torch.zeros(5, 10), torch.tensor([0, 3, 9, 1, 2]))
print(round(uniform.item(), 4), round(math.log(10), 4))
```

```output
2.3026 2.3026
```
막 초기화한 모델의 점수는 0 근처 난수라 첫 손실은 보통 이 값 **부근**에서 시작한다. 정확히 2.303일 필요는 없다. 학습이 진행돼도 손실이 이 근처에서 내려가지 않으면, 11장 11-7절의 표처럼 학습률·`zero_grad`·옵티마이저에 넣은 매개변수부터 확인한다.

점수가 크면 지수가 float32 범위를 넘는다(11장 11-10절). 직접 계산은 작은 점수 예제에만 쓰고, 실제로는 손실 함수에 맡긴다.

```python
big = torch.tensor([[1000.0, 0.0]])
print(torch.exp(big), torch.exp(big) / torch.exp(big).sum())     # 넘쳐서 inf, inf/inf = nan
print(torch.softmax(big - big.max(), dim=1))                       # 가장 큰 점수를 빼고 계산
print(nn.CrossEntropyLoss()(big, torch.tensor([1])).item())
```

```output
tensor([[inf, 1.]]) tensor([[nan, 0.]])
tensor([[1., 0.]])
1000.0
```
소프트맥스는 모든 점수에서 같은 값을 빼도 결과가 같다. 가장 큰 점수를 빼면 지수가 1 이하가 되어 넘치지 않는다. `torch.softmax`는 안에서 이렇게 계산한다. 그런데 정답 범주(1)의 확률은 float32에서 0으로 반올림되어, 확률에 −log를 취하면 `inf`가 된다. `CrossEntropyLoss`는 확률을 거치지 않고 점수에서 로그 확률을 바로 계산하므로, 정답 범주의 점수가 1000만큼 낮은 이 표본의 손실 1000을 정확히 낸다.

### 흔한 실수 두 가지

```python
loss_fn = nn.CrossEntropyLoss()
z = torch.tensor([[3.0, 0.5, -1.0],
                  [0.2, 0.1, 2.0]])
y_bin_style = torch.tensor([[0.0], [2.0]])           # 이진 분류 습관: (B, 1) float
try:
    loss_fn(z, y_bin_style)
except RuntimeError as e:
    print("(a) 오류:", type(e).__name__, "-", e)
y_ok = y_bin_style.reshape(-1).long()                # (B,) int64로 고친다
print("(a) 고친 뒤:", round(loss_fn(z, y_ok).item(), 4), tuple(y_ok.shape), y_ok.dtype)

sure = torch.tensor([[10.0, 0.0, 0.0]])              # 정답 범주 0을 아주 확신하는 점수
t = torch.tensor([0])
print("(c) 점수를 넘김:", round(loss_fn(sure, t).item(), 4))
print("(c) 확률을 넘김:", round(loss_fn(torch.softmax(sure, dim=1), t).item(), 4))
```

```output
(a) 오류: RuntimeError - 0D or 1D target tensor expected, multi-target not supported
(a) 고친 뒤: 0.1847 (2,) torch.int64
(c) 점수를 넘김: 0.0001
(c) 확률을 넘김: 0.5515
```
- **(a) 정답을 `(B, 1)` float으로 넘기면** `RuntimeError`가 난다. 다중 분류의 정답은 범주 번호를 담은 `(B,)` long이다. 이진 분류에서 쓰던 `reshape(-1, 1)`과 float 변환을 그대로 가져오면 생기는 실수다.
- **(c) 소프트맥스 확률을 넘기면** 오류 없이 엉뚱한 손실이 나온다. 손실 함수가 확률을 다시 점수로 보고 소프트맥스를 한 번 더 하기 때문이다. 확률은 0~1 사이라 소프트맥스를 한 번 더 하면 범주 사이 차이가 작아진다. 정답을 거의 확신하는데도 손실이 0.55 근처에서 더 내려가지 못한다. 그래서 모델 마지막 층은 소프트맥스 없이 점수를 내고, 확률이 필요할 때만 예측 단계에서 `torch.softmax`를 붙인다(11장의 `BCEWithLogitsLoss`와 같은 원칙).

::quiz{id="ch12-i06"}

::quiz{id="ch12-i07"}

## 12-6. 작은 CNN 만들고 학습하기

### 데이터 준비

**Fashion-MNIST**는 옷·신발·가방 사진 10종을 28×28 흑백으로 만든 데이터다. 훈련 60,000장, 테스트 10,000장이다. Zalando가 MIT 라이선스로 공개했다(저장소 LICENSE 파일). 압축 파일 네 개가 약 31MB이고, 처음 한 번 터미널에서 내려받는다.

이 자료의 코드는 환경 변수 `EDU_DATA_DIR`에 데이터 폴더가 있으면 그 폴더를, 없으면 `~/.cache/edu-app/data`를 쓴다. 아래 내려받기 명령도 같은 규칙으로 폴더를 고르므로, 내려받은 곳과 읽는 곳이 어긋나지 않는다.

```bash
python -c "import os; from pathlib import Path; from torchvision.datasets import FashionMNIST; FashionMNIST(os.environ.get('EDU_DATA_DIR', str(Path.home() / '.cache' / 'edu-app' / 'data')), download=True)"
```

읽는 코드는 `download=False`로 읽기만 하므로, 내려받지 않았으면 파일이 없다는 오류가 난다.

```python
from torchvision.datasets import FashionMNIST

DATA = os.environ.get("EDU_DATA_DIR", str(Path.home() / ".cache" / "edu-app" / "data"))
train_full = FashionMNIST(DATA, train=True, download=False)
test_full = FashionMNIST(DATA, train=False, download=False)
print(len(train_full), len(test_full))
print(train_full.classes)

img, label = train_full[0]                           # 표본 하나: (PIL 이미지, 정수 라벨)
arr = np.array(img)                                  # 복사본 배열(02장 np.asarray와 값은 같다)
print(type(img).__name__, arr.shape, arr.dtype, arr.min(), arr.max(), type(label).__name__, label)
print(tuple(train_full.data.shape), train_full.data.dtype, torch.equal(train_full.data[0], torch.from_numpy(arr)))
```

```output
60000 10000
['T-shirt/top', 'Trouser', 'Pullover', 'Dress', 'Coat', 'Sandal', 'Shirt', 'Sneaker', 'Bag', 'Ankle boot']
Image (28, 28) uint8 0 255 int 9
(60000, 28, 28) torch.uint8 True
```
- 표본 하나는 Pillow 이미지와 정수 라벨이다. 배열로 바꾸면 `(28, 28)` uint8, 값 0~255다(02장 표와 같다).
- 범주 번호와 이름은 0 티셔츠/상의, 1 바지, 2 풀오버, 3 드레스, 4 코트, 5 샌들, 6 셔츠, 7 운동화, 8 가방, 9 앵클부츠다.
- `train_full.data`는 6만 장을 한 텐서 `(60000, 28, 28)` uint8로 이미 들고 있다. 첫 장이 Pillow 이미지의 값과 같으므로, 이 장은 속도를 위해 이 텐서에서 바로 꺼내 쓴다.

```python
KO = ["티셔츠/상의", "바지", "풀오버", "드레스", "코트", "샌들", "셔츠", "운동화", "가방", "앵클부츠"]
```

### 분할: 층화 10,000장 → 훈련 8,000 / 검증 2,000, 테스트 10,000 고정

CPU에서 여러 번 비교하려고 훈련 60,000장 중 10,000장만 **층화 추출**한다(05장 `stratify`). 그 10,000장을 다시 층화해서 훈련 8,000장과 검증 2,000장으로 나눈다. 공식 테스트 10,000장은 그대로 두고 **마지막 보고에 한 번만** 쓴다. 모델·증강을 고르고 이동을 분석하는 일은 모두 검증 데이터에서 끝낸다.

```python
from sklearn.model_selection import train_test_split

labels = train_full.targets.numpy()
idx_10k, _ = train_test_split(np.arange(len(labels)), train_size=10_000, stratify=labels, random_state=0)
idx_tr, idx_va = train_test_split(idx_10k, test_size=2_000, stratify=labels[idx_10k], random_state=0)
print(len(idx_tr), len(idx_va), "겹치는 인덱스", len(set(idx_tr) & set(idx_va)))
print("훈련 범주별:", np.bincount(labels[idx_tr]))
print("검증 범주별:", np.bincount(labels[idx_va]))

X_tr, y_tr = train_full.data[idx_tr], train_full.targets[idx_tr]    # (8000, 28, 28) uint8, (8000,) int64
X_va, y_va = train_full.data[idx_va], train_full.targets[idx_va]
X_te, y_te = test_full.data, test_full.targets
print("테스트 범주별:", np.bincount(y_te.numpy()))
most = np.bincount(labels[idx_tr]).argmax()          # 훈련에서 가장 흔한 범주(동률이면 앞 번호)
print("가장 흔한 범주 예측의 검증 정확도:", (y_va.numpy() == most).mean())
```

```output
8000 2000 겹치는 인덱스 0
훈련 범주별: [800 800 800 800 800 800 800 800 800 800]
검증 범주별: [200 200 200 200 200 200 200 200 200 200]
테스트 범주별: [1000 1000 1000 1000 1000 1000 1000 1000 1000 1000]
가장 흔한 범주 예측의 검증 정확도: 0.1
```
범주가 정확히 같은 비율이라 "가장 흔한 범주 하나만 예측"하는 기준선의 정확도는 0.1이다. 모델은 적어도 이보다 훨씬 높아야 한다.

### 전처리: 0~1 변환과 표준화

픽셀 값 0~255를 255로 나눠 0~1로 바꾸고, 05장 규칙대로 **훈련 데이터로만** 구한 평균·표준편차로 **표준화**한다. 표 데이터에서는 열(특성)마다 평균을 구했다(02장). 이미지는 채널마다 평균 하나를 쓴다. 흑백이라 채널이 하나이므로 훈련 8,000장의 모든 픽셀(N·H·W 축)을 모아 평균·표준편차 하나씩을 구한다. 검증·테스트에도 이 값을 그대로 쓰고, 모델과 함께 저장한다(12-9절).

```python
x01 = X_tr.float() / 255                             # (8000, 28, 28), 0~1
MEAN, STD = x01.mean().item(), x01.std().item()      # 훈련 데이터로만, N·H·W 전체에서 하나씩
print(round(MEAN, 4), round(STD, 4), x01.numel())
```

```output
0.2856 0.3528 6272000
```
픽셀이 627만 개라 표준편차의 분모를 $n$으로 하든 $n - 1$로 하든(03장) 차이가 없다. 대부분이 배경(0)이라 평균은 0.29 정도다.

**검증·테스트 이미지까지 넣어 평균·표준편차를 구하면 안 된다.** 평가할 이미지의 정보가 전처리에 섞여 평가가 실제보다 낙관적이 될 수 있기 때문이다. 05장의 데이터 누수와 같은 이유다.

torchvision의 `transforms.v2`로 이 단계를 함수 하나로 묶는다. `Normalize`라는 이름이지만 하는 일은 주어진 평균·표준편차로 `(값 − 평균) / 표준편차`를 계산하는 표준화다. 평균·표준편차를 직접 추정하지 않으므로 위에서 구한 값을 넘긴다.

```python
from torch.utils.data import Dataset, DataLoader
from torchvision.transforms import v2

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
x0, y0 = ds_tr[0]
print(tuple(x0.shape), x0.dtype, type(y0).__name__)
print("변환 전", X_tr[0].min().item(), X_tr[0].max().item(),
      "/ 표준화 후", round(x0.min().item(), 3), round(x0.max().item(), 3),
      "/ 이론 범위", round((0 - MEAN) / STD, 3), round((1 - MEAN) / STD, 3))
xb, yb = next(iter(DataLoader(ds_tr, batch_size=64)))
print(tuple(xb.shape), xb.dtype, tuple(yb.shape), yb.dtype)
```

```output
(1, 28, 28) torch.float32 int
변환 전 0 254 / 표준화 후 -0.809 2.014 / 이론 범위 -0.809 2.025
(64, 1, 28, 28) torch.float32 (64,) torch.int64
```
11장의 `ArrayDataset`과 같은 틀이고, 12장에서 정한 **반환 규칙**은 이렇다.

- `__getitem__`은 이미지 한 장을 읽어 변환까지 마친 `(1, 28, 28)` float32 텐서와, 정답 **스칼라 정수**를 돌려준다.
- `DataLoader`가 64개를 쌓아 입력 `(64, 1, 28, 28)` float32, 정답 `(64,)` int64를 만든다. 정답에 축을 붙이지 않으므로 12-5절의 `CrossEntropyLoss` 형식과 바로 맞는다.
- 값 범위는 세 단계로 다르다. 원본 uint8은 0~255, `ToDtype` 뒤는 0~1, 표준화 뒤는 약 −0.81~2.03이다. 어느 단계의 값인지 늘 구분한다.

::quiz{id="ch12-i08"}

### CNN 조립과 shape 확인

12-4절 표의 CNN을 `nn.Sequential`로 만든다. 층 번호(0~7)는 뒤에서 일부 층만 꺼내 쓸 때 이름처럼 쓰이므로 순서를 바꾸지 않는다.

```python
def make_cnn():
    return nn.Sequential(
        nn.Conv2d(1, 8, 3, padding=1),               # 0
        nn.ReLU(),                                   # 1
        nn.MaxPool2d(2),                             # 2
        nn.Conv2d(8, 16, 3, padding=1),              # 3
        nn.ReLU(),                                   # 4
        nn.MaxPool2d(2),                             # 5
        nn.Flatten(),                                # 6
        nn.Linear(784, 10),                          # 7
    )

torch.manual_seed(0)
cnn = make_cnn()
h = xb
print("입력", tuple(h.shape))
for i, layer in enumerate(cnn):
    h = layer(h)
    print(i, type(layer).__name__, sum(p.numel() for p in layer.parameters()), tuple(h.shape))
print("전체 매개변수 수", sum(p.numel() for p in cnn.parameters()))
```

```output
입력 (64, 1, 28, 28)
0 Conv2d 80 (64, 8, 28, 28)
1 ReLU 0 (64, 8, 28, 28)
2 MaxPool2d 0 (64, 8, 14, 14)
3 Conv2d 1168 (64, 16, 14, 14)
4 ReLU 0 (64, 16, 14, 14)
5 MaxPool2d 0 (64, 16, 7, 7)
6 Flatten 0 (64, 784)
7 Linear 7850 (64, 10)
전체 매개변수 수 9098
```
- 매개변수는 80 + 1,168 + 7,850 = 9,098개다. 마지막 `Linear(784, 10)`이 784 × 10 + 10 = 7,850개로 가장 많다.
- **`Linear`의 입력 수 784는 shape을 따라가서 구한다.** 28 → 풀링 → 14 → 풀링 → 7이고 채널이 16이라 16 × 7 × 7 = 784다. 합성곱 층의 패딩이나 풀링 횟수를 바꾸면 이 수도 바뀐다. 잘못 적으면 첫 배치에서 shape 오류가 난다.

`nn.Sequential`은 리스트처럼 잘라 앞부분만 쓸 수 있다. `cnn[:7]`은 0~6번 층만 담은 새 `nn.Sequential`이다. 파이썬 슬라이스처럼 끝 번호 7은 포함되지 않는다. 이 앞부분이 이미지를 길이 784의 특성으로 바꾸는 **특징 추출기**(feature extractor)이고, 7번 `Linear`가 그 특성으로 범주 점수를 내는 **분류 머리**(classification head)다. 층 번호를 고정하는 이유가 이것이다.

```python
features, head = cnn[:7], cnn[7]                     # 0~6번 층 / 7번 층
feat = features(xb)
print(len(features), tuple(feat.shape), tuple(head(feat).shape), torch.equal(head(feat), cnn(xb)))
```

```output
7 (64, 784) (64, 10) True
```
앞부분의 출력 `(64, 784)`를 머리에 넣으면 전체 모델과 같은 점수 `(64, 10)`이 나온다.

`nn.Flatten()`은 첫 축(배치)을 남기고 나머지 축을 한 줄로 편다. 기본값이 `start_dim=1`이기 때문이다. 실제 텐서로 확인한다.

```python
t = torch.zeros(64, 16, 7, 7)
print(tuple(nn.Flatten()(t).shape), tuple(nn.Flatten(start_dim=0)(t).shape))
try:
    cnn[7](nn.Flatten(start_dim=0)(t))               # (d) 배치 축까지 합쳐 버린 실수
except RuntimeError as e:
    print("(d) 오류:", e)
```

```output
(64, 784) (50176,)
(d) 오류: mat1 and mat2 shapes cannot be multiplied (1x50176 and 784x10)
```
`start_dim=0`으로 배치 축까지 펴면 64장이 길이 50,176인 줄 하나로 합쳐진다. `Linear(784, 10)`은 길이 784를 기대하므로 오류가 난다. 오류 메시지의 두 shape(`1x50176`과 `784x10`)이 어디서 어긋났는지 알려 준다.

::quiz{id="ch12-i09"}

### 평가 함수: 다중 분류용으로 고친다

학습 한 에폭 함수는 11장과 똑같다. 평가 함수는 두 곳을 고친다.

- 예측이 `(z > 0)` 대신 `z.argmax(dim=1)`이다(12-5절).
- 검증·테스트 전체를 한 번에 모델에 넣지 않고 **배치 단위로** 돈다. 이미지는 표보다 커서 한 번에 넣으면 메모리가 모자랄 수 있다. 이때 손실은 `Σ(배치 평균 손실 × 배치 크기) / 전체 표본 수`, 정확도는 `전체 정답 수 / 전체 표본 수`로 계산한다. 마지막 배치는 크기가 다르므로 배치 평균을 단순 평균하면 틀린다.

```python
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

va_loader = DataLoader(ds_va, batch_size=256)        # 검증·테스트는 섞지 않는다
te_loader = DataLoader(ds_te, batch_size=256)
sizes = [len(yb) for _, yb in va_loader]
print(len(sizes), sizes[-1], sum(sizes))
```

```output
8 208 2000
```
검증 2,000장은 256장씩 배치 8개이고, 마지막 배치는 208장이다.

```python
loss0, acc0 = evaluate(cnn, va_loader)               # 학습 전
print(f"학습 전: 검증 손실 {loss0:.3f} (균등 예측 기준 {math.log(10):.3f}), 정확도 {acc0:.3f}")
```

```sample
학습 전: 검증 손실 2.301 (균등 예측 기준 2.303), 정확도 0.098
```
학습 전 손실은 균등 예측의 기준 손실 부근이고, 정확도는 찍기 수준(0.1 근처)이다.

### 학습: 11장 루프와 조기 종료

11장의 `fit`처럼 시드 하나로 초기화와 섞는 순서를 모두 정한다. 학습 구성은 배치 64, Adam(학습률 0.001), 최대 15에폭이다. 매 에폭 검증 손실을 재고, 가장 낮았던 에폭의 `state_dict`를 `deepcopy`로 보관하며, 3에폭(인내) 동안 나아지지 않으면 멈춘다(11장 11-7절). 끝나면 가장 좋았던 에폭으로 되돌린다.

```python
def fit(make_model, train_ds, seed=0, max_epochs=15, patience=3):
    torch.manual_seed(seed)                          # 초기 가중치(와 12-8절의 증강 난수)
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
            if wait >= patience:                     # 인내 3에폭
                break
    model.load_state_dict(best["state"])             # 가장 좋았던 에폭으로
    return {"model": model, "history": history, "best": best["epoch"], "seconds": time.perf_counter() - t0}

runs = {"CNN": {0: fit(make_cnn, ds_tr, seed=0)}}
r = runs["CNN"][0]
for e, (tr, va, acc) in enumerate(r["history"], start=1):
    print(f"에폭 {e}: 훈련 손실 {tr:.3f}, 검증 손실 {va:.3f}, 검증 정확도 {acc:.3f}")
print(f"가장 좋은 에폭 {r['best']}, 학습 시간 {r['seconds']:.0f}초")
```

```sample
에폭 1: 훈련 손실 0.977, 검증 손실 0.642, 검증 정확도 0.776
에폭 2: 훈련 손실 0.555, 검증 손실 0.545, 검증 정확도 0.800
에폭 3: 훈련 손실 0.483, 검증 손실 0.504, 검증 정확도 0.820
에폭 4: 훈련 손실 0.447, 검증 손실 0.459, 검증 정확도 0.833
에폭 5: 훈련 손실 0.407, 검증 손실 0.445, 검증 정확도 0.846
에폭 6: 훈련 손실 0.395, 검증 손실 0.434, 검증 정확도 0.847
에폭 7: 훈련 손실 0.365, 검증 손실 0.423, 검증 정확도 0.866
에폭 8: 훈련 손실 0.353, 검증 손실 0.413, 검증 정확도 0.854
에폭 9: 훈련 손실 0.342, 검증 손실 0.420, 검증 정확도 0.846
에폭 10: 훈련 손실 0.329, 검증 손실 0.409, 검증 정확도 0.862
에폭 11: 훈련 손실 0.323, 검증 손실 0.401, 검증 정확도 0.861
에폭 12: 훈련 손실 0.303, 검증 손실 0.388, 검증 정확도 0.870
에폭 13: 훈련 손실 0.298, 검증 손실 0.397, 검증 정확도 0.863
에폭 14: 훈련 손실 0.280, 검증 손실 0.387, 검증 정확도 0.875
에폭 15: 훈련 손실 0.275, 검증 손실 0.386, 검증 정확도 0.871
가장 좋은 에폭 15, 학습 시간 41초
```
- 작성 PC에서 첫 에폭 검증 정확도는 0.78 근처였고, 검증 손실이 오르내리면서도 15에폭까지 조금씩 내려가 정확도가 0.87 안팎에 이르렀다. 숫자는 CPU에 따라 조금 다를 수 있다.
- 검증 손실이 잠깐 오른 에폭(9, 13)이 있었지만 3에폭 안에 다시 최저를 갱신해 조기 종료는 일어나지 않았다. 인내를 너무 작게 잡으면 이런 작은 흔들림에도 일찍 멈춘다.
- 가장 좋은 에폭이 마지막 에폭(15)이다. 에폭 상한에 닿았다는 뜻이고, 10에폭 이후로는 개선 폭이 작아졌다. 이 장은 CPU 시간을 고려해 15에폭에서 멈춘다.
- 첫 에폭의 훈련 손실이 검증 손실보다 높은 것은 11장 11-5절에서 본 대로 훈련 손실이 에폭 **도중** 배치마다 잰 값의 평균이기 때문이다.

## 12-7. MLP와 비교

### 같은 조건으로

공정하게 비교하려면 모델 말고는 모두 같아야 한다. 같은 훈련·검증 분할, 같은 전처리, 같은 시드(초기화와 섞는 순서), 같은 옵티마이저 설정(Adam 0.001)과 배치·에폭·조기 종료 규칙이다. 모델마다 `fit` 안에서 **새 모델과 새 옵티마이저**를 만든다. MLP는 12-2절과 같은 구조이고, 맨 앞에 `nn.Flatten()`을 두어 `(B, 1, 28, 28)`을 `(B, 784)`로 편다.

```python
def make_mlp():
    return nn.Sequential(nn.Flatten(), nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))

print("MLP", sum(p.numel() for p in make_mlp().parameters()), "/ CNN", sum(p.numel() for p in make_cnn().parameters()))
```

```output
MLP 101770 / CNN 9098
```

```python
runs["MLP"] = {0: fit(make_mlp, ds_tr, seed=0)}
for name in ["MLP", "CNN"]:
    r = runs[name][0]
    va_loss, va_acc = r["history"][r["best"] - 1][1:]
    print(f"{name}: 가장 좋은 에폭 {r['best']}/{len(r['history'])}, 검증 손실 {va_loss:.3f}, "
          f"검증 정확도 {va_acc:.3f}, 학습 시간 {r['seconds']:.0f}초")
    print("  훈련 손실", [round(h[0], 2) for h in r["history"]])
    print("  검증 손실", [round(h[1], 2) for h in r["history"]])
```

```sample
MLP: 가장 좋은 에폭 8/11, 검증 손실 0.432, 검증 정확도 0.860, 학습 시간 16초
  훈련 손실 [0.7, 0.48, 0.43, 0.39, 0.35, 0.33, 0.3, 0.28, 0.27, 0.25, 0.24]
  검증 손실 [0.54, 0.51, 0.46, 0.46, 0.45, 0.45, 0.44, 0.43, 0.46, 0.45, 0.44]
CNN: 가장 좋은 에폭 15/15, 검증 손실 0.386, 검증 정확도 0.871, 학습 시간 41초
  훈련 손실 [0.98, 0.55, 0.48, 0.45, 0.41, 0.4, 0.37, 0.35, 0.34, 0.33, 0.32, 0.3, 0.3, 0.28, 0.27]
  검증 손실 [0.64, 0.55, 0.5, 0.46, 0.44, 0.43, 0.42, 0.41, 0.42, 0.41, 0.4, 0.39, 0.4, 0.39, 0.39]
```
- 작성 PC의 시드 0에서는 CNN의 검증 정확도(0.87 근처)가 MLP(0.86 근처)보다 조금 높았고, 검증 손실도 CNN이 낮았다(약 0.39 대 0.43). 매개변수가 11분의 1인 CNN이 더 나은 결과를 냈다.
- 두 모델의 곡선 모양은 다르다. MLP는 8에폭에서 검증 손실이 가장 낮았고, 그 뒤 3에폭 동안 나아지지 않아 11에폭에서 멈췄다. 그동안 훈련 손실은 계속 내려갔다. CNN은 15에폭까지 검증 손실이 조금씩 내려갔다.
- **훈련 손실은 내려가는데 검증 손실이 다시 오르기 시작하면 과적합이 시작된 것이고, 그때는 검증 손실이 가장 낮았던 에폭의 모델로 되돌린다**(11장 11-7절). `fit`이 끝에서 `best["state"]`를 다시 넣는 것이 이 일이다. 위 MLP가 돌아간 곳이 8에폭이다.
- **매개변수가 적다고 빠른 것은 아니다.** CNN은 모든 위치에서 커널을 곱하므로 계산량이 많아, 작성 PC의 CPU에서 한 에폭이 MLP보다 약 1.9배 오래 걸렸다.

![MLP와 CNN의 훈련·검증 손실을 에폭별로 비교한 학습 곡선](/figures/ai/ch12_학습곡선비교.svg)

**그림 설명.** 가로축은 에폭(1~15), 세로축은 교차 엔트로피 손실이다. 시드 0의 MLP(파랑)와 CNN(빨강)의 훈련 손실(점선)과 검증 손실(실선)을 그렸다. MLP는 조기 종료로 11에폭에서 끝난다. CNN은 첫 에폭 검증 손실이 더 높게 시작하지만(약 0.64 대 0.54) 4에폭쯤 MLP와 같아지고(약 0.46), 15에폭에 약 0.39까지 내려간다. MLP의 검증 손실은 8에폭에 약 0.43으로 가장 낮고 그 뒤 0.44~0.46을 오르내린다. 그사이 훈련 손실은 0.24까지 내려가 훈련·검증 간격이 벌어진다. CNN은 15에폭에도 훈련 약 0.27, 검증 약 0.39로 간격이 더 작다.

### 시드를 바꿔 반복

10장에서 본 것처럼 신경망은 시드마다 결과가 다르다. 시드 하나의 차이가 시드 사이의 흔들림보다 작으면 "어느 쪽이 낫다"고 말할 수 없다. 시드 1·2로 두 모델을 더 학습한다. 뒤의 증강 비교·이동 실험·최종 모델 선택이 이 세 시드의 결과를 쓴다. 12-13의 실습 노트북은 시간을 줄이려고 시드 하나로 한 번만 돌린다.

```python
for name, make in [("MLP", make_mlp), ("CNN", make_cnn)]:
    for seed in [1, 2]:
        runs[name][seed] = fit(make, ds_tr, seed=seed)

def best_acc(r):
    return r["history"][r["best"] - 1][2]

for name in ["MLP", "CNN"]:
    accs = [best_acc(runs[name][s]) for s in [0, 1, 2]]
    print(f"{name}: 시드 0·1·2 검증 정확도 {[round(a, 3) for a in accs]}, 평균 {np.mean(accs):.3f}, "
          f"가장 좋은 에폭 {[runs[name][s]['best'] for s in [0, 1, 2]]}, "
          f"평균 학습 시간 {np.mean([runs[name][s]['seconds'] for s in [0, 1, 2]]):.0f}초")
```

```sample
MLP: 시드 0·1·2 검증 정확도 [0.86, 0.844, 0.84], 평균 0.848, 가장 좋은 에폭 [8, 6, 5], 평균 학습 시간 14초
CNN: 시드 0·1·2 검증 정확도 [0.871, 0.87, 0.875], 평균 0.872, 가장 좋은 에폭 [15, 13, 15], 평균 학습 시간 36초
```
- 작성 PC에서 시드 셋의 평균은 CNN이 0.87 근처, MLP가 0.85 근처였다. CNN은 세 시드 모두 0.87~0.88 사이였고, MLP는 0.84~0.86 사이에서 흔들렸다. 세 시드 모두 CNN이 앞섰고, 평균 차이(약 0.02)가 MLP의 시드 사이 흔들림(약 0.02)과 비슷하거나 조금 크다. 이 데이터·이 조건에서는 CNN이 조금 낫다고 볼 수 있지만, 차이가 크지는 않다.
- MLP는 5~8에폭에서 가장 좋았고 조기 종료로 멈췄다. CNN은 검증 손실이 가장 낮은 에폭이 13~15로 상한 근처였다. 에폭을 더 주면 나아질 가능성은 있지만 이 결과만으로는 알 수 없다.
- CNN은 매개변수가 11분의 1이지만 학습 시간은 2배 이상 걸렸다. 정확도 말고도 매개변수 수(9,098 대 101,770)와 학습 시간을 함께 보고 고른다.

남은 질문이 있다. 12-2절에서 CNN은 같은 커널을 모든 위치에 쓴다고 했다. 그렇다면 옷을 한두 픽셀 옮긴 사진에서도 CNN이 MLP보다 잘 버틸까? 12-4절의 반례를 보면 꼭 그렇다고 할 수 없다. 다음 절에서 직접 잰다.

::quiz{id="ch12-i10"}

## 12-8. 데이터 증강

### 훈련 데이터에만, 라벨을 바꾸지 않는 변형

**데이터 증강**(data augmentation)은 훈련 이미지를 라벨이 바뀌지 않는 범위에서 조금씩 변형해, 모델이 에폭마다 조금씩 다른 이미지를 보게 하는 방법이다. 데이터를 새로 모으지 않고도 "옷이 약간 옮겨져도 같은 옷"이라는 사실을 학습에 넣을 수 있다. 이 장의 증강은 두 가지다.

- **이동**: 상하·좌우 각각 −2~+2픽셀 중 정수 하나를 같은 확률로 골라 옮긴다. 빈자리는 0(검은 배경)으로 채우고, 매번 적용한다. `RandomCrop(28, padding=2)`가 사방에 0을 2줄씩 붙인 32×32에서 28×28을 무작위 위치로 잘라 내는 방식으로 이 일을 한다.
- **좌우 반전**: 확률 0.5로 좌우를 뒤집는다. 이 데이터의 옷·신발·가방은 좌우를 뒤집어도 같은 범주라고 가정할 수 있다. 다만 성능이 오른다는 보장은 없다.

변환 순서는 uint8 이미지 → 이동 → 좌우 반전 → 0~1 변환 → 표준화다. 이동의 0 채움이 **표준화 전**에 일어나야 빈자리가 원래 배경과 같은 값(표준화하면 약 −0.81)이 된다. 표준화 뒤에 0을 채우면 배경보다 밝은 테두리가 생긴다.

아래에서는 가운데 점 하나만 밝은 이미지를 이동시킨 뒤, 점이 어디로 갔는지 `.nonzero()`로 찾는다. `.nonzero()`는 참(0이 아닌 값)인 원소마다 그 좌표를 한 행으로 담은 2차원 텐서를 돌려준다. 작은 불리언 배열로 먼저 본다.

```python
mask = torch.tensor([[False, False, False],
                     [False, False, True]])
print(mask.nonzero(), mask.nonzero()[0].tolist())
```

```output
tensor([[1, 2]]) [1, 2]
```
참인 원소가 하나뿐이라 결과는 shape `(1, 2)`이고, 첫 행 `[0]`에서 행 번호 1과 열 번호 2를 꺼낸다.

```python
train_tf_aug = v2.Compose([
    v2.ToImage(),
    v2.RandomCrop(28, padding=2),                    # 0을 2줄씩 붙이고 28×28을 무작위로 잘라 냄 = −2~+2픽셀 이동
    v2.RandomHorizontalFlip(p=0.5),                  # 확률 0.5로 좌우 반전
    v2.ToDtype(torch.float32, scale=True),
    v2.Normalize([MEAN], [STD]),
])
ds_tr_aug = ImageDataset(X_tr, y_tr, train_tf_aug)   # 훈련용만 증강, eval_tf와 다른 객체
print(train_tf_aug is eval_tf, ds_va.transform is eval_tf)

dot = torch.zeros(1, 28, 28, dtype=torch.uint8)
dot[0, 14, 14] = 255                                 # 가운데 점 하나
crop = v2.RandomCrop(28, padding=2)
torch.manual_seed(0)
moves = []
for _ in range(5000):
    r_, c_ = (crop(dot)[0] == 255).nonzero()[0].tolist()   # 밝은 점의 (행, 열)
    moves.append((r_ - 14, c_ - 14))
dy, dx = np.array(moves).T
for name, d in [("세로", dy), ("가로", dx)]:
    print(f"{name} 이동별 횟수:", {int(v): int((d == v).sum()) for v in range(-2, 3)})

torch.manual_seed(0)
views = [ds_tr_aug[0] for _ in range(4)]             # 같은 이미지를 네 번 꺼낸다
print("라벨:", [v[1] for v in views], "/ 원본과 같은 이미지:", [torch.equal(v[0], ds_tr[0][0]) for v in views])
```

```output
False True
세로 이동별 횟수: {-2: 998, -1: 1019, 0: 969, 1: 1052, 2: 962}
가로 이동별 횟수: {-2: 977, -1: 1057, 0: 952, 1: 1039, 2: 975}
라벨: [0, 0, 0, 0] / 원본과 같은 이미지: [False, False, False, False]
```
- 훈련용 변환과 검증용 변환은 서로 다른 객체다. 검증·테스트 데이터셋은 증강 없는 `eval_tf`를 쓴다.
- 점의 이동은 −2~+2의 다섯 값이 각각 약 1,000번씩 나왔다. 정수 이동이 같은 확률로 일어난다.
- 꺼낼 때마다 변형을 새로 뽑는다. 이 실행의 네 결과는 모두 원본과 달랐지만, 이동 (0, 0)과 반전 없음이 함께 뽑히면 원본과 같은 결과가 나올 수도 있다. 라벨은 늘 그대로다.

![같은 티셔츠 이미지를 여러 번 증강하면 위치와 좌우 방향이 조금씩 다르지만 라벨은 그대로다](/figures/ai/ch12_증강_전후.svg)

**그림 설명.** 왼쪽은 훈련 이미지 원본 한 장이고, 오른쪽은 같은 이미지를 증강 변환에 여러 번 통과시킨 결과다. 이미지마다 상하·좌우로 최대 2픽셀 옮겨졌고 일부는 좌우가 뒤집혔다. 옮겨진 자리의 빈 가장자리는 검은 배경과 같은 값이다. 각 이미지 아래의 라벨은 모두 원본과 같다.

**라벨을 바꾸는 변형은 쓰지 않는다.** 예를 들어 숫자 6을 180도 회전하면 9로 읽힌다. 숫자 데이터에 큰 회전을 증강으로 쓰면 라벨이 틀린 훈련 데이터를 만드는 셈이다. 옷 데이터의 **상하 반전**은 라벨이 바뀌어서가 아니라, 거꾸로 선 옷 사진이 실제로 들어올 일이 없는 부자연스러운 분포를 만들기 때문에 쓰지 않는다. 증강은 데이터에 없는 정보(예: 특정 색·체형의 옷이 아예 없는 편향)를 만들어 주지도 못한다.

::quiz{id="ch12-i11"}

### 검증에는 증강을 쓰지 않는다

검증 변환에 무작위 증강을 넣으면 어떻게 되는지 본다. 학습이 끝난 같은 CNN을 세 번 평가한다.

```python
bad_va_loader = DataLoader(ImageDataset(X_va, y_va, train_tf_aug), batch_size=256)   # 잘못된 예
cnn0 = runs["CNN"][0]["model"]
print("증강한 검증(3번):", [round(evaluate(cnn0, bad_va_loader)[1], 4) for _ in range(3)])
print("증강 없는 검증(3번):", [round(evaluate(cnn0, va_loader)[1], 4) for _ in range(3)])
```

```sample
증강한 검증(3번): [0.6375, 0.632, 0.633]
증강 없는 검증(3번): [0.8705, 0.8705, 0.8705]
```
작성 PC에서 증강한 검증 데이터로는 평가할 때마다 정확도가 0.63~0.64 사이에서 달랐고, 증강 없는 검증은 세 번 모두 같았다. 증강 없이 학습한 모델이라 옮기고 뒤집은 이미지에서 점수도 크게 떨어졌다.

- 모델은 그대로인데 **평가할 때마다 점수가 다르다.** 검증 점수는 모델끼리, 설정끼리 비교하는 기준인데 그 기준이 흔들리면 비교가 의미를 잃는다. 이것은 05장의 **데이터 누수**(평가 데이터의 정보가 훈련에 새어 드는 것)와는 다른 문제다. 평가가 재현되지 않고 비교 기준이 흔들리는 문제다.
- 증강에서 누수가 생기는 경우는 따로 있다. 원본 이미지와 그 증강본을 미리 만들어 두고 섞은 뒤 훈련·검증으로 나누면, 같은 사진의 변형이 양쪽에 들어간다. 검증 점수가 실제보다 좋게 나온다. 그래서 **먼저 나누고, 증강은 훈련 데이터를 꺼낼 때만** 한다.

::quiz{id="ch12-i12"}

### 증강 유무 비교

증강 없는 CNN과 같은 분할·같은 시드(같은 초기 가중치와 섞는 순서)로, 훈련 데이터셋만 `ds_tr_aug`로 바꿔 새 모델·새 옵티마이저로 학습한다.

```python
runs["CNN+증강"] = {s: fit(make_cnn, ds_tr_aug, seed=s) for s in [0, 1, 2]}
for name in ["MLP", "CNN", "CNN+증강"]:
    accs = [best_acc(runs[name][s]) for s in [0, 1, 2]]
    print(f"{name}: 검증 정확도 {[round(a, 3) for a in accs]}, 평균 {np.mean(accs):.3f}, "
          f"가장 좋은 에폭 {[runs[name][s]['best'] for s in [0, 1, 2]]}, "
          f"평균 학습 시간 {np.mean([runs[name][s]['seconds'] for s in [0, 1, 2]]):.0f}초")
```

```sample
MLP: 검증 정확도 [0.86, 0.844, 0.84], 평균 0.848, 가장 좋은 에폭 [8, 6, 5], 평균 학습 시간 14초
CNN: 검증 정확도 [0.871, 0.87, 0.875], 평균 0.872, 가장 좋은 에폭 [15, 13, 15], 평균 학습 시간 36초
CNN+증강: 검증 정확도 [0.841, 0.844, 0.843], 평균 0.842, 가장 좋은 에폭 [14, 15, 15], 평균 학습 시간 48초
```
- 작성 PC의 원본 검증 데이터에서는 증강한 CNN이 0.84 근처로, 증강 없는 CNN(0.87 근처)보다 세 시드 모두 **낮았다**. 증강이 늘 정확도를 올리지는 않는다.
- 관측: 세 시드 모두 검증 손실이 가장 낮은 에폭이 14~15로 상한 근처였다. 가설: 매 에폭 변형된 이미지를 보므로 같은 15에폭으로는 학습 시간이 부족했을 가능성이 있다. 그러나 원본 정확도가 낮아진 원인은 이 결과만으로 확정할 수 없고, 에폭을 늘린 비교는 이 장에서 하지 않았다.
- 작성 PC에서 학습 시간이 증강 없는 CNN보다 약 1.3배 걸렸다. 이미지마다 변환을 매번 새로 계산하기 때문이다.
- 원본 점수만 보면 증강은 손해다. 그러나 증강의 목적은 "옮겨진 사진"에 버티는 것이었다. 다음에서 그것을 잰다.

### 이동에 얼마나 버티나

검증 2,000장을 옮겨 평가한다. 조건은 원본 1개와 {위, 아래, 왼쪽, 오른쪽} × {1, 2픽셀} 8개, 모두 9개다. 한 번에 한 방향으로만 옮기고, 빈자리는 표준화 **전** uint8 값 0으로 채운다. 먼저 3×3 배열을 오른쪽으로 한 칸 옮겨 본다. 0으로 채운 같은 크기 배열을 만들고, 출력의 1열부터 끝까지(`[:, 1:]`)에 원본의 처음부터 마지막 열 앞까지(`[:, :-1]`)를 써 넣는다. 원본의 마지막 열은 밖으로 밀려나고, 출력의 0열은 0으로 남는다.

```python
small = torch.arange(1, 10, dtype=torch.uint8).reshape(3, 3)
right = torch.zeros_like(small)                      # 같은 shape, 모두 0
right[:, 1:] = small[:, :-1]                         # 출력 1열~끝 ← 원본 0열~끝 앞
print(right.tolist())
```

```output
[[0, 1, 2], [0, 4, 5], [0, 7, 8]]
```
일반 함수는 이것을 위아래·왼오른쪽 어느 방향으로든 옮기도록 넓힌다. 출력에 쓸 범위를 `r0:r1`(행)·`c0:c1`(열)로 정하면, 원본에서 읽을 범위는 그 범위를 옮긴 거리만큼 되돌린 곳이다. 검증 이미지는 `(2000, 28, 28)`처럼 앞에 축이 더 있으므로 `...`을 쓴다. `...`은 "앞쪽 축은 모두 그대로"라는 뜻이라, `x[..., r0:r1, c0:c1]`은 축이 몇 개든 마지막 두 축(높이·너비)만 자른다.

```python
def shift(images, dy, dx):
    """uint8 이미지 (..., H, W)를 아래로 dy, 오른쪽으로 dx만큼 옮기고 빈자리는 0."""
    out = torch.zeros_like(images)
    H, W = images.shape[-2:]
    r0, r1 = max(dy, 0), H + min(dy, 0)              # 출력에 쓸 행 범위
    c0, c1 = max(dx, 0), W + min(dx, 0)              # 출력에 쓸 열 범위
    out[..., r0:r1, c0:c1] = images[..., r0 - dy:r1 - dy, c0 - dx:c1 - dx]   # 원본에서 읽을 범위
    return out

print(shift(small, 0, 1).tolist(), shift(small, -1, 0).tolist())
```

```output
[[0, 1, 2], [0, 4, 5], [0, 7, 8]] [[4, 5, 6], [7, 8, 9], [0, 0, 0]]
```
오른쪽으로 1칸 옮기면 왼쪽 열이 0이 되고, 위로 1칸(`dy=-1`) 옮기면 아래 행이 0이 된다.

```python
CONDS = [("원본", 0, 0), ("위 1", -1, 0), ("위 2", -2, 0), ("아래 1", 1, 0), ("아래 2", 2, 0),
         ("왼 1", 0, -1), ("왼 2", 0, -2), ("오른 1", 0, 1), ("오른 2", 0, 2)]
shift_loaders = [DataLoader(ImageDataset(shift(X_va, dy, dx), y_va, eval_tf), batch_size=256)
                 for _, dy, dx in CONDS]

def shift_accs(model):
    return [evaluate(model, loader)[1] for loader in shift_loaders]

print(" " * 9 + " ".join(f"{c[0]:>6s}" for c in CONDS) + "   평균   최악")
summary = {}
for name in ["MLP", "CNN", "CNN+증강"]:
    rows = np.array([shift_accs(runs[name][s]["model"]) for s in [0, 1, 2]])   # (시드 3, 조건 9)
    summary[name] = rows
    acc = rows[0]                                                             # 시드 0
    print(f"{name:8s} " + " ".join(f"{a:6.3f}" for a in acc) + f" {acc.mean():6.3f} {acc.min():6.3f}")
print("시드 0·1·2 평균:")
for name, rows in summary.items():
    print(f"{name:8s} 원본 {rows[:, 0].mean():.3f}, 9조건 평균 {rows.mean(axis=1).mean():.3f}, "
          f"최악 {rows.min(axis=1).mean():.3f}, 원본 대비 최악 하락 {(rows[:, 0] - rows.min(axis=1)).mean():.3f}")
```

```sample
             원본    위 1    위 2   아래 1   아래 2    왼 1    왼 2   오른 1   오른 2   평균   최악
MLP       0.860  0.768  0.669  0.801  0.726  0.793  0.597  0.772  0.532  0.724  0.532
CNN       0.871  0.843  0.776  0.842  0.774  0.831  0.730  0.839  0.710  0.802  0.710
CNN+증강    0.841  0.835  0.815  0.835  0.824  0.842  0.829  0.834  0.820  0.830  0.815
시드 0·1·2 평균:
MLP      원본 0.848, 9조건 평균 0.723, 최악 0.553, 원본 대비 최악 하락 0.295
CNN      원본 0.872, 9조건 평균 0.805, 최악 0.718, 원본 대비 최악 하락 0.154
CNN+증강   원본 0.842, 9조건 평균 0.832, 최악 0.813, 원본 대비 최악 하락 0.030
```
- 작성 PC에서 **MLP는 이동에 가장 약했다.** 원본 0.85 근처에서 2픽셀 이동 조건의 최악값이 시드 평균 0.55 근처로 떨어졌다(최악 하락 약 0.30).
- **증강 없는 CNN도 이동에 강하지 않았다.** 시드 0에서 1픽셀 이동은 0.83~0.84, 2픽셀 이동은 0.71~0.78이었다(시드 평균 최악 하락 약 0.15). MLP보다는 덜 떨어졌지만, 같은 커널을 위치마다 쓴다고 해서 예측이 이동에 그대로 유지되지는 않았다. 12-4절의 반례처럼 풀링은 이런 민감도를 만들 수 있는 요인이고, 풀링·스트라이드가 있는 CNN의 이런 성질은 연구로도 보고되어 있다(Zhang, 2019). 이 모델에서는 가장자리 처리와, 펼친 위치마다 다른 가중치를 쓰는 마지막 `Linear`도 영향을 줄 수 있다. 각 요인이 얼마나 기여했는지는 따로 재지 않았다.
- **증강한 CNN은 원본 정확도가 가장 낮았지만 9조건 평균과 최악값은 가장 높았다.** 원본 대비 최악 하락이 약 0.03이다. 훈련에서 −2~+2픽셀 이동을 보았으므로 같은 범위의 이동에 강해졌다.
- 이 실험의 이동 범위(2픽셀)는 훈련 증강 범위와 같아서 증강한 모델에 유리한 조건이다. 어느 모델을 고를지는 쓰임새가 정한다. 사진이 늘 가운데 맞춰 들어온다면 원본 점수가, 위치가 흔들린다면 이동 조건의 점수가 기준이다.

![이동 픽셀 수가 커질수록 MLP의 정확도가 가장 크게 떨어지고, 증강한 CNN이 가장 적게 떨어진다](/figures/ai/ch12_이동민감도.svg)

**그림 설명.** 가로축은 이동 픽셀 수(0, 1, 2), 세로축은 검증 정확도(시드 0, 같은 픽셀 수의 네 방향 평균)다. MLP(파랑)는 약 0.86에서 1픽셀 약 0.78, 2픽셀 약 0.63으로 가장 크게 내려간다. CNN(빨강)은 약 0.87에서 약 0.84, 약 0.75로, 증강한 CNN(초록)은 약 0.84에서 약 0.84, 약 0.82로 내려간다. 2픽셀 이동에서는 증강한 CNN이 가장 높다. 관측한 결과를 그대로 그렸다.

## 12-9. 오답 읽기

### 10×10 혼동행렬

시드 셋의 평균 검증 정확도로 최종 모델 종류를 고르고(시드 하나로 고르면 12-7절처럼 흔들림에 좌우된다), 그 종류의 시드 0 모델의 검증 예측으로 05장의 혼동행렬을 10범주로 넓힌다. 행이 정답, 열이 예측이다(sklearn 규칙). **행 i·열 j 칸은 정답이 i인데 j로 예측한 표본 수다.** 대각선이 맞힌 수이고, 대각선 밖의 큰 칸이 자주 헷갈리는 곳이다. 이 장은 **i→j 오답과 j→i 오답을 합친 수가 가장 큰 두 범주**를 "가장 헷갈리는 쌍"으로 정한다. 한쪽 방향만 보면 두 범주가 서로 섞이는 정도를 절반만 보게 된다.

::quiz{id="ch12-i13"}

```python
from sklearn.metrics import confusion_matrix

def predict(model, loader):
    model.eval()
    preds = []
    with torch.no_grad():
        for xb, _ in loader:
            preds.append(model(xb).argmax(dim=1).numpy())
    return np.concatenate(preds)                     # 배치별 예측을 이어 붙인다

mean_acc = {name: np.mean([best_acc(runs[name][s]) for s in [0, 1, 2]]) for name in runs}
final_name = max(mean_acc, key=mean_acc.get)                               # 시드 평균 검증 정확도로 고른다
final = runs[final_name][0]["model"]
pred_va = predict(final, va_loader)
cm = confusion_matrix(y_va.numpy(), pred_va, labels=list(range(10)))
print("최종 모델:", final_name)
print(cm)
off = cm + cm.T                                      # i→j와 j→i 오답을 합친다
np.fill_diagonal(off, 0)
i, j = np.unravel_index(off.argmax(), off.shape)
print(f"가장 헷갈리는 쌍: {KO[i]}·{KO[j]} ({cm[i, j]} + {cm[j, i]}장)")
print("범주별 재현율:", {KO[k]: round(float(cm[k, k] / cm[k].sum()), 2) for k in range(10)})
```

```sample
최종 모델: CNN
[[160   0   2  19   0   0  16   0   3   0]
 [  0 192   1   3   3   0   1   0   0   0]
 [  7   0 155   3  22   0  12   0   1   0]
 [  7   2   1 182   3   0   5   0   0   0]
 [  0   0  13   7 166   0  14   0   0   0]
 [  0   0   0   1   0 191   0   6   0   2]
 [ 28   0  13   8  25   0 124   0   2   0]
 [  0   0   0   0   0   5   0 190   0   5]
 [  0   1   0   2   3   4   1   2 187   0]
 [  0   0   0   0   0   1   0   5   0 194]]
가장 헷갈리는 쌍: 티셔츠/상의·셔츠 (16 + 28장)
범주별 재현율: {'티셔츠/상의': 0.8, '바지': 0.96, '풀오버': 0.78, '드레스': 0.91, '코트': 0.83, '샌들': 0.95, '셔츠': 0.62, '운동화': 0.95, '가방': 0.94, '앵클부츠': 0.97}
```
- 최종 모델은 시드 평균 검증 정확도가 가장 높았던 증강 없는 CNN(시드 0)이다.
- 작성 PC에서 가장 헷갈리는 쌍은 티셔츠/상의와 셔츠였다(정답 셔츠를 티셔츠/상의로 약 30장, 반대로 약 15장). 정답 셔츠를 코트로, 정답 풀오버를 코트로 예측한 칸도 컸다. 모두 윗옷끼리다. 28×28 흑백에서는 깃·단추·소매 같은 차이가 몇 픽셀에 불과하다.
- 범주별 재현율(05장, 행 합 대비 대각선)은 바지·드레스·샌들·운동화·가방·앵클부츠가 0.9 이상이고, 셔츠가 0.6 근처로 가장 낮았다.
- 정확도 하나(0.87)로는 이 차이가 보이지 않는다. 헷갈리는 쌍을 찾으면 그 범주의 틀린 이미지(`X_va`에서 정답·예측으로 골라낸 것)를 직접 보고, 사람에게도 어려운 사진인지, 라벨이 틀린 것은 아닌지부터 확인한다.

![10×10 혼동행렬에서 셔츠와 티셔츠/상의, 셔츠·풀오버와 코트 칸이 대각선 밖에서 크다](/figures/ai/ch12_혼동행렬.svg)

**그림 설명.** 세로축은 정답 범주, 가로축은 예측 범주(0 티셔츠/상의 ~ 9 앵클부츠)이고, 칸의 숫자는 검증 이미지 수(범주마다 200장)다. 대각선 칸은 124~194로 진하다. 대각선 밖에서 큰 칸은 셔츠→티셔츠/상의 28, 셔츠→코트 25, 풀오버→코트 22, 티셔츠/상의→드레스 19, 티셔츠/상의→셔츠 16이다. 작은 오답 수도 보이도록 색의 진하기를 조정했으므로, 실제 수는 색이 아니라 칸의 숫자로 비교한다. 가장 헷갈리는 쌍(티셔츠/상의·셔츠)의 두 칸을 굵은 테두리로 표시했다.

### 최종 테스트 한 번

모델 선택이 끝났으므로 테스트 10,000장으로 한 번만 평가해 보고한다. 이 숫자를 보고 모델을 다시 고르면 테스트 데이터가 검증 데이터로 바뀌어 버린다(05장).

```python
te_loss, te_acc = evaluate(final, te_loader)
print(f"{final_name} 테스트: 손실 {te_loss:.3f}, 정확도 {te_acc:.3f}")
```

```sample
CNN 테스트: 손실 0.363, 정확도 0.878
```
작성 PC에서 테스트 정확도는 0.88 근처로 검증 정확도(0.87 근처)와 비슷했다. 검증 데이터로 고른 모델이 처음 보는 10,000장에서도 비슷하게 동작한다는 확인이다.

### 저장과 재로딩

11장 11-8절처럼 `state_dict`를 저장한다. 표준화 통계와 범주 이름, 구조 설명도 함께 넣는다. 다시 쓸 때 같은 전처리와 같은 범주 번호가 필요하기 때문이다.

```python
import tempfile

makers = {"MLP": make_mlp, "CNN": make_cnn, "CNN+증강": make_cnn}
path = os.path.join(tempfile.mkdtemp(), "fashion_cnn.pt")
torch.save({"model": final.state_dict(), "mean": MEAN, "std": STD,
            "classes": train_full.classes, "layers": [str(layer) for layer in final]}, path)

ck = torch.load(path, weights_only=True)
restored = makers[final_name]()                      # 같은 구조의 새 모델
restored.load_state_dict(ck["model"])
print(sorted(ck), ck["mean"] == MEAN)
print(np.array_equal(predict(restored, va_loader), pred_va))
```

```output
['classes', 'layers', 'mean', 'model', 'std'] True
True
```
같은 구조에 가중치를 넣자 검증 예측 2,000개가 모두 같았다.

### 더 읽기(선택): `BatchNorm2d`와 드롭아웃

11장 11-9절의 배치 정규화와 드롭아웃을 CNN에도 넣을 수 있다. `nn.BatchNorm2d(C)`는 `BatchNorm1d`가 특성마다 하던 일을 **채널마다** 한다. 배치·높이·너비에 걸친 그 채널의 평균·표준편차로 표준화하고, 채널마다 $\gamma$·$\beta$를 학습한다. 보통 합성곱 층 바로 뒤, ReLU 앞에 둔다. 드롭아웃은 마지막 `Linear` 앞에 두는 경우가 많다. 둘 다 훈련과 평가에서 동작이 다르므로 `model.train()`·`model.eval()`을 지금처럼 꼭 부른다. 이 장의 작은 CNN과 15에폭 학습에서는 효과를 따로 재지 않았다.

```python
bn = nn.BatchNorm2d(8)
print(sum(p.numel() for p in bn.parameters()), tuple(bn.running_mean.shape), tuple(bn(torch.randn(4, 8, 28, 28)).shape))
```

```output
16 (8,) (4, 8, 28, 28)
```
채널 8개마다 $\gamma$·$\beta$가 하나씩이라 학습 매개변수는 16개이고, 누적 평균도 채널마다 하나다. 출력 shape은 입력과 같다.

## 12-10. 언제 CNN을 쓰나

| 상황 | CNN | 다른 선택 |
|---|---|---|
| 사진·스캔처럼 격자 모양 입력, 이웃 픽셀이 함께 뜻을 만든다 | 기본 선택. 합성곱 + 풀링을 쌓고 마지막에 `Linear` | 펴서 MLP에 넣는 것은 기준선으로 |
| 표 데이터, 특성마다 뜻이 있다 | 맞지 않는다. 열의 순서에 "이웃"이라는 뜻이 없다 | 트리 앙상블(07·09장) |
| 이미지가 적고 위치·방향이 조금씩 다르다 | 훈련 데이터에만 라벨을 보존하는 증강 | 데이터 더 모으기 |
| 이미지가 크고(예: 224×224 컬러) 데이터가 적다 | 처음부터 학습하기보다 큰 데이터로 미리 학습한 CNN을 가져와 쓰는 것을 검토한다 | 원리는 작은 CNN으로 직접 해 보는 사전학습·전이학습 (→15장) |

이 장의 CNN은 작고 15에폭만 학습했다. 성능이 목표가 아니라 합성곱이 어떻게 계산되고 학습 루프에 어떻게 들어가는지를 보는 것이 목표였다.

## 12-11. 수학 상자: 합성곱 식, 출력 크기, 매개변수 수

**합성곱 식.** 입력 $x$(채널 $C_{\text{in}}$개), 출력 채널 $o$의 커널 $w_o$(shape $C_{\text{in}} \times k \times k$)와 절편 $b_o$, 스트라이드 $s$일 때, 출력 채널 $o$의 $(i, j)$ 칸은 다음과 같다.

$$
y_{o,i,j} = b_o + \sum_{c=0}^{C_{\text{in}}-1} \sum_{u=0}^{k-1} \sum_{v=0}^{k-1} w_{o,c,u,v} \, x_{c,\, s i + u,\, s j + v}
$$

$u$·$v$에 대한 합이 ①의 "겹친 9칸의 곱의 합"이고, $c$에 대한 합이 ⑤의 "채널마다 구해 더하기"다. $x$는 패딩을 붙인 뒤의 입력이고 번호는 0부터 센다. 커널을 뒤집지 않으므로 수학의 정의로는 상호상관이다(12-3절 수학 상자).

**출력 크기 식 유도.** 패딩을 붙이면 입력 길이는 $n + 2p$다. 창의 왼쪽 끝은 $0, s, 2s, \dots$에 놓이고, 창 끝 $ts + k - 1$이 마지막 칸 번호 $n + 2p - 1$을 넘지 않아야 한다. 즉 $ts \le n + 2p - k$이고 이를 만족하는 정수 $t \ge 0$의 개수가 출력 크기다.

$$
n_{\text{out}} = \left\lfloor \frac{n + 2p - k}{s} \right\rfloor + 1
$$

$s = 1$, $p = (k - 1)/2$이면 $n_{\text{out}} = n$이다. 같은 식이 최대 풀링에도 그대로 쓰인다. `MaxPool2d(2)`는 $k = s = 2$, $p = 0$이라 $\lfloor (28 - 2)/2 \rfloor + 1 = 14$다.

**매개변수 수.** 합성곱 층은 $C_{\text{out}} \cdot C_{\text{in}} \cdot k^2 + C_{\text{out}}$개다(절편이 있을 때). 입력의 높이·너비가 식에 없다. 같은 입력·출력 크기를 갖는 완전 연결 층(`Linear`, 입력 $C_{\text{in}} H W$, 출력 $C_{\text{out}} H W$)은 절편까지 $C_{\text{in}} H W \cdot C_{\text{out}} H W + C_{\text{out}} H W$개가 필요하다. 이 장의 첫 층이라면 $784 \times 6272 + 6272 = 4{,}923{,}520$개(약 492만 개)로, 합성곱 층의 80개와 비교가 되지 않는다.

## 12-12. 선택 기준표에 추가

| 상황 | 고를 것 | 이유 | 장 |
|---|---|---|---|
| 입력이 이미지(격자)다 | 합성곱 층 + 풀링 + 마지막 `Linear`(CNN). 픽셀을 펴서 MLP에 넣는 것은 기준선으로만 | 같은 필터를 위치마다 써서 매개변수가 적고 이웃 관계를 구조로 쓴다. 이동 안정성은 보장이 아니므로 증강·검증으로 확인한다 | 12 |
| 다중 분류 손실을 고른다 | 마지막 층은 점수 `(B, K)`, 손실은 `CrossEntropyLoss`(정답 `int64` `(B,)`) | 소프트맥스를 손실 안에서 안정하게 계산한다 | 12 |
| 이미지 데이터가 적다 | 훈련 데이터에만 라벨을 보존하는 증강, 검증·테스트는 전처리만 | 훈련 변형을 늘리되 평가 기준을 흔들지 않는다 | 12 |

### 누적 복습 3 · 숫자에서 이미지까지

1. 28×28 흑백 사진에 한 변이 3인 정사각형 필터 8개를 적용한다. 패딩 없이 한 칸씩 움직이면 출력의 높이와 너비, 채널 수는 얼마인가? 필터마다 절편 하나를 포함한 학습값도 세자.
2. 같은 필터가 여러 위치에서 쓰인다. 한 위치에서 구한 기울기만으로 필터를 갱신해도 될까?
3. 훈련 정확도가 오르는데 검증 정확도가 떨어진다. 모델을 더 깊게 만들기 전에 무엇을 확인할까?

**풀이와 대조하기**

1. 시작 위치는 각 방향으로 28 − 3 + 1 = 26개다. 출력은 26×26에 8채널이고 학습값은 (3×3×1 + 1)×8 = 80개다.
2. 한 가중치가 손실에 영향을 준 모든 경로의 기울기를 더한다. 10장에서 입력 하나가 여러 뉴런으로 갈라졌던 계산과 같은 원리다.
3. 훈련과 검증의 입력 범위, 검증에 무작위 증강이 섞였는지, 평가 모드를 확인한다. 조건이 맞으면 과적합을 의심해 검증 손실이 낮았던 시점과 비교한다.

## 12-13. 실습과 문제

[실습/문제/ch12_CNN과_이미지.ipynb](/notebooks/ai/문제/ch12_CNN과_이미지.ipynb)를 `.venv` 커널로 열고 위에서부터 푼다. 12-6절의 명령으로 Fashion-MNIST를 먼저 내려받아 둔다. 다 푼 뒤 [해설 노트북](/notebooks/ai/해설/ch12_CNN과_이미지.ipynb)과 비교한다. 실습은 원고와 같은 데이터로 시드 하나만 학습하고, 시드 3개 반복은 선택 셀로 둔다. 점검 셀은 정확도의 승패가 아니라 shape, 손실이 유한한지, 저장 후 다시 불러와 같은 예측을 내는지를 확인한다.

| 번호 | 유형 | 내용 |
|---|---|---|
| 1 | 코드 | 합성곱 한 칸 계산 구현 |
| 2 | 코드 | 두 채널 합산 구현 |
| 3 | 코드 | 출력 크기·매개변수 수 계산 |
| 4 | 코드 | 풀링·shape 추적 |
| 5 | 코드 | 다중 분류 손실과 `argmax` 평가 |
| 6 | 코드 | CNN 조립과 shape 확인 |
| 7 | 코드 | 학습과 평가(배치 평가 규칙) |
| 8 | 코드 | MLP와의 비교(시드 1개) |
| 9 | 코드 | 증강 비교(훈련만 증강) |
| 10 | 사례 | 혼동행렬 읽기·선택 기준 사례 |

## 12-14. 공식 문서와 참고 자료

- `nn.Conv2d`(출력 크기 식, 가중치 shape, `padding="same"`): <https://docs.pytorch.org/docs/stable/generated/torch.nn.Conv2d.html>
- `torch.nn.functional.conv2d`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.conv2d.html>
- `nn.MaxPool2d`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.MaxPool2d.html>
- `nn.Flatten`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.modules.flatten.Flatten.html>
- `nn.CrossEntropyLoss`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html>
- `nn.BatchNorm2d`: <https://docs.pytorch.org/docs/stable/generated/torch.nn.BatchNorm2d.html>
- `torchvision.datasets.FashionMNIST`: <https://docs.pytorch.org/vision/stable/generated/torchvision.datasets.FashionMNIST.html>
- torchvision 변환(`transforms.v2`): <https://docs.pytorch.org/vision/stable/transforms.html>
- `v2.RandomCrop`: <https://docs.pytorch.org/vision/stable/generated/torchvision.transforms.v2.RandomCrop.html>
- `v2.Normalize`: <https://docs.pytorch.org/vision/stable/generated/torchvision.transforms.v2.Normalize.html>
- 재현성(난수 고정, PyTorch 노트): <https://docs.pytorch.org/docs/stable/notes/randomness.html>
- `sklearn.metrics.confusion_matrix`: <https://scikit-learn.org/stable/modules/generated/sklearn.metrics.confusion_matrix.html>
- Fashion-MNIST 저장소(데이터 설명·라이선스): <https://github.com/zalandoresearch/fashion-mnist>
- 풀링·스트라이드가 있는 CNN의 이동 민감도(Zhang, 2019, Making Convolutional Networks Shift-Invariant Again): <https://proceedings.mlr.press/v97/zhang19a.html>
