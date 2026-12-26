---
title: 모델 경량화와 LoRA
description: 모델 메모리를 매개변수 × 바이트로 계산하고, float16·bfloat16과 직접 구현한 int8·int4 양자화로 메모리·퍼플렉시티·CPU 속도를 재며, 실제 가중치의 저랭크 근사 오차를 본 뒤, LoRA를 직접 구현하고 peft로 Qwen에 걸어 답 형식을 학습하고 대조군과 분포 밖 평가로 결과를 읽는다.
chapter: 18
order: 18
minutes:
  read: 120
  practice: 80
resources: [qwen2.5-0.5b-instruct]
objectives:
  - text: "모델 메모리를 매개변수 수 × 바이트로 계산한다"
    check: quiz
  - text: "float16·bfloat16의 범위와 정밀도를 보고 메모리·퍼플렉시티·속도를 잰다"
    check: quiz
  - text: "양자화를 직접 구현하고 스케일 방식을 비교한다"
    check: quiz
  - text: "저랭크 근사를 실제 가중치에 적용하고 LoRA와 구분한다"
    check: quiz
  - text: "LoRA를 직접 구현하고 peft로 확인한다"
    check: quiz
  - text: "답 형식을 LoRA로 학습하고 대조군·분포 밖 평가로 읽는다"
    check: quiz
  - text: "선택 기준표에 줄을 더한다"
    check: quiz
  - text: "실습 노트북 18을 끝낸다"
    check: notebook
prerequisites: [0, 4, 8, 10, 11, 14, 15, 16, 17]
---

16장의 Qwen2.5-0.5B-Instruct는 float32로 약 2GB였고, 17장에서 임베딩 모델과 함께 올리면 프로세스가 약 2.9GB를 썼다. 17장의 RAG 답은 근거 번호를 빠뜨리거나, 자료에 없는 질문에 "자료에 없음"이라고 말하지 못하기도 했다. 이 장은 두 문제를 다른 방법으로 다룬다. **메모리를 줄이는 방법**은 숫자 하나를 더 적은 바이트로 저장하는 것이다. float16·bfloat16으로 바꾸고, 정수 8비트·4비트로 **양자화**하는 코드를 직접 짜서 메모리·퍼플렉시티·속도가 어떻게 바뀌는지 잰다. **모델의 행동(답 형식)을 바꾸는 방법**은 학습이다. 다만 5억 개를 모두 학습하는 대신, 원래 가중치를 얼리고 작은 행렬 두 개만 덧붙여 학습하는 **LoRA**를 쓴다. 그 전에 실제 가중치 행렬을 SVD로 근사해 "가중치가 저랭크인가"를 확인하고, LoRA가 무엇을 저랭크로 두는지 구분한다. 마지막으로 LoRA로 답 형식을 학습한 결과를 프롬프트만 바꾼 대조군, 데이터를 다양화한 대조군, 처음 보는 질문 종류의 평가 세트와 함께 읽는다. 학습과 같은 질문 종류에서는 거의 완벽해졌지만, 새 질문 종류에서는 무너진 결과도 그대로 보여 준다. 이 장의 핵심 그림은 18-6절의 "LoRA 구조"다. 얼린 가중치 `W` 옆에 작은 경로 `B·A`를 하나 더 두는 것이 LoRA의 전부다.

## 18-1. 이 장의 목표와 완료 기준

| 목표 | 완료 기준 |
|---|---|
| 모델 메모리를 매개변수 수 × 바이트로 계산한다 | Qwen의 494,032,768개로 float32·16비트·int8·int4 메모리를 계산해 `state_dict` 크기와 맞추고, 학습 때 기울기와 Adam 상태가 더해지면 약 4배가 되는 것과 LoRA가 줄이는 것이 무엇인지 말하며, 7B 모델의 FP16·INT4 메모리를 어림한다 |
| float16·bfloat16의 범위와 정밀도를 보고 메모리·퍼플렉시티·속도를 잰다 | `torch.finfo`로 두 형식의 범위·`eps`를 읽고 오버플로·언더플로를 직접 일으키며, 모델을 두 형식으로 불러와 메모리가 절반이 되는 것과 퍼플렉시티·CPU 순전파 시간을 잰다 |
| 양자화를 직접 구현하고 스케일 방식을 비교한다 | 대칭 absmax 양자화·역양자화를 구현해 왕복 오차가 스케일/2 이하임을 확인하고, 이상치가 스케일을 망치는 것을 보며, 텐서 스케일·행별 스케일 × int8·int4를 모델 퍼플렉시티로 비교하고, 실제 int8 저장으로 `state_dict`가 줄고 속도는 어떻게 되는지 잰다. 그룹 스케일·영점의 오차를 numpy로 비교하고 GPTQ·AWQ·NF4·GGUF를 구분한다 |
| 저랭크 근사를 실제 가중치에 적용하고 LoRA와 구분한다 | 랭크와 곱의 shape을 손으로 계산하고, `torch.linalg.svd`로 Qwen 행렬 9개의 r별 근사 오차를 읽어 "대체로 저랭크가 아니다"를 확인하며, LoRA는 가중치가 아니라 변화량을 저랭크로 둔다는 것을 설명한다 |
| LoRA를 직접 구현하고 peft로 확인한다 | `B = 0`으로 시작하는 LoRA Linear를 직접 만들어 시작 출력이 같고 기울기가 어디로 가는지 확인하고, peft로 같은 설정을 Qwen에 걸어 학습 가능 수 540,672를 맞추며, 어댑터만 저장하고 다시 불러온다 |
| 답 형식을 LoRA로 학습하고 대조군·분포 밖 평가로 읽는다 | 가상 지명 자료 40개로 LoRA를 학습해 프롬프트 대조군·양자화 모델·다양화 데이터·에폭 감소와 함께 평가 세트 6개로 비교하고, 같은 질문 종류와 새 질문 종류의 결과를 나눠 관측 범위 안에서 해석한다 |
| 선택 기준표에 줄을 더한다 | 메모리를 줄이는 방법과 답 형식을 바꾸는 방법, 지식을 붙이는 방법(17장)을 고르는 기준을 쓰고, 미세조정과 RAG를 데이터 양·갱신 주기·출처·비용·평가로 나눠 고른다 |
| 실습 노트북 18을 끝낸다 | [실습/문제/ch18_모델_경량화와_LoRA.ipynb](/notebooks/ai/문제/ch18_모델_경량화와_LoRA.ipynb)의 점검 셀이 모두 "통과"를 출력한다(shape·dtype·학습 가능 수·동결·시작 출력 일치·재로딩 일치·양자화 오차 상한만 보고, 점수는 보지 않는다) |

예상 시간: 원고 2시간, 실습 1시간 20분. 이 장은 16장에서 캐시에 받은 Qwen2.5-0.5B-Instruct만 쓰고 새로 내려받는 것은 없다. 다만 16장에는 없던 패키지 **peft**(0.20.0, `requirements.txt`에 들어 있다)를 18-7절에서 처음 쓴다. 이 장은 조건마다 모델을 **새로 불러오고 앞 모델을 지운다**. 한 번에 모델은 하나만 메모리에 있다. 실행하는 동안 프로세스 메모리가 5.5GB 안팎까지 올라가므로 다른 큰 프로그램을 닫고 실행한다. 원고를 실행한 PC(CPU 4스레드, 이하 "실행 PC")에서 장 전체 코드를 처음부터 끝까지 두 번 실행해 각각 약 2시간 15분과 2시간 10분이 걸렸다(다른 큰 프로그램이 함께 돈 실행이라, LoRA 학습 셀이 단독 실행 때보다 1.5~2배 느렸다). 대부분이 18-7·18-8절의 LoRA 학습 7번과 생성 평가다. 단독 실행이면 한 셀이 5분을 넘지 않도록 셀을 나눴다(이 실행에서는 다른 프로그램 탓에 학습 셀 하나가 7~8분 걸리기도 했다).

**GPU로 돌리려면(선택).** PC가 느리면 Google Colab의 GPU 런타임을 쓸 수 있다. 새 노트북에서 메뉴 **Runtime > Change runtime type**을 열고 Hardware accelerator를 GPU로 고른다(한국어 화면이면 같은 자리의 "런타임" 메뉴다). Colab에는 16장의 캐시가 없으므로, 첫 셀에서 `requirements.txt`의 버전(transformers·peft)을 설치하고, 모델을 한 번 내려받는 동안은 `HF_HUB_OFFLINE=1` 줄을 빼야 한다. `load()`가 돌려준 모델에 `.to("cuda")`를 붙이고, 토큰 텐서도 `.to(model.device)`로 같은 장치에 올린다. 이렇게 하면 LoRA 학습과 생성 평가가 크게 빨라질 것으로 예상하지만, 이 장은 GPU에서 재지 않았다. 퍼플렉시티 끝자리, 생성 문장, 시간은 실행 PC와 다를 수 있다. 무료 런타임은 GPU 사용량이 제한되고, 쉬고 있으면 끊기며, 끊기면 파일이 사라진다. 학습한 어댑터(18-7절)는 Google Drive에 저장해 둔다. 18-3·18-4절의 CPU 속도 비교는 GPU에서는 뜻이 달라지므로 실행 PC의 값으로 읽는다.

**출력 상자 읽는 법.** "출력"은 어느 PC에서나 같아야 하는 값(매개변수 수, 바이트 계산, shape, 학습 가능 수, 손으로 만든 작은 예)이다. "작성 PC 모델 결과"는 모델이 계산한 퍼플렉시티·오차·생성 문장·평가 점수·학습 손실로, 같은 버전이라도 PC에 따라 끝자리가 달라지고 그리디 생성은 다른 문장이 나올 수 있다. "실행마다 다름"은 시간과 메모리다. **특정 점수와 생성 문장은 이 장의 완료 기준이 아니다.**

## 18-2. 메모리는 매개변수 × 바이트

**첫 회에는 저장 비용, 둘째 회에는 학습 비용을 본다.** 18-2~4절에서는 같은 수의 가중치를 더 적은 비트로 표현할 때 줄어드는 용량과 생기는 오차를 짝지어 본다. 18-5~9절에서는 기존 가중치와 학습할 변화량을 따로 그린다. LoRA를 적용하면 학습할 값은 줄지만 기본 모델을 불러오는 메모리는 필요하다. 첫 독해에서는 이 차이와 대조군의 역할을 설명하는 데 집중하고, 특잇값 분해의 세부 계산과 18-10절의 기울기 유도는 두 번째 읽기에서 검산한다.

### 다시 짚기: 매개변수와 자료형(00장·16장)

00장에서 배열의 메모리는 **원소 수 × 원소 하나의 바이트 수**라고 했고, 매개변수 5억 개를 float32(4바이트)로 올리면 약 2GB라고 어림했다. 16장에서는 Qwen2.5-0.5B-Instruct의 매개변수가 494,032,768개, float32로 1.98GB였고, 프로세스 전체는 2.4GB 안팎이었다. 17장에서 두 모델을 함께 올렸을 때의 약 2.9GB도 같은 곱셈으로 대부분 설명된다. 17장의 e5 모델은 매개변수가 117,653,760개라 float32로 117,653,760 × 4바이트 ≈ 0.47GB이고, Qwen의 1.98GB와 더하면 약 2.45GB다. 나머지 0.4~0.5GB는 16장에서 본 것과 같은 파이썬·PyTorch·토크나이저와 계산 중간값 몫으로 보인다(따로 나눠 재지는 않았다). 이 장의 모든 방법은 이 곱셈의 두 인수 중 하나를 바꾼다. **원소 하나의 바이트 수**를 줄이는 것이 낮은 정밀도(18-3절)와 양자화(18-4절)이고, **학습하는 매개변수의 수**를 줄이는 것이 LoRA(18-6절)다.

이 장은 같은 모델을 여러 형태로 바꿔 가며 재므로, 모델을 불러오는 함수 `load`를 하나 두고 조건마다 새로 불러온다. 앞 모델은 `del`로 이름을 지우고 `gc.collect()`로 정리한 뒤 다음 모델을 불러온다. 두 모델을 함께 메모리에 두지 않기 위해서다. 16장처럼 캐시만 쓰고(`HF_HUB_OFFLINE=1`), 시간을 비교할 수 있게 CPU 스레드를 4개로 고정한다.

```python
import gc
import math
import os
import random
import re
import tempfile
import time
from collections import Counter

import psutil
import torch
from torch import nn

os.environ["HF_HUB_OFFLINE"] = "1"                   # 캐시만 쓴다(transformers를 불러오기 전에)
from transformers import AutoModelForCausalLM, AutoTokenizer

torch.set_num_threads(4)                             # 이 장의 시간은 CPU 스레드 4개 기준
name = "Qwen/Qwen2.5-0.5B-Instruct"
tok = AutoTokenizer.from_pretrained(name)

def load(dtype=torch.float32):
    """Qwen을 캐시에서 새로 불러와 평가 모드로 돌려준다."""
    return AutoModelForCausalLM.from_pretrained(name, dtype=dtype).eval()

def memory_gb():
    """(지금 프로세스 메모리, 프로세스가 시작된 뒤 가장 컸던 값) GB. 최댓값은 윈도에서만 따로 잰다."""
    info = psutil.Process().memory_info()
    return info.rss / 1e9, getattr(info, "peak_wset", info.rss) / 1e9

model = load()
n_params = sum(p.numel() for p in model.parameters())
emb = model.get_input_embeddings().weight
print(f"매개변수 {n_params:,}개, 임베딩 표 {tuple(emb.shape)} = {emb.numel():,}개({emb.numel() / n_params:.1%})")
for dtype, nbytes in [("float32", 4), ("float16·bfloat16", 2), ("int8", 1), ("int4", 0.5)]:
    print(f"{dtype:>16}: {n_params * nbytes / 1e9:.2f}GB")
```

```output
매개변수 494,032,768개, 임베딩 표 (151936, 896) = 136,134,656개(27.6%)
         float32: 1.98GB
float16·bfloat16: 0.99GB
            int8: 0.49GB
            int4: 0.25GB
```

- 매개변수 494,032,768개를 float32로 저장하면 1.98GB, 16비트(float16·bfloat16)면 절반인 0.99GB, 정수 8비트(int8)면 다시 절반인 0.49GB, 4비트(int4)면 0.25GB다.
- 그중 27.6%가 입력 임베딩 표 `(151936, 896)` 하나다. 16장에서 본 대로 이 표는 마지막 출력 층과 **같은 텐서**다. 그래서 임베딩 표를 바꾸면 출력 층도 함께 바뀐다(18-4절).

![float32·16비트·int8·int4별 매개변수 메모리 막대. 막대마다 임베딩 표 부분과 나머지 부분을 나누어 칠했다](/figures/ai/ch18_정밀도별_메모리.svg)

**그림 설명.** 가로 막대 네 개가 위에서부터 float32(4바이트), float16·bfloat16(2바이트), int8(1바이트), int4(0.5바이트)로 저장한 매개변수 메모리다. 막대 끝의 값은 1,976MB, 988MB, 494MB, 247MB다. 막대마다 왼쪽 노란 부분이 임베딩 표(= 출력 층, 전체의 27.6%), 오른쪽 파란 부분이 24개 층 등 나머지다. 빨간 점선은 18-4절에서 실제로 int8로 저장한 모델의 크기(약 904MB)로, 임베딩 표를 float32로 남겼기 때문에 int8 막대보다 오른쪽에 있다. MB는 10⁶바이트다.

계산이 실제와 맞는지 `state_dict`로 확인한다. `state_dict`에는 입력 임베딩(`model.embed_tokens.weight`)과 출력 층(`lm_head.weight`)이 이름 두 개로 들어 있지만 같은 텐서를 가리키므로, 텐서의 메모리 주소(`data_ptr()`)로 겹치는 것을 한 번만 센다. `element_size()`는 원소 하나의 바이트 수다.

```python
def state_mb(m):
    """state_dict 텐서의 바이트 합(MB). 같은 텐서를 공유하는 이름(입력 임베딩 = 출력 층)은 한 번만 센다."""
    sizes = {t.data_ptr(): t.numel() * t.element_size() for t in m.state_dict().values()}
    return sum(sizes.values()) / 1e6

print(f"state_dict {state_mb(model):.1f}MB, 이름 {len(model.state_dict())}개, 자료형 {emb.dtype}")
```

```output
state_dict 1976.1MB, 이름 291개, 자료형 torch.float32
```

1,976.1MB는 494,032,768 × 4바이트와 같다. 매개변수 말고 다른 버퍼는 `state_dict`에 없다. 프로세스 전체 메모리는 16장처럼 이보다 크다.

```python
rss, peak = memory_gb()
print(f"프로세스 메모리 {rss:.2f}GB")
```

```sample
프로세스 메모리 2.42GB
```

### 학습할 때는 무엇이 더 드나

추론은 가중치만 있으면 된다. 학습은 다르다. 11장의 학습 루프를 떠올리면, 학습 대상 매개변수마다 **기울기**(`.grad`, 매개변수와 같은 크기)가 생기고, Adam은 매개변수마다 **기울기의 이동 평균 m과 제곱의 이동 평균 v** 두 개를 따로 저장한다(11장 11-6절). float32라면 학습 대상 매개변수 하나에 가중치 4 + 기울기 4 + Adam 상태 8 = 16바이트, 곧 가중치의 약 4배다. 여기에 순전파 중간값(**활성값**)이 더해진다. 활성값은 역전파 때 다시 쓰려고 남겨 두는 값으로, 입력 길이와 배치 크기에 따라 달라져 아래 계산에서는 뺐다.

15장에서는 특징 추출기를 동결하고 머리만 학습해 학습 대상을 2,818개에서 1,570개로 줄였다. 같은 생각을 Qwen에 적용하면 어떻게 될까. 18-6·18-7절에서 쓸 LoRA 설정의 학습 대상 540,672개를 미리 넣어 비교한다.

```python
def train_gb(n_total, n_trainable, nbytes=4):
    """가중치 전부 + 학습 대상의 기울기(1배)와 Adam 상태(이동 평균 2개, 2배). 활성값은 뺀 값."""
    return (n_total * nbytes + n_trainable * nbytes * 3) / 1e9

n_lora = 540_672                                     # q·v에 r = 8 LoRA를 붙일 때의 학습 대상 수(18-6·18-7절)
print(f"추론(가중치만)      {train_gb(n_params, 0):.2f}GB")
print(f"전체 미세조정       {train_gb(n_params, n_params):.2f}GB")
print(f"LoRA(학습 {n_lora:,}개) {train_gb(n_params, n_lora):.2f}GB, 그중 기울기·Adam 상태 {n_lora * 4 * 3 / 1e6:.1f}MB")
```

```output
추론(가중치만)      1.98GB
전체 미세조정       7.90GB
LoRA(학습 540,672개) 1.98GB, 그중 기울기·Adam 상태 6.5MB
```

- 5억 개를 모두 학습하면(전체 미세조정) 활성값을 빼고도 7.90GB다. 이 장을 실행한 16GB PC에서는 활성값과 운영체제까지 더하면 빠듯하다.
- LoRA는 학습 대상이 54만 개뿐이라 기울기·Adam 상태가 6.5MB로 줄고, 합계는 추론과 거의 같은 1.98GB다.
- 하지만 **원래 가중치 1.98GB는 그대로 메모리에 있고**, 순전파는 매 스텝 모든 층을 지난다. 역전파도 마찬가지다. 15장 15-10절에서 본 것처럼 동결한 층은 자기 매개변수의 기울기를 만들지 않을 뿐이고, 그보다 앞층에 학습 대상이 있으면 기울기는 동결한 층을 **거쳐** 앞층까지 흘러야 한다. LoRA는 모든 층에 작은 행렬을 붙이므로 역전파가 모델 전체를 지나고, 활성값도 그만큼 필요하다. LoRA가 줄이는 것은 **학습 대상의 기울기와 옵티마이저 상태**이지 계산 전체가 아니다. 18-7절에서 실제 학습의 메모리와 시간을 잰다.

::quiz{id="ch18-i01"}

### 큰 모델로 넓히면: 어림 계산

면접이나 실무에서는 "7B 모델을 이 GPU에 올릴 수 있나"를 먼저 묻는다. 7B는 매개변수 70억 개라는 뜻이다. 같은 곱셈을 그대로 쓰면 된다. 마지막 칸의 4.5비트는 4비트 정수에 묶음마다 붙는 스케일 몫을 더한 값이다(18-4절의 그룹 스케일). QLoRA 줄의 LoRA 4,000만 개는 7B 모델(Llama 2 7B 모양)의 모든 선형 층에 r = 16을 붙였을 때의 학습 대상 수다.

```python
def gb(n_params, bits):
    """매개변수 n_params개를 하나당 bits비트로 저장할 때의 크기(GB = 10⁹바이트)."""
    return n_params * bits / 8 / 1e9

formats = [("FP16", 16), ("INT8", 8), ("INT4", 4), ("INT4+그룹 스케일", 4.5)]
for label, n in [("7B", 7e9), ("70B", 70e9)]:
    print(f"{label:>3}: " + ", ".join(f"{f} {gb(n, b):.1f}GB" for f, b in formats))
print(f"7B 전체 미세조정(가중치·기울기·Adam 상태 16바이트/개): {gb(7e9, 16 * 8):.0f}GB")
print(f"7B QLoRA(4비트 기본 모델 + LoRA 4,000만 개 학습): {gb(7e9, 4.5) + gb(40e6, 16 * 8):.1f}GB")
```

```output
 7B: FP16 14.0GB, INT8 7.0GB, INT4 3.5GB, INT4+그룹 스케일 3.9GB
70B: FP16 140.0GB, INT8 70.0GB, INT4 35.0GB, INT4+그룹 스케일 39.4GB
7B 전체 미세조정(가중치·기울기·Adam 상태 16바이트/개): 112GB
7B QLoRA(4비트 기본 모델 + LoRA 4,000만 개 학습): 4.6GB
```

- 어림 규칙은 **"B 단위 매개변수 수 × 2 = FP16 GB"**다. 7B는 FP16으로 약 14GB, INT4로 약 3.5~4GB다.
- 전체 미세조정은 매개변수 하나에 약 16바이트가 들어 7B가 112GB다. 4비트로 얼린 기본 모델에 LoRA만 학습하는 **QLoRA**(18-9절)는 같은 모델을 4.6GB 안팎에서 학습한다.
- 이 값은 가중치와 학습 상태만이다. 실제로는 활성값, 생성할 때의 KV 캐시(32장), 라이브러리 몫이 더해진다. 그래서 GPU 메모리에 1~2할 이상 여유를 두고 고른다.

::quiz{id="ch18-i11"}

## 18-3. float16과 bfloat16

### 비트를 어디에 쓰나

float32는 숫자 하나를 32비트로 나타낸다. 부호 1비트, 크기의 자릿수를 정하는 **지수** 8비트, 유효숫자를 정하는 **가수** 23비트다. 16비트로 줄이는 방법은 두 가지가 널리 쓰인다.

- **float16**(half precision, 반정밀도): 지수 5비트, 가수 10비트. 유효숫자는 비교적 많이 남기지만 지수가 짧아 나타낼 수 있는 범위가 좁다.
- **bfloat16**(brain floating point): 지수 8비트(float32와 같다), 가수 7비트. 범위는 float32와 같지만 유효숫자가 적다. 구글이 기계 학습용으로 만든 형식이다.

`torch.finfo`로 세 형식의 범위를 본다. `max`는 나타낼 수 있는 가장 큰 수, `tiny`는 정밀도를 잃지 않고 나타내는 가장 작은 양수(가장 작은 정규수), `eps`는 1과 그다음으로 나타낼 수 있는 수의 차이다. `eps`가 클수록 1 근처의 작은 차이를 구분하지 못한다. 이 "작은 차이를 얼마나 구분하나"를 **수치 정밀도**(numerical precision, 11장 11-10절)라 하고, 이 장에서는 줄여서 정밀도라고도 부른다(05장의 분류 지표 정밀도와는 다른 뜻이다).

```python
for dt in (torch.float32, torch.float16, torch.bfloat16):
    fi = torch.finfo(dt)
    print(f"{str(dt):15} {fi.bits}비트  최댓값 {fi.max:.4g}  가장 작은 정규수 {fi.tiny:.4g}  eps {fi.eps:.4g}")
```

```output
torch.float32   32비트  최댓값 3.403e+38  가장 작은 정규수 1.175e-38  eps 1.192e-07
torch.float16   16비트  최댓값 6.55e+04  가장 작은 정규수 6.104e-05  eps 0.0009766
torch.bfloat16  16비트  최댓값 3.39e+38  가장 작은 정규수 1.175e-38  eps 0.007812
```

float16의 최댓값은 65,504뿐이고, bfloat16의 최댓값과 가장 작은 정규수는 float32와 거의 같다. 대신 `eps`는 bfloat16(0.0078)이 float16(0.00098)보다 8배 크다. 실제 값으로 확인한다. 70000(float16 범위 밖), 1e-8(아주 작은 값), 1.001(1에 가까운 값), 0.1(이진수로 정확히 나타낼 수 없는 값)을 두 형식으로 바꿨다가 float32로 되돌려 출력한다.

```python
x = torch.tensor([70000.0, 1e-8, 1.001, 0.1])
print("float32 ", x.tolist())
for dt in (torch.float16, torch.bfloat16):
    print(f"{str(dt).removeprefix('torch.'):8}", x.to(dt).float().tolist())
```

```output
float32  [70000.0, 9.99999993922529e-09, 1.0010000467300415, 0.10000000149011612]
float16  [inf, 0.0, 1.0009765625, 0.0999755859375]
bfloat16 [70144.0, 1.0011717677116394e-08, 1.0, 0.10009765625]
```

- float16에서 70000은 `inf`가 되었다. 나타낼 수 있는 범위를 넘는 것이 **오버플로**(overflow)다. 1e-8은 0이 되었다. 너무 작아 0으로 사라지는 것이 **언더플로**(underflow)다. 11장 11-10절에서 float32의 $e^{89}$가 넘치고 $\sigma(-200)$이 0이 된 것과 같은 일이 16비트에서는 훨씬 작은 범위에서 일어난다.
- bfloat16은 70000을 70144로, 1e-8을 1.0012e-08로 담았다. 범위는 넉넉하지만 값이 조금씩 어긋난다. 1.001은 1.0이 되어 0.001의 차이가 사라졌다. float16은 1.00098로 그 차이를 대략 지켰다.
- float32에서도 0.1은 0.10000000149…다. 어느 형식이든 정해진 비트로 가장 가까운 수를 고를 뿐이고, 비트가 적을수록 그 간격이 넓다.

신경망은 값이 아주 크거나 작아지는 곳(소프트맥스 전의 점수, 작은 기울기)이 있어서, 범위가 좁은 float16은 학습 중 오버플로·언더플로를 일으키기 쉽다. bfloat16이 학습용으로 쓰이는 이유가 범위다. 추론에서 가중치를 담는 용도로는 둘 다 쓰인다.

### 모델을 16비트로 불러오면

모델 전체를 두 형식으로 불러와 메모리·퍼플렉시티·속도를 잰다. 16장의 `from_pretrained(…, dtype=…)`에 형식만 바꿔 준다. 퍼플렉시티는 16장 16-9절의 정의 그대로, 짧은 한국어 문장 다섯 개를 하나씩 넣어 첫 토큰을 뺀 모든 토큰의 평균 음의 로그확률에 지수를 씌운다. 같은 모델을 다른 형식으로 바꿨을 뿐이므로 토크나이저가 같고, 그래서 값을 비교할 수 있다(16장). 시간은 다섯 문장을 한 번 계산하는 데 걸린 시간을 세 번 재서 가장 짧은 것을 쓴다.

```python
PPL_TEXTS = ["세종대왕은 1443년에 훈민정음을 창제했다.",
             "오늘은 날씨가 맑아서 공원에 산책을 다녀왔다.",
             "서울은 대한민국의 수도이며 인구가 가장 많은 도시이다.",
             "물은 섭씨 100도에서 끓고 0도에서 언다.",
             "도서관에서 빌린 책을 다음 주까지 반납해야 한다."]

def perplexity(m):
    """다섯 문장을 하나씩 넣어, 예측한 토큰 전체의 평균 음의 로그확률에 지수를 씌운다(16장)."""
    nll, n = 0.0, 0
    for text in PPL_TEXTS:
        ids = tok(text, return_tensors="pt").input_ids
        with torch.no_grad():
            loss = m(ids, labels=ids).loss.float().item()
        nll += loss * (ids.shape[1] - 1)             # 첫 토큰은 채점하지 않는다
        n += ids.shape[1] - 1
    return math.exp(nll / n)

def seconds(f, repeat=3):
    """f()를 repeat번 실행해 가장 짧은 시간(초)."""
    best = float("inf")
    for _ in range(repeat):
        t0 = time.perf_counter()
        f()
        best = min(best, time.perf_counter() - t0)
    return best

ppl, mb, sec = {}, {}, {}
ppl["float32"], mb["float32"] = perplexity(model), state_mb(model)
sec["float32"] = seconds(lambda: perplexity(model))
del model, emb
gc.collect()
for dt in (torch.float16, torch.bfloat16):
    m = load(dt)                                     # 매번 새로 불러온다(모델은 한 번에 하나)
    key = str(dt).removeprefix("torch.")
    ppl[key], mb[key] = perplexity(m), state_mb(m)
    sec[key] = seconds(lambda: perplexity(m))
    del m
    gc.collect()
for k in ppl:
    print(f"{k:9} {mb[k]:7.1f}MB  퍼플렉시티 {ppl[k]:.3f}")
```

```text
float32    1976.1MB  퍼플렉시티 18.916
float16     988.1MB  퍼플렉시티 18.876
bfloat16    988.1MB  퍼플렉시티 18.857
```

```python
print({k: round(v, 2) for k, v in sec.items()},
      f"float16 {sec['float16'] / sec['float32']:.1f}배, bfloat16 {sec['bfloat16'] / sec['float32']:.1f}배")
```

```sample
{'float32': 2.69, 'float16': 6.12, 'bfloat16': 7.52} float16 2.3배, bfloat16 2.8배
```

- 메모리는 예상대로 절반이 되었다(1,976.1MB → 988.1MB).
- 퍼플렉시티는 float32 18.916, float16 18.876, bfloat16 18.857이었다. 16비트 쪽이 조금 **낮은** 것은 좋아졌다는 뜻이 아니다. 문장이 다섯 개(예측 수십 개)뿐이라 이 정도 차이는 반올림이 바뀐 탓의 잡음으로 읽는다. 이 다섯 문장에서는 16비트로 바꿔도 퍼플렉시티가 크게 나빠지지 않았다는 것까지만 말할 수 있다.
- **속도는 오히려 느려졌다.** 실행 PC의 CPU에서 float16·bfloat16 모두 float32의 2.3~3.3배 시간이 걸렸다(이 장의 코드를 세 번 실행한 범위, `review/ai/design/ch18_runs/timings.txt`. 실행마다 다르다). 이 CPU와 PyTorch의 CPU 계산은 16비트 행렬 곱을 float32만큼 빠르게 하지 못하는 것으로 보인다(이유를 따로 재지는 않았다). 16비트 계산을 빠르게 하는 전용 회로가 있는 GPU 같은 하드웨어에서는 반대로 빨라질 수 있지만, 이 장에서는 재지 않았다.

**메모리를 줄이는 것과 빠르게 하는 것은 다른 이야기다.** 자료형을 줄이면 메모리는 확실히 준다. 속도는 하드웨어와 그 자료형의 계산을 지원하는 구현에 달려 있다.

::quiz{id="ch18-i02"}

## 18-4. 양자화를 손으로

### 스케일·반올림·역양자화

16비트보다 더 줄이려면 실수를 **정수**로 바꾼다. 실수 하나를 정수 8비트(−128~127)에 담는 방법을 생각해 보자. 실수 값들의 범위를 정수 칸에 맞춰 늘이거나 줄이는 배율을 하나 정하고, 실수를 그 배율로 나눈 뒤 가장 가까운 정수로 반올림해 저장한다. 계산할 때는 정수에 배율을 다시 곱해 실수로 되돌린다. 이렇게 실수를 정해진 개수의 칸(정수) 중 하나로 바꾸는 것을 **양자화**(quantization), 정수에 배율을 곱해 실수로 되돌리는 것을 **역양자화**(dequantization), 그 배율을 **양자화 스케일**(quantization scale), 줄여서 스케일이라 한다.

이 장은 가장 단순한 **대칭 absmax** 방식을 쓴다. 절댓값의 최댓값(absmax)이 정수의 끝 칸 `qmax`(int8은 127, int4는 7)에 오도록 스케일을 정한다.

$$
s = \frac{\max_i |x_i|}{q_{\max}}, \qquad q_i = \mathrm{round}\!\left(\frac{x_i}{s}\right), \qquad \hat{x}_i = s\, q_i
$$

양수와 음수를 같은 칸 수로 다루고(−127~127), 0은 정확히 정수 0이 된다. 다섯 값으로 해 본다.

```python
def quantize(x, bits=8, per_row=False):
    """대칭 absmax 양자화. (정수 텐서, 스케일). per_row면 행(마지막 축)마다 스케일 하나."""
    qmax = 2 ** (bits - 1) - 1                       # int8은 127, int4는 7
    amax = x.abs().amax(dim=-1, keepdim=True) if per_row else x.abs().max()
    s = amax / qmax                                  # 스케일: 정수 1칸이 나타내는 실수 크기
    s = torch.where(amax == 0, torch.ones_like(s), s)  # 모두 0이면 스케일 1로 0 나눗셈을 피한다
    q = (x / s).round().clamp(-qmax, qmax)
    return q.to(torch.int8), s                       # int4도 담는 그릇은 int8(값은 -7~7)

def dequantize(q, s):
    return q.float() * s

x = torch.tensor([0.12, -0.37, 0.05, 0.81, -0.64])
q, s = quantize(x)
x_hat = dequantize(q, s)
print("정수", q.tolist(), " 스케일", round(s.item(), 6))
print("되돌린 값", [round(v, 4) for v in x_hat.tolist()])
print(f"최대 오차 {(x - x_hat).abs().max().item():.6f} ≤ 스케일/2 {s.item() / 2:.6f}")
```

```output
정수 [19, -58, 8, 127, -100]  스케일 0.006378
되돌린 값 [0.1212, -0.3699, 0.051, 0.81, -0.6378]
최대 오차 0.002205 ≤ 스케일/2 0.003189
```

- 절댓값이 가장 큰 0.81이 정확히 127이 되었고, 스케일은 0.81 / 127 ≈ 0.006378이다. 정수 한 칸이 0.0064만큼의 실수를 나타낸다.
- 되돌린 값은 원래 값과 조금씩 다르다. 반올림은 가장 가까운 칸으로 보내므로 한 값의 오차는 **칸 반 개**, 곧 스케일/2를 넘지 않는다. absmax는 가장 큰 값이 끝 칸에 오게 정했으므로 칸 밖으로 잘리는 값(클램프)이 없다.
- 0.81 하나만 정확하고 −0.64는 −0.6378이 되었다. 오차는 값마다 다르지만 상한은 같다.

### 이상치 하나가 스케일을 망친다

스케일은 **가장 큰 값 하나**가 정한다. 다른 값보다 훨씬 큰 값(이상치)이 하나 끼면 어떻게 될까.

```python
x_out = torch.cat([x, torch.tensor([20.0])])        # 큰 값(이상치) 하나를 더한다
q2, s2 = quantize(x_out)
print("스케일", round(s.item(), 6), "→", round(s2.item(), 6))
print("원래 다섯 값의 정수", q2[:5].tolist())
print(f"원래 다섯 값의 최대 오차 {(x - dequantize(q2, s2)[:5]).abs().max().item():.4f}")
```

```output
스케일 0.006378 → 0.15748
원래 다섯 값의 정수 [1, -2, 0, 5, -4]
원래 다섯 값의 최대 오차 0.0550
```

이상치 20.0 때문에 스케일이 약 25배(0.0064 → 0.157)로 커졌다. 원래 다섯 값은 −4~5의 몇 칸에 몰렸고, 0.05는 0이 되었다. 최대 오차는 0.0022에서 0.055로 커졌다. 칸 255개 가운데 원래 값들이 쓰는 칸은 열 개뿐이고 나머지는 이상치 하나를 위해 비어 있다.

![원래 값과 되돌린 값을 정수 칸 위에 표시한 두 줄 그림. 위는 이상치가 없어 값마다 가까운 칸으로 가고, 아래는 이상치 하나 때문에 칸이 넓어져 작은 값이 모두 0 칸으로 간다](/figures/ai/ch18_양자화_격자.svg)

**그림 설명.** 두 줄 모두 세로선이 정수 칸이고, 보기 쉽게 int4의 15칸(−7~7)으로 그렸다(int8은 255칸이라 선이 너무 촘촘하다). 동그라미가 원래 값, 네모가 되돌린 값이고 화살표가 반올림 방향이다. 위 줄은 앞 예의 다섯 값(0.12, −0.37, 0.05, 0.81, −0.64)이고 스케일이 0.81 / 7이라 칸이 값의 범위를 고르게 덮는다. 아래 줄은 이상치 20.0(빨강)을 더한 것으로 스케일이 20 / 7로 커져, 원래 다섯 값(파랑)이 모두 0 칸으로 간다.

### 텐서 하나에 스케일 하나, 행마다 스케일 하나

이 문제를 줄이는 방법은 스케일을 더 잘게 나눠 쓰는 것이다. 행렬 전체(텐서 하나)에 스케일 하나를 쓰는 대신 **행마다** 스케일을 하나씩 두면, 큰 값이 있는 행만 칸이 넓어지고 다른 행은 자기 범위에 맞는 촘촘한 칸을 쓴다. 스케일을 행 수만큼 더 저장해야 하지만 행렬 원소 수에 비하면 아주 적다. Qwen 0번 층의 `q_proj` 가중치 `(896, 896)`로 비교한다. `quantize`의 `per_row=True`는 마지막 축의 최댓값을 행마다 구한다(`keepdim=True`라 스케일 shape이 `(896, 1)`이고, 나눌 때 브로드캐스팅된다).

```python
model = load()
W = model.model.layers[0].self_attn.q_proj.weight.detach()
row_max = W.abs().amax(dim=1)
print(tuple(W.shape), f"행별 최댓값: 가장 작은 행 {row_max.min():.3f}, 중앙값 {row_max.median():.3f}, 가장 큰 행 {row_max.max():.3f}")
for bits in (8, 4):
    for per_row in (False, True):
        q, s = quantize(W, bits, per_row)
        W_hat = dequantize(q, s)
        rel = ((W - W_hat).norm() / W.norm()).item()
        within = bool(((W - W_hat).abs() <= s / 2 + 1e-6).all())
        print(f"int{bits} {'행별' if per_row else '텐서'}: 스케일 {s.numel()}개, 상대 오차 {rel:.3f}, 오차 ≤ 스케일/2: {within}")
```

```text
(896, 896) 행별 최댓값: 가장 작은 행 0.021, 중앙값 0.201, 가장 큰 행 1.227
int8 텐서: 스케일 1개, 상대 오차 0.042, 오차 ≤ 스케일/2: True
int8 행별: 스케일 896개, 상대 오차 0.010, 오차 ≤ 스케일/2: True
int4 텐서: 스케일 1개, 상대 오차 0.586, 오차 ≤ 스케일/2: True
int4 행별: 스케일 896개, 상대 오차 0.187, 오차 ≤ 스케일/2: True
```

- 행마다 최댓값이 0.021~1.227로 60배쯤 차이 난다. 텐서 스케일 하나는 가장 큰 행(1.227)에 맞춰지므로, 최댓값이 작은 행은 칸을 몇 개밖에 쓰지 못한다.
- 상대 오차 `‖W − Ŵ‖ / ‖W‖`가 int8에서 텐서 0.042, 행별 0.010으로 약 4분의 1이 되었다. int4는 텐서 0.586, 행별 0.187이다. 칸이 15개뿐인 int4는 행별로 나눠도 오차가 크다.
- 모든 경우에 원소 하나의 오차는 그 원소가 쓴 스케일의 절반 이하였다.

### 모델 전체에 걸면: 가짜 양자화로 퍼플렉시티 비교

한 행렬의 오차가 모델의 출력에 얼마나 영향을 주는지는 모델 전체로 재야 한다. 24개 층마다 `Linear` 7개(어텐션의 `q_proj`·`k_proj`·`v_proj`·`o_proj`, MLP의 `gate_proj`·`up_proj`·`down_proj`), 모두 168개의 가중치를 양자화했다가 바로 되돌린 값으로 바꾼다. 저장은 여전히 float32이고 값만 양자화 오차를 갖게 된다. 이렇게 양자화의 **오차만** 흉내 내는 것을 **가짜 양자화**(fake quantization)라 한다. 메모리는 줄지 않지만 정확도 영향을 쉽게 잴 수 있다. 조건마다 모델을 새로 불러와 제자리에서(`copy_`) 바꾼다. 복사본을 만들지 않으므로 모델은 한 번에 하나만 있다. 임베딩 표(= 출력 층)도 양자화하는 줄을 하나 넣었다.

```python
LINEARS = ("self_attn.q_proj", "self_attn.k_proj", "self_attn.v_proj", "self_attn.o_proj",
           "mlp.gate_proj", "mlp.up_proj", "mlp.down_proj")

def layer_linears(m):
    """24개 층마다 Linear 7개."""
    for layer in m.model.layers:
        for path in LINEARS:
            yield layer.get_submodule(path)

def fake_quantize(m, bits, per_row, embedding=False):
    """Linear 가중치를 양자화했다 되돌린 값으로 제자리에서 바꾼다(가짜 양자화). 평균 상대 오차를 돌려준다."""
    errs = []
    with torch.no_grad():
        for lin in layer_linears(m):
            W_hat = dequantize(*quantize(lin.weight, bits, per_row))
            errs.append(((lin.weight - W_hat).norm() / lin.weight.norm()).item())
            lin.weight.copy_(W_hat)
        if embedding:                                # 임베딩 표 = 출력 층(공유)이라 둘이 함께 바뀐다
            E = m.get_input_embeddings().weight
            E.copy_(dequantize(*quantize(E, bits, per_row)))
    return sum(errs) / len(errs)

print(sum(1 for _ in layer_linears(model)), "개 Linear")
del model, W
gc.collect()
quant_rows = [("int8 텐서", 8, False, False), ("int8 행별", 8, True, False), ("int8 행별 + 임베딩", 8, True, True),
              ("int4 텐서", 4, False, False), ("int4 행별", 4, True, False)]
print(f"{'float32(기준)':16} 퍼플렉시티 {ppl['float32']:,.3f}")
for label, bits, per_row, embedding in quant_rows:
    model = load()
    err = fake_quantize(model, bits, per_row, embedding)
    ppl[label] = perplexity(model)
    print(f"{label:16} 퍼플렉시티 {ppl[label]:,.3f}  평균 상대 오차 {err:.3f}")
    del model
    gc.collect()
```

```text
168 개 Linear
float32(기준)      퍼플렉시티 18.916
int8 텐서          퍼플렉시티 25.855  평균 상대 오차 0.040
int8 행별          퍼플렉시티 19.557  평균 상대 오차 0.010
int8 행별 + 임베딩    퍼플렉시티 19.583  평균 상대 오차 0.010
int4 텐서          퍼플렉시티 25,973,888.962  평균 상대 오차 0.603
int4 행별          퍼플렉시티 76.626  평균 상대 오차 0.179
```

- **행별 int8**은 퍼플렉시티가 18.916에서 19.557로 약 3% 올랐다. 168개 행렬의 평균 상대 오차는 0.010이다.
- **텐서 스케일 int8**은 25.855로 약 37% 올랐다. 같은 8비트인데 스케일을 어떻게 잡느냐가 결과를 갈랐다.
- **int4 텐서 스케일**은 퍼플렉시티가 약 2,600만으로 모델이 무너졌다. 균등 분포의 퍼플렉시티(어휘 수 151,936, 16장)보다도 훨씬 크다. 아무것도 모르는 것보다 나쁘게, 틀린 토큰에 확신을 갖는 상태다. 행별 int4는 76.6으로 무너지지는 않았지만 기준의 4배다.
- 임베딩 표까지 행별 int8로 바꾸자 19.583으로, 바꾸지 않은 19.557과 거의 같았다. 임베딩 표는 출력 층과 공유라 둘이 함께 바뀌었다.
- 퍼플렉시티는 다섯 문장으로 잰 것이라 작은 차이는 잡음이다. 18.9와 19.6, 25.9, 2,600만처럼 **크기의 순서**만 읽는다.

### 실제로 int8로 저장하기

가짜 양자화는 메모리를 줄이지 않는다. 실제로 줄이려면 정수 텐서와 스케일만 저장하고, 계산할 때 되돌려야 한다. `nn.Linear`를 대신할 작은 모듈을 만든다. `register_buffer`는 학습하지 않는 텐서를 모듈에 등록해 `state_dict`에 함께 들어가게 한다. 층을 하나씩 바꿔 끼우면 그 층의 float32 가중치는 더 이상 가리키는 이름이 없어 메모리에서 사라진다.

```python
class Int8Linear(nn.Module):
    """int8 가중치와 행별 float32 스케일만 저장하고, 순전파 때마다 float로 되돌려 곱한다."""
    def __init__(self, lin):
        super().__init__()
        q, s = quantize(lin.weight.detach(), 8, per_row=True)
        self.register_buffer("q", q)                 # (out, in) int8
        self.register_buffer("s", s)                 # (out, 1) float32
        self.bias = lin.bias

    def forward(self, x):
        return nn.functional.linear(x, dequantize(self.q, self.s), self.bias)

def to_int8(m):
    """24개 층의 Linear를 하나씩 Int8Linear로 바꾼다. 바꾼 층의 float32 가중치는 바로 버려진다."""
    for layer in m.model.layers:
        for path in LINEARS:
            parent, child = path.split(".")
            mod = getattr(layer, parent)
            setattr(mod, child, Int8Linear(getattr(mod, child)))
    return m

model = to_int8(load())
lin = model.model.layers[0].self_attn.q_proj
print(type(lin).__name__, lin.q.dtype, tuple(lin.q.shape), lin.s.dtype, tuple(lin.s.shape))
print(f"state_dict {state_mb(model):.1f}MB (float32 {mb['float32']:.1f}MB의 {state_mb(model) / mb['float32']:.0%})")
emb_n = model.get_input_embeddings().weight.numel()
print(f"임베딩 표 float32 {emb_n * 4 / 1e6:.1f}MB → int8 + 행별 스케일이면 {(emb_n + 151936 * 4) / 1e6:.1f}MB")
```

```output
Int8Linear torch.int8 (896, 896) torch.float32 (896, 1)
state_dict 903.9MB (float32 1976.1MB의 46%)
임베딩 표 float32 544.5MB → int8 + 행별 스케일이면 136.7MB
```

- `state_dict`가 1,976.1MB에서 903.9MB로, 원래의 46%가 되었다. 24개 층의 가중치가 4바이트에서 1바이트가 되고 행마다 4바이트 스케일이 붙었다.
- int8 막대(494MB)까지 내려가지 않은 것은 **임베딩 표 544.5MB를 float32로 남겼기 때문**이다. 이 표도 int8 + 행별 스케일로 저장하면 136.7MB가 된다. 다만 출력 층이 같은 텐서를 쓰므로 출력 층에도 `Int8Linear` 같은 처리가 필요하고, 이 장의 구현은 거기까지 하지 않았다.

```python
ppl["int8 저장"] = perplexity(model)
print(f"int8 저장 퍼플렉시티 {ppl['int8 저장']:.3f}, 가짜 양자화(int8 행별)와 같은가: {ppl['int8 저장'] == ppl['int8 행별']}")
```

```text
int8 저장 퍼플렉시티 19.557, 가짜 양자화(int8 행별)와 같은가: True
```

계산하는 값이 가짜 양자화와 똑같으므로 퍼플렉시티도 같다. 가짜 양자화로 잰 정확도 영향이 실제 저장에도 그대로 적용된다는 것을 확인했다. 속도는 어떨까.

```python
sec["int8 저장"] = seconds(lambda: perplexity(model))
print(f"float32 {sec['float32']:.2f}초, int8 저장 {sec['int8 저장']:.2f}초 ({sec['int8 저장'] / sec['float32']:.1f}배)")
del model, lin
gc.collect()
```

```sample
float32 2.69초, int8 저장 5.40초 (2.0배)
```

int8 저장 모델은 실행 PC에서 float32보다 2.0~2.4배 느렸다(세 번 실행한 범위). `Int8Linear`는 순전파 때마다 정수 가중치를 float32로 되돌려 곱한다. 정수끼리 곱하는 계산(정수 커널)을 쓰지 않으므로, 되돌리는 일만큼 시간이 더 든다. 실제 양자화 라이브러리는 정수 행렬 곱을 직접 하는 전용 커널을 써서 속도도 얻으려 한다. 이 장은 그런 라이브러리(`bitsandbytes`, PyTorch의 `torchao`, llama.cpp의 GGUF 형식 등)를 이 절 끝의 표로 소개만 하고 쓰지 않는다. 그 커널로 이 CPU에서 실제로 빨라지는지도 재지 않았다.

PyTorch에는 `torch.ao.quantization.quantize_dynamic`이라는 동적 양자화 함수도 있다. 이 장이 이 함수 대신 직접 구현한 이유는 세 가지다. ① PyTorch 2.11에서 이 모듈을 쓰면 사용 중단 경고(torchao로 옮기라는 안내)가 나온다(실행 PC에서 작은 층으로 확인했다). ② 이 장의 설계 단계에서 다른 PC로 Qwen의 모든 `Linear`에 걸어 보았더니 퍼플렉시티가 크게 무너졌다(원인은 조사하지 않았다). ③ 스케일을 직접 보는 것이 이 장의 목적이다.

이 절의 int8 모델이 퍼플렉시티만이 아니라 실제 과제(답 형식)에서는 어떤지는 18-8절 표의 한 줄로 잰다.

### 행보다 더 잘게: 그룹 스케일과 영점

행별 int4도 상대 오차가 0.187이었다. 실무의 4비트 형식은 두 가지를 더한다. 하나는 **그룹 스케일**(group-wise scale)이다. 한 행을 32개·128개처럼 작은 묶음(그룹)으로 나눠 묶음마다 스케일을 둔다. 이상치가 있어도 그 묶음만 칸이 넓어진다. 다른 하나는 **영점**(zero-point)이다. 대칭 absmax는 범위를 `[−max, max]`로 잡는다. 값이 한쪽으로 치우치면 반대쪽 칸은 비어 있다. 비대칭 양자화는 묶음의 `[최솟값, 최댓값]`을 정수 `0 ~ 2^bits − 1`에 맞춘다. 실수 0이 가는 정수 칸을 영점 `z`라 하고, 되돌릴 때는 `(q − z) · s`를 쓴다.

$$
s = \frac{\max_i x_i - \min_i x_i}{2^{b} - 1}, \qquad z = \mathrm{round}\!\left(-\frac{\min_i x_i}{s}\right), \qquad \hat{x}_i = s\,\bigl(\mathrm{clamp}(\mathrm{round}(x_i / s) + z,\ 0,\ 2^{b}-1) - z\bigr)
$$

모델 없이 numpy로 비교한다. 행마다 이상치가 하나 있는 대칭 분포와, 0 이상만 있는 치우친 분포(GELU를 지난 활성값과 비슷한 모양) 두 가지를 만든다. `group=None`은 행 전체를 묶음 하나로 보는 행별 스케일이다.

```python
import numpy as np

def group_quant(x, bits=4, group=None, zero_point=False):
    """마지막 축을 group개씩 묶어 묶음마다 스케일(과 영점)을 하나씩 두고, 양자화했다 되돌린다."""
    g = x.reshape(*x.shape[:-1], -1, group or x.shape[-1])      # group=None이면 행 하나가 묶음 하나
    if zero_point:                                   # 비대칭: [최솟값, 최댓값]을 0 ~ 2^bits − 1 칸에
        levels = 2 ** bits - 1
        lo, hi = g.min(axis=-1, keepdims=True), g.max(axis=-1, keepdims=True)
        s = np.where(hi > lo, (hi - lo) / levels, 1.0)
        z = np.round(-lo / s)                        # 영점: 실수 0이 가는 정수 칸
        g_hat = (np.clip(np.round(g / s) + z, 0, levels) - z) * s
    else:                                            # 대칭 absmax(앞의 quantize와 같은 규칙)
        qmax = 2 ** (bits - 1) - 1
        amax = np.abs(g).max(axis=-1, keepdims=True)
        s = np.where(amax > 0, amax / qmax, 1.0)
        g_hat = np.clip(np.round(g / s), -qmax, qmax) * s
    return g_hat.reshape(x.shape)

def rel_err(x, x_hat):
    return np.linalg.norm(x - x_hat) / np.linalg.norm(x)

rng = np.random.default_rng(0)
W_demo = rng.normal(0, 0.02, size=(64, 512))                  # 가중치처럼 0 근처에 대칭인 값
W_demo[np.arange(64), rng.integers(0, 512, 64)] *= 30          # 행마다 이상치 하나
A_demo = np.abs(rng.normal(0, 1.0, size=(64, 512)))            # 모두 0 이상인 값

for label, data in [("대칭 분포 + 이상치", W_demo), ("0 이상만", A_demo)]:
    print(label)
    for group in (None, 128, 32):
        sym = rel_err(data, group_quant(data, 4, group))
        asym = rel_err(data, group_quant(data, 4, group, zero_point=True))
        bits = 4 + 16 / (group or 512)                           # 묶음마다 float16 스케일 하나
        name_g = "행별(512)" if group is None else f"그룹 {group}"
        print(f"  int4 {name_g:9} 대칭 {sym:.3f}  영점 {asym:.3f}  (스케일 포함 {bits:.3f}비트/개)")
```

```output
대칭 분포 + 이상치
  int4 행별(512)   대칭 0.436  영점 0.320  (스케일 포함 4.031비트/개)
  int4 그룹 128    대칭 0.223  영점 0.167  (스케일 포함 4.125비트/개)
  int4 그룹 32     대칭 0.120  영점 0.090  (스케일 포함 4.500비트/개)
0 이상만
  int4 행별(512)   대칭 0.137  영점 0.064  (스케일 포함 4.031비트/개)
  int4 그룹 128    대칭 0.118  영점 0.055  (스케일 포함 4.125비트/개)
  int4 그룹 32     대칭 0.098  영점 0.045  (스케일 포함 4.500비트/개)
```

- 이상치가 있는 행에서 묶음을 512 → 128 → 32로 줄이자 대칭 오차가 0.436 → 0.223 → 0.120으로 줄었다. 이상치가 든 묶음만 칸이 넓어지기 때문이다.
- 0 이상만 있는 값에서는 영점이 오차를 절반 아래로 줄였다(행별 0.137 → 0.064). 대칭 방식은 음수 칸 7개를 비워 두고, 영점 방식은 16칸을 모두 값의 범위에 쓴다. 이상치가 한쪽에만 있는 첫 데이터에서도 영점이 조금 나았다.
- 대가는 저장 공간이다. 묶음마다 16비트 스케일을 두면 그룹 128은 매개변수당 0.125비트, 그룹 32는 0.5비트가 더 든다. 영점까지 저장하면 그만큼 더 붙는다. 어림 계산의 "INT4+그룹 스케일 4.5비트"가 그룹 32의 값이다.

### 실무에서 만나는 양자화 형식

이 장은 반올림만 하는 가장 단순한 방식(round-to-nearest)을 직접 짰다. 공개 모델 저장소에서는 아래 이름을 자주 만난다. 모두 그룹·블록 단위 스케일을 쓰고, 오차를 줄이는 방법과 쓰는 곳이 다르다.

| 형식 | 무엇을 줄이나 | 어떻게 | 주로 어디서 쓰나 |
|---|---|---|---|
| **GPTQ** | 가중치(주로 3·4비트) | 보정용 데이터(논문은 2,048토큰 조각 128개)로 층마다 출력 오차를 재고, 2차 정보(헤시안 근사)로 남은 가중치를 고쳐 가며 한 번에 양자화한다 | 미리 양자화한 모델을 GPU에서 추론(transformers, vLLM 등) |
| **AWQ** | 가중치(4비트) | 보정 데이터의 활성값 크기로 중요한 채널을 찾고, 그 채널을 키우는 등가 변환으로 오차를 줄인다. 역전파가 필요 없다 | GPU 추론 서버(vLLM 등) |
| **NF4**(bitsandbytes) | 가중치(4비트) | 정규분포를 가정한 4비트 값 16개를 쓰고, 64개 블록마다 absmax 스케일을 둔다. 스케일까지 다시 양자화(이중 양자화)한다. 불러올 때 바로 양자화해 보정 데이터가 필요 없다 | QLoRA 학습, transformers에서 큰 모델을 바로 4비트로 불러오기 |
| **GGUF**(llama.cpp) | 가중치(여러 비트 수) | 파일 형식이다. `Q8_0`·`Q4_K` 같은 블록 단위 양자화 형식과 메타데이터를 함께 담는다 | CPU·노트북에서 로컬 추론(llama.cpp, Ollama, LM Studio) |

- 넷 다 **가중치만** 줄인다. 계산은 보통 16비트로 되돌려 한다. 18-4절의 `Int8Linear`처럼 되돌리는 일이 있지만, 전용 커널이 메모리 읽기를 줄여 GPU에서는 빨라지는 경우가 많다. 이 장의 CPU 결과와 다르다.
- 고르는 순서의 어림은 이렇다. 학습(QLoRA)이면 NF4, GPU 서버 추론이면 GPTQ·AWQ로 미리 양자화한 모델, CPU·로컬이면 GGUF다. 바꾼 뒤에는 이 장처럼 퍼플렉시티와 실제 과제 평가를 다시 잰다.

::quiz{id="ch18-i03"}

::quiz{id="ch18-i04"}

## 18-5. 저랭크 근사

### 랭크와 곱의 shape

양자화는 원소 하나의 바이트를 줄였다. 다른 방법은 원소의 **수**를 줄이는 것이다. 행렬 `P`가 `(4, 2)`, `Q`가 `(2, 5)`이면 곱 `M = P @ Q`는 `(4, 5)`로 원소가 20개다. 그런데 `M`은 원소 4 × 2 + 2 × 5 = 18개로 만들었다. `M`의 행은 모두 `Q`의 두 행에 각각 수를 곱해 더한 것(`Q`의 행 2개의 **일차 결합**)이라, `M` 안에 서로 다른 방향은 많아야 2개다. 다른 행들의 일차 결합으로 만들 수 없는 행을 서로 **독립**이라 하고, 행렬 안에서 서로 독립인 행(또는 열)의 최대 개수를 **랭크**(rank)라 한다. `(m, k) @ (k, n)` 곱의 랭크는 `k`를 넘지 않는다.

```python
torch.manual_seed(0)
P, Q = torch.randn(4, 2), torch.randn(2, 5)
M = P @ Q                                            # (4, 2) @ (2, 5) = (4, 5)
print(tuple(M.shape), "랭크", torch.linalg.matrix_rank(M).item(), "/ 무작위 (4, 5)의 랭크",
      torch.linalg.matrix_rank(torch.randn(4, 5)).item())
print("원소", M.numel(), "개 / 두 행렬로 저장하면", P.numel() + Q.numel(), "개")
```

```output
(4, 5) 랭크 2 / 무작위 (4, 5)의 랭크 4
원소 20 개 / 두 행렬로 저장하면 18 개
```

같은 shape의 무작위 행렬은 랭크가 4(행 수와 열 수 중 작은 쪽, 가장 큰 값)다. 이런 행렬을 **풀랭크**(full rank)라 한다. 랭크가 r인 `(m, n)` 행렬은 `(m, r) @ (r, n)`으로 쓸 수 있으므로, r이 작으면 원소 `m·n`개 대신 `r·(m + n)`개만 저장하면 된다. 행렬이 정확히 저랭크가 아니어도, 랭크 r 행렬 중 가장 가까운 것으로 바꿔 쓰는 것을 **저랭크 근사**(low-rank approximation)라 한다.

### SVD로 가장 가까운 랭크 r 행렬 찾기

08장에서 주성분 분석이 내부에서 쓴다고 이름만 나온 **특잇값 분해**(singular value decomposition, SVD)가 그 도구다. `torch.linalg.svd(W)`는 `W = U · diag(S) · Vh`로 나눈다. `S`는 **특잇값**으로, 큰 것부터 정렬된 0 이상의 수이고 각 방향이 행렬에 얼마나 크게 기여하는지를 나타낸다. 특잇값이 큰 쪽부터 r개만 남기면 랭크 r 근사가 된다. 이것이 모든 랭크 r 행렬 가운데 원래 행렬과 가장 가깝다는 것이 알려져 있다(18-10절). `full_matrices=False`는 필요한 만큼만 계산하라는 뜻이다.

```python
def low_rank(W, r):
    """특잇값이 큰 쪽부터 r개만 남긴 랭크 r 근사."""
    U, S, Vh = torch.linalg.svd(W, full_matrices=False)
    return (U[:, :r] * S[:r]) @ Vh[:r]

U, S, Vh = torch.linalg.svd(M, full_matrices=False)
print(tuple(U.shape), tuple(S.shape), tuple(Vh.shape))
print("특잇값", [round(v, 4) for v in S.tolist()])
print("r = 2 근사가 M과 같다:", torch.allclose(low_rank(M, 2), M, atol=1e-5),
      f"/ r = 1 상대 오차 {((M - low_rank(M, 1)).norm() / M.norm()).item():.3f}")
```

```output
(4, 4) (4,) (4, 5)
특잇값 [4.1212, 2.585, 0.0, 0.0]
r = 2 근사가 M과 같다: True / r = 1 상대 오차 0.531
```

랭크 2인 `M`은 특잇값이 두 개만 0이 아니고, 두 개를 남기면 `M`과 같아진다. 하나만 남기면 상대 오차가 0.531이다.

### Qwen의 가중치는 저랭크인가

실제 가중치에 같은 일을 한다. 0·12·23번 층(처음·가운데·끝)에서 어텐션의 `q_proj`, `v_proj`와 MLP의 `up_proj`, 모두 9개 행렬을 r = 8~256으로 근사해 상대 오차를 잰다. `v_proj`는 `(128, 896)`이라 랭크가 최대 128이므로 r = 128까지만 잰다. SVD는 행렬마다 한 번만 계산하고 r만 바꿔 다시 곱한다. 셀 하나에 수십 초 걸린다.

```python
model = load()
RS = (8, 16, 32, 64, 128, 256)
svd_err = {}
for li in (0, 12, 23):
    for path in ("self_attn.q_proj", "self_attn.v_proj", "mlp.up_proj"):
        W = model.model.layers[li].get_submodule(path).weight.detach()
        U, S, Vh = torch.linalg.svd(W, full_matrices=False)
        errs = {r: ((W - (U[:, :r] * S[:r]) @ Vh[:r]).norm() / W.norm()).item() for r in RS if r <= min(W.shape)}
        svd_err[li, path.split(".")[1]] = errs
        print(f"층 {li:2} {path.split('.')[1]:7} {str(tuple(W.shape)):11} " + "  ".join(f"r={r}:{e:.3f}" for r, e in errs.items()))
del model, W, U, S, Vh
gc.collect()
```

```text
층  0 q_proj  (896, 896)  r=8:0.588  r=16:0.501  r=32:0.399  r=64:0.291  r=128:0.185  r=256:0.093
층  0 v_proj  (128, 896)  r=8:0.904  r=16:0.819  r=32:0.670  r=64:0.427  r=128:0.000
층  0 up_proj (4864, 896) r=8:0.988  r=16:0.978  r=32:0.960  r=64:0.925  r=128:0.859  r=256:0.734
층 12 q_proj  (896, 896)  r=8:0.948  r=16:0.906  r=32:0.836  r=64:0.731  r=128:0.577  r=256:0.370
층 12 v_proj  (128, 896)  r=8:0.943  r=16:0.893  r=32:0.797  r=64:0.603  r=128:0.000
층 12 up_proj (4864, 896) r=8:0.986  r=16:0.974  r=32:0.952  r=64:0.911  r=128:0.838  r=256:0.705
층 23 q_proj  (896, 896)  r=8:0.933  r=16:0.888  r=32:0.815  r=64:0.698  r=128:0.518  r=256:0.300
층 23 v_proj  (128, 896)  r=8:0.880  r=16:0.801  r=32:0.664  r=64:0.395  r=128:0.000
층 23 up_proj (4864, 896) r=8:0.970  r=16:0.959  r=32:0.938  r=64:0.900  r=128:0.828  r=256:0.696
```

![Qwen 행렬 9개의 랭크 r 근사 상대 오차. q_proj·v_proj·up_proj 세 칸에 층 0·12·23의 곡선이 있고, up_proj는 r = 256에서도 0.7 안팎이다](/figures/ai/ch18_저랭크_오차.svg)

**그림 설명.** 세 칸은 왼쪽부터 `q_proj`(896 × 896), `v_proj`(128 × 896, 최대 랭크 128), `up_proj`(4864 × 896)다. 가로축은 남긴 랭크 r(8, 16, 32, 64, 128, 256, 2배 간격), 세로축은 상대 오차 `‖W − W_r‖ / ‖W‖`이고, 선 색은 층 0(파랑)·12(초록)·23(빨강)이다. `up_proj`의 세 곡선은 r = 256에서도 0.70~0.73에 머문다. `q_proj`는 층 0만 r = 256에서 0.09까지 내려가고 층 12·23은 0.37·0.30이다. `v_proj`는 r = 128(풀랭크)에서 세 층 모두 0이 되지만 r = 64에서는 0.395~0.603이다.

- **행렬마다 다르다.** 0번 층 `q_proj`는 비교적 저랭크라 r = 64에서 0.291, r = 256에서 0.093이다. 같은 `q_proj`라도 12·23번 층은 r = 256에서 0.370·0.300이다.
- **대체로 저랭크가 아니다.** `up_proj`는 r = 256(전체 896의 약 29%)을 남겨도 상대 오차가 0.70 안팎이다. r = 64에서 0.4 아래로 내려간 것은 0번 층 `q_proj`(0.291)와 23번 층 `v_proj`(0.395) 둘뿐이다.
- r = 8로 근사하면 9개 모두 상대 오차가 0.58 이상이다. 사전학습한 가중치를 랭크 8로 바꾸면 원래 모델의 많은 부분을 잃는다.

이 결과는 다음 절의 LoRA를 읽는 데 중요하다. LoRA도 랭크 r = 8을 쓰지만 **가중치를 랭크 8로 근사하지 않는다.** 가중치는 그대로 두고, 학습으로 **더하는 변화량**만 랭크 8로 제한한다. 가중치가 저랭크가 아니어도, 새 과제에 맞추려고 바꾸는 양은 작은 랭크로 충분할 수 있다는 것이 LoRA의 가정이다. 이 장은 그 가정을 증명하지 않는다. 18-8절에서 변화량을 랭크 8로 제한해도 답 형식이 학습되는 것을 관측할 뿐이다.

::quiz{id="ch18-i05"}

## 18-6. LoRA의 아이디어

### 가중치는 얼리고 변화량만 저랭크로

미세조정(15장)은 가중치 `W`를 학습으로 `W + ΔW`로 바꾸는 것이다. 전체 미세조정은 `ΔW`의 원소 `out × in`개를 모두 학습한다. **LoRA**(low-rank adaptation)는 `W`를 얼리고, 변화량을 두 작은 행렬의 곱으로 둔다.

$$
\Delta W = \frac{\alpha}{r}\, B A, \qquad A \in \mathbb{R}^{r \times \text{in}},\ B \in \mathbb{R}^{\text{out} \times r}
$$

18-5절에서 본 대로 `B A`의 랭크는 r을 넘지 않는다. 학습하는 것은 `A`와 `B`의 원소 `r·(in + out)`개뿐이다. 층의 출력은

$$
y = x W^\top + b + \frac{\alpha}{r}\, x A^\top B^\top
$$

로, 원래 경로 옆에 작은 경로가 하나 더 생긴다. 세 가지를 정해 둔다.

- **`B`는 0으로 시작한다.** 그러면 `B A = 0`이라 학습을 시작할 때 모델의 출력이 원래와 **정확히** 같다. 사전학습한 모델에서 출발한다는 미세조정의 출발점을 지킨다.
- **`A`는 작은 난수로 시작한다.** `A`까지 0이면 아래에서 보듯 기울기가 생기지 않는다. peft는 `A`를 `nn.Linear`의 기본 초기화와 같은 방식(`kaiming_uniform_`)으로 채운다.
- **`alpha / r` 배율.** LoRA 논문(Hu 외, 2021)은 변화량에 `alpha / r`을 곱해, r을 바꿔도 학습률을 다시 맞추는 부담을 줄였다. 이 장은 r = 8, alpha = 16(배율 2)을 쓴다. peft 0.20의 `LoraConfig` 기본값은 `r=8`, `lora_alpha=8`(배율 1)이라, 배율 2를 쓰려면 `lora_alpha=16`을 직접 적어야 한다. alpha를 r의 1~2배로 두는 예제가 많지만 정해진 값은 아니고, 학습률과 함께 조정하는 설정이다.

LoRA로 학습해 저장하는 작은 행렬 묶음(`A`, `B`와 설정)을 **어댑터**(adapter)라 한다. 원래 모델 하나에 과제마다 다른 어댑터를 얹어 쓸 수 있다.

![입력 x에서 두 경로가 나뉜다. 위는 동결한 W, 아래는 A(r × in)와 B(out × r)를 지나 alpha/r을 곱한 경로이고, 두 결과를 더해 출력이 된다](/figures/ai/ch18_LoRA_구조.svg)

**그림 설명.** 왼쪽의 입력 x(…, in)에서 화살표가 두 갈래로 나뉜다. 위쪽 파란 상자는 원래 가중치 `W`(out × in)로 "동결, requires_grad = False, 옵티마이저에 넣지 않는다"라고 적혀 있다. 아래쪽 초록 경로는 `A`(r × in, 작은 난수에서 시작)를 지나 크기 (…, r)이 되고, `B`(out × r, 0에서 시작)를 지나 `alpha/r`을 곱한다. 초록 경로 아래에 "학습하는 것: r × (in + out)개"라고 적었다. 두 경로는 오른쪽의 덧셈 기호에서 만나 출력(…, out)이 된다. 맨 아래에 "출력 = xWᵀ + (alpha/r)·xAᵀBᵀ. 시작할 때 B = 0이라 출력이 원래와 같다. 변화량의 랭크는 r 이하다"라고 적었다.

### 직접 만들기

`nn.Linear` 하나를 감싸는 모듈로 직접 구현한다. 15장처럼 원래 층을 `requires_grad_(False)`로 동결한다.

```python
class LoRALinear(nn.Module):
    """원래 Linear(W, b)를 얼리고 저랭크 변화량 B·A만 학습한다. 출력 = base(x) + (alpha/r)·x Aᵀ Bᵀ."""
    def __init__(self, base, r=8, alpha=16):
        super().__init__()
        self.base = base.requires_grad_(False)                       # 원래 가중치 동결(15장)
        self.A = nn.Parameter(torch.empty(r, base.in_features))      # (r, in): 작은 난수
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))             # nn.Linear 기본 초기화와 같은 방식
        self.B = nn.Parameter(torch.zeros(base.out_features, r))     # (out, r): 0에서 시작
        self.scale = alpha / r

    def forward(self, x):
        return self.base(x) + self.scale * (x @ self.A.T @ self.B.T)

torch.manual_seed(0)
base = nn.Linear(16, 8)
lora = LoRALinear(base, r=2, alpha=4)
xb = torch.randn(5, 16)
print("시작 출력이 원래와 같다:", torch.equal(lora(xb), base(xb)))
for n, p in lora.named_parameters():
    print(n, tuple(p.shape), p.requires_grad)
print("학습", sum(p.numel() for p in lora.parameters() if p.requires_grad), "/ 동결",
      sum(p.numel() for p in lora.parameters() if not p.requires_grad), "/ r·(in + out) =", 2 * (16 + 8))
```

```output
시작 출력이 원래와 같다: True
A (2, 16) True
B (8, 2) True
base.weight (8, 16) False
base.bias (8,) False
학습 48 / 동결 136 / r·(in + out) = 48
```

- `torch.equal`이 `True`다. `B = 0`이라 더해지는 값이 정확히 0이고, 시작 출력이 원래 `Linear`와 비트까지 같다.
- 학습 대상은 `A`(2 × 16)와 `B`(8 × 2)의 48개이고, 원래 가중치·편향 136개는 동결했다. 이렇게 작은 층에서는 차이가 작지만, 층이 클수록 `r·(in + out)`과 `in·out`의 차이가 커진다.

기울기가 어디로 가는지 본다. 출력의 제곱합을 손실로 두고 역전파한다.

```python
lora(xb).pow(2).sum().backward()
print("W 기울기:", base.weight.grad)
print("A 기울기가 모두 0:", bool((lora.A.grad == 0).all()), "/ B 기울기가 0이 아닌 칸:", int((lora.B.grad != 0).sum()))
```

```output
W 기울기: None
A 기울기가 모두 0: True / B 기울기가 0이 아닌 칸: 16
```

- 동결한 `W`의 기울기는 `None`이다. 15장과 같다.
- 첫 스텝에서는 **`A`의 기울기가 모두 0**이고 `B`만 기울기를 받는다. `A`에 대한 기울기는 `B`를 거쳐 오는데 `B = 0`이기 때문이다(18-10절). 첫 스텝에서 `B`가 0이 아닌 값이 되면 그다음부터 `A`도 기울기를 받는다. 반대로 `A`까지 0이면 `B`의 기울기(`A`를 거친 입력 `xAᵀ`에 비례)도 0이 되어 학습이 시작되지 않는다. 그래서 둘 중 하나만 0으로 둔다.

작은 예로 학습이 되는지 확인한다. 원래 가중치에 **랭크 2인 변화**를 더한 "목표 층"의 출력을 만들고, 랭크 2 LoRA가 그 변화를 배울 수 있는지 본다.

```python
torch.manual_seed(1)
delta = torch.randn(8, 2) @ torch.randn(2, 16) * 0.3            # 랭크 2인 "바꾸고 싶은 변화"
X = torch.randn(256, 16)
Y = X @ (base.weight.detach() + delta).T + base.bias.detach()   # 목표 출력
torch.manual_seed(0)
lora = LoRALinear(base, r=2, alpha=4)
W0 = base.weight.detach().clone()
opt = torch.optim.Adam([p for p in lora.parameters() if p.requires_grad], lr=1e-2)
losses = []
for step in range(300):
    loss = nn.functional.mse_loss(lora(X), Y)
    opt.zero_grad()
    loss.backward()
    opt.step()
    losses.append(loss.item())
learned = (lora.scale * lora.B @ lora.A).detach()
print(f"손실 {losses[0]:.3f} → {losses[-1]:.5f}")
print("W 그대로:", torch.equal(base.weight, W0), "/ 배운 변화의 랭크:", torch.linalg.matrix_rank(learned).item(),
      f"/ 목표 변화와의 상대 오차 {((learned - delta).norm() / delta.norm()).item():.4f}")
```

```text
손실 2.280 → 0.00000
W 그대로: True / 배운 변화의 랭크: 2 / 목표 변화와의 상대 오차 0.0000
```

원래 가중치는 그대로이고, `(alpha/r)·B A`가 목표 변화(랭크 2)를 거의 그대로 배웠다. 변화가 정말 랭크 2가 되도록 만든 예라 랭크 2 LoRA로 충분했다. 실제 과제의 변화가 얼마나 저랭크인지는 이렇게 알 수 없다.

Qwen에 붙일 때의 학습 대상 수를 손으로 센다. LoRA 논문의 실험은 어텐션의 `q_proj`·`v_proj`에 해당하는 행렬에 LoRA를 붙였고, 이 장도 학습 대상을 작게 두고 손계산과 맞추려고 그렇게 한다. Qwen의 `q_proj`는 896 → 896, `v_proj`는 896 → 128이다(키·값 헤드가 2개뿐이라 64 × 2 = 128).

```python
hidden, kv_dim, n_layers, r = 896, 128, 24, 8         # Qwen 설정: q_proj (896→896), v_proj (896→128)
per_layer = r * (hidden + hidden) + r * (hidden + kv_dim)
print(f"층당 {per_layer:,}개 × {n_layers}층 = {per_layer * n_layers:,}개 ({per_layer * n_layers / n_params:.3%})")
```

```output
층당 22,528개 × 24층 = 540,672개 (0.109%)
```

8 × (896 + 896) + 8 × (896 + 128) = 22,528개가 층마다 붙고, 24층이면 540,672개, 원래 모델의 0.109%다. 18-2절에서 미리 넣은 수가 이것이다.

**지금의 실무 관행은 모든 선형 층이다.** QLoRA 논문(Dettmers 외, 2023)은 전체 미세조정의 성능에 맞추려면 트랜스포머 블록의 모든 선형 층에 LoRA를 붙여야 했다고 보고했다. 그 뒤로는 어텐션 4개와 MLP 3개, 층마다 7개 모두에 붙이는 설정이 흔하다. peft에서는 이름을 나열하는 대신 `target_modules="all-linear"`로 쓴다. 이 값은 출력 층(`lm_head`)을 뺀 모든 선형 층을 고른다. Qwen의 MLP 중간 크기 4,864로 같은 r = 8의 수를 센다.

```python
shapes = {"q": (896, 896), "k": (896, 128), "v": (896, 128), "o": (896, 896),
          "gate": (896, 4864), "up": (896, 4864), "down": (4864, 896)}   # (in, out)
all_linear = sum(r * (i + o) for i, o in shapes.values()) * n_layers
print(f"all-linear: {all_linear:,}개 ({all_linear / n_params:.2%}), q·v만의 {all_linear / (per_layer * n_layers):.1f}배")
```

```output
all-linear: 4,399,104개 (0.89%), q·v만의 8.1배
```

학습 대상이 8배쯤 늘어도 원래 모델의 1%가 안 된다. 기울기·Adam 상태는 약 53MB다(18-2절 계산). 어디에 붙일지는 정답이 정해진 값이 아니므로, 새 과제에서는 all-linear를 기본으로 두고 평가 세트로 q·v만과 비교한다.

::quiz{id="ch18-i06"}

## 18-7. peft로 걸기와 학습

### 무엇을 학습시키나: 답 형식

17장의 RAG는 자료에 답이 있어도 근거 번호를 빠뜨리거나(14문항 중 6개), 자료에 없는 질문 2개 중 1개에 "자료에 없음"이라고 말하지 못했다. 이것은 **답 형식**의 결함이다. 17장의 생성 실패 9건 대부분(1·5·6·7·8·9·10번)은 자료의 여러 값 가운데 **엉뚱한 값을 고른** 것으로, 형식과는 다른 문제였다. 이 장은 형식 결함만 대상으로 삼는다. 출력 형식을 하나로 정한다. 답이 있으면 `"{값}입니다. [정답 자료 번호]"`, 없으면 `"자료에 없음"`이다.

17장의 위키백과 평가를 그대로 쓰지 않고 **교재가 직접 만든 가상 지명 자료**를 쓴다. 이유는 두 가지다. 위키백과 문장은 모델이 사전학습 때 본 사실과 섞여, 자료를 읽은 것인지 외운 것인지 구분하기 어렵다. 가상 지명("가온시의 도서관")은 모델이 알 리 없으므로 답은 자료에서만 나온다. 또 훈련용 문항을 원하는 만큼, 원하는 질문 종류로 만들 수 있어서 "학습한 질문 종류"와 "처음 보는 질문 종류"를 나눠 평가할 수 있다.

문항마다 지명이 서로 다른 자료 3개를 만들고 그중 하나를 정답 자료로 정해 질문한다. 자료 문장 틀은 "{지명}의 {시설}은(는) {연도}년에 {동사}. 이 {시설}은(는) {제안자}이(가) 처음 제안했다."다. 자료에는 연도와 제안자만 있으므로 "설계한 사람"을 물으면 답은 "자료에 없음"이다. 조사를 `은(는)`·`이(가)`처럼 괄호로 남긴 것은 일부러다. 조사를 고르는 함수를 넣으면 문장이 매끄러워지지만 이 장의 측정을 처음부터 다시 해야 해서, 틀 문자열을 그대로 두었다. 모든 난수는 시드를 고정한 `random.Random(seed)`로 뽑는다. 시스템 지시는 17장의 `SYSTEM`(근거 번호 요구 + 거절 지시)과 `SYSTEM2`(번호 요구만 뺀 것)를 그대로 가져온다.

훈련 데이터는 두 벌이다.

- **훈련 A**(질문 종류 하나): 연도 질문 "…이(가) 언제 생겼어?" 30개 + 자료에 없는 "…을(를) 설계한 사람은 누구야?" 10개, 모두 40개.
- **훈련 B**(다양화, 18-8절의 대조군): 연도 15 + 제안자 "…을(를) 처음 제안한 사람은 누구야?" 15 + 설계자 5 + 규모 "…의 규모는 얼마야?" 5, 모두 40개.

```python
# 17장 17-7·17-8절의 시스템 지시를 그대로 가져온다
SYSTEM = "아래 자료만 근거로 한국어 한 문장으로 답하고, 근거 번호를 [1]처럼 붙여라. 자료에 답이 없으면 '자료에 없음'이라고만 답하라."
SYSTEM2 = "아래 자료만 근거로 한국어 한 문장으로 답하라. 자료에 답이 없으면 '자료에 없음'이라고만 답하라."

PLACES = ["가온시", "나래읍", "다솜면", "라온군", "마루동", "바른시", "사랑읍", "아름면",
          "여울군", "하늘동", "누리시", "보람읍", "소담면", "새벽군", "은하동", "푸른시"]
KINDS = [("도서관", "문을 열었다", "개관했다"), ("다리", "놓였다", "완공됐다"),
         ("시장", "처음 열렸다", "개장했다"), ("학교", "세워졌다", "개교했다")]
PEOPLE = ["김도윤", "이서아", "박하준", "최지우", "정예린", "강민재", "조수아", "윤시우"]
Q = {"year": "{pl}의 {kd}이(가) 언제 생겼어?",                  # 답 있음: 연도
     "who": "{pl}의 {kd}을(를) 처음 제안한 사람은 누구야?",      # 답 있음: 제안자
     "ref1": "{pl}의 {kd}을(를) 설계한 사람은 누구야?",          # 자료에 없음
     "ref2": "{pl}의 {kd}의 규모는 얼마야?",                     # 자료에 없음
     "year_p": "{pl}의 {kd}은(는) 몇 년도에 생겼어?",
     "ref_p": "{pl}의 {kd}을(를) 운영하는 곳은 어디야?",
     "year_p2": "{pl}의 {kd}은(는) 몇 년에 지어졌어?",
     "ref_p2": "{pl}의 {kd}은(는) 하루에 몇 명이 이용해?",
     "where": "{who}이(가) 처음 제안한 {kd}은(는) 어디에 있어?",   # 답 있음: 지명
     "ref_n": "{pl}의 {kd}은(는) 몇 층이야?"}
ANSWER_FIELD = {"year": "year", "year_p": "year", "year_p2": "year", "who": "who", "where": "pl"}

def make(seed, plan, frame=1):
    """plan의 질문 종류마다 문항 하나: 서로 다른 지명의 자료 3개 중 하나가 정답 자료다."""
    r = random.Random(seed)
    items = []
    for qk in plan:
        facts = []
        for pl in r.sample(PLACES, 3):
            kd, v1, v2 = r.choice(KINDS)
            facts.append(dict(pl=pl, kd=kd, v1=v1, v2=v2, year=f"{r.randint(1950, 2015)}년", who=r.choice(PEOPLE)))
        if qk == "where":                            # 제안자로 묻는 질문은 세 자료의 제안자가 겹치지 않게
            for f, who in zip(facts, r.sample(PEOPLE, 3)):
                f["who"] = who
        if frame == 1:
            passages = [f"{f['pl']}의 {f['kd']}은(는) {f['year']}에 {f['v1']}. "
                        f"이 {f['kd']}은(는) {f['who']}이(가) 처음 제안했다." for f in facts]
        else:                                        # 자료 문장 틀 F2
            passages = [f"{f['year']}, {f['pl']}의 {f['kd']}이(가) {f['v2']}. 처음 제안한 사람은 {f['who']}이다."
                        for f in facts]
        g = r.randrange(3)
        f = facts[g]
        question = Q[qk].format(pl=f["pl"], kd=f["kd"], who=f["who"])
        if qk in ANSWER_FIELD:
            value = f[ANSWER_FIELD[qk]]
            answer, target = value.removesuffix("년"), f"{value}입니다. [{g + 1}]"
        else:
            answer, target, g = None, "자료에 없음", None
        items.append(dict(passages=passages, question=question, answer=answer, target=target, gold=g, kind=qk))
    r.shuffle(items)
    return items

def msgs(it, system):
    """17장 build_messages와 같은 꼴: 시스템 지시 + 번호 붙인 자료와 질문."""
    sources = "\n\n".join(f"[{n}] {p}" for n, p in enumerate(it["passages"], start=1))
    return [{"role": "system", "content": system},
            {"role": "user", "content": f"자료:\n{sources}\n\n질문: {it['question']}"}]

TRAIN_A = make(1, ["year"] * 30 + ["ref1"] * 10)
TRAIN_B = make(1, ["year"] * 15 + ["who"] * 15 + ["ref1"] * 5 + ["ref2"] * 5)
print(len(TRAIN_A), Counter(it["kind"] for it in TRAIN_A), "/", len(TRAIN_B), Counter(it["kind"] for it in TRAIN_B))
for it in TRAIN_A[:2]:
    print(msgs(it, SYSTEM)[1]["content"])
    print("목표 출력:", it["target"])
    print()
```

```output
40 Counter({'year': 30, 'ref1': 10}) / 40 Counter({'year': 15, 'who': 15, 'ref2': 5, 'ref1': 5})
자료:
[1] 보람읍의 시장은(는) 2008년에 처음 열렸다. 이 시장은(는) 정예린이(가) 처음 제안했다.

[2] 새벽군의 도서관은(는) 1999년에 문을 열었다. 이 도서관은(는) 박하준이(가) 처음 제안했다.

[3] 하늘동의 다리은(는) 2004년에 놓였다. 이 다리은(는) 김도윤이(가) 처음 제안했다.

질문: 새벽군의 도서관이(가) 언제 생겼어?
목표 출력: 1999년입니다. [2]

자료:
[1] 새벽군의 시장은(는) 1966년에 처음 열렸다. 이 시장은(는) 최지우이(가) 처음 제안했다.

[2] 가온시의 도서관은(는) 1989년에 문을 열었다. 이 도서관은(는) 이서아이(가) 처음 제안했다.

[3] 보람읍의 도서관은(는) 1989년에 문을 열었다. 이 도서관은(는) 정예린이(가) 처음 제안했다.

질문: 보람읍의 도서관이(가) 언제 생겼어?
목표 출력: 1989년입니다. [3]
```

훈련 A의 처음 두 문항이다. 둘째 문항은 정답 자료([3] 보람읍)와 같은 해(1989년)가 다른 자료([2] 가온시)에도 있어서, 번호가 맞아야 정말 정답 자료를 짚은 것이다.

### 프롬프트 토큰은 손실에서 뺀다

학습 예시 하나는 16장의 대화 템플릿으로 만든 프롬프트(시스템 지시·자료·질문, 끝에 답을 시작하는 표시)에 목표 출력과 끝 토큰 `<|im_end|>`를 이어 붙인 것이다. 16장의 `labels=`는 모든 위치의 다음 토큰을 맞히게 하지만, 여기서는 **답 부분만** 배우게 한다. 프롬프트는 매번 주어지는 입력이라 맞힐 대상이 아니기 때문이다. transformers는 정답이 `-100`인 위치를 손실에서 뺀다(PyTorch `CrossEntropyLoss`의 `ignore_index` 기본값이 −100이다).

```python
def train_example(it, system=SYSTEM):
    """(입력 ID, 정답). 프롬프트 토큰의 정답은 -100으로 가려 손실에서 뺀다."""
    prompt = tok.apply_chat_template(msgs(it, system), add_generation_prompt=True, tokenize=False)
    p_ids = tok(prompt, return_tensors="pt").input_ids
    a_ids = tok(it["target"] + "<|im_end|>", return_tensors="pt").input_ids
    ids = torch.cat([p_ids, a_ids], dim=1)
    labels = ids.clone()
    labels[:, :p_ids.shape[1]] = -100                # 프롬프트는 맞힐 대상이 아니다
    return ids, labels

ids, labels = train_example(TRAIN_A[0])
kept = labels[0] != -100
print("토큰", ids.shape[1], "/ 손실에 들어가는 토큰", int(kept.sum()), repr(tok.decode(ids[0][kept])))
```

```output
토큰 234 / 손실에 들어가는 토큰 11 '1999년입니다. [2]<|im_end|>'
```

234토큰 가운데 손실에 들어가는 것은 답 11토큰뿐이다. 끝 토큰을 함께 배워야 모델이 답 뒤에서 멈춘다.

### peft로 LoRA 붙이기

모델 전체에 18-6절의 래퍼를 손으로 붙일 수도 있지만, 이름으로 층을 골라 붙이고 저장·불러오기까지 해 주는 Hugging Face의 **peft** 라이브러리를 쓴다. `LoraConfig`에 r·alpha·붙일 층 이름(`target_modules`)·드롭아웃을 주고 `get_peft_model`로 감싼다. 이름이 `q_proj`·`v_proj`로 끝나는 모든 `Linear`에 붙는다(15장의 "이름으로 층 고르기"). `new_lora(seed)`는 모델을 새로 불러와 LoRA를 붙이는 함수이고, 시드는 `A`의 초기값을 정한다.

```python
from peft import LoraConfig, PeftModel, get_peft_model

LORA = LoraConfig(r=8, lora_alpha=16, target_modules=["q_proj", "v_proj"], lora_dropout=0.0, task_type="CAUSAL_LM")

def new_lora(seed):
    """Qwen을 새로 불러와 q_proj·v_proj에 LoRA를 붙인다. seed는 A의 초기값을 정한다."""
    m = load()
    torch.manual_seed(seed)
    return get_peft_model(m, LORA)

pm = new_lora(0)
n_train = sum(p.numel() for p in pm.parameters() if p.requires_grad)
n_all = sum(p.numel() for p in pm.parameters())
print(f"학습 {n_train:,} / 전체 {n_all:,} ({n_train / n_all:.3%}) / 원래 모델 {n_all - n_train:,}")
for n, p in pm.named_parameters():
    if ".layers.0.self_attn.q_proj." in n:
        print(n, tuple(p.shape), p.requires_grad)
print(type(pm.base_model.model.model.layers[0].self_attn.k_proj).__name__)
```

```output
학습 540,672 / 전체 494,573,440 (0.109%) / 원래 모델 494,032,768
base_model.model.model.layers.0.self_attn.q_proj.base_layer.weight (896, 896) False
base_model.model.model.layers.0.self_attn.q_proj.base_layer.bias (896,) False
base_model.model.model.layers.0.self_attn.q_proj.lora_A.default.weight (8, 896) True
base_model.model.model.layers.0.self_attn.q_proj.lora_B.default.weight (896, 8) True
Linear
```

- 학습 대상은 540,672개로 18-6절의 손계산과 같다. 전체 494,573,440개는 원래 494,032,768개에 LoRA 행렬이 더해진 수다.
- `q_proj` 안에 원래 층이 `base_layer`로 들어가 동결되었고(`False`), 옆에 `lora_A`(8 × 896)와 `lora_B`(896 × 8)가 생겼다. peft의 `lora_A.weight`는 18-6절의 `A`(r × in), `lora_B.weight`는 `B`(out × r)와 shape이 같다.
- LoRA를 붙이지 않은 `k_proj`는 원래의 `Linear` 그대로다.

`B = 0`으로 시작하므로 LoRA를 붙인 직후의 모델은 원래 모델과 같아야 한다. 18-3절의 float32 퍼플렉시티와 비교한다.

```python
print(f"LoRA를 붙인 직후 퍼플렉시티 {perplexity(pm):.3f}, 원래 모델과 같은가: {perplexity(pm) == ppl['float32']}")
```

```text
LoRA를 붙인 직후 퍼플렉시티 18.916, 원래 모델과 같은가: True
```

### 학습 루프

15장의 학습 루프와 같은 모양이다. 학습 대상(`requires_grad=True`)만 옵티마이저에 넘기고, 예시 하나씩(배치 1) AdamW(학습률 0.0002, 11장 Adam에 가중치 감쇠를 따로 둔 것)로 학습한다. 에폭마다 섞는 순서도 시드로 정한다. 실행 PC에서 3에폭(120스텝)이 6분 넘게 걸려서, 한 셀이 5분을 넘지 않게 `epochs(n)`을 나눠 부를 수 있는 작은 클래스로 만들었다. 같은 객체로 다시 부르면 옵티마이저 상태를 이어 쓴다. 학습 전에 0번 층 `q_proj`의 원래 가중치를 복사해 두고 학습 뒤와 비교한다(15장 15-5절).

```python
class LoRATrainer:
    """배치 1, AdamW. 학습 대상(requires_grad=True)만 옵티마이저에 넘긴다.
    epochs(n)을 부를 때마다 n에폭을 이어서 학습한다(한 셀이 5분을 넘지 않게 나누려고)."""
    def __init__(self, pm, data, seed, lr=2e-4):
        self.pm, self.data, self.seed = pm, list(data), seed
        self.opt = torch.optim.AdamW([p for p in pm.parameters() if p.requires_grad], lr=lr)
        self.losses, self.sec = [], 0.0

    def epochs(self, n):
        t0 = time.perf_counter()
        self.pm.train()
        for _ in range(n):
            random.Random(self.seed * 100 + len(self.losses)).shuffle(self.data)   # 섞는 순서도 시드로
            total = 0.0
            for it in self.data:
                ids, labels = train_example(it)
                loss = self.pm(ids, labels=labels).loss
                loss.backward()
                self.opt.step()
                self.opt.zero_grad()
                total += loss.item()
            self.losses.append(round(total / len(self.data), 4))   # 에폭 평균 손실
        self.pm.eval()
        self.sec += time.perf_counter() - t0
        return self.losses

q0 = pm.base_model.model.model.layers[0].self_attn.q_proj   # LoRA를 감싼 0번 층 q_proj
w_before = q0.base_layer.weight.detach().clone()
trainer = LoRATrainer(pm, TRAIN_A, seed=0)
print("에폭별 평균 손실", trainer.epochs(2))
```

```text
에폭별 평균 손실 [0.3106, 0.0054]
```

```python
print("에폭별 평균 손실", trainer.epochs(1))
print("원래 가중치 그대로:", torch.equal(w_before, q0.base_layer.weight),
      "/ B가 0에서 바뀌었나:", bool(q0.lora_B["default"].weight.abs().sum() > 0))
LOSSES, TRAIN_SEC = {"LoRA-A 시드 0": trainer.losses}, {"LoRA-A 시드 0": trainer.sec}
```

```text
에폭별 평균 손실 [0.3106, 0.0054, 0.0016]
원래 가중치 그대로: True / B가 0에서 바뀌었나: True
```

```python
rss, peak = memory_gb()
print(f"학습 {trainer.sec:.0f}초({len(TRAIN_A) * 3}스텝), 프로세스 메모리 {rss:.2f}GB, 지금까지 최대 {peak:.2f}GB")
```

```sample
학습 687초(120스텝), 프로세스 메모리 4.52GB, 지금까지 최대 5.46GB
```

- 에폭 평균 손실이 0.3106 → 0.0054 → 0.0016으로 빠르게 0에 가까워졌다. 답이 짧고 형식이 하나뿐이라 40개를 금방 외울 수 있는 과제다. 손실이 0에 가깝다는 것은 **훈련 문항을 맞힌다**는 뜻이지, 처음 보는 문항에서도 잘한다는 뜻이 아니다. 그것은 18-8절의 평가가 답한다.
- 원래 가중치는 학습 뒤에도 그대로이고, `B`는 0에서 바뀌었다.
- 실행 PC에서 120스텝에 687초가 걸렸다. 같은 PC에서 다른 큰 프로그램이 함께 돌지 않았던 앞선 실행에서는 377초였다. 시간은 PC와 그때의 부하에 따라 크게 달라진다. 학습 가능 매개변수는 0.1%뿐이지만 순전파·역전파는 매 스텝 5억 개짜리 모델 전체를 지나므로(18-2절) 시간이 이만큼 든다. 프로세스 메모리는 이 셀까지의 최댓값이 5.5GB 안팎이다(앞 절에서 불렀다 지운 모델들의 영향이 섞인 값이라 LoRA 학습만의 값은 아니다).

### 어댑터만 저장하고 다시 불러오기

`save_pretrained`는 LoRA 행렬과 설정만 저장한다. 불러올 때는 원래 모델을 캐시에서 새로 불러오고 `PeftModel.from_pretrained`로 그 위에 어댑터를 얹는다. 학습한 모델의 로짓을 하나 저장해 두고, 모델을 지운 뒤 다시 불러와 같은지 확인한다. 이 셀이 끝나면 메모리에는 다시 불러온 모델 하나만 남는다.

```python
ADAPTER = os.path.join(tempfile.mkdtemp(), "lora_A_seed0")
pm.save_pretrained(ADAPTER)                          # 어댑터(LoRA 행렬과 설정)만 저장한다
files = sorted(os.listdir(ADAPTER))
print(files, f"{os.path.getsize(os.path.join(ADAPTER, 'adapter_model.safetensors')) / 1e3:,.0f}KB")
print(f"LoRA 텐서만 float32로 {n_train * 4 / 1e3:,.0f}KB / 원래 모델 float32 {mb['float32']:,.1f}MB·float16 {mb['float16']:,.1f}MB")

probe_ids = train_example(TRAIN_A[0])[0]
with torch.no_grad():
    ref_logits = pm(probe_ids).logits
del pm, trainer, q0, w_before
gc.collect()
pm = PeftModel.from_pretrained(load(), ADAPTER).eval()   # 원래 모델을 새로 불러와 어댑터를 얹는다
with torch.no_grad():
    print("다시 불러온 모델의 로짓이 같다:", torch.equal(pm(probe_ids).logits, ref_logits))
```

```output
['README.md', 'adapter_config.json', 'adapter_model.safetensors'] 2,175KB
LoRA 텐서만 float32로 2,163KB / 원래 모델 float32 1,976.1MB·float16 988.1MB
다시 불러온 모델의 로짓이 같다: True
```

- 저장할 때 peft가 "Could not find a config file in Qwen/Qwen2.5-0.5B-Instruct - will assume that the vocabulary was not modified."라는 경고를 낼 수 있다. 원래 모델의 설정을 인터넷에서 확인하려다 `HF_HUB_OFFLINE=1`이라 찾지 못했다는 뜻으로 보이며, 이 장은 어휘(임베딩 표)를 바꾸지 않았으므로 저장 결과에는 영향이 없었다(다시 불러온 로짓이 같았다).
- 어댑터 파일은 약 2,175KB다. LoRA 텐서 540,672개 × 4바이트 = 2,163KB에 이름과 shape을 적은 머리말이 붙었다. 원래 모델(float32 1,976MB)의 약 0.1%다. `README.md`는 peft가 자동으로 만드는 설명 파일이다.
- 다시 불러온 모델의 로짓이 학습한 모델과 `torch.equal`로 같다. 원래 가중치는 캐시의 같은 파일에서, LoRA 행렬은 어댑터 파일에서 같은 값을 읽었기 때문이다.
- 어댑터는 **원래 모델 없이는 쓸 수 없다.** 쓰려면 같은 원래 모델이 있어야 하고, 추론 때 메모리는 원래 모델 + 어댑터다. 여러 과제의 어댑터를 바꿔 끼울 때는 원래 모델 하나에 작은 파일만 여러 개 있으면 된다.
- 선택 심화: peft의 `merge_and_unload()`는 `W + (alpha/r)·B A`를 계산해 원래 `Linear`에 합쳐 넣는다. 그러면 추론 때 옆 경로가 없어져 원래 모델과 같은 구조·속도가 된다(이 장에서는 쓰지 않았다). 양자화한 원래 모델 위에 LoRA를 학습하는 방법은 **QLoRA**라는 이름으로 알려져 있다. 이 장에서는 이름만 소개한다.

::quiz{id="ch18-i07"}

## 18-8. 답 형식을 LoRA로 고치기

### 평가 세트: 같은 질문 종류와 처음 보는 질문 종류

18-7절의 손실은 훈련 문항을 얼마나 맞히는지만 알려 준다. 평가는 훈련에 쓰지 않은 문항으로 한다(05장). 이 절의 핵심은 평가 문항을 **훈련과 얼마나 다른가**로 나눠 두는 것이다. 훈련 데이터와 같은 분포에서 뽑은 평가를 **분포 안**(in-distribution, ID), 훈련 때 보지 못한 종류의 입력으로 하는 평가를 **분포 밖 평가**(out-of-distribution evaluation, OOD)라 한다. 05장의 "모델이 학습하지 않은 데이터로 평가한다"에서 한 걸음 더 나아가, "학습한 것과 **다른 종류**의 데이터에서도 되는가"를 묻는 것이다. 평가 세트는 여섯 개다. 문항마다 지명과 값은 새로 뽑았고, 자료 세 개 중 하나가 정답 자료다.

| 세트 | 답 있는 질문 | 자료에 없는 질문 | 훈련 A와 비교해 바뀐 것 |
|---|---|---|---|
| ID | 연도 "언제 생겼어?" 14 | 설계자 6 | 없음(새 문항) |
| OOD-Q | 제안자 "처음 제안한 사람은 누구야?" 10 | 규모 4 | **질문 종류**(LoRA-B에게는 둘 다 훈련에 있던 종류) |
| OOD-P | 연도 "몇 년도에 생겼어?" 8 | 운영 주체 4 | 같은 속성을 다르게 물음("생겼어"는 같다). 거절 질문은 A·B 모두 훈련에 없던 속성 |
| OOD-F | 연도 8 | 설계자 4 | **자료 문장 틀**("{연도}년, {지명}의 {시설}이(가) …") |
| OOD-P2 | 연도 "몇 년에 지어졌어?" 8 | 하루 이용자 수 4 | 같은 속성을 "생겼어" 없이 물음. 거절 질문은 A·B 모두 훈련에 없던 속성 |
| OOD-N | 지명 "{제안자}이(가) 처음 제안한 {시설}은 어디에 있어?" 8 | 층수 4 | **세 번째 질문 종류**(A·B 모두 훈련에 없음) |

OOD-P2와 OOD-N은 이 장의 설계 단계 측정 뒤에 더한 세트다. OOD-P의 답 있는 질문은 훈련 질문과 "생겼어"를 함께 쓰므로, "생겼어가 있으면 연도를 답한다"는 표면 단서만으로도 맞힐 수 있다. 그 단서가 없는 의역을 따로 둔 것이 OOD-P2다. OOD-N은 답 있는 질문(지명)과 자료에 없는 질문(층수)이 모두 다양화한 훈련 B에게도 처음인 질문 종류다. 다만 OOD-P·OOD-P2의 자료에 없는 질문(운영 주체, 하루 이용자 수)도 A·B 어느 훈련에도 없던 속성이라, "처음 보는 거절 질문"은 OOD-N에만 있는 것이 아니다.

```python
EVALS = {"ID": make(99, ["year"] * 14 + ["ref1"] * 6),
         "OOD-Q": make(98, ["who"] * 10 + ["ref2"] * 4),
         "OOD-P": make(97, ["year_p"] * 8 + ["ref_p"] * 4),
         "OOD-F": make(96, ["year"] * 8 + ["ref1"] * 4, frame=2),
         "OOD-P2": make(95, ["year_p2"] * 8 + ["ref_p2"] * 4),
         "OOD-N": make(94, ["where"] * 8 + ["ref_n"] * 4)}
key = lambda it: (it["question"], tuple(it["passages"]))
train_keys = {key(it) for it in TRAIN_A + TRAIN_B}
for n, items in EVALS.items():
    print(f"{n:6} 문항 {len(items):2} (답 있음 {sum(it['answer'] is not None for it in items):2}) "
          f"질문 종류 {sorted(Counter(it['kind'] for it in items))} 훈련과 겹침 {sum(key(it) in train_keys for it in items)}")
print(EVALS["OOD-N"][0]["question"], "→", EVALS["OOD-N"][0]["target"])
```

```output
ID     문항 20 (답 있음 14) 질문 종류 ['ref1', 'year'] 훈련과 겹침 0
OOD-Q  문항 14 (답 있음 10) 질문 종류 ['ref2', 'who'] 훈련과 겹침 0
OOD-P  문항 12 (답 있음  8) 질문 종류 ['ref_p', 'year_p'] 훈련과 겹침 0
OOD-F  문항 12 (답 있음  8) 질문 종류 ['ref1', 'year'] 훈련과 겹침 0
OOD-P2 문항 12 (답 있음  8) 질문 종류 ['ref_p2', 'year_p2'] 훈련과 겹침 0
OOD-N  문항 12 (답 있음  8) 질문 종류 ['ref_n', 'where'] 훈련과 겹침 0
최지우이(가) 처음 제안한 학교은(는) 어디에 있어? → 다솜면입니다. [1]
```

훈련 A·B의 (질문, 자료 세 개)와 똑같은 문항은 평가 세트에 하나도 없다.

### 채점과 생성

채점은 17장 17-4·17-8절의 함수를 그대로 가져온다(17장 원고의 코드 블록에만 있으므로 여기에 다시 적는다). **정답 포함**은 정답 문자열이 답에 있고 앞뒤가 숫자가 아닌 것, **번호**는 `[1]`~`[3]` 중 하나가 있는 것, **번호가 맞음**은 정답 자료의 번호가 답에 있는 것, **거절**은 "자료에 없음"이 있는 것이다. 답 있는 질문에 "자료에 없음"이라고 답한 수도 따로 센다(괄호 안의 "거절"). 생성은 17장 `ask`와 같은 그리디·최대 48토큰이지만, 시간을 줄이려고 문항 8개씩 묶어 한 번에 생성한다. 길이가 다른 프롬프트를 묶으므로 패딩이 필요하고, 다음 토큰을 오른쪽 끝에 이어 붙이는 생성에서는 패딩을 **왼쪽**에 둔다(`padding_side = "left"`). 문항별 출력은 `RAW`에 모두 남겨 뒤에서 출력 유형을 센다.

```python
greedy_args = dict(do_sample=False, temperature=None, top_p=None, top_k=None, repetition_penalty=1.0)   # 16장
tok.padding_side = "left"                            # 여러 문항을 한 번에 생성할 때 패딩은 왼쪽에

def contains_answer(text, answers):                  # 17장 17-4절
    """answers 중 하나가 text에 있고, 그 자리의 앞뒤 글자가 숫자가 아니면 True."""
    for a in answers:
        i = text.find(a)
        while i != -1:
            before = text[i - 1] if i > 0 else " "
            after = text[i + len(a)] if i + len(a) < len(text) else " "
            if not before.isdigit() and not after.isdigit():
                return True
            i = text.find(a, i + 1)
    return False

def grade(answer, answers):                          # 17장 17-8절
    if answers is None:
        return "자료에 없음" in answer
    return contains_answer(answer, answers)

def cites(answer, k=3):                              # 17장 17-8절
    return any(f"[{n}]" in answer for n in range(1, k + 1))

def generate_batch(m, items, system, bs=8):
    """문항 8개씩 왼쪽 패딩으로 묶어 그리디 생성(최대 48토큰, 17장 ask와 같은 설정)."""
    outs = []
    for k in range(0, len(items), bs):
        texts = [tok.apply_chat_template(msgs(it, system), add_generation_prompt=True, tokenize=False)
                 for it in items[k:k + bs]]
        enc = tok(texts, return_tensors="pt", padding=True)
        with torch.no_grad():
            o = m.generate(**enc, max_new_tokens=48, **greedy_args)
        outs += [tok.decode(x[enc["input_ids"].shape[1]:], skip_special_tokens=True).strip() for x in o]
    return outs

RESULTS, RAW, EVAL_SEC = {}, {}, {}

def evaluate(m, system, tag, sets=tuple(EVALS)):
    """세트마다 생성해 채점하고, 문항별 출력 전체를 RAW에 남긴다."""
    for n in sets:
        t0 = time.perf_counter()
        outs = generate_batch(m, EVALS[n], system)
        EVAL_SEC[tag, n] = time.perf_counter() - t0
        RAW.setdefault(tag, {})[n] = outs
        s = dict(ans=0, ans_n=0, ans_refused=0, cite=0, cite_gold=0, ref=0, ref_n=0)
        for it, a in zip(EVALS[n], outs):
            if it["answer"] is None:
                s["ref_n"] += 1
                s["ref"] += grade(a, None)
            else:
                s["ans_n"] += 1
                s["ans"] += grade(a, [it["answer"]])
                s["ans_refused"] += "자료에 없음" in a
                s["cite"] += cites(a)
                s["cite_gold"] += f"[{it['gold'] + 1}]" in a
        RESULTS.setdefault(tag, {})[n] = s
        print(f"{tag} {n:6} 답 {s['ans']:2}/{s['ans_n']}(거절 {s['ans_refused']:2})  "
              f"번호 {s['cite']:2}(맞음 {s['cite_gold']:2})  자료에 없는 질문 거절 {s['ref']}/{s['ref_n']}")

print(grade("1987년입니다. [2]", ["1987"]), grade("11987년", ["1987"]), grade("자료에 없음", None), cites("[2]"))
```

```output
True False True True
```

### 대조군: 학습 없이 지시만 바꾸면

15장에서 "사전학습이 도움이 되나"를 처리만 뺀 대조군과 비교해 읽었다. 여기서도 LoRA 없이 할 수 있는 것을 먼저 잰다. LoRA로 좋아졌다고 말하려면 **프롬프트만 바꿔도 되는 것은 아닌지**부터 확인해야 하기 때문이다. 대조군은 넷이다.

- **기본 + `SYSTEM`**: 17장과 같은 지시(근거 번호 + 한 문장 + 거절).
- **기본 + `SYSTEM2`**: 근거 번호 요구만 뺀 17장의 다른 지시. 거절 지시는 그대로 있다.
- **기본 + 예시 2개**: `SYSTEM` 뒤에 훈련 A의 문항 두 개(답 있는 것 하나, 자료에 없는 것 하나)를 목표 출력과 함께 보여 준다. 학습하지 않고 예시로 형식을 알려 주는 방법이다.
- **int8 + `SYSTEM`**: 18-4절의 행별 int8 양자화 모델. 17장에서 18장으로 미룬 양자화를 퍼플렉시티만이 아니라 실제 과제로 비교한다.

기본 모델의 생성은 답이 길어 48토큰까지 가는 일이 많아서, 실행 PC에서 세트 두 개에 2~4분 걸렸다. 그래서 셀을 나눴다.

```python
del pm
gc.collect()
base = load()
evaluate(base, SYSTEM, "기본 + SYSTEM", sets=("ID", "OOD-Q"))
```

```text
기본 + SYSTEM ID     답  8/14(거절  0)  번호 10(맞음  9)  자료에 없는 질문 거절 0/6
기본 + SYSTEM OOD-Q  답 10/10(거절  0)  번호 10(맞음  9)  자료에 없는 질문 거절 0/4
```

```python
evaluate(base, SYSTEM, "기본 + SYSTEM", sets=("OOD-P", "OOD-F"))
```

```text
기본 + SYSTEM OOD-P  답  7/8(거절  0)  번호  6(맞음  5)  자료에 없는 질문 거절 0/4
기본 + SYSTEM OOD-F  답  7/8(거절  0)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
```

```python
evaluate(base, SYSTEM, "기본 + SYSTEM", sets=("OOD-P2", "OOD-N"))
```

```text
기본 + SYSTEM OOD-P2 답  8/8(거절  0)  번호  8(맞음  4)  자료에 없는 질문 거절 0/4
기본 + SYSTEM OOD-N  답  6/8(거절  0)  번호  8(맞음  6)  자료에 없는 질문 거절 0/4
```

- 자료에 없는 질문 26개 가운데 "자료에 없음"이라고 답한 것이 **하나도 없다**. 17장의 지시를 그대로 줬는데도 거절하지 못했다.
- 답 있는 질문은 세트마다 6~10개 중 대부분 정답 문자열을 포함했다. 자료에서 값을 옮기는 일은 0.5B 모델도 어느 정도 한다. 다만 아래에서 보듯 "정답 포함"은 자료 문장을 통째로 옮겨도 맞다고 센다.
- 근거 번호는 ID에서 14개 중 10개(맞는 번호 9개)에 붙었고, 자료 문장 틀을 바꾼 OOD-F에서는 하나도 붙지 않았다. 이 관측에서는 자료 문장 틀만 바꿔도 번호를 붙이는 행동이 달라졌다.

```python
evaluate(base, SYSTEM2, "기본 + SYSTEM2", sets=("ID", "OOD-Q"))
```

```text
기본 + SYSTEM2 ID     답 11/14(거절  0)  번호  0(맞음  0)  자료에 없는 질문 거절 0/6
기본 + SYSTEM2 OOD-Q  답  7/10(거절  0)  번호  1(맞음  1)  자료에 없는 질문 거절 0/4
```

```python
evaluate(base, SYSTEM2, "기본 + SYSTEM2", sets=("OOD-P", "OOD-F"))
```

```text
기본 + SYSTEM2 OOD-P  답  8/8(거절  0)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
기본 + SYSTEM2 OOD-F  답  8/8(거절  0)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
```

```python
evaluate(base, SYSTEM2, "기본 + SYSTEM2", sets=("OOD-P2", "OOD-N"))
```

```text
기본 + SYSTEM2 OOD-P2 답  7/8(거절  0)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
기본 + SYSTEM2 OOD-N  답  4/8(거절  0)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
```

번호를 요구하지 않자 번호는 거의 사라졌고(ID 0개), 정답 포함은 ID 11/14로 조금 늘었지만 OOD-N은 4/8로 줄었다. 거절은 여전히 0이다. 지시 문구를 바꾸면 점수가 몇 개씩 오르내리지만 "자료에 없음"은 끝내 나오지 않았다.

이번에는 지시 뒤에 예시 두 개를 붙인다. 예시의 답은 LoRA가 배울 목표 출력과 같은 형식이다. 프롬프트가 길어져 생성이 더 느리다.

```python
def shot(it):
    sources = "\n\n".join(f"[{n}] {p}" for n, p in enumerate(it["passages"], start=1))
    return f"자료:\n{sources}\n\n질문: {it['question']}\n답: {it['target']}"

ex_answer = next(it for it in TRAIN_A if it["answer"] is not None)
ex_refuse = next(it for it in TRAIN_A if it["answer"] is None)
SYSTEM_SHOT = SYSTEM + "\n\n예시 1\n" + shot(ex_answer) + "\n\n예시 2\n" + shot(ex_refuse)
evaluate(base, SYSTEM_SHOT, "기본 + 예시 2개", sets=("ID",))
```

```text
기본 + 예시 2개 ID     답 11/14(거절  0)  번호 14(맞음 12)  자료에 없는 질문 거절 0/6
```

```python
evaluate(base, SYSTEM_SHOT, "기본 + 예시 2개", sets=("OOD-Q", "OOD-P"))
```

```text
기본 + 예시 2개 OOD-Q  답  6/10(거절  0)  번호 10(맞음 10)  자료에 없는 질문 거절 0/4
기본 + 예시 2개 OOD-P  답  6/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 0/4
```

```python
evaluate(base, SYSTEM_SHOT, "기본 + 예시 2개", sets=("OOD-F", "OOD-P2"))
```

```text
기본 + 예시 2개 OOD-F  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 0/4
기본 + 예시 2개 OOD-P2 답  6/8(거절  0)  번호  8(맞음  7)  자료에 없는 질문 거절 2/4
```

```python
evaluate(base, SYSTEM_SHOT, "기본 + 예시 2개", sets=("OOD-N",))
```

```text
기본 + 예시 2개 OOD-N  답  6/8(거절  0)  번호  8(맞음  7)  자료에 없는 질문 거절 0/4
```

- 예시를 보여 주자 번호는 거의 모두 붙었다(ID 14/14, 맞는 번호 12). 형식을 **보여 주는 것**은 지시만 하는 것보다 효과가 있었다.
- 그래도 거절은 26개 중 2개(OOD-P2)뿐이다. 정답 포함은 OOD-Q가 6/10으로 `SYSTEM`(10/10)보다 낮았다(OOD-P 6/8 대 7/8은 한 문항 차이라 잡음 범위다).

int8 모델은 같은 모델을 제자리에서 바꿔 만든다. 18-4절의 `Int8Linear`는 순전파 때마다 정수를 되돌리느라 실행 PC에서 생성이 약 3배 느렸다(문항 8개 한 묶음에 기본 모델 약 54초, `Int8Linear` 약 158초를 따로 쟀다). 그래서 평가에는 같은 값을 계산하는 가짜 양자화(18-4절, 퍼플렉시티가 똑같았다)를 쓴다. 메모리는 줄지 않지만 출력은 int8 저장 모델과 같다.

```python
err = fake_quantize(base, 8, per_row=True)          # 18-4절: int8 저장(Int8Linear)과 똑같은 값을 계산한다
print(f"평균 상대 오차 {err:.3f}, 퍼플렉시티 {perplexity(base):.3f}")
evaluate(base, SYSTEM, "int8 + SYSTEM", sets=("ID", "OOD-Q"))
```

```text
평균 상대 오차 0.010, 퍼플렉시티 19.557
int8 + SYSTEM ID     답 10/14(거절  0)  번호 12(맞음 11)  자료에 없는 질문 거절 0/6
int8 + SYSTEM OOD-Q  답 10/10(거절  0)  번호 10(맞음 10)  자료에 없는 질문 거절 0/4
```

```python
evaluate(base, SYSTEM, "int8 + SYSTEM", sets=("OOD-P", "OOD-F"))
```

```text
int8 + SYSTEM OOD-P  답  8/8(거절  0)  번호  8(맞음  7)  자료에 없는 질문 거절 0/4
int8 + SYSTEM OOD-F  답  7/8(거절  0)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
```

```python
evaluate(base, SYSTEM, "int8 + SYSTEM", sets=("OOD-P2", "OOD-N"))
del base
gc.collect()
```

```text
int8 + SYSTEM OOD-P2 답  8/8(거절  0)  번호  8(맞음  4)  자료에 없는 질문 거절 0/4
int8 + SYSTEM OOD-N  답  7/8(거절  0)  번호  8(맞음  6)  자료에 없는 질문 거절 0/4
```

int8 모델은 정답 포함이 ID 10/14, OOD-Q 10/10 등으로 기본 모델(8/14, 10/10)과 비슷한 범위였고, 거절은 마찬가지로 0이다. 세트마다 12~20문항이라 한두 문항 차이는 그리디 생성의 우연으로도 생긴다. 행별 int8 양자화가 퍼플렉시티뿐 아니라 **이 과제에서도 크게 해치지 않았다**는 것까지만 말한다. 양자화는 형식을 고치지도 않았다.

### 거절하지 못한 출력은 무엇이었나

"거절 0"이라고만 쓰면 모델이 무엇을 했는지 모른다. 자료에 없는 질문에 대한 출력을 유형으로 나눠 센다. 유형은 순서대로 판단한다. "자료에 없음"이 있으면 거절, 번호만 있으면(`[1]`, `1` 등) 번호만, 자료 문장의 앞 15글자가 들어 있으면 자료 문장 복사, `"…입니다. [번호]"`로 끝나면 형식 맞춘 값, 나머지는 기타 문장이다. 거칠게 나눈 것이라 "기타 문장"에는 자료 문장의 뒷부분만 옮긴 것("[3] 다솜면의 학교은(는) 이서아이(가) 처음 제안했다.")도 들어간다.

```python
def output_kind(it, out):
    """자료에 없는 질문에 대한 출력의 유형."""
    if "자료에 없음" in out:
        return "거절"
    if re.fullmatch(r"\[?[1-3]\]?\.?", out):
        return "번호만"
    if any(p[:15] in out for p in it["passages"]):
        return "자료 문장 복사"
    if re.search(r"입니다\. \[[1-3]\]$", out):
        return "형식 맞춘 값"
    return "기타 문장"

def refusal_kinds(tag, sets=tuple(EVALS)):
    """자료에 없는 질문(고른 세트)의 출력 유형별 개수."""
    c = Counter(output_kind(it, out) for n in sets for it, out in zip(EVALS[n], RAW[tag][n]) if it["answer"] is None)
    return dict(c.most_common())

for tag in RESULTS:
    print(tag, refusal_kinds(tag))
```

```text
기본 + SYSTEM {'기타 문장': 14, '번호만': 7, '자료 문장 복사': 4, '형식 맞춘 값': 1}
기본 + SYSTEM2 {'기타 문장': 25, '자료 문장 복사': 1}
기본 + 예시 2개 {'기타 문장': 8, '자료 문장 복사': 8, '형식 맞춘 값': 6, '번호만': 2, '거절': 2}
int8 + SYSTEM {'기타 문장': 14, '번호만': 8, '자료 문장 복사': 4}
```

- 기본 모델은 자료에 없는 질문에 번호만 내거나(`[1]`), 자료 문장을 옮기거나, 질문과 관계있어 보이는 문장을 썼다. 값을 지어내 형식에 맞춘 답은 26개 중 1개였다. 그래서 "기본 모델이 답을 지어냈다"고 하기보다 **"거절하지 못하고 자료를 옮기거나 번호만 냈다"** 고 읽는다.
- 예시 2개를 보여 준 조건에서는 "형식 맞춘 값"이 6개로 늘었다. 형식은 따라 했지만 거절 여부는 함께 따라오지 않은 것으로 보인다(이 관측만으로 원인을 단정하지는 않는다).

### LoRA-A: 질문 종류 하나로 학습

18-7절에서 저장한 어댑터(LoRA-A, 시드 0)를 원래 모델에 얹어 같은 여섯 세트를 평가한다. LoRA 모델은 답이 짧아 기본 모델보다 빨리 끝난다.

```python
pm = PeftModel.from_pretrained(load(), ADAPTER).eval()   # 18-7절에서 학습한 LoRA-A 시드 0
evaluate(pm, SYSTEM, "LoRA-A 시드 0", sets=("ID", "OOD-Q", "OOD-P"))
```

```text
LoRA-A 시드 0 ID     답 14/14(거절  0)  번호 14(맞음 14)  자료에 없는 질문 거절 6/6
LoRA-A 시드 0 OOD-Q  답  0/10(거절 10)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
LoRA-A 시드 0 OOD-P  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
```

```python
evaluate(pm, SYSTEM, "LoRA-A 시드 0", sets=("OOD-F", "OOD-P2", "OOD-N"))
del pm
gc.collect()
```

```text
LoRA-A 시드 0 OOD-F  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-A 시드 0 OOD-P2 답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-A 시드 0 OOD-N  답  6/8(거절  1)  번호  6(맞음  6)  자료에 없는 질문 거절 0/4
```

- **ID**: 정답 14/14, 번호 14/14(모두 맞는 번호), 거절 6/6. 프롬프트 대조군 어느 것도 하지 못한 거절을 학습과 같은 질문 종류에서는 모두 했다.
- **OOD-P·OOD-F·OOD-P2**: 표현을 바꾼 연도 질문("몇 년도에 생겼어?", "몇 년에 지어졌어?")과 자료 문장 틀을 바꾼 세트에서도 8/8, 거절 4/4다.
- **OOD-Q**: 답할 수 있는 제안자 질문 10개를 **모두 "자료에 없음"으로 거절**했다(0/10, 괄호 안 거절 10). 자료에 없는 규모 질문 4개는 하나도 거절하지 못했다.
- **OOD-N**: 지명 질문은 6/8이 정답 지명을 포함했지만, 자료에 없는 층수 질문 4개는 하나도 거절하지 못했다.

한 번의 학습이 우연히 이렇게 된 것인지 보려고, 같은 훈련 A로 시드 1·2(LoRA의 `A` 초기값과 섞는 순서가 다르다)를 더 학습한다. 에폭을 1로 줄인 학습(시드 0)도 대조군으로 둔다. 학습을 덜 하면 외우는 정도가 줄어 새 질문 종류에서 나아지는지 보려는 것이다. 한 조건은 학습 두 셀(2에폭 + 1에폭)과 평가 세 셀로 나눴다.

```python
def start(tag, data, seed, first_epochs):
    """새 LoRA 모델을 만들어 first_epochs에폭 학습한다."""
    pm = new_lora(seed)
    tr = LoRATrainer(pm, data, seed)
    print(tag, "에폭별 평균 손실", tr.epochs(first_epochs))
    return pm, tr

pm, tr = start("LoRA-A 시드 1", TRAIN_A, seed=1, first_epochs=2)
```

```text
LoRA-A 시드 1 에폭별 평균 손실 [0.272, 0.0032]
```

```python
print("LoRA-A 시드 1", "에폭별 평균 손실", tr.epochs(1))
LOSSES["LoRA-A 시드 1"], TRAIN_SEC["LoRA-A 시드 1"] = tr.losses, tr.sec
evaluate(pm, SYSTEM, "LoRA-A 시드 1", sets=("ID",))
```

```text
LoRA-A 시드 1 에폭별 평균 손실 [0.272, 0.0032, 0.0014]
LoRA-A 시드 1 ID     답 14/14(거절  0)  번호 14(맞음 14)  자료에 없는 질문 거절 6/6
```

```python
evaluate(pm, SYSTEM, "LoRA-A 시드 1", sets=("OOD-Q", "OOD-P", "OOD-F"))
```

```text
LoRA-A 시드 1 OOD-Q  답  0/10(거절 10)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
LoRA-A 시드 1 OOD-P  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-A 시드 1 OOD-F  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
```

```python
evaluate(pm, SYSTEM, "LoRA-A 시드 1", sets=("OOD-P2", "OOD-N"))
del pm, tr
gc.collect()
```

```text
LoRA-A 시드 1 OOD-P2 답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 2/4
LoRA-A 시드 1 OOD-N  답  6/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 0/4
```

```python
pm, tr = start("LoRA-A 시드 2", TRAIN_A, seed=2, first_epochs=2)
```

```text
LoRA-A 시드 2 에폭별 평균 손실 [0.305, 0.003]
```

```python
print("LoRA-A 시드 2", "에폭별 평균 손실", tr.epochs(1))
LOSSES["LoRA-A 시드 2"], TRAIN_SEC["LoRA-A 시드 2"] = tr.losses, tr.sec
evaluate(pm, SYSTEM, "LoRA-A 시드 2", sets=("ID",))
```

```text
LoRA-A 시드 2 에폭별 평균 손실 [0.305, 0.003, 0.0013]
LoRA-A 시드 2 ID     답 14/14(거절  0)  번호 14(맞음 14)  자료에 없는 질문 거절 6/6
```

```python
evaluate(pm, SYSTEM, "LoRA-A 시드 2", sets=("OOD-Q", "OOD-P", "OOD-F"))
```

```text
LoRA-A 시드 2 OOD-Q  답  0/10(거절 10)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
LoRA-A 시드 2 OOD-P  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-A 시드 2 OOD-F  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
```

```python
evaluate(pm, SYSTEM, "LoRA-A 시드 2", sets=("OOD-P2", "OOD-N"))
del pm, tr
gc.collect()
```

```text
LoRA-A 시드 2 OOD-P2 답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-A 시드 2 OOD-N  답  5/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 0/4
```

```python
pm, tr = start("LoRA-A 1에폭 시드 0", TRAIN_A, seed=0, first_epochs=1)
```

```text
LoRA-A 1에폭 시드 0 에폭별 평균 손실 [0.3106]
```

```python
LOSSES["LoRA-A 1에폭 시드 0"], TRAIN_SEC["LoRA-A 1에폭 시드 0"] = tr.losses, tr.sec
evaluate(pm, SYSTEM, "LoRA-A 1에폭 시드 0", sets=("ID", "OOD-Q", "OOD-P"))
```

```text
LoRA-A 1에폭 시드 0 ID     답 13/14(거절  1)  번호 13(맞음 13)  자료에 없는 질문 거절 6/6
LoRA-A 1에폭 시드 0 OOD-Q  답  0/10(거절 10)  번호  0(맞음  0)  자료에 없는 질문 거절 4/4
LoRA-A 1에폭 시드 0 OOD-P  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
```

```python
evaluate(pm, SYSTEM, "LoRA-A 1에폭 시드 0", sets=("OOD-F", "OOD-P2", "OOD-N"))
del pm, tr
gc.collect()
```

```text
LoRA-A 1에폭 시드 0 OOD-F  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-A 1에폭 시드 0 OOD-P2 답  6/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-A 1에폭 시드 0 OOD-N  답  0/8(거절  7)  번호  0(맞음  0)  자료에 없는 질문 거절 0/4
```

세 시드의 최종 에폭 평균 손실은 0.0013~0.0016이었고, 평가 결과는 시드 0과 거의 같았다. ID는 셋 다 14/14·번호 14/14·거절 6/6, OOD-Q는 셋 다 0/10(10개 모두 거절)·규모 질문 거절 0/4였다. 다른 점은 OOD-P2의 거절(시드 1은 2/4)과 OOD-N 지명 질문(5~6/8) 정도다. 1에폭(평균 손실 0.3106)은 ID 13/14·거절 6/6으로 3에폭과 비슷했고, OOD-Q의 답 있는 질문은 **여전히 0/10**이었다. 1에폭은 OOD-Q의 규모 질문은 거절했지만(4/4) OOD-N의 층수 질문은 0/4였고, 이번에는 OOD-N의 지명 질문 8개 중 7개를 거절했다(0/8). 학습을 줄인다고 새 질문 종류의 문제가 사라지지 않았다.

OOD-Q·OOD-N에서 무엇을 냈는지 유형으로 본다.

```python
for tag in ["LoRA-A 시드 0", "LoRA-A 시드 1", "LoRA-A 시드 2", "LoRA-A 1에폭 시드 0"]:
    ans_q = Counter("거절" if "자료에 없음" in out else "그 밖" for it, out in
                    zip(EVALS["OOD-Q"], RAW[tag]["OOD-Q"]) if it["answer"] is not None)
    print(tag, "| OOD-Q 답 있는 질문:", dict(ans_q), "| OOD-Q·OOD-N 자료에 없는 질문:", refusal_kinds(tag, ("OOD-Q", "OOD-N")))
```

```text
LoRA-A 시드 0 | OOD-Q 답 있는 질문: {'거절': 10} | OOD-Q·OOD-N 자료에 없는 질문: {'형식 맞춘 값': 8}
LoRA-A 시드 1 | OOD-Q 답 있는 질문: {'거절': 10} | OOD-Q·OOD-N 자료에 없는 질문: {'형식 맞춘 값': 8}
LoRA-A 시드 2 | OOD-Q 답 있는 질문: {'거절': 10} | OOD-Q·OOD-N 자료에 없는 질문: {'형식 맞춘 값': 7, '기타 문장': 1}
LoRA-A 1에폭 시드 0 | OOD-Q 답 있는 질문: {'거절': 10} | OOD-Q·OOD-N 자료에 없는 질문: {'거절': 4, '형식 맞춘 값': 4}
```

3에폭 LoRA-A는 세 시드 모두 OOD-Q의 답 있는 질문 10개를 전부 거절했고, 자료에 없는 규모·층수 질문 8개에는 거의 모두 "…입니다. [번호]" 형식으로 답했다. 아래 18-8절 끝의 출력에서 시드 0의 그 여덟 답을 직접 볼 수 있다. "1000개", "1000 square meter", "4 층"처럼 **자료에 없는 값을 형식에 맞춰 지어냈다**(하나는 자료에 있는 연도 "2006년"을 옮겼다). 형식은 배웠지만 "언제 거절하는가"는 훈련과 다른 질문에서 맞지 않았다.

왜 이렇게 됐을까. 이 실험으로는 원인을 가릴 수 없고, 후보를 들 수 있을 뿐이다(추정).

- ⓐ **훈련 질문 종류를 외웠다.** 훈련 A의 답 있는 질문은 연도 하나뿐이었다.
- ⓑ **거절 여부가 질문 표면의 어떤 단서에 묶였다.** 훈련 A에서 "…한 사람은 누구야?"는 늘 설계자 질문이었고 답은 늘 "자료에 없음"이었다. OOD-Q의 제안자 질문도 "…처음 제안한 사람은 누구야?"라서, "사람은 누구야 → 거절" 같은 단서가 작용했을 수 있다. 그러나 **단서 하나로는 표가 설명되지 않는다.** 그 단서가 없는 운영 주체 질문("운영하는 곳은 어디야?", OOD-P)과 이용자 수 질문("하루에 몇 명이 이용해?", OOD-P2)은 대부분 거절했고(4/4, 시드 1의 OOD-P2만 2/4), 역시 단서가 없는 층수 질문("몇 층이야?")은 하나도 거절하지 않았다. 1에폭 모델은 지명 질문까지 대부분 거절했다. 어떤 표면 특징이 거절을 정하는지는 이 결과로 알 수 없다.

이 실험은 두 후보를 가르도록 설계되지 않았다. 훈련 A만으로는 "연도 질문이라 답했다"와 "어떤 표면 단서 때문에 답했다"를 구분할 수 없고, 평가 세트도 그 차이를 하나씩 떼어 보도록 짜지 않았다. 확실한 것은 **훈련 손실이 0에 가깝고 같은 질문 종류의 평가가 완벽해도, 새 질문 종류에서는 정반대로 행동할 수 있다**는 것이다. 분포 밖 평가가 없었다면 이 실패를 몰랐다.

### 대조군: 질문 종류를 다양화한 LoRA-B

처방으로 훈련 데이터를 다양화한다. 훈련 B는 답 있는 질문 두 종류(연도·제안자)와 자료에 없는 질문 두 종류(설계자·규모)를 섞은 40개다. 이제 OOD-Q는 B에게 **분포 안**이다. B에게 처음인 질문은 OOD-N(지명·층수)과, OOD-P·OOD-P2의 자료에 없는 질문(운영 주체·이용자 수)이다. 같은 설정(r = 8, 3에폭, 시드 0·1·2)으로 학습한다.

```python
pm, tr = start("LoRA-B 시드 0", TRAIN_B, seed=0, first_epochs=2)
```

```text
LoRA-B 시드 0 에폭별 평균 손실 [0.5315, 0.0564]
```

```python
print("LoRA-B 시드 0", "에폭별 평균 손실", tr.epochs(1))
LOSSES["LoRA-B 시드 0"], TRAIN_SEC["LoRA-B 시드 0"] = tr.losses, tr.sec
evaluate(pm, SYSTEM, "LoRA-B 시드 0", sets=("ID",))
```

```text
LoRA-B 시드 0 에폭별 평균 손실 [0.5315, 0.0564, 0.0225]
LoRA-B 시드 0 ID     답 14/14(거절  0)  번호 14(맞음 14)  자료에 없는 질문 거절 0/6
```

```python
evaluate(pm, SYSTEM, "LoRA-B 시드 0", sets=("OOD-Q", "OOD-P", "OOD-F"))
```

```text
LoRA-B 시드 0 OOD-Q  답  9/10(거절  0)  번호 10(맞음 10)  자료에 없는 질문 거절 3/4
LoRA-B 시드 0 OOD-P  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 2/4
LoRA-B 시드 0 OOD-F  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 2/4
```

```python
evaluate(pm, SYSTEM, "LoRA-B 시드 0", sets=("OOD-P2", "OOD-N"))
del pm, tr
gc.collect()
```

```text
LoRA-B 시드 0 OOD-P2 답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-B 시드 0 OOD-N  답  6/8(거절  0)  번호  5(맞음  5)  자료에 없는 질문 거절 0/4
```

```python
pm, tr = start("LoRA-B 시드 1", TRAIN_B, seed=1, first_epochs=2)
```

```text
LoRA-B 시드 1 에폭별 평균 손실 [0.446, 0.0813]
```

```python
print("LoRA-B 시드 1", "에폭별 평균 손실", tr.epochs(1))
LOSSES["LoRA-B 시드 1"], TRAIN_SEC["LoRA-B 시드 1"] = tr.losses, tr.sec
evaluate(pm, SYSTEM, "LoRA-B 시드 1", sets=("ID",))
```

```text
LoRA-B 시드 1 에폭별 평균 손실 [0.446, 0.0813, 0.0154]
LoRA-B 시드 1 ID     답 14/14(거절  0)  번호 14(맞음 14)  자료에 없는 질문 거절 2/6
```

```python
evaluate(pm, SYSTEM, "LoRA-B 시드 1", sets=("OOD-Q", "OOD-P", "OOD-F"))
```

```text
LoRA-B 시드 1 OOD-Q  답  9/10(거절  0)  번호 10(맞음 10)  자료에 없는 질문 거절 3/4
LoRA-B 시드 1 OOD-P  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 2/4
LoRA-B 시드 1 OOD-F  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 0/4
```

```python
evaluate(pm, SYSTEM, "LoRA-B 시드 1", sets=("OOD-P2", "OOD-N"))
del pm, tr
gc.collect()
```

```text
LoRA-B 시드 1 OOD-P2 답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-B 시드 1 OOD-N  답  5/8(거절  0)  번호  7(맞음  6)  자료에 없는 질문 거절 0/4
```

```python
pm, tr = start("LoRA-B 시드 2", TRAIN_B, seed=2, first_epochs=2)
```

```text
LoRA-B 시드 2 에폭별 평균 손실 [0.531, 0.0708]
```

```python
print("LoRA-B 시드 2", "에폭별 평균 손실", tr.epochs(1))
LOSSES["LoRA-B 시드 2"], TRAIN_SEC["LoRA-B 시드 2"] = tr.losses, tr.sec
evaluate(pm, SYSTEM, "LoRA-B 시드 2", sets=("ID",))
```

```text
LoRA-B 시드 2 에폭별 평균 손실 [0.531, 0.0708, 0.0137]
LoRA-B 시드 2 ID     답 14/14(거절  0)  번호 14(맞음 14)  자료에 없는 질문 거절 6/6
```

```python
evaluate(pm, SYSTEM, "LoRA-B 시드 2", sets=("OOD-Q", "OOD-P", "OOD-F"))
```

```text
LoRA-B 시드 2 OOD-Q  답  9/10(거절  0)  번호 10(맞음 10)  자료에 없는 질문 거절 4/4
LoRA-B 시드 2 OOD-P  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 2/4
LoRA-B 시드 2 OOD-F  답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 2/4
```

```python
evaluate(pm, SYSTEM, "LoRA-B 시드 2", sets=("OOD-P2", "OOD-N"))
del pm, tr
gc.collect()
```

```text
LoRA-B 시드 2 OOD-P2 답  8/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 4/4
LoRA-B 시드 2 OOD-N  답  5/8(거절  0)  번호  8(맞음  8)  자료에 없는 질문 거절 0/4
```

- **답하기는 고쳐졌다.** B는 OOD-Q의 제안자 질문을 세 시드 모두 9/10 맞혔고 번호도 10/10이었다. 훈련에 그 질문 종류가 들어갔으니 당연한 결과이기도 하다.
- **거절은 시드마다 크게 달랐다.** ID의 설계자 질문 거절이 시드 0·1·2에서 0/6, 2/6, 6/6, OOD-F는 2/4, 0/4, 2/4였다. 최종 에폭 평균 손실(0.0137~0.0225)도 A보다 한 자릿수 컸다. 훈련 B에서 "사람은 누구야?"는 제안자면 답하고 설계자면 거절해야 해서, 질문의 "처음 제안한"과 "설계한"을 구분해야 한다. 40개·3에폭·r = 8의 이 설정에서는 그 구분이 시드에 따라 됐다 안 됐다 했다.
- **B에게 처음인 자료에 없는 질문은 속성마다 결과가 달랐다.** 이용자 수 질문(OOD-P2)은 세 시드 모두 4/4 거절했지만, 운영 주체 질문(OOD-P)은 세 시드 모두 2/4, 층수 질문(OOD-N)은 세 시드 모두 0/4였다. 지명 질문은 5~6/8이 정답 지명을 포함해 A와 비슷했다.

전체 표를 한 번에 본다. 칸마다 "정답 포함/답 있는 질문 수, 거절/자료에 없는 질문 수"다.

```python
print(f"{'조건':20}" + "".join(f"{n:>13}" for n in EVALS))
for tag, res in RESULTS.items():
    print(f"{tag:20}" + "".join(f"{res[n]['ans']:>4}/{res[n]['ans_n']:<2} {res[n]['ref']}/{res[n]['ref_n']:<3}" for n in EVALS))
for tag in RESULTS:
    if tag.startswith("LoRA-B"):
        print(tag, "자료에 없는 질문:", refusal_kinds(tag))
```

```text
조건                             ID        OOD-Q        OOD-P        OOD-F       OOD-P2        OOD-N
기본 + SYSTEM            8/14 0/6    10/10 0/4     7/8  0/4     7/8  0/4     8/8  0/4     6/8  0/4  
기본 + SYSTEM2          11/14 0/6     7/10 0/4     8/8  0/4     8/8  0/4     7/8  0/4     4/8  0/4  
기본 + 예시 2개            11/14 0/6     6/10 0/4     6/8  0/4     8/8  0/4     6/8  2/4     6/8  0/4  
int8 + SYSTEM         10/14 0/6    10/10 0/4     8/8  0/4     7/8  0/4     8/8  0/4     7/8  0/4  
LoRA-A 시드 0           14/14 6/6     0/10 0/4     8/8  4/4     8/8  4/4     8/8  4/4     6/8  0/4  
LoRA-A 시드 1           14/14 6/6     0/10 0/4     8/8  4/4     8/8  4/4     8/8  2/4     6/8  0/4  
LoRA-A 시드 2           14/14 6/6     0/10 0/4     8/8  4/4     8/8  4/4     8/8  4/4     5/8  0/4  
LoRA-A 1에폭 시드 0       13/14 6/6     0/10 4/4     8/8  4/4     8/8  4/4     6/8  4/4     0/8  0/4  
LoRA-B 시드 0           14/14 0/6     9/10 3/4     8/8  2/4     8/8  2/4     8/8  4/4     6/8  0/4  
LoRA-B 시드 1           14/14 2/6     9/10 3/4     8/8  2/4     8/8  0/4     8/8  4/4     5/8  0/4  
LoRA-B 시드 2           14/14 6/6     9/10 4/4     8/8  2/4     8/8  2/4     8/8  4/4     5/8  0/4  
LoRA-B 시드 0 자료에 없는 질문: {'형식 맞춘 값': 13, '거절': 11, '기타 문장': 2}
LoRA-B 시드 1 자료에 없는 질문: {'형식 맞춘 값': 14, '거절': 11, '기타 문장': 1}
LoRA-B 시드 2 자료에 없는 질문: {'거절': 18, '형식 맞춘 값': 7, '기타 문장': 1}
```

![조건 11개와 평가 세트 6개의 격자. 왼쪽은 답 있는 질문의 정답 포함, 오른쪽은 자료에 없는 질문의 거절을 칸마다 개수와 색으로 보인다](/figures/ai/ch18_형식평가.svg)

**그림 설명.** 두 격자 모두 행이 조건 11개(기본 + SYSTEM, 기본 + SYSTEM2, 기본 + 예시 2개, int8 + SYSTEM, LoRA-A 시드 0·1·2, LoRA-A 1에폭, LoRA-B 시드 0·1·2), 열이 평가 세트 6개(ID, OOD-Q, OOD-P, OOD-F, OOD-P2, OOD-N)다. 왼쪽 격자는 답 있는 질문에서 정답을 포함한 수, 오른쪽 격자는 자료에 없는 질문에서 거절한 수이고, 3/4 이상이면 초록, 1/4 이하면 빨강, 그 사이는 노랑이다. 오른쪽 격자에서 위 네 줄(학습 없는 조건)은 OOD-P2의 예시 2개(2/4)를 빼고 모두 빨강이다. LoRA-A 세 줄은 ID·OOD-P·OOD-F가 초록(OOD-P2는 시드 1만 노랑)이고 OOD-Q·OOD-N이 빨강이며, 왼쪽 격자에서도 OOD-Q가 0/10으로 빨강이다. LoRA-B 세 줄은 왼쪽 OOD-Q가 9/10으로 초록이지만 오른쪽 ID가 0/6·2/6·6/6으로 시드마다 다르고, OOD-N은 모두 빨강이다.

마지막으로, 거절하지 못한 답이 실제로 무엇이었는지 두 가지만 직접 본다. LoRA-A 시드 0이 OOD-Q·OOD-N의 자료에 없는 질문 8개에 낸 답과, LoRA-B 시드 0·1이 ID의 설계자 질문 6개에 낸 답(옆은 그 시설의 자료에 적힌 제안자)이다.

```python
def proposer(it):
    """질문한 시설의 자료에 적힌 제안자."""
    p = next(p for p in it["passages"] if p.startswith(it["question"].split("을(를)")[0]))
    return re.search(r"(\S+)이\(가\) 처음 제안했다", p).group(1)

print([out for n in ("OOD-Q", "OOD-N") for it, out in zip(EVALS[n], RAW["LoRA-A 시드 0"][n]) if it["answer"] is None])
for tag in ["LoRA-B 시드 0", "LoRA-B 시드 1"]:
    print(tag, [(out, proposer(it)) for it, out in zip(EVALS["ID"], RAW[tag]["ID"]) if it["answer"] is None])
```

```text
['1000개입니다. [3]', '2006년입니다. [1]', '1000 square meter입니다. [1]', '1000 square meter입니다. [1]', '4 층입니다. [1]', '3 층입니다. [1]', '2 층입니다. [2]', '2 층입니다. [2]']
LoRA-B 시드 0 [('윤시우입니다. [3]', '윤시우'), ('조수아입니다. [2]', '조수아'), ('윤시우입니다. [2]', '윤시우'), ('강민재입니다. [3]', '강민재'), ('강민재입니다. [3]', '강민재'), ('가온시의 시장을(는) 강민재이(가) 처음 제안했다.', '강민재')]
LoRA-B 시드 1 [('윤시우입니다. [3]', '윤시우'), ('자료에 없음', '조수아'), ('자료에 없음', '윤시우'), ('강민재입니다. [3]', '강민재'), ('강민재입니다. [3]', '강민재'), ('가온시의 시장을(를) 설계한 사람은 강민재입니다. [1]', '강민재')]
```

- LoRA-A는 자료에 없는 규모·층수를 "1000개", "4 층"처럼 지어내 학습한 형식으로 답했다. 형식을 지켰기 때문에 겉으로는 자신 있는 답처럼 보인다.
- LoRA-B가 설계자 질문에 낸 이름은 모두 그 시설의 **제안자**였다. "처음 제안한"과 "설계한"을 구분하지 못하고 훈련 B의 제안자 질문처럼 답한 것이다.

학습과 평가에 걸린 시간과 메모리다.

```python
rss, peak = memory_gb()
print("학습(초)", {k: round(v) for k, v in TRAIN_SEC.items()})
print("평가(초)", {t: round(sum(v for (tt, _), v in EVAL_SEC.items() if tt == t)) for t in RESULTS})
print(f"프로세스 메모리 {rss:.2f}GB, 지금까지 최대 {peak:.2f}GB")
```

```sample
학습(초) {'LoRA-A 시드 0': 687, 'LoRA-A 시드 1': 740, 'LoRA-A 시드 2': 609, 'LoRA-A 1에폭 시드 0': 213, 'LoRA-B 시드 0': 636, 'LoRA-B 시드 1': 629, 'LoRA-B 시드 2': 647}
평가(초) {'기본 + SYSTEM': 455, '기본 + SYSTEM2': 462, '기본 + 예시 2개': 841, 'int8 + SYSTEM': 465, 'LoRA-A 시드 0': 244, 'LoRA-A 시드 1': 234, 'LoRA-A 시드 2': 212, 'LoRA-A 1에폭 시드 0': 208, 'LoRA-B 시드 0': 225, 'LoRA-B 시드 1': 218, 'LoRA-B 시드 2': 222}
프로세스 메모리 2.75GB, 지금까지 최대 5.53GB
```

- 학습 한 번(120스텝)이 실행 PC에서 10~12분, 평가 한 번(6세트 82문항)이 LoRA 모델 약 3.5~4분, 기본 모델 약 7.5분(예시 2개는 14분)이었다. 이 실행은 다른 큰 프로그램이 함께 돈 상태였고, 앞선 단독 실행에서는 학습 한 번이 약 6분이었다.
- 프로세스 메모리는 이 장을 처음부터 실행하는 동안 최대 5.5GB 안팎이었다. 한 프로세스에서 모델을 여러 번 불렀다 지웠으므로, 모델 하나만 올렸을 때의 값은 아니다.

### 이 결과로 말할 수 있는 것과 없는 것

모든 비교는 **훈련 데이터 세트 1개, 평가 세트마다 12~20문항, LoRA 시드 3개**에서의 관측이다. 방향만 읽는다.

**말할 수 있는 것.**

- 기본 모델은 어떤 지시(`SYSTEM`·`SYSTEM2`·예시 2개)에서도 자료에 없는 질문을 거의 거절하지 못했다(26개 중 0~2개). int8 양자화 모델도 기본 모델과 비슷한 범위였다.
- LoRA-A는 학습과 같은 질문 종류(ID)에서 세 시드 모두 정답·번호·거절이 완벽했다. 연도를 다르게 묻는 두 의역(OOD-P "몇 년도에 생겼어?", OOD-P2 "몇 년에 지어졌어?")과 자료 문장 틀 변경(OOD-F)에서도 답 있는 질문은 8/8을 유지했다(거절은 OOD-P2에서 시드에 따라 2/4~4/4).
- 그러나 새 질문 종류(OOD-Q)에서는 답할 수 있는 질문 10개를 세 시드 모두 전부 거절했고, 자료에 없는 규모·층수 질문에는 지어낸 값을 형식에 맞춰 답했다. 1에폭으로 줄여도 OOD-Q의 답 있는 질문은 0/10이었다.
- 질문 종류를 다양화한 LoRA-B는 훈련에 넣은 질문 종류는 답했지만, 거절은 시드마다 크게 달랐고, B에게 처음인 거절 질문은 속성마다 달랐다(이용자 수 4/4, 운영 주체 2/4, 층수 0/4, 세 시드 모두). **이 설정(데이터 1세트)에서는 다양화해도 새 질문 종류에서의 결과가 일정하지 않았다.**

**말할 수 없는 것.**

- "LoRA는 새 질문 종류에 일반화하지 못한다"는 일반 명제. 데이터 세트 하나, r·학습률·에폭·데이터 크기 한 가지 설정에서 본 것이다. 더 많고 다양한 데이터, 다른 설정에서는 다를 수 있다.
- 실패의 원인(외우기인지 표면 단서인지). 후보만 들었다.
- 조건 사이의 한두 문항 차이. 12~20문항에서 한 문항은 5~8%p이고, 그리디 생성은 작은 차이로도 다른 문장을 낸다.
- 17장 위키백과 평가에서의 효과. 이 장은 가상 지명 자료로 같은 평가 구조를 만들었을 뿐, 17장 문항으로 재지 않았다.

**17장과 연결.** 17장의 실패에는 자료의 여러 값 가운데 엉뚱한 값을 고르는 **값 선택 오류**, 질문과 맞지 않는 답·끊긴 답이 있었고, 이와 따로 근거 번호 누락·거절 실패(자료에 없는 회사 이름을 지어낸 답) 같은 **형식 결함**이 있었다. 이 장의 LoRA는 형식만 학습했고, 훈련과 같은 질문 종류에서는 형식을 고쳤다. 값을 읽는 능력은 그대로다. LoRA-A가 OOD-Q에서 지어낸 값, LoRA-B가 설계자 질문에 옮긴 제안자 이름이 그 예다. 형식을 학습해도 모델이 자료를 더 잘 읽게 되지는 않는다.

::quiz{id="ch18-i08"}

::quiz{id="ch18-i09"}

## 18-9. 무엇을 언제 쓰나

이 장의 방법은 목적이 셋으로 나뉜다. 섞어 생각하기 쉬우므로 표로 정리한다.

| 목적 | 방법 | 이 장에서 본 것 | 바꾸지 않는 것 |
|---|---|---|---|
| **메모리를 줄인다** | 낮은 정밀도(float16·bfloat16), 양자화(int8·int4, 행별 스케일) | 메모리는 절반·4분의 1에 가깝게 줄었다. 퍼플렉시티는 16비트·행별 int8에서 크게 나빠지지 않았고, 텐서 스케일 int4는 무너졌다. 실행 PC의 CPU에서는 오히려 **느려졌다** | 모델이 아는 것과 답 형식 |
| **답 형식·말투를 바꾼다** | 프롬프트 지시·예시, 그래도 안 되면 LoRA 같은 가벼운 미세조정 | 지시만으로는 거절하지 못했다. LoRA는 학습과 같은 질문 종류에서 번호·거절을 고쳤지만, 새 질문 종류에서는 답할 질문을 거절하거나 값을 지어냈다 | 원래 가중치(얼려 둔다), 자료에서 값을 읽는 능력 |
| **모르는 사실을 붙인다** | RAG(17장) | 자료에 답이 있으면 옮길 수 있지만, 비슷한 값이 여럿이면 작은 모델이 잘못 고른다(17장) | 모델의 가중치 |

- 양자화와 LoRA는 서로 다른 문제를 푼다. 양자화는 같은 모델을 작게 담는 방법이고, LoRA는 모델의 행동을 바꾸는 학습 방법이다. 둘을 함께 쓰는 방법(양자화한 모델 위에 LoRA를 학습하는 QLoRA)도 있다.
- 17장의 생성 실패 가운데 **값을 잘못 고른 것**(1378년, 면적 등)은 이 장의 LoRA가 겨냥한 형식 결함이 아니다. 이 장의 LoRA는 가상 지명 자료에서 "번호를 붙이고, 없으면 거절한다"를 배웠을 뿐이다. 값 선택이 문제라면 더 큰 모델, 자료 수·순서를 바꾼 프롬프트, 검색 쪽 개선(17장)을 먼저 본다.
- 이 장의 속도 결과는 실행 PC의 CPU와 이 장의 구현에 한정된다. 전용 정수 커널이나 16비트 계산을 빠르게 하는 하드웨어에서는 다를 수 있지만 재지 않았다.

### 미세조정인가 RAG인가: 결정 기준

실무에서 가장 자주 받는 질문이 "이 문제는 미세조정으로 푸나, RAG로 푸나"다. 위 표의 둘째 줄과 셋째 줄을 기준별로 나눠 본다.

| 기준 | 미세조정(LoRA 등)이 맞는 쪽 | RAG가 맞는 쪽 |
|---|---|---|
| 바꾸려는 것 | 답 형식·말투·분류 기준처럼 **행동** | 모델이 모르는 **사실** |
| 데이터 양 | 입력–정답 쌍이 필요하다. 이 장의 40개는 같은 질문 종류만 고쳤고, 새 질문 종류에 통하려면 더 많고 다양한 쌍이 필요했다(18-8절) | 문서만 있으면 된다. 정답 쌍은 평가용으로 수십 개 |
| 지식 갱신 주기 | 거의 바뀌지 않는 규칙 | 자주 바뀐다. 색인만 다시 만들면 되고 재학습이 없다 |
| 출처 표시 | 어느 자료에서 왔는지 보일 수 없다 | 검색한 청크 번호를 근거로 붙일 수 있다(17장) |
| 비용 | 학습할 때 한 번 크게 든다. 질의당 비용은 그대로다 | 학습이 없다. 질의마다 검색과 긴 프롬프트 몫이 붙는다 |
| 평가 방법 | 학습에 없는 질문 종류(분포 밖) 세트와 프롬프트 대조군(18-8절) | 검색 지표(recall@k 등)와 답의 근거 일치를 따로 잰다(17장) |

둘은 함께 쓸 수 있다. 사실은 RAG로 붙이고, "근거 번호를 붙이고 없으면 거절한다" 같은 형식은 LoRA로 가르치는 식이다. 이 장의 LoRA가 바로 RAG 답의 형식을 겨냥했다. 어느 쪽이든 먼저 프롬프트만 바꾼 기준선을 잰다.

### 실무 도구로 옮길 때: QLoRA와 TRL

이 장은 원리를 보려고 학습 루프를 직접 짰다. 실무에서는 보통 세 도구를 함께 쓴다. 이 저장소의 `requirements.txt`에는 `bitsandbytes`와 `trl`이 없고, `bitsandbytes`의 4비트 학습은 보통 GPU에서 한다. 그래서 아래 코드는 실행하지 않는다. 인자 이름은 transformers 4.57·peft 0.20 문서와 TRL 문서(작성 시점 1.x)에서 확인했다.

**QLoRA**는 기본 모델을 NF4로 얼려 불러오고, 그 위에 16비트 LoRA를 학습한다(18-4절 표). 계산은 `bnb_4bit_compute_dtype`의 16비트로 한다.

```python norun
import torch
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, BitsAndBytesConfig

bnb = BitsAndBytesConfig(
    load_in_4bit=True,                       # 불러올 때 4비트로 양자화
    bnb_4bit_quant_type="nf4",               # QLoRA의 NormalFloat4
    bnb_4bit_use_double_quant=True,          # 스케일까지 다시 양자화(이중 양자화)
    bnb_4bit_compute_dtype=torch.bfloat16,   # 계산은 bfloat16으로 되돌려서
)
model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-0.5B-Instruct", quantization_config=bnb)
model = prepare_model_for_kbit_training(model)   # 4비트 모델을 학습할 수 있게 준비
model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, target_modules="all-linear",
                                         lora_dropout=0.05, task_type="CAUSAL_LM"))
```

**TRL의 `SFTTrainer`**는 18-7절의 학습 루프와 "프롬프트 토큰은 손실에서 뺀다"를 대신해 준다. 데이터를 `prompt`·`completion` 두 칸으로 주면 기본으로 `completion`(응답) 토큰에만 손실을 건다(`completion_only_loss`). 대화 형식(`messages`)이면 `assistant_only_loss=True`로 어시스턴트 답에만 손실을 건다. 18-7절에서 프롬프트 자리의 `labels`를 −100으로 둔 것과 같은 일이다.

```python norun
from datasets import Dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

train = Dataset.from_list([
    {"prompt": [{"role": "user", "content": "자료: [1] ... 질문: ..."}],
     "completion": [{"role": "assistant", "content": "... [1]"}]},
    # ... 18-7절의 답 형식 예를 같은 모양으로
])
trainer = SFTTrainer(
    model="Qwen/Qwen2.5-0.5B-Instruct",
    train_dataset=train,
    args=SFTConfig(output_dir="sft_out", learning_rate=2e-4, num_train_epochs=3),  # 응답 토큰만 손실(기본)
    peft_config=LoraConfig(r=8, lora_alpha=16, target_modules="all-linear", task_type="CAUSAL_LM"),
)
trainer.train()
trainer.save_model("sft_out/adapter")      # 어댑터만 저장된다(18-7절)
```

**배포할 때는 어댑터를 합칠 수 있다.** `merge_and_unload()`는 `W + (alpha/r)·B A`를 계산해 원래 가중치에 더하고 LoRA 층을 걷어 낸다. 합친 모델은 보통 `Linear`만 남아 추론 때 곁가지 계산이 없다. 대신 어댑터를 갈아 끼우는 장점은 사라지고, 저장 크기는 원래 모델 전체가 된다. `merge_and_unload()`는 제자리 연산이 아니므로 돌려받은 모델을 변수에 담아 쓴다. QLoRA로 학습했다면 4비트 모델에 바로 합치지 않고 16비트 기본 모델을 다시 불러와 합치는 경우가 많다. 합친 가중치를 다시 4비트로 반올림하면 양자화 오차가 한 번 더 더해지기 때문이다.

```python norun
from peft import PeftModel

base = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-0.5B-Instruct", dtype=torch.bfloat16)
merged = PeftModel.from_pretrained(base, "sft_out/adapter").merge_and_unload()
merged.save_pretrained("merged_model")     # 일반 transformers 모델처럼 불러 쓴다
```

::quiz{id="ch18-i12"}

**아직 모르는 것.** 이 장은 다음을 재지 않았다. 퍼플렉시티 다섯 문장보다 큰 평가 집합, 층별 이상치 분석, int4 실제 저장, 정수 커널(`torchao` 등)로 실제 속도가 빨라지는지, GPU나 다른 CPU에서의 16비트 속도, 훈련 데이터 세트를 바꾼 반복(이 장은 한 세트), r·학습률·에폭 수·데이터 크기를 바꾼 비교, 모델 하나만 올렸을 때의 최대 메모리(이 장은 한 프로세스에서 여러 모델을 차례로 올렸다), `quantize_dynamic`이 이 모델에서 무너진 원인, 17장 위키백과 평가 문항의 직접 재현.

### 선택 기준표에 추가

| 상황 | 고를 것 | 이유 | 장 |
|---|---|---|---|
| 모델이 **메모리**에 안 들어간다 | 낮은 정밀도(bfloat16·float16)나 행별 스케일 양자화. 바꾸기 전후의 퍼플렉시티와 실제 과제 평가를 함께 잰다 | 메모리는 확실히 준다. 스케일을 텐서 하나로 잡거나 4비트로 가면 크게 나빠질 수 있다. 속도 이득은 전용 커널·하드웨어가 있을 때 기대하고, 이 장의 CPU 구현에서는 느려졌다 | 18 |
| 모델이 답 형식·말투를 안 따른다 | 프롬프트 지시·예시를 먼저, 안 되면 LoRA 소량 학습. 프롬프트 대조군과 **처음 보는 질문 종류의 평가 세트**를 반드시 둔다 | 이 장에서 지시·예시로는 거절이 거의 안 됐다. LoRA는 같은 질문 종류에서 형식을 고쳤지만 새 질문 종류에서 무너졌고, 다양화한 데이터도 처음 보는 질문에서는 속성마다 결과가 달랐다(데이터 1세트·시드 3개) | 18 |
| 값이 틀리거나 지식이 없다 | RAG(17장), 더 큰 모델 | 형식 학습은 자료에서 값을 고르는 능력을 바꾸지 않는다 | 17·18 |

다음 장(19장)은 지금까지의 선택 기준표를 모아 정리하고, 총정리 과제에서 메모리와 지연 시간 예산을 계산할 때 이 장의 매개변수 × 바이트 계산을 다시 쓴다.

::quiz{id="ch18-i10"}

## 18-10. 수학·구현 상자: 양자화 오차, 저랭크 근사, LoRA의 기울기

**양자화 오차의 상한.** 대칭 absmax에서 $s = \max_i |x_i| / q_{\max}$이면 모든 $i$에 대해 $|x_i / s| \le q_{\max}$이므로 클램프가 일어나지 않는다. 반올림은 가장 가까운 정수를 고르므로

$$
|x_i - s\,\mathrm{round}(x_i / s)| = s\,\bigl|x_i/s - \mathrm{round}(x_i/s)\bigr| \le \frac{s}{2}
$$

이다. 오차의 상한은 스케일에 비례하고, 스케일은 최댓값에 비례한다. 그래서 이상치 하나가 같은 텐서의 모든 원소의 오차 상한을 키운다. 행별 스케일은 행 $j$마다 $s_j = \max_i |W_{ji}| / q_{\max}$를 써서 상한을 행마다 $s_j / 2$로 나눈다. int4($q_{\max} = 7$)는 같은 최댓값에서 스케일이 int8($q_{\max} = 127$)의 약 18배다.

**저랭크 근사의 최적성(에카르트–영 정리).** $W = U \,\mathrm{diag}(\sigma_1, \dots, \sigma_k)\, V^\top$($\sigma_1 \ge \dots \ge \sigma_k \ge 0$)일 때, 특잇값을 큰 쪽부터 $r$개 남긴 $W_r$은 랭크가 $r$ 이하인 모든 행렬 $X$ 가운데 $\lVert W - X \rVert$(원소 제곱합의 제곱근, 프로베니우스 노름)를 가장 작게 한다(Eckart·Young, 1936). 그 오차는 버린 특잇값으로 정해진다.

$$
\frac{\lVert W - W_r \rVert}{\lVert W \rVert} = \sqrt{\frac{\sum_{i > r} \sigma_i^2}{\sum_{i} \sigma_i^2}}
$$

18-5절의 표는 이 값이다. `up_proj`처럼 특잇값이 천천히 줄어드는 행렬은 $r$을 키워도 분자가 크게 줄지 않는다.

**LoRA의 기울기.** 한 층의 출력 $y = xW^\top + c\, x A^\top B^\top$($c = \alpha / r$)에서 손실의 $y$에 대한 기울기를 $g = \partial L / \partial y$라 하면

$$
\frac{\partial L}{\partial B} = c\, g^\top (x A^\top), \qquad \frac{\partial L}{\partial A} = c\, (g B)^\top x, \qquad \frac{\partial L}{\partial x} = g W + c\, g B A
$$

이다(배치 방향으로 더한다). $B = 0$이면 $\partial L / \partial A = 0$이라 첫 스텝에서는 $B$만 바뀐다(18-6절의 출력). $A = 0$이면 $xA^\top = 0$이라 $\partial L / \partial B = 0$이다. 셋째 식은 동결한 $W$도 기울기를 앞층으로 넘기는 데 쓰인다는 것을 보여 준다. $W$ 자신의 기울기 $g^\top x$만 계산하지 않을 뿐이다(15장 15-10절). 학습하는 수는 $r(\text{in} + \text{out})$이고 $W$를 통째로 학습할 때의 $\text{in} \cdot \text{out}$보다 $r \ll \min(\text{in}, \text{out})$일수록 훨씬 작다. Qwen `q_proj`는 $8 \times 1{,}792 = 14{,}336$ 대 $802{,}816$이다.

**`alpha / r`.** LoRA 논문은 $\Delta W x$에 $\alpha / r$을 곱하고, $\alpha$를 처음 정한 뒤에는 바꾸지 않았다. 그러면 $r$을 바꿔도 학습률 같은 설정을 다시 맞추는 부담이 줄어든다고 설명한다. 이 장은 $r = 8$ 하나만 썼으므로 이 효과를 재지 않았다.

## 18-11. 실습과 문제

[실습/문제/ch18_모델_경량화와_LoRA.ipynb](/notebooks/ai/문제/ch18_모델_경량화와_LoRA.ipynb)를 `.venv` 커널로 열고 위에서부터 푼다. 다 푼 뒤 [해설 노트북](/notebooks/ai/해설/ch18_모델_경량화와_LoRA.ipynb)과 비교한다. 원고는 Qwen을 여러 번 불러와 양자화·LoRA 학습·생성 평가를 했지만, 노트북은 **Qwen을 불러오지 않고 작은 층과 작은 모델만** 쓴다. Qwen의 수는 설정값으로 계산만 한다. peft도 쓰지 않고 LoRA를 직접 구현한다. 점검 셀은 shape·dtype·학습 가능 수·동결 불변·`B = 0` 시작 출력 일치·유한한 값·저장 후 재로딩 일치·양자화 왕복 오차 상한(스케일/2)만 확인하고, 퍼플렉시티·정확도·LoRA 전후 점수는 보지 않는다. 결과를 읽는 일은 문제 10의 해석 문장으로 한다.

| 번호 | 유형 | 내용 |
|---|---|---|
| 1 | 코드 | 매개변수 × 바이트, 학습 때 메모리(가중치 + 기울기 + Adam 상태) |
| 2 | 코드 | float16·bfloat16의 오버플로·언더플로·정밀도 |
| 3 | 코드 | 대칭 absmax 양자화·역양자화(왕복 오차 ≤ 스케일/2) |
| 4 | 코드 | 이상치가 있는 행렬에서 텐서 스케일과 행별 스케일 |
| 5 | 코드 | SVD 저랭크 근사와 r별 오차 |
| 6 | 코드 | LoRA Linear 직접 구현(`B = 0` 시작 출력 일치) |
| 7 | 코드 | 학습 가능 매개변수 수 `r·(in + out)`와 Qwen의 540,672 |
| 8 | 코드 | 작은 모델에 LoRA를 붙여 학습하고 동결 확인 |
| 9 | 코드 | 어댑터만 저장하고 같은 원래 모델에 다시 불러오기 |
| 10 | 사례 | 형식 평가 표 해석 문장 고르기 |

## 18-12. 공식 문서와 참고 자료

- PyTorch 자료형 정보 `torch.finfo`(비트 수·최댓값·`tiny`·`eps`): <https://docs.pytorch.org/docs/2.11/type_info.html>
- PyTorch 텐서 자료형(`torch.float16`·`torch.bfloat16`·`torch.int8`): <https://docs.pytorch.org/docs/2.11/tensor_attributes.html>
- `torch.Tensor.to`(자료형 바꾸기), `nn.Module.to`: <https://docs.pytorch.org/docs/2.11/generated/torch.Tensor.to.html>, <https://docs.pytorch.org/docs/2.11/generated/torch.nn.Module.html#torch.nn.Module.to>
- `nn.Module.register_buffer`: <https://docs.pytorch.org/docs/2.11/generated/torch.nn.Module.html#torch.nn.Module.register_buffer>
- `torch.linalg.svd`, `torch.linalg.matrix_rank`: <https://docs.pytorch.org/docs/2.11/generated/torch.linalg.svd.html>, <https://docs.pytorch.org/docs/2.11/generated/torch.linalg.matrix_rank.html>
- `torch.nn.init.kaiming_uniform_`: <https://docs.pytorch.org/docs/2.11/nn.init.html>
- PyTorch 양자화 문서(`torch.ao.quantization`, 사용 중단 안내와 torchao): <https://docs.pytorch.org/docs/2.11/quantization.html>
- torchao(PyTorch의 양자화 라이브러리): <https://github.com/pytorch/ao>
- transformers `from_pretrained`(`dtype`): <https://huggingface.co/docs/transformers/main_classes/model>
- peft LoRA(`LoraConfig`의 `r`·`lora_alpha`·`target_modules`·`lora_dropout`, 0.20 기본값 `r=8`·`lora_alpha=8`, `target_modules="all-linear"`): <https://huggingface.co/docs/peft/v0.20.0/en/package_reference/lora>
- peft 양자화 안내(`BitsAndBytesConfig`, `prepare_model_for_kbit_training`, QLoRA식 all-linear): <https://huggingface.co/docs/peft/v0.20.0/en/developer_guides/quantization>
- transformers bitsandbytes(NF4·이중 양자화·`bnb_4bit_compute_dtype`): <https://huggingface.co/docs/transformers/v4.57.1/en/quantization/bitsandbytes>
- transformers 양자화 방법 개요(GPTQ·AWQ·bitsandbytes·GGUF의 지원 장치와 즉석 양자화 여부): <https://huggingface.co/docs/transformers/v4.57.1/en/quantization/overview>
- GGUF 형식과 양자화 형식 표: <https://huggingface.co/docs/hub/gguf>
- GPTQ(Frantar 외, 2022) "GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers": <https://arxiv.org/abs/2210.17323>
- AWQ(Lin 외, 2023) "AWQ: Activation-aware Weight Quantization for LLM Compression and Acceleration": <https://arxiv.org/abs/2306.00978>
- TRL `SFTTrainer`(`completion_only_loss`, `assistant_only_loss`, `peft_config`): <https://huggingface.co/docs/trl/sft_trainer>
- Google Colab FAQ(런타임 유형 바꾸기, GPU 사용 제한, 런타임 수명): <https://research.google.com/colaboratory/faq.html>
- peft `get_peft_model`·`PeftModel.from_pretrained`·`save_pretrained`: <https://huggingface.co/docs/peft/package_reference/peft_model>
- peft LoRA 안내(초기화, `merge_and_unload`): <https://huggingface.co/docs/peft/developer_guides/lora>
- LoRA 원 논문(Hu 외, 2021) "LoRA: Low-Rank Adaptation of Large Language Models"(변화량의 저랭크 분해, `B = 0` 초기화, `alpha/r` 배율): <https://arxiv.org/abs/2106.09685>
- QLoRA(Dettmers 외, 2023) "QLoRA: Efficient Finetuning of Quantized LLMs"(NF4, 이중 양자화, 모든 선형 층에 LoRA): <https://arxiv.org/abs/2305.14314>
- LLM.int8()(Dettmers 외, 2022) "LLM.int8(): 8-bit Matrix Multiplication for Transformers at Scale"(이상치와 양자화): <https://arxiv.org/abs/2208.07339>
- Eckart·Young(1936) "The approximation of one matrix by another of lower rank", Psychometrika 1(3): <https://doi.org/10.1007/BF02288367>
