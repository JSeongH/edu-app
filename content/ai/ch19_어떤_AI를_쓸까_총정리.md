---
title: "어떤 AI를 쓸까: 총정리"
description: 1~18장의 선택 기준표 85줄을 여섯 축(데이터 종류·라벨 양·라벨 유무·설명 필요성·지연·비용)으로 다시 읽고, 사례 문제를 풀며, Fashion-MNIST 라벨 예산 과제에서 요구사항을 숫자 합격 기준으로 바꾸고 기준선과 후보 네 개를 같은 평가 계약으로 재서, 판정 규칙 하나로 카드 세 장에 서로 다른 모델을 고르고 제출물을 채점표로 점검한다.
chapter: 19
order: 19
minutes:
  read: 120
  practice: 70
resources: [fashion-mnist]
objectives:
  - text: "선택 기준표를 여섯 축으로 다시 읽고 결정을 가르는 축을 말한다"
    check: quiz
  - text: "사례 문제에서 첫 방법·기준선·평가 방법을 고른다"
    check: quiz
  - text: "요구사항을 숫자와 단위가 있는 합격 기준으로 바꾼다"
    check: quiz
  - text: "기준선과 후보를 같은 평가 계약으로 재고 크기·지연·학습 시간을 잰다"
    check: quiz
  - text: "판정 규칙으로 차이를 판단하고 카드마다 결정 축과 함께 모델을 고른다"
    check: quiz
  - text: "고른 모델만 테스트로 한 번 보고하고 제출물을 채점표로 점검한다"
    check: quiz
  - text: "선택 기준표에 마지막 줄을 더한다"
    check: quiz
  - text: "실습 노트북 19를 끝낸다"
    check: notebook
prerequisites: [0, 1, 4, 5, 6, 7, 9, 10, 11, 12, 13, 15, 17, 18]
---

1장부터 18장까지 장마다 선택 기준표에 줄을 더했다. 모두 85줄이다. 줄 하나하나는 그 장의 실험에서 나왔지만, 새 문제를 받았을 때 85줄을 위에서부터 읽어 내려갈 수는 없다. 이 장은 두 가지를 한다. 먼저 85줄을 **여섯 축**(데이터 종류·라벨 양·라벨 유무·설명 필요성·지연·비용)으로 다시 묶고, 상황 하나에서 어느 축이 결정을 가르는지 사례 문제로 연습한다. 그다음 **종합 과제**를 직접 푼다. 12장의 옷 사진(Fashion-MNIST)으로, 요구사항이 다른 카드 세 장을 받아 각각 숫자 합격 기준으로 바꾸고, 최빈값 기준선과 후보 네 개(로지스틱 회귀·HistGradientBoosting·MLP·CNN)를 **같은 평가 계약**으로 잰 뒤, 판정 규칙 하나로 "차이가 있는가"를 정하고 카드마다 모델을 고른다. 같은 후보, 같은 측정 결과에서 카드 세 장의 답이 서로 다르게 나오는 것이 이 과제의 요점이다. 고른 모델만 공식 테스트로 한 번 보고하고, 제출물을 채점표로 점검한다. 이 장의 핵심 그림은 19-2절의 "결정 흐름"이다. 데이터 종류에서 시작해 축을 하나씩 지나면 첫 방법과 그 근거가 된 장이 나온다.

## 19-1. 이 장의 목표와 완료 기준

| 목표 | 완료 기준 |
|---|---|
| 선택 기준표를 여섯 축으로 다시 읽고 결정을 가르는 축을 말한다 | 여섯 축의 뜻을 말하고, 1~18장 기준표의 상황 하나를 받아 어느 축(또는 "작업 절차")에 속하는지, 결정을 가른 축이 무엇인지 말한다 |
| 사례 문제에서 첫 방법·기준선·평가 방법을 고른다 | 표 회귀·불균형 분류·이미지 소량 라벨·짧은 글·사실 질의응답·답 형식·메모리 부족 카드에서 첫 방법, 비교할 기준선, 평가 방법, 흔한 함정을 쓴다 |
| 요구사항을 숫자와 단위가 있는 합격 기준으로 바꾼다 | 카드 문장을 고정 키(`labels_per_class`·`max_size_mb`·`max_latency_ms`·`explain`) 딕셔너리로 바꾸고, "빠르게"·"가볍게"를 측정 방식이 정해진 숫자로 바꾼다 |
| 기준선과 후보를 같은 평가 계약으로 재고 크기·지연·학습 시간을 잰다 | 최빈값(동률 규칙)부터 로지스틱·HGB·MLP·CNN을 같은 라벨 예산·같은 분할·시드 3개로 학습하고(조기 종료는 예산 안 20%), 매개변수 × 바이트와 직렬화 크기, 1장 지연과 배치 장당 지연(1스레드 중앙값), 학습 시간을 잰다 |
| 판정 규칙으로 차이를 판단하고 카드마다 결정 축과 함께 모델을 고른다 | 짝지은 차이·p·기준 T·r로 "차이 있음 / 경계 / 차이 없음"을 정하고, 카드 A·B·C에서 서로 다른 모델을 결정 축과 함께 고르며, 카드 B의 정확도 대가를 숫자로 말한다 |
| 고른 모델만 테스트로 한 번 보고하고 제출물을 채점표로 점검한다 | 카드마다 고른 모델 하나만 공식 테스트로 평가하고, 고정 키 제출 틀을 채워 채점표 여덟 항목으로 점검한다 |
| 선택 기준표에 마지막 줄을 더한다 | 새 문제를 받았을 때의 순서를 한 줄로 쓴다 |
| 실습 노트북 19를 끝낸다 | [실습/문제/ch19_어떤_AI를_쓸까_총정리.ipynb](/notebooks/ai/문제/ch19_어떤_AI를_쓸까_총정리.ipynb)의 점검 셀이 모두 "통과"를 출력한다(키·단위·계산값·고정 입력에서의 함수 동작만 보고, 내가 잰 정확도·지연은 보지 않는다) |

예상 시간: 원고 2시간, 실습 1시간 10분. 이 장은 12장에서 내려받은 Fashion-MNIST(약 31MB)만 쓰고 새로 내려받는 것은 없다. 원고를 실행한 PC(AMD 4코어 8스레드 CPU, RAM 16GB, 이하 "실행 PC")에서 이 장의 코드를 처음부터 끝까지 실행하는 데 7~8.5분 걸렸고(세 번 실행해 505초, 498초, 433초), 프로세스 메모리는 최대 약 1.4GB였다. 대부분이 19-5절의 학습이다. 셀 하나가 5분을 넘지 않도록 클래스당 1,000장 학습을 두 셀로 나눴다.

**출력 상자 읽는 법.** "출력"은 같은 버전이면 다시 실행해도 같은 값이다. 분할·표본·초기값을 시드로 고정했으므로 정확도·재현율·판정·저장 크기가 여기에 든다(12·15장처럼 작성 PC 기준이고, 다른 PC·버전에서는 끝자리가 다를 수 있다). "실행마다 다름"은 지연 시간·학습 시간·메모리다. 이 값들은 PC, 스레드 수, 함께 도는 프로그램에 따라 달라진다. 지연을 잴 때는 다른 큰 프로그램을 끄고 잰다. 이 장의 결론은 한도와 측정값의 차이가 크게 벌어진 곳에만 기댄다(19-4절).

## 19-2. 기준표를 여섯 축으로 다시 보기

### 여섯 축

00장과 01장에서 "19장에서 데이터 종류·양·라벨·설명 필요성·지연·비용 기준으로 정리한다"고 약속했다. 이 장은 그 여섯 가지를 다음 이름으로 고정해 쓴다. "양"과 "라벨"은 라벨이 **몇 개**인가와 라벨이 **있는가**로 나눴다.

| 축 | 묻는 것 | 예 |
|---|---|---|
| 데이터 종류 | 입력·출력이 무엇인가 | 표, 이미지, 글·시퀀스, 생성할 답 |
| 라벨 양 | 정답 붙은 표본이 몇 개인가 | 클래스당 20장, 100장, 1,000장, 불균형(양성 1%) |
| 라벨 유무 | 정답이 있나, 없나, 모델이 이미 배운 것을 쓰나 | 지도 학습, 비지도(군집·검색), 사전학습 모델·RAG |
| 설명 필요성 | 사람이 결정 근거를 확인해야 하나 | 규칙, 계수, 순열 중요도, 근거 문서 번호 |
| 지연 | 입력 하나에 답하는 데 몇 ms 안에 끝나야 하나 | 1장 지연, 배치 장당 지연 |
| 비용 | 저장 크기·메모리·학습 시간·돈이 얼마나 드나 | 매개변수 × 바이트, 직렬화 크기, 학습 초 |

입력 하나를 넣고 답이 나올 때까지 걸리는 시간을 **지연 시간**(latency)이라 하고, 이 장은 줄여서 "지연"이라 부른다.

여섯 축과 별도로 거의 모든 문제에 들어가는 **성능 축 "정확도"**(중요 클래스의 재현율 같은 지표 포함)가 있다. 정확도는 모든 카드에서 재지만, 이 장은 "정확도만 보고 고르지 않는다"를 연습하므로 결정을 가른 축을 적을 때 따로 이름을 붙인다. 이 일곱 낱말(여섯 축 + 정확도)이 19-8절 제출 틀의 `deciding_axis`에 쓸 수 있는 어휘다.

85줄 가운데 46줄은 방법을 **고르는** 줄이 아니라 **바르게 하는** 줄이다. 결측을 훈련 중앙값으로 채운다(03장), 전처리는 훈련 부분으로만 `fit`한다(05장), 학습한 신경망은 `state_dict`와 전처리 값을 함께 저장한다(11장) 같은 줄이다. 이런 줄은 어느 축을 골라도 지켜야 하므로 축에 넣지 않고 **"작업 절차"** 로 묶는다. 한 줄이 두 축에 걸치기도 한다(예: 18장 "모델이 메모리에 안 들어간다"는 비용과 지연). 85줄 각각을 어느 축에 넣었는지는 대응 파일(`review/ai/design/ch19_rows.yaml`)에 장·줄 번호와 함께 적었고, 검사 스크립트가 원래 장의 문구가 바뀌지 않았는지와 아래 표가 장 번호를 빠뜨리지 않았는지 확인한다. 줄 수는 작업 절차 46, 데이터 종류 20, 비용 9, 설명 필요성 8, 라벨 유무 8, 라벨 양 6, 지연 3이다(두 축에 걸친 줄은 양쪽에 센다).

### 작업 절차: 9-10절 표에 3·4부를 더한다

09장 9-10절은 1·2부(01~09장)의 기준표를 표 데이터 작업 순서로 묶었다. 그 표를 그대로 두고 3·4부(10~18장)의 작업 절차 줄을 같은 형식으로 더한다. 각 줄의 자세한 이유는 `장` 열의 장에 있다.

| 단계 | 판단 | 기본 선택 | 장 |
|---|---|---|---|
| 방법 | 규칙이 법·정책으로 정해져 있나, 정답 달린 예시가 있나 | 정해진 규칙은 규칙 기반, 정답 달린 예시가 있으면 지도 학습, 정답이 없으면 비지도. 꼭 지킬 조건은 규칙 + 모델 | 01 |
| 데이터 모양 | 모델이 받는 모양인가 | `(표본, 특성)` 숫자 배열, 계산은 벡터화 | 02 |
| 데이터 확인 | 결측·범주·중복 키·목표 분포 | 숫자 결측은 훈련 중앙값 + 결측 표시, 순서 없는 범주는 원-핫(`ignore`), ID는 뺀다, 합칠 때 `merge(validate=…)` | 03·09 |
| 나누기 | 어떻게 채점할까 | 훈련·검증(교차검증)·테스트, 분류는 층화, 테스트는 마지막 한 번 | 05 |
| 전처리 | `fit`하는 단계가 있나 | 모두 파이프라인 안에서 훈련 부분으로만 `fit` | 05·09 |
| 기준선 | 무엇과 비교할까 | 평균·최빈값 예측 → 선형(회귀 `LinearRegression`·`Ridge`, 분류 표준화 + `LogisticRegression`) | 04·06·09 |
| 개선 | 무엇부터 바꿀까 | 목표 변환·특성 공학 → 트리 앙상블(HistGradientBoosting + 조기 종료) | 06·07·09 |
| 선형·거리 모델 | 정규화·스케일 | 표준화 후 `C`·`alpha`·`k`를 로그 간격 후보와 교차검증으로 | 06·08 |
| 탐색 | 하이퍼파라미터 | 마지막에 `GridSearchCV`·`RandomizedSearchCV`, 홀드아웃 한 번 | 09 |
| 제출·저장(표) | 같은 규칙, 같은 행 | id로 맞춘 제출 + 점검, 파이프라인 통째 저장 + 새 프로세스 확인 | 09 |
| 신경망 점검 | 손실이 안 줄거나 이상하다 | 기울기 비우기 → 초기화 → 출력·정답 모양 → dtype → 학습률. 직접 구현한 기울기는 수치 미분과 비교 | 04·10 |
| 학습 루프 | 옵티마이저·배치·멈출 때 | Adam(lr 0.001~0.01), 배치 32~128, 검증 손실로 조기 종료하고 가장 좋은 `state_dict` 보관 | 11 |
| 출력과 손실 | 이진인가 다중인가 | 이진은 로짓 + `BCEWithLogitsLoss`, 다중은 점수 `(B, K)` + `CrossEntropyLoss` | 11·12 |
| 비교 | 결과가 우연인가 | 시드 여러 개, 같은 조건, 같은 시드끼리 짝지어 비교 | 10·15·19 |
| 시퀀스 배치 | 길이가 다르다 | 오른쪽 0 패딩 + `lengths`, 어텐션은 `key_padding_mask`, 다음 토큰 예측은 뒤를 가리는 마스크, 흔들리면 클리핑 | 13·14 |
| 저장·불러오기(신경망) | 다시 쓸 수 있나 | `state_dict` + 전처리 값 + 클래스 대응, `weights_only=True`, `strict=False`면 `missing_keys` 확인 | 11·15 |
| 생성 설정 | 같은 답이 필요한가 | 채점·비교는 그리디와 기본값 무력화, 초안은 샘플링 + 설정 기록, 지시 모델은 대화 템플릿 | 16 |
| 언어 모델 비교 | 퍼플렉시티를 비교해도 되나 | 같은 토크나이저일 때만 토큰당, 다르면 글자당 | 16 |
| 검색·RAG 평가 | 어디서 틀렸나 | 정답 문서를 표시한 평가 세트, 문단 경계 청크, 검색 실패와 생성 실패를 나눈다 | 17 |

### 여섯 축으로 본 기준표

방법을 고르는 줄은 축별로 묶는다. 원문을 줄여 썼고, 줄마다 원래 장 번호를 달았다. 9-10절 표의 "지표"·"정답 없음"·"해석" 줄은 방법을 고르는 줄이라 위 작업 절차 표에서 빼고 이 표(라벨 양·라벨 유무·설명 필요성)로 옮겼다.

| 축 | 상황 | 고를 것 | 장 |
|---|---|---|---|
| 데이터 종류 | 표(행 = 표본, 열 = 특성) | `(표본, 특성)` 배열, 표준화 + 선형·로지스틱 기준선 → 트리 앙상블. 치우친 회귀 정답은 로그 변환, 범위 밖 예측은 트리 단독을 피한다 | 02·04·06·07·09 |
| 데이터 종류 | 관계가 곡선·휜 경계인데 특성을 모른다 | 특성 추가(제곱·곱), 트리, 은닉층 1~2개 MLP | 04·06·10 |
| 데이터 종류 | 이미지(격자) | CNN. 픽셀을 펴서 MLP·로지스틱에 넣는 것은 기준선으로 | 02·12 |
| 데이터 종류 | 글·시퀀스 | 순서가 덜 중요하면 단어 주머니 + 로지스틱, 순서가 뜻을 바꾸면 LSTM, 먼 위치 관계(수백 이하)면 트랜스포머 | 02·13·14 |
| 데이터 종류 | 질문에 맞는 문서를 찾는다 | 낱말이 그대로 겹치면 키워드 검색 기준선, 다른 말로 쓰면 문장 임베딩 검색 | 17 |
| 라벨 유무 | 판단 규칙이 이미 정해져 있다 | 규칙 기반(라벨이 필요 없다) | 01 |
| 라벨 유무 | 정답 달린 예시가 있다 / 없다 | 있으면 지도 학습, 없으면 군집·PCA·코사인 검색이고 결과는 사람이 해석 | 01·08 |
| 라벨 유무 | 모델이 모르는 사실로 답해야 한다 | 라벨로 다시 학습하지 않고 근거 문서를 찾아 넣는다(RAG), 그래도 안 되면 더 큰 모델 | 17·18 |
| 라벨 양 | 표본이 수천 개 이하이거나 차이가 작다 | k-겹 교차검증 평균 ± 표준편차 | 05 |
| 라벨 양 | 범주가 불균형하다 | 정확도 대신 재현율·정밀도·F1·AUC, 다수 범주 기준선 | 05 |
| 라벨 양 | 이미지 라벨이 적다 | 훈련 데이터에만 라벨을 보존하는 증강 | 12 |
| 라벨 양 | 라벨이 적고 비슷한 사전학습 가중치가 있다 / 라벨이 늘었다 | 특징 추출(대조군과 비교) → 라벨이 늘면 미세조정·처음부터와 다시 비교 | 15 |
| 라벨 양 | 답 형식만 바꾸면 된다(예시 수십 개) | 프롬프트 먼저, 안 되면 LoRA 소량 학습 + 새 질문 종류 평가 | 18 |
| 설명 필요성 | 판단 근거를 사람이 확인해야 한다 | 규칙, 규칙 + 모델, 깊이를 제한한 트리 | 01·07 |
| 설명 필요성 | 쓸모 있는 특성이 일부다 | L1으로 계수 대부분을 0으로 | 06 |
| 설명 필요성 | 특성 중요도를 보고한다 | 검증 데이터 순열 중요도, 인과로 읽지 않는다 | 07 |
| 설명 필요성 | 사실 답변에 근거가 필요하다 | 작은 언어 모델 단독 대신 근거 문서를 넣고 근거 번호를 받는다 | 16·17 |
| 지연 | 시퀀스가 아주 길다 | 자르거나 나누기를 먼저 검토, 순환 층과 시간·메모리를 재서 | 14 |
| 지연 | 문서가 수백만 개다 | 근사 최근접 검색 도구 | 17 |
| 지연 | 양자화하면 빨라질까 | 재 봐야 한다. 18장의 CPU 구현에서는 느려졌다 | 18 |
| 비용 | FN과 FP의 비용이 다르다 | 확률 + 검증에서 임계값 고르기 | 05 |
| 비용 | 차원·저장을 줄인다 | PCA(설명된 분산으로 개수) | 08 |
| 비용 | 메모리에 안 들어간다 | 배치 크기 조정, 16비트·행별 int8 양자화와 전후 평가 | 11·18 |
| 비용 | 긴 시퀀스·병렬 학습 | 어텐션, 시간·메모리를 재서 순환 층과 비교 | 13·14 |
| 비용 | 문서가 아주 많다 / 미세조정이 비싸다 | 근사 최근접 검색, 원래 가중치를 얼린 LoRA | 17·18 |

![데이터 종류에서 시작해 라벨 유무·양, 설명 필요성, 지연·비용 조건을 거쳐 장 번호가 달린 첫 방법으로 가는 결정 흐름](/figures/ai/ch19_결정_흐름.svg)

**그림 설명.** 왼쪽 열이 데이터 종류 네 가지(표, 이미지, 글·시퀀스, 이미 학습한 언어 모델로 답을 만드는 경우), 가운데 열이 그 안에서 갈라지는 조건(라벨 유무·양, 설명 필요성, 메모리), 오른쪽 열이 첫 방법과 근거가 된 장 번호다. 예를 들어 표에서 "라벨 있음 + 근거를 보여야 함"은 "로지스틱·얕은 트리 (06·07)"로, 이미지에서 "라벨 적음"은 "기준선과 판정 규칙으로 비교, 차이 없으면 작은 모델 (19)"로 간다. 맨 아래 띠는 어느 갈래로 가든 공통인 순서(요구사항을 숫자 기준으로 → 기준선부터 같은 계약으로 재기 → 판정 규칙)다. 지연과 비용은 갈래보다 이 공통 단계의 숫자 기준으로 들어간다.

### 축 하나가 결정을 가른다

축 여러 개가 함께 걸려도, 실제로 답을 바꾸는 축은 대개 하나다. 다른 조건을 모두 같게 두고 그 축 하나만 바꿔 보면 알 수 있다.

1. **설명 필요성.** 대출 심사 표 데이터에서 정답(연체 여부)이 수만 건 있다. 설명 조건이 없으면 기준선 다음으로 HGB를 시도한다(07·09장). 그런데 "거절 사유를 고객에게 설명해야 한다"가 더해지면 계수를 읽을 수 있는 로지스틱이나 깊이를 제한한 트리가 첫 후보가 된다(06·07장). 데이터 종류·라벨은 그대로이고 설명 필요성만 바뀌었다.
2. **라벨 양.** 같은 옷 사진 분류라도 클래스당 라벨이 수천 장이면 처음부터 CNN을 학습하는 것이 기본이지만(12장), 20장뿐이고 비슷한 사진으로 사전학습한 가중치가 있으면 특징 추출을 대조군과 함께 비교한다(15장). 이 장의 종합 과제에서도 라벨이 클래스당 100장일 때와 1,000장일 때 답이 갈린다(19-7절).
3. **지연.** 비슷한 문서 찾기는 문서가 수천 개면 정규화한 벡터의 행렬곱 한 번으로 모두 비교하면 된다(08·17장). 문서가 수백만 개이고 질문마다 바로 답해야 하면 근사 최근접 검색 도구가 필요하다(17장). 데이터 종류도 라벨도 같고 지연 한도가 결정을 바꾼다.

::quiz{id="ch19-i01"}

## 19-3. 사례 문제

카드마다 상황만 적었다. 읽고 **첫 방법, 비교할 기준선, 평가 방법, 흔한 함정** 네 가지를 먼저 스스로 써 본 뒤, 절 끝의 답과 비교한다. 답은 하나가 아니다. 답에 적은 장 번호의 실험이 근거다.

1. **중고차 가격.** 표 데이터 8,000행, 열은 연식·주행거리·연료(범주)·지역(범주)이고 결측이 있다. 가격은 오른쪽으로 길게 치우쳤다. 가격을 예측해 판매 가격 제안에 쓴다.
2. **카드 사기 탐지.** 거래 표 20만 행, 사기는 0.5%다. 사기를 놓치면 손해가 크고, 정상 거래를 막으면 고객 불만이 생긴다.
3. **불량품 사진.** 공장 부품 사진 6종류, 종류마다 라벨 30장. 비슷한 부품 사진으로 미리 학습한 CNN 가중치가 있다.
4. **리뷰 감성.** 짧은 상품 리뷰 2만 건에 긍정·부정 라벨이 있다. 하루에 몇만 건을 분류해야 한다.
5. **사내 규정 질의응답.** 사내 규정 문서 300쪽으로 직원 질문에 답한다. 규정에 없는 질문에는 "자료에 없음"이라고 해야 한다.
6. **답 형식.** 5번의 시스템이 답은 대체로 맞는데, 근거 번호를 빠뜨리거나 자료에 없는 질문에도 답을 지어낸다.
7. **메모리 부족.** 16GB 노트북에서 매개변수 30억 개짜리 언어 모델을 float32로 불러오려니 메모리가 부족하다.

### 사례 문제 답

| 카드 | 첫 방법 | 기준선 | 평가 | 흔한 함정 |
|---|---|---|---|---|
| 1 중고차 | `ColumnTransformer`(숫자: 중앙값 + 결측 표시·표준화, 범주: 원-핫 `ignore`) + 로그 변환 목표의 선형 회귀 → HGB(09장) | 평균 가격 예측, 선형 회귀 | 홀드아웃 또는 교차검증 RMSE·MAE를 **원래 가격 단위로**, 테스트는 마지막 한 번 | 전처리를 전체 데이터로 `fit`(05장), 로그 단위 오차를 원래 단위처럼 보고 |
| 2 사기 | 표준화 + 로지스틱 → HGB, 확률을 내고 검증에서 임계값을 고른다(05·07장) | "모두 정상"(정확도 99.5%) | 층화 분할, 재현율·정밀도·F1·AUC, 놓침과 오탐의 비용으로 임계값 | 정확도 99.5%를 성공으로 읽기 |
| 3 불량품 | 사전학습 특징 추출기를 고정하고 머리만 학습(특징을 뽑아 로지스틱도 가능), 훈련만 증강(12·15장) | 최빈값, 처음부터 학습한 작은 CNN, 무작위 고정 특징 | 시드 여러 개의 짝지은 차이, 판정 규칙(19장). 검증 라벨이 적으니 교차검증도 검토 | 사전학습 데이터에 대상 부품이 섞임(15장 누수), 시드 하나로 결론 |
| 4 리뷰 | 단어 주머니 + 로지스틱 → LSTM·트랜스포머를 같은 조건으로(13·14장) | 단어 주머니 + 로지스틱 | 같은 분할·여러 시드의 정확도, 지연(하루 몇만 건) | 기준선 없이 큰 모델부터, 테스트로 모델 고르기 |
| 5 규정 | RAG: 문단 경계 청크, 키워드 검색 기준선과 임베딩 검색 비교, 근거 번호와 함께 생성(17장) | 키워드 검색, 언어 모델 단독 | 정답 문서를 표시한 평가 세트로 상위 k 적중률, 답은 질문별 표로(근거 번호·거절 포함) | 작은 언어 모델 단독으로 사실 답변(16장), 검색 실패와 생성 실패를 섞어 읽기 |
| 6 답 형식 | 프롬프트 지시·예시 → 안 되면 LoRA 소량 학습(18장) | 프롬프트만 바꾼 대조군 | 학습과 같은 질문 종류 + **처음 보는 질문 종류** 평가 세트 | 같은 질문 종류에서만 재고 성공 선언, 형식 학습으로 값 고르기까지 나아질 거라 기대 |
| 7 메모리 | 매개변수 × 바이트 계산(30억 × 4바이트 = 12GB) → bfloat16(6GB) → 행별 int8(18장) | float32 원래 모델(다른 PC에서) 또는 작은 모델 | 바꾸기 전후 퍼플렉시티와 실제 과제 평가, 속도는 재서 확인 | 양자화하면 빨라진다고 가정, 텐서 하나에 스케일 하나로 int4 |

- 카드 5·6·7은 셋 다 "언어 모델이 잘 안 된다"로 보이지만 고칠 곳이 다르다. 사실이 없으면 검색(17장), 형식이 틀리면 학습(18장), 메모리가 모자라면 양자화(18장)다. 18장 18-9절 표의 세 목적과 같다.
- 카드 3에 이 장의 종합 과제가 가장 가깝다. 라벨이 적을 때는 후보 사이의 차이가 잡음 안에 들어가기 쉽다. 그 경우 무엇으로 고르는지를 19-7절에서 실제로 본다.

::quiz{id="ch19-i02"}

## 19-4. 종합 과제: 요구사항을 합격 기준으로

### 카드 세 장

Fashion-MNIST(12장)의 옷 사진 10종을 분류하는 서비스를 생각한다. 같은 데이터와 같은 후보로 요구사항이 다른 카드 세 장을 받았다.

- **카드 A. 쇼핑앱 자동 분류.** 상품 사진을 올리면 앱이 종류를 붙인다. 라벨은 클래스당 1,000장까지 붙일 수 있다. 정확도가 가장 중요하고, 셔츠(가장 헷갈리는 클래스, 12장 12-9절)의 재현율을 함께 보고한다. 모델은 앱에 넣으므로 파일이 1MB 이하여야 한다. 사진 한 장에 2ms 안에 답해야 한다.
- **카드 B. 검수 담당자에게 근거 제시.** 라벨은 클래스당 1,000장. 담당자가 클래스마다 "어느 픽셀이 이 클래스 점수를 올리는지"를 그림으로 확인할 수 있어야 한다.
- **카드 C. 라벨이 적은 새 서비스.** 라벨은 클래스당 100장뿐이다. 판정 규칙으로 정확도에 차이가 없으면 저장 크기가 가장 작은 모델을 쓴다.

세 카드 모두 평가용 라벨 2,000장(선택 검증)은 **라벨 예산과 별도로** 준비되어 있다고 가정한다. 예산은 학습에 쓰는 라벨이다.

### 문장을 숫자로

"정확도가 중요하다", "가볍게", "빨리"는 비교할 수 없다. 후보마다 통과·탈락을 정하려면 숫자와 단위, 그리고 **어떻게 재는지**가 있어야 한다. 이렇게 숫자·단위·측정 방식이 정해진 조건을 **합격 기준**(acceptance criteria)이라 한다. 이 장에서 **예산**(budget)은 쓸 수 있는 자원의 한도다. 학습에 쓸 라벨 수(라벨 예산), 파일 크기, 지연 시간이 모두 예산이다. 카드 A의 "한 장에 2ms"는 다음처럼 정한다.

- 무엇을: 배포할 형태 그대로(sklearn은 `predict`, PyTorch는 `forward`) 사진 **한 장**을 넣고 답이 나올 때까지.
- 어떻게: 스레드 1개, 워밍업 20회 뒤 300회를 재서 **중앙값**.
- 어디서: 이 장을 실행한 PC. 다른 PC에서는 값이 달라지므로, 결론은 한도와 측정값이 크게 벌어진 경우에만 기댄다. 여유가 작으면 지연 대신 결정적인 값(크기 같은)이 결정하게 둔다.

한도를 "가장 빠른 후보의 10배 이하"처럼 상대 배수로 정하지 않은 데에도 이유가 있다. 그러면 기준이 되는 후보가 바뀔 때마다 한도도 바뀌어 답이 흔들린다. 크기 한도 1MB는 직렬화한 파일의 바이트 수(MB = 10⁶바이트)로 잰다. 크기는 같은 모델이면 어느 PC에서나 같다.

카드를 고정 키 딕셔너리로 바꾼다. 단위는 키 이름이 정한다(`_mb`, `_ms`). 조건이 없으면 `None`이다. 19-7절에서 이 딕셔너리를 그대로 선택 함수에 넣는다.

| 키 | 카드 A | 카드 B | 카드 C |
|---|---|---|---|
| `labels_per_class`(장) | 1000 | 1000 | 100 |
| `max_size_mb` | 1.0 | `None` | `None` |
| `max_latency_ms` | 2.0 | `None` | `None` |
| `explain` | `None` | `"픽셀 가중치"` | `None` |
| 보고 | 셔츠 재현율 | 가장 높은 후보와의 정확도 차이(대가) | — |
| 고르는 규칙 | 조건을 지키는 후보 중 정확도가 가장 높은 것. 판정 규칙으로 차이가 없으면 더 작은 것 | 같음 | 같음 |

세 카드의 고르는 규칙은 같다. 다른 것은 필수 조건(크기·지연·설명)과 라벨 예산뿐이다. 그런데도 답이 달라지는지가 19-7절에서 볼 것이다.

### 평가 계약

모든 후보를 같은 조건으로 재야 비교가 된다. 이 장의 **평가 계약**은 다음과 같다.

1. **라벨 예산.** 공식 훈련 60,000장에서 선택 검증 2,000장을 뗀 58,000장을 저장소로 두고, 시드 0·1·2로 클래스마다 n장(n = 100, 1,000)을 뽑는다. 모든 방법은 **정확히 이 n × 10장만** 학습에 쓴다.
2. **조기 종료는 예산 안에서.** MLP·CNN은 예산의 20%(층화)를 떼어 조기 종료에 쓰고 나머지 80%로 학습한다(Adam 학습률 0.001, 배치 64, 인내 5, 최대 200에폭, 가장 좋은 `state_dict` 복원, 11장). HGB도 `validation_fraction=0.2`로 같은 비율을 떼지만, HGB가 자기 난수로 뽑으므로 신경망과 **다른 표본**이다. 로지스틱은 조기 종료 없이 예산 전체로 학습한다(`C=0.1`, `max_iter=100`).
3. **선택 검증 2,000장.** 공식 훈련에서 층화로 한 번 떼어 고정한다(`random_state=0`). 예산 밖이고, **비교와 선택에만** 쓴다.
4. **공식 테스트 10,000장.** 카드마다 고른 모델 하나를 마지막에 한 번만 평가한다.
5. **같은 지표·여러 시드.** 정확도와 셔츠 재현율을 같은 검증 2,000장에서 시드 3개로 재고, 같은 시드끼리 짝지어 비교한다.

2번이 중요하다. 신경망의 조기 종료를 예산 밖의 라벨(예를 들어 선택 검증 2,000장)로 하면, 신경망만 예산보다 많은 라벨을 본 셈이다. 이 장의 설계 단계 첫 실측이 그렇게 했다가 계약 위반으로 버렸다. 그때는 클래스당 100장에서 CNN이 다른 후보보다 조금 높게 나왔지만, 계약을 지켜 다시 재자 차이가 사라졌다(19-7절). 다만 그 변화가 조기 종료 집합 때문인지 학습량이 80%로 준 때문인지는 이 실험으로 가를 수 없다. 말할 수 있는 것은 "예산 밖 라벨로 멈추면 계약 위반이고, 계약을 지키면 이 조건에서 차이가 없었다"까지다.

::quiz{id="ch19-i03"}


## 19-5. 기준선과 후보 재기

### 데이터와 분할: 12장과 다르다

12장은 훈련 60,000장에서 10,000장을 층화로 뽑아 훈련 8,000장·검증 2,000장으로 나눴다. 이 장은 다르다. 공식 훈련 60,000장 **전체**에서 선택 검증 2,000장을 층화로 한 번 떼고(`random_state=0`), 남은 58,000장을 라벨 예산을 뽑는 **저장소**로 둔다. 검증 세트가 12장과 다르므로 12장의 정확도와 이 장의 정확도를 나란히 비교하지 않는다.

```python
import copy
import io
import os
import pickle
import time
import warnings
from pathlib import Path

import numpy as np
import psutil
import torch
from torch import nn
from torchvision.datasets import FashionMNIST
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits

T_START = time.perf_counter()                        # whole-chapter wall clock
torch.set_num_threads(4)                             # training uses 4 CPU threads
DATA = os.environ.get("EDU_DATA_DIR", str(Path.home() / ".cache" / "edu-app" / "data"))
train_full = FashionMNIST(DATA, train=True, download=False)
test_full = FashionMNIST(DATA, train=False, download=False)
KO = ["티셔츠/상의", "바지", "풀오버", "드레스", "코트", "샌들", "셔츠", "운동화", "가방", "앵클부츠"]
SHIRT = 6

labels = train_full.targets.numpy()
idx_pool, idx_va = train_test_split(np.arange(len(labels)), test_size=2_000, stratify=labels, random_state=0)
print(len(idx_pool), len(idx_va), np.bincount(labels[idx_va]).tolist())
```

```output
58000 2000 [200, 200, 200, 200, 200, 200, 200, 200, 200, 200]
```

- 저장소 58,000장, 선택 검증 2,000장이고 검증은 클래스마다 200장이다.

표준화 통계(평균·표준편차)는 저장소로만 계산한다. 검증·테스트 이미지는 이 통계로 바꾸기만 한다(05장).

```python
X01 = train_full.data.float() / 255
MEAN, STD = X01[idx_pool].mean().item(), X01[idx_pool].std().item()   # statistics from the pool only
XS = ((X01 - MEAN) / STD).unsqueeze(1)                                  # (60000, 1, 28, 28)
XS_te = ((test_full.data.float() / 255 - MEAN) / STD).unsqueeze(1)
labels_te = test_full.targets.numpy()
X_va, y_va = XS[idx_va], labels[idx_va]
del X01
print(f"평균 {MEAN:.4f}, 표준편차 {STD:.4f}", tuple(XS.shape), tuple(XS_te.shape))
```

```output
평균 0.2860, 표준편차 0.3529 (60000, 1, 28, 28) (10000, 1, 28, 28)
```

라벨 예산을 뽑는 함수와, 예산을 학습 80%·조기 종료 20%로 나누는 함수를 둔다. 시드 0의 클래스당 100장 예산을 확인한다.

```python
def budget(n, seed):
    """n images per class drawn from the pool with this seed (indices into the official train set)."""
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.permutation(idx_pool[labels[idx_pool] == k])[:n] for k in range(10)])

def split_es(idx, seed):
    """Stratified 80/20 split of the budget: (train part, early-stopping part)."""
    return train_test_split(idx, test_size=0.2, stratify=labels[idx], random_state=seed)

idx = budget(100, 0)
idx_fit, idx_es = split_es(idx, 0)
print(len(idx), len(idx_fit), len(idx_es), np.bincount(labels[idx_es]).tolist())
print("검증과 겹침", len(set(idx) & set(idx_va)), "/ 시드 1 예산과 겹침", len(set(idx) & set(budget(100, 1))))
```

```output
1000 800 200 [20, 20, 20, 20, 20, 20, 20, 20, 20, 20]
검증과 겹침 0 / 시드 1 예산과 겹침 19
```

- 예산 1,000장을 800장(학습)과 200장(조기 종료, 클래스마다 20장)으로 나눴다. **조기 종료에 쓴 200장도 예산 1,000장 안에 있다.**
- 예산은 선택 검증과 겹치지 않는다. 시드가 다르면 다른 사진을 뽑는다(시드 0과 1의 예산은 1,000장 중 19장만 겹친다). 그래서 시드 3개는 "같은 예산 크기의 다른 표본"이다.

### 기준선: 최빈값

09장의 순서대로 가장 단순한 기준선부터 잰다. 훈련 라벨에서 가장 많은 클래스를 늘 답하는 **최빈값 예측**이다. 이 장의 예산은 클래스마다 같은 수라 열 클래스가 모두 동률이다. 동률일 때 무엇을 고를지 정해 두지 않으면 기준선이 실행마다 달라질 수 있다. 이 장은 **개수가 같으면 가장 작은 번호**를 고른다. `np.bincount(...).argmax()`는 최댓값이 여럿이면 가장 앞(작은 번호)을 돌려주므로 그대로 이 규칙이 된다.

```python
counts = np.bincount(labels[idx], minlength=10)
majority = counts.argmax()                           # ties go to the smallest class index
print(counts.tolist(), majority, KO[majority], f"검증 정확도 {(y_va == majority).mean():.3f}")
```

```output
[100, 100, 100, 100, 100, 100, 100, 100, 100, 100] 0 티셔츠/상의 검증 정확도 0.100
```

0(티셔츠/상의)만 답하면 검증 정확도는 0.100이다. 아무것도 배우지 않은 바닥이다.

::quiz{id="ch19-i04"}

### 후보 네 개

후보는 1~12장에서 만든 것을 그대로 쓴다. 모두 같은 표준화 픽셀을 받는다. 로지스틱과 HGB는 28×28을 펴서 784개 특성으로 받는다.

- **로지스틱 회귀**(06장): `C=0.1`, `max_iter=100`, 예산 전체로 학습한다. 수렴 경고(`ConvergenceWarning`)가 나는지 기록한다.
- **HistGradientBoosting**(07장, 이하 HGB): 기본 설정에 조기 종료를 켠다. 표본이 1만 개 이하이면 `early_stopping='auto'`가 조기 종료를 켜지 않으므로 `early_stopping=True`를 명시하고, 기본 `validation_fraction=0.1`을 신경망과 같은 비율 0.2로 바꾼다.

```python
def fit_logistic(idx, seed, max_iter=100):
    """Logistic regression on the whole budget (no early stopping). Records ConvergenceWarning."""
    X = XS[idx].reshape(len(idx), -1).numpy()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)
        model = LogisticRegression(C=0.1, max_iter=max_iter).fit(X, labels[idx])
    warned = any(issubclass(w.category, ConvergenceWarning) for w in caught)
    return model, dict(warned=warned, n_iter=int(model.n_iter_.max()))

def fit_hgb(idx, seed):
    """HGB with early stopping on 20% of the budget (HGB draws that 20% itself)."""
    X = XS[idx].reshape(len(idx), -1).numpy()
    model = HistGradientBoostingClassifier(early_stopping=True, validation_fraction=0.2,
                                           random_state=seed).fit(X, labels[idx])
    return model, dict(n_iter=int(model.n_iter_))
```

- **MLP**(10장): 은닉층 128유닛 하나. **CNN**(12장): 12장의 `make_cnn`과 같은 층이다.
- 두 신경망은 11장의 학습 루프로 학습한다. Adam(학습률 0.001), 배치 64, 예산의 80%로 학습하고 20%의 손실이 5에폭 동안 나아지지 않으면 멈춘 뒤 가장 좋았던 `state_dict`로 되돌린다. 초기값과 섞는 순서는 시드 `1000 + seed`로 고정한다.

```python
def make_mlp():
    return nn.Sequential(nn.Flatten(), nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))

def make_cnn():                                      # same layers as chapter 12
    return nn.Sequential(
        nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Conv2d(8, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Flatten(), nn.Linear(784, 10))

loss_fn = nn.CrossEntropyLoss()

def fit_net(make, idx, seed, max_epochs=200, patience=5):
    """Adam lr 1e-3, batch 64. Train on 80% of the budget, early-stop on the other 20%, keep the best state_dict."""
    idx_fit, idx_es = split_es(idx, seed)
    X, y = XS[idx_fit], torch.from_numpy(labels[idx_fit])
    X_es, y_es = XS[idx_es], torch.from_numpy(labels[idx_es])
    torch.manual_seed(1000 + seed)
    model = make()
    gen = torch.Generator().manual_seed(1000 + seed)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    best, best_loss, best_epoch, bad = None, float("inf"), 0, 0
    for epoch in range(1, max_epochs + 1):
        model.train()
        perm = torch.randperm(len(X), generator=gen)
        for i in range(0, len(X), 64):
            b = perm[i:i + 64]
            opt.zero_grad()
            loss_fn(model(X[b]), y[b]).backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            es_loss = loss_fn(model(X_es), y_es).item()
        if es_loss < best_loss - 1e-4:
            best, best_loss, best_epoch, bad = copy.deepcopy(model.state_dict()), es_loss, epoch, 0
        else:
            bad += 1
            if bad >= patience:
                break
    model.load_state_dict(best)
    return model.eval(), dict(best_epoch=best_epoch)
```

네 방법을 같은 모양으로 부르는 표 `FIT`, 예측 함수, 그리고 (방법, n, 시드)마다 학습하고 검증 정확도·셔츠 재현율·학습 시간을 `RES`에 모으는 `run`을 둔다. 셔츠 재현율은 정답이 셔츠인 검증 200장 가운데 셔츠로 맞힌 비율이다(05장 재현율).

```python
FIT = {"로지스틱": fit_logistic, "HGB": fit_hgb,
       "MLP": lambda idx, seed: fit_net(make_mlp, idx, seed),
       "CNN": lambda idx, seed: fit_net(make_cnn, idx, seed)}
METHODS, SEEDS = list(FIT), [0, 1, 2]

def predict(model, X):
    """Class predictions for images X of shape (N, 1, 28, 28)."""
    if isinstance(model, nn.Module):
        with torch.no_grad():
            return model(X).argmax(1).numpy()
    return model.predict(X.reshape(len(X), -1).numpy())

RES = {}                                             # (method, n, seed) -> result dict

def run(method, n, seed):
    idx = budget(n, seed)
    t0 = time.perf_counter()
    model, info = FIT[method](idx, seed)
    info["train_s"] = time.perf_counter() - t0
    pred = predict(model, X_va)
    info.update(model=model, acc=float((pred == y_va).mean()),
                shirt=float((pred[y_va == SHIRT] == SHIRT).mean()))
    RES[method, n, seed] = info

def show_acc(n):
    print(f"n = {n:,}/클래스 | 검증 정확도 시드 0 / 1 / 2 | 평균 | 셔츠 재현율 시드 0 / 1 / 2")
    for m in METHODS:
        acc = [RES[m, n, s]["acc"] for s in SEEDS]
        shirt = [RES[m, n, s]["shirt"] for s in SEEDS]
        print(f"{m:>4} | {' / '.join(f'{a:.4f}' for a in acc)} | {np.mean(acc):.4f} | {' / '.join(f'{r:.3f}' for r in shirt)}")
```

### 클래스당 100장

네 방법 × 시드 3개를 학습한다. 실행 PC에서 약 1분 걸린다(대부분 HGB). 학습 시간은 19-6절에서 따로 본다. 이 셀은 정확도만 출력한다.

```python
for m in METHODS:
    for s in SEEDS:
        run(m, 100, s)
show_acc(100)
```

```output
n = 100/클래스 | 검증 정확도 시드 0 / 1 / 2 | 평균 | 셔츠 재현율 시드 0 / 1 / 2
로지스틱 | 0.7890 / 0.8005 / 0.7890 | 0.7928 | 0.510 / 0.580 / 0.480
 HGB | 0.7945 / 0.7880 / 0.7910 | 0.7912 | 0.455 / 0.475 / 0.430
 MLP | 0.7875 / 0.7960 / 0.7915 | 0.7917 | 0.615 / 0.600 / 0.585
 CNN | 0.7915 / 0.7960 / 0.8050 | 0.7975 | 0.430 / 0.470 / 0.455
```

- 네 방법의 평균이 0.791~0.798에 모여 있다. 가장 높은 CNN(0.7975)과 가장 낮은 HGB(0.7912)의 차이는 0.6%p다.
- 시드 사이의 흔들림도 그만큼 크다. 로지스틱은 0.7890~0.8005, CNN은 0.7915~0.8050이다. 같은 방법을 시드만 바꿔도 1%p 넘게 움직인다.
- 셔츠 재현율은 0.43~0.62로 다른 클래스보다 낮다(12장과 같은 관찰). 셔츠는 검증에 200장뿐이라 표준오차가 약 3.5%p이고 시드마다 크게 흔들린다. 이 장은 셔츠 재현율의 차이를 판정하지 않고 보고만 한다.

### 클래스당 1,000장

예산이 열 배라 셀을 둘로 나눈다. 로지스틱과 HGB가 실행 PC에서 3분 반쯤 걸린다.

```python
for m in ["로지스틱", "HGB"]:
    for s in SEEDS:
        run(m, 1000, s)
print({m: [RES[m, 1000, s]["acc"] for s in SEEDS] for m in ["로지스틱", "HGB"]})
```

```output
{'로지스틱': [0.8355, 0.8325, 0.845], 'HGB': [0.8605, 0.858, 0.8625]}
```

```python
for m in ["MLP", "CNN"]:
    for s in SEEDS:
        run(m, 1000, s)
show_acc(1000)
```

```output
n = 1,000/클래스 | 검증 정확도 시드 0 / 1 / 2 | 평균 | 셔츠 재현율 시드 0 / 1 / 2
로지스틱 | 0.8355 / 0.8325 / 0.8450 | 0.8377 | 0.585 / 0.560 / 0.625
 HGB | 0.8605 / 0.8580 / 0.8625 | 0.8603 | 0.600 / 0.620 / 0.635
 MLP | 0.8570 / 0.8465 / 0.8620 | 0.8552 | 0.665 / 0.465 / 0.715
 CNN | 0.8805 / 0.8800 / 0.8840 | 0.8815 | 0.755 / 0.670 / 0.655
```

- 평균이 로지스틱 0.8377, MLP 0.8552, HGB 0.8603, CNN 0.8815로 벌어졌다. CNN은 세 시드 모두 0.88 이상이다.
- 100장에서 모여 있던 네 방법이 1,000장에서 갈라진다. 데이터가 늘면 모델 사이의 차이가 드러난다. 이 차이가 잡음보다 큰지는 19-7절의 판정 규칙으로 정한다.
- 셔츠 재현율은 CNN 0.655~0.755, MLP 0.465~0.715처럼 시드마다 크게 흔들린다.

### `max_iter`와 수렴 경고

로지스틱 회귀는 모든 실행에서 수렴 경고를 냈다. 반복 상한 `max_iter=100`에 닿기 전에 멈추는 기준(06장 `lbfgs`)을 만족하지 못했다는 뜻이다. 경고가 나면 "더 돌려야 하나"를 검증 점수로 판단한다. 시드 0에서만 `max_iter=300`으로 다시 학습해 본다(1,000장은 약 1분).

```python
print({n: [RES["로지스틱", n, s]["warned"] for s in SEEDS] for n in [100, 1000]})
for n in [100, 1000]:
    model, info = fit_logistic(budget(n, 0), 0, max_iter=300)
    acc = (predict(model, X_va) == y_va).mean()
    print(f"n = {n:,}, 시드 0: max_iter=100 정확도 {RES['로지스틱', n, 0]['acc']:.4f} / "
          f"max_iter=300 반복 {info['n_iter']}회, 경고 {info['warned']}, 정확도 {acc:.4f}")
```

```output
{100: [True, True, True], 1000: [True, True, True]}
n = 100, 시드 0: max_iter=100 정확도 0.7890 / max_iter=300 반복 218회, 경고 False, 정확도 0.7910
n = 1,000, 시드 0: max_iter=100 정확도 0.8355 / max_iter=300 반복 300회, 경고 True, 정확도 0.8340
```

- 처음 줄은 (n별 시드 0·1·2) 모두 경고가 났다는 뜻이다.
- 100장에서는 300이면 218회에 경고 없이 수렴하고 정확도는 0.7890에서 0.7910으로 0.2%p 달라졌다. 1,000장에서는 300회로도 경고가 나고 정확도는 0.8355에서 0.8340이다. 두 경우 모두 0.2%p 이하의 차이다(이 데이터·이 설정에서). 이 장은 시간이 3배 드는 300 대신 100을 쓴다. **경고는 "확인하라"는 신호이고, 판단은 검증 점수로 한다.**

::quiz{id="ch19-i05"}

## 19-6. 예산 재기: 크기·지연·학습 시간

### 저장 크기: 매개변수 × 바이트와 실제 파일

18장에서 모델 메모리는 매개변수 수 × 원소 하나의 바이트 수였다. 이 장의 모델은 모두 float32(4바이트)다. 실제로 저장하면 얼마인지도 잰다. 모델을 파일에 쓸 수 있는 바이트 열로 바꾸는 것을 **직렬화**(serialization)라 한다. 신경망은 `torch.save(model.state_dict(), …)`를 파일 대신 메모리의 바이트 버퍼(`io.BytesIO`)에 써서 바이트 수를 세고, sklearn 모델은 `pickle.dumps`의 길이를 잰다. HGB는 매개변수 대신 **트리 노드**를 저장하므로 노드 수를 센다(밑줄로 시작하는 내부 속성 `_predictors`를 읽으므로 sklearn 버전에 따라 바뀔 수 있다).

```python
def n_params(model):
    if isinstance(model, nn.Module):
        return sum(p.numel() for p in model.parameters())
    return model.coef_.size + model.intercept_.size  # logistic regression

def n_nodes(hgb):
    """Total number of tree nodes. _predictors is private and may change between versions."""
    return sum(tree.nodes.shape[0] for per_iter in hgb._predictors for tree in per_iter)

def stored_bytes(model):
    """Serialized size: torch.save(state_dict) for networks, pickle for sklearn models."""
    if isinstance(model, nn.Module):
        buf = io.BytesIO()
        torch.save(model.state_dict(), buf)
        return buf.getbuffer().nbytes
    return len(pickle.dumps(model))

for m in METHODS:
    for n in [100, 1000]:
        models = [RES[m, n, s]["model"] for s in SEEDS]
        sizes = [stored_bytes(x) for x in models]
        for s, size in zip(SEEDS, sizes):
            RES[m, n, s]["bytes"] = size
        if m == "HGB":
            count = "노드 " + " / ".join(f"{n_nodes(x):,}" for x in models)
        else:
            count = f"매개변수 {n_params(models[0]):,} x 4바이트 = {n_params(models[0]) * 4:,}"
        print(f"{m:>4} n = {n:>5,}: {count} | 저장 " + " / ".join(f"{b:,}" for b in sizes))
```

```output
로지스틱 n =   100: 매개변수 7,850 x 4바이트 = 31,400 | 저장 32,165 / 32,165 / 32,165
로지스틱 n = 1,000: 매개변수 7,850 x 4바이트 = 31,400 | 저장 32,165 / 32,165 / 32,165
 HGB n =   100: 노드 22,064 / 18,412 / 24,530 | 저장 2,312,084 / 2,108,179 / 2,471,233
 HGB n = 1,000: 노드 31,110 / 30,500 / 28,670 | 저장 2,827,970 / 2,788,009 / 2,682,790
 MLP n =   100: 매개변수 101,770 x 4바이트 = 407,080 | 저장 409,309 / 409,309 / 409,309
 MLP n = 1,000: 매개변수 101,770 x 4바이트 = 407,080 | 저장 409,309 / 409,309 / 409,309
 CNN n =   100: 매개변수 9,098 x 4바이트 = 36,392 | 저장 39,189 / 39,189 / 39,189
 CNN n = 1,000: 매개변수 9,098 x 4바이트 = 36,392 | 저장 39,189 / 39,189 / 39,189
```

- 로지스틱 7,850개 × 4 = 31,400바이트인데 파일은 32,165바이트, CNN 36,392바이트는 39,189바이트다. 차이 수 KB는 키 이름·형식 정보다. 크기는 학습한 값과 상관없이 같은 구조면 같다(시드마다 같다).
- HGB는 노드가 1.8만~3.1만 개이고 파일이 2.1~2.8MB다. 라벨이 늘면 트리가 커진다. 클래스당 100장에서도 1MB를 넘는다.
- CNN은 MLP의 약 1/11 크기다. 저장 크기는 로지스틱(32KB) < CNN(39KB) < MLP(409KB) < HGB(2.1~2.8MB) 순서다.
- 이 값은 같은 버전이면 어느 PC에서나 같다. 카드 A의 1MB 한도가 흔들리지 않는 이유다.

pickle(그리고 `torch.load(weights_only=False)`)은 파일을 열 때 임의의 코드를 실행할 수 있다(09·11장). 제출물로 받은 모델 파일은 믿을 수 있는 곳의 것만 연다.

### 지연: 1장과 배치

지연을 재는 함수는 측정값을 **목록**으로 돌려준다. 요약(중앙값)은 밖에서 계산한다. 목록이 있으면 나중에 최솟값·평균·분포를 다시 볼 수 있다. 측정 방식은 19-4절에서 정한 대로다. 배포 형태 그대로(sklearn `predict`, PyTorch `forward`), PyTorch는 `torch.set_num_threads(1)`, NumPy·sklearn은 `threadpool_limits(limits=1)`(scikit-learn과 함께 설치되는 threadpoolctl 패키지)로 스레드를 1개로 묶고, 워밍업 20회 뒤 300회의 **중앙값**이다. 18장은 최솟값을 썼다. 이 장이 중앙값을 쓰는 이유는 19-10절에 있다. 배치 256장도 50회를 재서 중앙값을 장 수로 나눈 **배치 장당 지연**을 함께 본다. 이 셀은 24개 모델을 모두 재므로 실행 PC에서 약 40초 걸린다. **다른 큰 프로그램을 끄고 실행한다.**

```python
def measure(fn, reps=300, warmup=20):
    """Call fn warmup times, then return a list of reps wall-clock times (seconds)."""
    for _ in range(warmup):
        fn()
    times = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return times

def latency(model):
    """Deployment form (sklearn predict / torch forward), 1 thread. Returns raw one-image times and batch times."""
    x1, xb = X_va[:1], X_va[:256]
    torch.set_num_threads(1)
    with threadpool_limits(limits=1), torch.no_grad():
        if isinstance(model, nn.Module):
            one, batch = measure(lambda: model(x1)), measure(lambda: model(xb), reps=50)
        else:
            f1, fb = x1.reshape(1, -1).numpy(), xb.reshape(256, -1).numpy()
            one, batch = measure(lambda: model.predict(f1)), measure(lambda: model.predict(fb), reps=50)
    torch.set_num_threads(4)
    return one, batch

for key, r in RES.items():
    one, batch = latency(r["model"])
    r["lat1_ms"] = float(np.median(one) * 1e3)
    r["batch_ms"] = float(np.median(batch) * 1e3 / 256)
    r["lat1_raw"] = one

def span(values, fmt):
    return f"{fmt.format(min(values))}~{fmt.format(max(values))}"

print("방법 n | 1장 지연 ms | 배치 장당 ms | 학습 초   (중앙값, 시드 0~2 범위)")
for m in METHODS:
    for n in [100, 1000]:
        rs = [RES[m, n, s] for s in SEEDS]
        print(f"{m:>4} {n:>5,} | {span([r['lat1_ms'] for r in rs], '{:.3f}')} | "
              f"{span([r['batch_ms'] for r in rs], '{:.4f}')} | {span([r['train_s'] for r in rs], '{:.1f}')}")
```

```sample
방법 n | 1장 지연 ms | 배치 장당 ms | 학습 초   (중앙값, 시드 0~2 범위)
로지스틱   100 | 0.127~0.152 | 0.0012~0.0013 | 2.6~4.0
로지스틱 1,000 | 0.137~0.181 | 0.0012~0.0017 | 22.7~35.7
 HGB   100 | 2.596~4.007 | 0.0732~0.1144 | 15.6~20.8
 HGB 1,000 | 4.250~5.031 | 0.0928~0.1046 | 40.0~44.4
 MLP   100 | 0.048~0.070 | 0.0031~0.0033 | 0.3~0.6
 MLP 1,000 | 0.039~0.051 | 0.0030~0.0031 | 2.9~3.6
 CNN   100 | 0.221~0.288 | 0.1100~0.1209 | 2.3~3.0
 CNN 1,000 | 0.176~0.245 | 0.1151~0.1172 | 22.1~26.2
```

이 표는 실행 PC의 한 번 측정이다(다른 PC, 다른 실행에서는 다르다). 학습 시간은 4스레드다.

- **크기와 지연은 다른 축이다.** CNN은 매개변수가 MLP의 약 1/11인데, 1장 지연은 MLP의 약 4~5배이고, 배치 장당은 약 35~40배다. 합성곱은 같은 작은 가중치를 28×28 위치마다 다시 곱하므로 매개변수에 비해 계산이 많다(19-10절). 매개변수 수로 지연을 추정하면 틀린다.
- 1장 지연이 배치 장당 지연보다 훨씬 긴 모델이 있다. MLP는 1장 0.04~0.07ms, 배치 장당 0.003ms다. 1장을 처리할 때는 계산보다 **호출 비용**(call overhead), 곧 함수 호출·입력 검사·텐서 만들기·결과 꺼내기에 드는 시간이 크다. CNN은 1장과 배치 장당이 비슷하다(0.18~0.29ms 대 0.11~0.12ms). 대부분이 실제 계산이다.
- HGB의 1장 지연은 2.6~5.0ms로 가장 길다. 트리 수십~수백 개를 차례로 따라 내려가야 한다. 라벨이 많아 트리가 커진 1,000장 모델이 더 느리다.
- 학습 시간은 HGB 1,000장이 40~44초, 로지스틱 1,000장이 23~36초, CNN 1,000장이 22~26초, MLP는 수 초다.

sklearn의 1장 지연은 무엇을 재고 있을까. 같은 로지스틱 계수로 NumPy 행렬곱 + `argmax`를 직접 계산해 비교한다.

```python
lr_model = RES["로지스틱", 1000, 0]["model"]
W, b = lr_model.coef_.astype(np.float32), lr_model.intercept_.astype(np.float32)
f1 = X_va[:1].reshape(1, -1).numpy()
print("같은 예측", np.argmax(f1 @ W.T + b, axis=1) == lr_model.predict(f1))
with threadpool_limits(limits=1):
    t_np = np.median(measure(lambda: np.argmax(f1 @ W.T + b, axis=1))) * 1e3
print(f"sklearn predict {RES['로지스틱', 1000, 0]['lat1_ms']:.3f}ms / NumPy 행렬곱 + argmax {t_np:.4f}ms")
```

```sample
같은 예측 [ True]
sklearn predict 0.137ms / NumPy 행렬곱 + argmax 0.0081ms
```

예측은 같고, NumPy로 직접 계산하면 약 0.008ms다. sklearn `predict` 0.14ms의 약 94%는 계산이 아니라 입력 검사·형식 변환 같은 **호출 비용**이다. 라이브러리마다 호출 비용이 다르므로, "모델 A가 B보다 빠르다"는 같은 배포 형태로 잰 값끼리만 비교한다. 카드 A의 측정 방식에 "배포 형태 그대로"를 넣은 이유다.

![검증 정확도 대 저장 크기(로그 축) 산점도. 클래스당 1,000장에서 CNN이 가장 위에 있고 HGB는 1MB 한도선 오른쪽에 있다. 100장에서는 네 점이 정확도 0.79~0.80에 모여 있다](/figures/ai/ch19_정확도_크기.svg)

**그림 설명.** 가로축은 저장 크기(MB, 로그 축), 세로축은 검증 정확도(시드 3개 평균)다. 속이 빈 점이 클래스당 100장, 채운 점이 1,000장이고, 점의 넓이가 1장 지연(실행 PC, 1스레드 중앙값)이다. 1,000장에서 CNN(0.039MB, 0.88)이 가장 위에 있고, HGB(약 2.8MB, 0.86)는 빨간 점선인 카드 A의 크기 한도 1MB 오른쪽에 있으며 점이 가장 크다(1장 4~5ms). 100장에서는 네 점이 정확도 0.79~0.80에 모여 있어 위아래 차이가 거의 없고, 크기만 로지스틱(0.032MB) < CNN < MLP(0.41MB) < HGB(약 2.3MB)로 벌어진다.

::quiz{id="ch19-i06"}

::quiz{id="ch19-i07"}

## 19-7. 판정하고, 카드별로 고르고, 테스트는 한 번

### 판정 규칙

두 모델의 평균 정확도가 다르다고 차이가 있는 것은 아니다. 19-5절에서 같은 방법도 시드만 바꾸면 1%p 넘게 움직였다. 이 장은 **판정 규칙 하나**로 차이를 정한다.

1. 두 모델 a·b를 같은 검증 2,000장으로, 같은 시드끼리 **짝지어** 잰다. 이렇게 조건을 맞춘 쌍의 차이로 비교하는 것을 **짝지은 비교**(paired comparison)라 한다. 시드별 차이 $d_s = \text{acc}_a - \text{acc}_b$와 평균 $\bar d$를 구한다.
2. $p$는 두 모델 평균 정확도의 평균이다(순서를 바꿔도 같다). 정확도의 표준오차 $\mathrm{SE} = \sqrt{p(1-p)/2000}$(13장)로 기준 $T = 2\sqrt{2}\,\mathrm{SE}$를 정하고, 비율 $r = |\bar d| / T$를 구한다.
3. 세 시드의 부호가 같고 $r \ge 1.1$이면 **차이 있음**, 부호가 같고 $0.9 \le r < 1.1$이면 **경계(판정 보류)**, 그 밖(부호가 섞이거나 $r < 0.9$)이면 **차이 없음**이다.

$\sqrt{2}$는 두 정확도 차이의 표준오차를 어림한 것이고, 같은 검증 세트로 쟀으므로 실제로는 보수적이다(19-10절). 경계 폭 ±10%는 이 장의 약속이다. 통계 검정이 아니다. 시드 범위는 함께 보고하지만 판정에는 쓰지 않는다.

```python
def paired(acc_a, acc_b, n_val=2000):
    """Decision rule of this chapter: paired differences over seeds, symmetric p, threshold T = 2*sqrt(2)*SE."""
    d = np.array(acc_a) - np.array(acc_b)
    p = (np.mean(acc_a) + np.mean(acc_b)) / 2
    T = 2 * np.sqrt(2) * np.sqrt(p * (1 - p) / n_val)
    r = abs(d.mean()) / T
    same_sign = bool(np.all(d > 0) or np.all(d < 0))
    if same_sign and r >= 1.1:
        verdict = "차이 있음"
    elif same_sign and r >= 0.9:
        verdict = "경계"
    else:
        verdict = "차이 없음"
    return dict(d=d, mean=d.mean(), T=T, r=r, verdict=verdict)

def accs(m, n):
    return [RES[m, n, s]["acc"] for s in SEEDS]

PAIRS = [("CNN", "로지스틱"), ("CNN", "MLP"), ("CNN", "HGB"), ("HGB", "로지스틱"), ("MLP", "로지스틱"), ("HGB", "MLP")]
JUDGE = {}
print("n | 비교 | 시드별 차이 %p | 평균 | 기준 T | r | 판정")
for n in [100, 1000]:
    for a, b in PAIRS:
        j = paired(accs(a, n), accs(b, n))
        JUDGE[a, b, n] = j
        print(f"{n:,} | {a} - {b} | {' / '.join(f'{x * 100:+.2f}' for x in j['d'])} | {j['mean'] * 100:+.2f} | "
              f"{j['T'] * 100:.2f} | {j['r']:.2f} | {j['verdict']}")
```

```output
n | 비교 | 시드별 차이 %p | 평균 | 기준 T | r | 판정
100 | CNN - 로지스틱 | +0.25 / -0.45 / +1.60 | +0.47 | 2.55 | 0.18 | 차이 없음
100 | CNN - MLP | +0.40 / +0.00 / +1.35 | +0.58 | 2.56 | 0.23 | 차이 없음
100 | CNN - HGB | -0.30 / +0.80 / +1.40 | +0.63 | 2.56 | 0.25 | 차이 없음
100 | HGB - 로지스틱 | +0.55 / -1.25 / +0.20 | -0.17 | 2.57 | 0.06 | 차이 없음
100 | MLP - 로지스틱 | -0.15 / -0.45 / +0.25 | -0.12 | 2.57 | 0.05 | 차이 없음
100 | HGB - MLP | +0.70 / -0.80 / -0.05 | -0.05 | 2.57 | 0.02 | 차이 없음
1,000 | CNN - 로지스틱 | +4.50 / +4.75 / +3.90 | +4.38 | 2.20 | 1.99 | 차이 있음
1,000 | CNN - MLP | +2.35 / +3.35 / +2.20 | +2.63 | 2.14 | 1.23 | 차이 있음
1,000 | CNN - HGB | +2.00 / +2.20 / +2.15 | +2.12 | 2.12 | 1.00 | 경계
1,000 | HGB - 로지스틱 | +2.50 / +2.55 / +1.75 | +2.27 | 2.26 | 1.00 | 경계
1,000 | MLP - 로지스틱 | +2.15 / +1.40 / +1.70 | +1.75 | 2.28 | 0.77 | 차이 없음
1,000 | HGB - MLP | +0.35 / +1.15 / +0.05 | +0.52 | 2.21 | 0.23 | 차이 없음
```

- **클래스당 100장: 여섯 쌍 모두 차이 없음**(r ≤ 0.25). 부호가 섞이거나(CNN − 로지스틱 +0.25 / −0.45 / +1.60), 부호가 같아도 0인 시드가 있다(CNN − MLP의 시드 1은 +0.00).
- **클래스당 1,000장: CNN은 로지스틱·MLP와 차이 있음**(r = 1.99, 1.23). 세 시드 모두 2%p 이상 높다. 12장 기준표의 "입력이 이미지면 CNN"이 이 데이터에서 확인된다.
- **CNN − HGB와 HGB − 로지스틱(1,000장)은 r = 1.00으로 경계**다. 세 시드의 부호는 같지만 평균 차이가 기준과 거의 같다. 이 규칙의 정밀도로는 있다고도 없다고도 말하지 않는다. 다른 실행·다른 PC에서 어느 쪽으로든 움직일 수 있는 값이다. **경계면 다른 축이 결정한다.**
- MLP − 로지스틱(1,000장)은 세 시드 모두 양수지만 r = 0.77이라 차이 없음이다. "세 번 다 이겼다"만으로는 부족하다.

규칙이 인자 순서에 따라 바뀌지 않는지 경계 사례로 확인한다.

```python
print(paired(accs("HGB", 1000), accs("CNN", 1000))["verdict"], paired(accs("CNN", 1000), accs("HGB", 1000))["verdict"])
```

```output
경계 경계
```

p를 두 평균의 평균으로 잡았으므로 순서를 바꿔도 같은 "경계"다. p를 "a의 평균"으로 잡으면 r이 1 근처인 쌍에서 순서에 따라 판정이 뒤집힐 수 있다(19-10절).

![클래스당 100장과 1,000장에서 여섯 쌍의 시드별 정확도 차이와 기준 T. CNN - 로지스틱은 100장에서 기준선 아래, 1,000장에서 위에 있고, CNN - HGB는 1,000장에서 기준선에 붙어 있다](/figures/ai/ch19_짝지은_차이.svg)

**그림 설명.** 왼쪽이 클래스당 100장, 오른쪽이 1,000장이다. 가로축은 여섯 쌍, 세로축은 시드별 정확도 차이(%p)다. 쌍마다 작은 점 세 개가 시드 0·1·2의 차이, 굵은 가로선이 평균이고, 검은 가로선이 기준 T(2.1~2.6%p), 그 주위의 노란 띠(0.9T~1.1T)가 경계 구간이다. 점선은 −T다. 100장에서는 모든 쌍의 평균이 0.7%p 이하로 기준선보다 훨씬 아래이고 점이 0 위아래로 섞여 있다(파랑, 차이 없음). 1,000장에서 CNN − 로지스틱(평균 4.4%p)과 CNN − MLP(2.6%p)는 기준선 위에 있고(초록, 차이 있음), CNN − HGB(2.1%p)와 HGB − 로지스틱(2.3%p)은 평균이 노란 띠 안, 기준선에 붙어 있다(빨강, 경계).

::quiz{id="ch19-i08"}

### 카드별로 고르기

19-4절의 고르는 규칙을 함수로 만든다. 순서는 ① 필수 조건(크기·지연·설명)을 지키는 후보만 남기고 ② 그중 평균 정확도가 가장 높은 것을 찾은 뒤 ③ 그것과 판정이 "차이 있음"이 **아닌** 후보(경계 포함) 가운데 저장 크기가 가장 작은 것을 고른다. 크기와 지연은 시드 3개 중 가장 나쁜 값(가장 큰 값)으로 본다. 설명 조건은 방법마다 정해 둔다. 로지스틱은 클래스마다 픽셀 784개의 가중치를 그대로 28×28 그림으로 그릴 수 있다. HGB의 특성 중요도는 클래스별로 부호가 있는 픽셀 가중치가 아니고, MLP·CNN은 따로 설명 기법이 필요한데 이 교재는 다루지 않았다.

```python
CRITERIA = {
    "A": {"labels_per_class": 1000, "max_size_mb": 1.0, "max_latency_ms": 2.0, "explain": None},
    "B": {"labels_per_class": 1000, "max_size_mb": None, "max_latency_ms": None, "explain": "픽셀 가중치"},
    "C": {"labels_per_class": 100, "max_size_mb": None, "max_latency_ms": None, "explain": None},
}
EXPLAIN = {"로지스틱": "픽셀 가중치", "HGB": None, "MLP": None, "CNN": None}

def summary(n):
    """Per method: seed accuracies, largest stored size (MB) and largest one-image latency (ms) over seeds."""
    return {m: dict(acc=accs(m, n), mb=max(RES[m, n, s]["bytes"] for s in SEEDS) / 1e6,
                    ms=max(RES[m, n, s]["lat1_ms"] for s in SEEDS), explain=EXPLAIN[m]) for m in METHODS}

def choose(crit, table):
    """Required conditions first; then the best mean accuracy; among models with no clear difference from it, the smallest."""
    ok = [m for m, t in table.items()
          if (crit["max_size_mb"] is None or t["mb"] <= crit["max_size_mb"])
          and (crit["max_latency_ms"] is None or t["ms"] <= crit["max_latency_ms"])
          and (crit["explain"] is None or t["explain"] == crit["explain"])]
    best = max(ok, key=lambda m: np.mean(table[m]["acc"]))
    tied = [m for m in ok if m == best or paired(table[best]["acc"], table[m]["acc"])["verdict"] != "차이 있음"]
    return min(tied, key=lambda m: table[m]["mb"]), ok, tied

CHOICE = {}
for card, crit in CRITERIA.items():
    table = summary(crit["labels_per_class"])
    pick, ok, tied = choose(crit, table)
    CHOICE[card] = pick
    print(f"카드 {card}: 조건 통과 {ok} → 가장 높은 것과 차이 없음 {tied} → {pick}")
```

```output
카드 A: 조건 통과 ['로지스틱', 'MLP', 'CNN'] → 가장 높은 것과 차이 없음 ['CNN'] → CNN
카드 B: 조건 통과 ['로지스틱'] → 가장 높은 것과 차이 없음 ['로지스틱'] → 로지스틱
카드 C: 조건 통과 ['로지스틱', 'HGB', 'MLP', 'CNN'] → 가장 높은 것과 차이 없음 ['로지스틱', 'HGB', 'MLP', 'CNN'] → 로지스틱
```

같은 후보, 같은 측정, 같은 함수인데 카드마다 답이 다르다.

| 카드 | 답 | 결정을 가른 축 | 읽는 법 |
|---|---|---|---|
| A 쇼핑앱 | CNN | **정확도**, **비용**(저장 크기) | HGB는 크기 2.7~2.8MB로 1MB 한도에서 떨어진다. HGB와 CNN의 정확도는 경계라 정확도로는 가를 수 없지만, 크기가 결정했다. 남은 로지스틱·MLP와는 CNN이 차이 있음이다. 지연은 보조 조건이다. CNN의 1장 지연은 세 번 잰 실행에서 0.17~0.25ms로 한도 2ms의 약 1/8 이하라 여유가 크다. HGB는 이 실행 4.3~5.0ms, 다시 잰 두 실행 4.2~4.8ms·3.5~3.9ms로 한도의 약 1.7~2.5배였다. 이 정도 여유는 PC나 함께 도는 프로그램에 따라 뒤집힐 수 있으므로, HGB를 떨어뜨린 근거는 지연이 아니라 결정적인 값인 크기다 |
| B 검수 근거 | 로지스틱 | **설명 필요성** | 필수 조건이 후보를 하나로 좁혔다. 대신 그 **대가**를 숫자로 말한다(아래) |
| C 라벨 적음 | 로지스틱 | **라벨 양**, **비용**(저장 크기) | 100장에서는 네 후보 모두 가장 높은 CNN과 차이 없음이라, 가장 작은 로지스틱(32KB)이 남았다. CNN(39KB)과의 크기 차이는 작아 실제로는 어느 쪽이든 괜찮다. 규칙이 그렇게 정했을 뿐이다 |

카드 B의 대가는 가장 높은 후보와 로지스틱의 짝지은 차이로 말한다.

```python
top = max(METHODS, key=lambda m: np.mean(accs(m, 1000)))
j = paired(accs(top, 1000), accs("로지스틱", 1000))
print(f"카드 B의 대가: {top} - 로지스틱 = {j['mean'] * 100:+.2f}%p (r = {j['r']:.2f}, {j['verdict']})")
```

```output
카드 B의 대가: CNN - 로지스틱 = +4.38%p (r = 1.99, 차이 있음)
```

검수 담당자의 요구를 지키는 대신 검증 정확도를 약 4.4%p 내준다. 이 차이는 판정 규칙으로 "차이 있음"이다. 이것을 받아들일지는 요구사항을 낸 쪽이 정한다. 제출물에는 "로지스틱, 대가 4.4%p(r = 1.99)"처럼 적는다.

로지스틱의 가중치를 그려 본다. 클래스마다 784개 가중치를 28×28로 되돌려, 양수(그 픽셀이 밝으면 이 클래스 점수가 오른다)를 빨강, 음수를 파랑으로 칠했다.

![로지스틱 회귀의 클래스별 픽셀 가중치 28×28 그림 다섯 장. 바지는 다리 사이 세로줄이 음(파랑), 바로 양옆 두 다리 자리가 양(빨강)이다. 운동화는 넓게 덩어리진 무늬이고 셔츠·티셔츠/상의는 점처럼 흩어져 있다](/figures/ai/ch19_로지스틱_가중치.svg)

**그림 설명.** 왼쪽부터 티셔츠/상의, 바지, 셔츠, 운동화, 가방 순서의 가중치 그림이다. 클래스당 1,000장·시드 0의 로지스틱 모델이고, 빨강은 양(그 픽셀이 밝을수록 그 클래스 점수가 오른다), 파랑은 음, 흰색은 0 근처다. 바지에서는 아래쪽 가운데의 좁은 세로줄(두 다리 사이 빈칸)이 진한 파랑이고, 그 바로 양옆이 옅은 빨강이다. 운동화는 가운데 위쪽을 휘어 지나는 파란 띠와 왼쪽·아래쪽의 빨간 부분처럼 색이 넓은 덩어리로 모여 있다. 셔츠와 티셔츠/상의는 빨강과 파랑 점이 섞여 흩어져 있어 모양을 읽기 어렵다. 가방은 맨 윗줄 가장자리가 파랑이고 안쪽은 흩어진 편이다.

숫자로도 확인한다. 바지 가중치를 다리 사이(아래쪽 가운데 2열)와 그 바로 양옆 열로 나눠 평균을 내고, 클래스마다 옆 픽셀끼리 가중치의 상관(무늬가 얼마나 덩어리졌나)을 잰다.

```python
W = RES["로지스틱", 1000, 0]["model"].coef_.reshape(10, 28, 28)
gap, legs = W[1, 15:28, 13:15].mean(), W[1, 15:28, [11, 12, 15, 16]].mean()
print(f"바지: 다리 사이(15~27행, 13~14열) {gap:+.3f} / 바로 양옆 두 다리 자리 {legs:+.3f}")
smooth = [np.corrcoef(W[k, :, :-1].ravel(), W[k, :, 1:].ravel())[0, 1] for k in range(10)]
print("옆 픽셀끼리 가중치 상관:", {KO[k]: round(float(c), 2) for k, c in enumerate(smooth)})
```

```output
바지: 다리 사이(15~27행, 13~14열) -0.229 / 바로 양옆 두 다리 자리 +0.077
옆 픽셀끼리 가중치 상관: {'티셔츠/상의': 0.24, '바지': 0.33, '풀오버': 0.24, '드레스': 0.26, '코트': 0.25, '샌들': 0.61, '셔츠': 0.14, '운동화': 0.58, '가방': 0.4, '앵클부츠': 0.63}
```

- 바지는 다리 사이가 −0.229, 바로 양옆 두 다리 자리가 +0.077이다. "가운데가 비고 양옆에 천이 있으면 바지"라고 읽을 수 있다.
- 옆 픽셀끼리의 상관은 샌들·운동화·앵클부츠(0.58~0.63)가 높아 무늬가 덩어리지고, 셔츠(0.14)·티셔츠/상의(0.24)는 낮아 점처럼 흩어진다. **가장 헷갈리는 윗옷 클래스일수록 이 그림은 읽기 어렵다.** 카드 B를 받아들일지 정할 때 이 한계도 함께 보여 준다.

### 테스트는 카드마다 한 번

이제 공식 테스트 10,000장을 연다. 카드마다 고른 방법의 **시드 0 모델**(테스트를 보기 전에 정해 둔 것)만 한 번 평가한다. 검증 점수가 가장 높은 시드를 고르지 않은 이유는, 그것도 검증으로 한 번 더 고르는 일이라 그 점수가 운 좋게 높았을 가능성이 커지기 때문이다. 테스트 결과를 본 뒤에는 모델을 다시 고르지 않는다.

```python
TEST = {}
for card, m in CHOICE.items():
    n = CRITERIA[card]["labels_per_class"]
    model = RES[m, n, 0]["model"]                    # the seed-0 model, fixed before looking at the test set
    pred = predict(model, XS_te)
    TEST[card] = dict(method=m, n=n, acc=float((pred == labels_te).mean()),
                      shirt=float((pred[labels_te == SHIRT] == SHIRT).mean()), pred=pred)
    print(f"카드 {card}: {m} (n = {n:,}, 시드 0) 검증 {RES[m, n, 0]['acc']:.4f} → 테스트 {TEST[card]['acc']:.4f}, "
          f"셔츠 재현율 {TEST[card]['shirt']:.3f}")
```

```output
카드 A: CNN (n = 1,000, 시드 0) 검증 0.8805 → 테스트 0.8620, 셔츠 재현율 0.700
카드 B: 로지스틱 (n = 1,000, 시드 0) 검증 0.8355 → 테스트 0.8305, 셔츠 재현율 0.538
카드 C: 로지스틱 (n = 100, 시드 0) 검증 0.7890 → 테스트 0.7944, 셔츠 재현율 0.506
```

- 카드 A의 CNN은 검증 0.8805, 테스트 0.8620이다. 검증으로 고른 모델의 테스트 점수가 검증보다 조금 낮을 수 있다. 여러 후보 중 검증에서 가장 높았던 것을 고르면, 그 검증 점수에는 운 좋게 높게 나온 몫이 섞이기 쉽다. 이 장은 그 몫과 검증·테스트 사진의 차이를 가르지 않았다. 테스트 10,000장의 표준오차는 약 0.35%p다.
- 카드 B와 C의 로지스틱은 검증과 테스트가 0.5%p 안쪽이다.
- 카드 A와 B는 테스트 정확도가 3.2%p 다르지만, 이 값으로 카드 B의 결정을 바꾸지 않는다. 대가는 검증의 짝지은 차이(4.4%p)로 이미 말했다. 테스트로 비교해 고르면 테스트가 검증이 된다.

카드 A는 셔츠 재현율을 보고하기로 했다. CNN의 테스트 혼동행렬을 본다.

```python
cm = confusion_matrix(labels_te, TEST["A"]["pred"])
off = cm - np.diag(np.diag(cm))
i, j = np.unravel_index(off.argmax(), off.shape)
print(f"가장 큰 오답 칸: 정답 {KO[i]} → 예측 {KO[j]} {off[i, j]}장")
print("셔츠 행:", dict(zip(KO, cm[SHIRT].tolist())))
```

```output
가장 큰 오답 칸: 정답 티셔츠/상의 → 예측 셔츠 185장
셔츠 행: {'티셔츠/상의': 94, '바지': 4, '풀오버': 78, '드레스': 35, '코트': 72, '샌들': 0, '셔츠': 700, '운동화': 0, '가방': 17, '앵클부츠': 0}
```

- 셔츠 1,000장 중 700장을 맞혔다(재현율 0.700). 놓친 셔츠는 티셔츠/상의 94장, 풀오버 78장, 코트 72장, 드레스 35장으로 대부분 윗옷이다(12장과 같은 관찰).
- 가장 큰 오답 칸은 정답 티셔츠/상의를 셔츠로 예측한 185장이다. 셔츠는 놓치기도 하고, 다른 윗옷을 셔츠로 끌어오기도 한다.

마지막으로 장 전체의 실행 시간과 메모리를 기록한다(제출 틀의 `repro`).

```python
mem = psutil.Process().memory_info()
peak = getattr(mem, "peak_wset", mem.rss) / 1e9      # peak working set on Windows, current RSS elsewhere
print(f"장 전체 실행 {time.perf_counter() - T_START:.0f}초, 프로세스 최대 메모리 {peak:.2f}GB")
```

```sample
장 전체 실행 505초, 프로세스 최대 메모리 1.39GB
```

`peak_wset`(가장 컸던 메모리)은 윈도에서만 있고, 다른 운영체제에서는 지금 메모리로 대신한다. 메모리는 6만 장을 float32로 표준화한 배열(약 190MB)과 모델 24개, 학습 중간값이 대부분이다.

::quiz{id="ch19-i09"}

## 19-8. 제출물과 채점표

### 제출 틀

종합 과제의 제출물은 키가 정해진 딕셔너리 하나다. 키를 고정하면 빠진 항목을 기계로 잡을 수 있다.

| 키 | 담는 것 |
|---|---|
| `criteria` | 카드별 합격 기준(19-4절 딕셔너리, 숫자·단위) |
| `results` | 방법 × n × 시드마다 정확도, 셔츠 재현율, 저장 크기, 1장·배치 지연, 학습 시간 |
| `judgements` | 비교 쌍마다 시드별 차이, 평균, 기준 T, r, 판정 |
| `choice` | 카드마다 모델, 결정을 가른 축(`deciding_axis`, 축 어휘의 목록), 테스트 정확도 |
| `limits` | 표본·시드·PC의 한계 |
| `repro` | 시드, 버전, 분할, 실행 시간 |

`deciding_axis`는 19-2절의 축 어휘(여섯 축 + "정확도")에서 고른 **목록**이다. 카드 A처럼 축 두 개가 함께 결정할 수 있다.

```python
AXES = {"데이터 종류", "라벨 양", "라벨 유무", "설명 필요성", "지연", "비용", "정확도"}
REQUIRED = {"criteria", "results", "judgements", "choice", "limits", "repro"}

def check_submission(sub):
    """Fixed keys, non-empty values, deciding_axis is a non-empty subset of AXES, test once per card."""
    assert set(sub) == REQUIRED, f"키가 다르다: {sorted(set(sub) ^ REQUIRED)}"
    assert all(sub[k] for k in REQUIRED), "빈 항목이 있다"
    assert set(sub["criteria"]) == set(sub["choice"]) == {"A", "B", "C"}
    for card, c in sub["choice"].items():
        axes = c["deciding_axis"]
        assert isinstance(axes, list) and axes and set(axes) <= AXES, f"카드 {card}: deciding_axis는 축 어휘의 목록"
        assert isinstance(c["test_acc"], float), f"카드 {card}: 테스트 정확도 하나"
    assert {"seeds", "versions", "split", "runtime_s"} <= set(sub["repro"])
    return "통과"

submission = {
    "criteria": CRITERIA,
    "results": [dict(method=m, n=n, seed=s, **{k: RES[m, n, s][k] for k in ("acc", "shirt", "bytes", "lat1_ms", "batch_ms", "train_s")})
                for (m, n, s) in RES],
    "judgements": [dict(pair=f"{a} - {b}", n=n, d=j["d"].tolist(), mean=j["mean"], T=j["T"], r=j["r"], verdict=j["verdict"])
                   for (a, b, n), j in JUDGE.items()],
    "choice": {"A": {"model": CHOICE["A"], "deciding_axis": ["정확도", "비용"], "test_acc": TEST["A"]["acc"]},
               "B": {"model": CHOICE["B"], "deciding_axis": ["설명 필요성"], "test_acc": TEST["B"]["acc"]},
               "C": {"model": CHOICE["C"], "deciding_axis": ["라벨 양", "비용"], "test_acc": TEST["C"]["acc"]}},
    "limits": "Fashion-MNIST 하나, 시드 3개, 선택 검증 2,000장. 지연·학습 시간은 이 PC(1스레드 중앙값)의 값",
    "repro": {"seeds": SEEDS, "versions": {"torch": torch.__version__, "numpy": np.__version__},
              "split": "pool 58,000 / selection validation 2,000 (stratified, random_state=0) / official test 10,000",
              "runtime_s": round(time.perf_counter() - T_START)},
}
print(check_submission(submission), len(submission["results"]), len(submission["judgements"]))
```

```output
통과 24 12
```

점검 함수가 키·빈 값·축 어휘·테스트 정확도 형식을 확인했다. 결과 24줄(4방법 × 2n × 3시드), 판정 12쌍이다. 버전은 `repro`에 들어 있다.

### 채점표

**채점표**(rubric)는 제출물을 항목별로 점검하는 표다. 17장의 "질문별 표"처럼 항목마다 배점과 만점 조건, 흔한 감점을 적는다. 100점이고, **통과는 70점 이상이면서 ★ 항목이 하나도 0점이 아닐 때**다.

| 항목 | 배점 | 만점 조건 | 흔한 감점 |
|---|---|---|---|
| ★ 합격 기준 수치화 | 15 | 카드마다 모든 요구사항이 숫자와 단위(또는 상대 배수)로 | "빠르게"·"가볍게" 같은 말만(−10) |
| 기준선 | 10 | 최빈값(동률 규칙 명시) + 단순 모델 | 기준선 없이 후보만(−10) |
| ★ 같은 계약 | 15 | 같은 예산·분할·지표, 시드 3개, 조기 종료는 예산 안 | 예산 밖 검증으로 조기 종료(−10), 시드 1개(−5) |
| ★ 판정 근거 | 15 | 짝지은 차이·p·기준·r·판정(세 범주)을 쌍마다 | 평균 정확도만 비교(−10), 경계 사례를 단정(−5) |
| 예산 측정 | 10 | 크기·1장·배치 지연, 측정 조건(PC·스레드·중앙값) | 매개변수 수로 지연을 추정(−5), 조건 누락(−5) |
| ★ 카드별 선택 | 15 | 카드마다 모델·결정 축·대가(카드 B) | 셋 다 "가장 높은 정확도"(−10) |
| 테스트 한 번 | 10 | 고른 모델만 공식 테스트, 이후 재선택 없음 | 여러 모델을 테스트로 비교(−10) |
| 한계·재현 | 10 | 시드·버전·분할·실행 시간, 다른 PC 주의 | 버전 없음(−5) |

### 예시 제출물 채점

다음은 일부러 감점할 곳을 넣은 예시 제출물의 요약이다.

- 카드 A 기준: "앱에 넣으니 가볍고 빠르게". 카드 B·C는 이 장과 같다.
- 기준선: 최빈값(동률이면 작은 번호) 0.100, 로지스틱.
- 계약: 시드 3개, 같은 분할. 단 CNN과 MLP의 조기 종료를 **선택 검증 2,000장**으로 했다.
- 판정: 쌍마다 차이·T·r을 적었지만 CNN − HGB(1,000장, r = 1.00)를 "CNN이 확실히 높다"고 썼다.
- 예산: 크기와 1장·배치 지연을 적었지만 스레드 수와 요약 방식(중앙값)을 적지 않았다.
- 선택: A CNN `["정확도", "비용"]`, B 로지스틱 `["설명 필요성"]`·대가 4.4%p, C 로지스틱 `["라벨 양", "비용"]`.
- 테스트: 고른 모델만 한 번. 한계·재현: 시드·버전·분할·실행 시간을 적었다.

| 항목 | 점수 | 이유 |
|---|---|---|
| ★ 합격 기준 수치화 | 5 / 15 | 카드 A의 크기·지연이 숫자가 아니다(−10). "1MB 이하", "1장 2ms 이하(배포 형태, 1스레드, 300회 중앙값)"로 고친다 |
| 기준선 | 10 / 10 | |
| ★ 같은 계약 | 5 / 15 | 신경망만 예산 밖 라벨 2,000장으로 조기 종료했다(−10). 예산 안 20%로 고친다 |
| ★ 판정 근거 | 10 / 15 | 경계 사례를 단정했다(−5). "경계, 크기 한도가 HGB를 거른다"로 고친다 |
| 예산 측정 | 5 / 10 | 측정 조건 누락(−5) |
| ★ 카드별 선택 | 15 / 15 | |
| 테스트 한 번 | 10 / 10 | |
| 한계·재현 | 10 / 10 | |
| 합계 | 70 / 100 | 70점 이상이고 ★ 항목이 모두 0점이 아니라 **통과**. 하지만 ★ 두 항목이 크게 깎였다 |

경계선에서 통과했지만, 같은 계약 위반은 숫자 전체를 믿을 수 없게 만든다. 조기 종료를 고치면 신경망의 결과가 바뀌므로 판정과 선택도 다시 해야 한다. 점수보다 **고친 뒤 다시 잴 것이 무엇인가**를 보는 데 채점표를 쓴다.

::quiz{id="ch19-i10"}

## 19-9. 선택 기준표 마지막 줄과 다음 공부

### 선택 기준표에 추가

| 상황 | 고를 것 | 이유 | 장 |
|---|---|---|---|
| 새 문제를 받았다 | 요구사항을 숫자 합격 기준(정확도·중요 클래스 지표·크기·지연·비용·설명)으로 바꾸고, 기준선부터 같은 예산·분할·여러 시드로 재서, 판정 규칙으로 차이가 없으면 기준을 넘는 가장 싼 것 | 기준 없이 고르면 가장 높은 점수만 보게 되고, 잡음 범위의 차이로 비싼 모델을 고른다 | 19 |

이 줄이 85줄을 쓰는 순서다. 데이터 종류와 라벨이 후보를 정하고(19-2절 그림), 설명·지연·비용이 필수 조건으로 후보를 거르고, 남은 후보는 같은 계약으로 재서 판정 규칙으로 고른다. 85줄의 나머지 대부분(작업 절차)은 그 측정이 공정하도록 지키는 규칙이다.

### 이 교재가 다루지 않은 것

이 교재는 계획서의 범위 안에서 CPU 한 대로 직접 재 볼 수 있는 것만 다뤘다. 보상을 받으며 행동을 배우는 **강화학습**, GPU 여러 대로 큰 모델을 처음부터 학습하는 **대규모 학습**, 모델을 서비스로 올리고 입력 분포가 바뀌는 것을 감시하며 다시 학습하는 **배포·운영**은 다루지 않았다. 어느 쪽으로 가든 이 장의 순서(숫자 기준 → 기준선 → 같은 계약 → 판정 → 테스트 한 번)는 그대로 쓴다.

::quiz{id="ch19-i11"}

## 19-10. 수학·구현 상자: 두 정확도 차이의 표준오차, 중앙값, 매개변수 × 바이트

**정확도의 표준오차(13장).** 검증 $n$장에서 맞힌 비율 $\hat p$는 각 장의 맞음·틀림(0·1)의 평균이다. 장마다 독립이고 맞힐 확률이 $p$라면 분산은 $p(1-p)/n$이고 표준오차는

$$
\mathrm{SE}(\hat p) = \sqrt{\frac{p(1-p)}{n}}
$$

이다. $n = 2{,}000$, $p = 0.8$이면 약 0.0089(0.89%p)다.

**두 정확도 차이의 표준오차.** 두 모델 a·b의 정확도 차이 $\hat p_a - \hat p_b$의 분산은

$$
\mathrm{Var}(\hat p_a - \hat p_b) = \mathrm{Var}(\hat p_a) + \mathrm{Var}(\hat p_b) - 2\,\mathrm{Cov}(\hat p_a, \hat p_b)
$$

이다. 두 정확도를 **서로 다른** 검증 세트로 쟀다면 공분산이 0이고, 두 분산이 비슷하면 차이의 표준오차는 $\sqrt{2}\,\mathrm{SE}$다. 이 장의 기준 $T = 2\sqrt{2}\,\mathrm{SE}$는 이 어림의 두 배다. 그런데 이 장은 두 모델을 **같은** 검증 2,000장으로 쟀다. 두 모델은 같은 쉬운 사진을 함께 맞히고 같은 어려운 사진을 함께 틀리는 경향이 있어 공분산이 양수이고, 그만큼 실제 차이의 잡음은 $\sqrt{2}\,\mathrm{SE}$보다 작다. 그래서 이 기준은 차이를 "있다"고 말하는 데 **보수적**이다. 같은 사진에서 한쪽만 맞힌 수를 세는 짝지은 검정(McNemar 검정 등)은 이 공분산을 직접 쓰지만 이 장은 다루지 않았다. 또 시드 3개의 평균 $\bar d$는 표본·초기값의 흔들림도 함께 줄이므로, 이 기준은 시드 사이의 흔들림을 따로 모형화하지 않은 **이 장의 약속**이다. 경계 폭 ±10%(0.9 ≤ r < 1.1)도 약속이다.

**p를 두 평균의 평균으로.** $T$는 $p$에 따라 달라진다. $p$를 "a의 평균"으로 잡으면 a·b를 바꿨을 때 $T$가 달라져, r이 1 근처인 쌍에서 판정이 뒤집힐 수 있다. 두 평균의 평균 $p = (\bar p_a + \bar p_b)/2$는 순서를 바꿔도 같다.

**중앙값으로 시간 재기.** 18장은 같은 계산을 몇 번 재서 **최솟값**을 썼다. 최솟값은 "방해가 없을 때 이 PC가 낼 수 있는 가장 빠른 시간"에 가깝고, 짧은 계산의 순수한 비용을 비교할 때 알맞다. 이 장은 **중앙값**을 쓴다. 지연 한도는 서비스에서 "보통 걸리는 시간"을 묻고, 300회 중 몇 번 다른 프로그램이 끼어들어 길어진 측정은 중앙값을 거의 움직이지 않는다. 평균은 그런 긴 측정 몇 개에 끌려 올라간다. 실제 서비스라면 "100번 중 99번은 이 안에"를 뜻하는 99번째 백분위수 같은 꼬리 값도 함께 본다. 이 장의 `measure`가 측정값 목록을 그대로 돌려주는 것은 이렇게 나중에 다른 요약을 낼 수 있게 하기 위해서다. PyTorch에는 이런 일을 더 꼼꼼히 해 주는 `torch.utils.benchmark`가 있다.

**매개변수 × 바이트(18장).** float32 매개변수 $N$개는 $4N$바이트다. 이 장의 CNN은 $9{,}098 \times 4 = 36{,}392$바이트이고, `torch.save`한 파일은 여기에 키 이름과 형식 정보가 붙어 조금 더 크다(19-6절). 저장 크기는 매개변수 수로 정해지지만 계산량은 아니다. 합성곱 층은 같은 $3 \times 3$ 가중치를 위치마다 다시 곱하므로, 첫 층만 해도 $28 \times 28$ 위치 × 출력 8채널 × 9 = 56,448번 곱한다. 매개변수는 80개뿐이다.

## 19-11. 실습과 문제

[실습/문제/ch19_어떤_AI를_쓸까_총정리.ipynb](/notebooks/ai/문제/ch19_어떤_AI를_쓸까_총정리.ipynb)를 `.venv` 커널로 열고 위에서부터 푼다. 다 푼 뒤 [해설 노트북](/notebooks/ai/해설/ch19_어떤_AI를_쓸까_총정리.ipynb)과 비교한다. 노트북은 원고와 같은 분할·학습 조건으로 **n = 100, 시드 하나**만 학습한다(1분 안팎). 점검 셀은 딕셔너리의 키·단위, 계산값, 함수 반환 형태, 고정 입력에서의 함수 동작(판정·카드 선택은 원고의 고정 결과 표로)만 확인하고, 내가 잰 정확도·지연은 보지 않는다.

| 번호 | 유형 | 내용 |
|---|---|---|
| 1 | 코드 | 카드 문장을 합격 기준 딕셔너리로(키·단위 고정) |
| 2 | 코드 | 최빈값 기준선과 동률 규칙 |
| 3 | 코드 | 매개변수 수와 float32 바이트 |
| 4 | 코드 | 직렬화 크기와 다시 불러오기 |
| 5 | 코드 | 지연 측정 함수(측정값 목록 반환, 중앙값은 따로) |
| 6 | 코드 | 정확도 표준오차와 기준 T |
| 7 | 코드 | 고정 결과 표에서 예산을 넘는 후보 거르기 |
| 8 | 코드 | 판정 함수(경계·부호 섞임·인자 순서) |
| 9 | 코드 | 고정 결과 표로 카드 A·B·C 고르기 |
| 10 | 사례 | 제출 틀 채우기(결정 축 어휘·한계) |

## 19-12. 공식 문서와 참고 자료

- scikit-learn `LogisticRegression`(`max_iter`, 기본 `solver='lbfgs'`, `n_iter_`): <https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html>
- scikit-learn `ConvergenceWarning`: <https://scikit-learn.org/stable/modules/generated/sklearn.exceptions.ConvergenceWarning.html>
- scikit-learn `HistGradientBoostingClassifier`(`early_stopping`의 `'auto'`는 표본 1만 개 초과일 때 켜진다, `validation_fraction` 기본 0.1): <https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html>
- scikit-learn 모델 저장(pickle·joblib의 보안 주의): <https://scikit-learn.org/stable/model_persistence.html>
- scikit-learn `confusion_matrix`, `recall_score`(`labels`, `average`): <https://scikit-learn.org/stable/modules/generated/sklearn.metrics.confusion_matrix.html>, <https://scikit-learn.org/stable/modules/generated/sklearn.metrics.recall_score.html>
- scikit-learn `train_test_split`(`stratify`): <https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.train_test_split.html>
- threadpoolctl(`threadpool_limits`, NumPy·sklearn의 스레드 수 제한): <https://github.com/joblib/threadpoolctl>
- PyTorch `torch.set_num_threads`: <https://docs.pytorch.org/docs/2.11/generated/torch.set_num_threads.html>
- PyTorch 모델 저장과 불러오기(`state_dict`, `torch.save`): <https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html>
- PyTorch `torch.utils.benchmark`(더 꼼꼼한 시간 측정 도구): <https://docs.pytorch.org/docs/2.11/benchmark_utils.html>
- Python `time.perf_counter`(단조 고해상도 시계): <https://docs.python.org/3/library/time.html#time.perf_counter>
- Python `statistics.median`(중앙값의 정의): <https://docs.python.org/3/library/statistics.html#statistics.median>
- Fashion-MNIST 저장소(데이터 설명·MIT 라이선스): <https://github.com/zalandoresearch/fashion-mnist>
- McNemar 검정(같은 표본에서 두 분류기를 짝지어 비교하는 검정, 이 장은 다루지 않음) Dietterich(1998) "Approximate Statistical Tests for Comparing Supervised Classification Learning Algorithms": <https://doi.org/10.1162/089976698300017197>
