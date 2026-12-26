---
title: 이벤트 루프와 Promise
description: 동기 코드와 예약한 콜백의 순서를 읽고 Promise 체인으로 결과를 연결한다.
chapter: 11
order: 11
minutes: {read: 55, practice: 45}
prerequisites: [3,8,10]
objectives:
  - {text: "동기 코드와 호출 스택의 반환 순서를 추적한다.", check: quiz}
  - {text: "태스크와 마이크로태스크의 실행 순서를 예상한다.", check: quiz}
  - {text: "Promise의 상태와 then·catch를 설명한다.", check: quiz}
  - {text: "체이닝에서 값과 Promise가 이어지는 방식을 구분한다.", check: quiz}
---

## 11-1. 이 장에서 할 일

10장에서 나중에 실행할 이벤트 콜백을 등록했다. 이 장에서는 같은 모듈에서 이미 실행 중인 코드와 예약된 콜백의 순서를 비교하고, 주문 처리를 Promise 체인으로 묶는다. 읽기 55분, 실습 45분을 잡는다.

| 학습 목표 | 확인할 곳 |
|---|---|
| 동기 코드와 호출 스택의 반환 순서를 추적한다. | 함수가 끝나는 순서 |
| 태스크와 마이크로태스크의 실행 순서를 예상한다. | 타이머를 예약한 뒤 실행하기, 마이크로태스크와 타이머 비교하기, 현재 로그와 나중 로그를 구분하기 |
| Promise의 상태와 then·catch를 설명한다. | Promise의 상태와 콜백, 거부된 결과를 처리하기 |
| 체이닝에서 값과 Promise가 이어지는 방식을 구분한다. | then이 반환한 값을 이어 받기, Promise를 반환하는 콜백 |

![호출이 쌓이고 끝나는 순서](/figures/js/ch11_stack.svg)

그림 설명. order에서 pack을 부른다, pack이 끝나면 order로 돌아온다, order가 끝나면 바깥 코드가 이어진다.

## 11-2. 함수가 끝나는 순서

03장에서 함수를 호출하면 호출한 자리에서 반환값을 받았다. 함수가 다른 함수를 부르면 안쪽 호출이 먼저 끝난다. 아래 네 줄을 먼저 종이에 적어 본다.

```js
function pack() { console.log('포장'); }
function order() {
  console.log('주문 시작');
  pack();
  console.log('주문 끝');
}
order();
console.log('파일 끝');
```

```output
주문 시작
포장
주문 끝
파일 끝
```

호출 스택(call stack)은 아직 끝나지 않은 함수 호출을 쌓아 둔다.

order가 pack을 부르면 pack이 위에 놓인다. pack이 끝나면 바로 아래에 있던 order가 이어서 실행한다. 마지막에 order도 끝나야 바깥 코드가 이어진다.

### 세 함수가 겹치면 돌아갈 자리 찾기

할인 문구를 만드는 함수가 수량을 읽는 함수를 호출한다. 각각 눈에 보이는 출력을 남겨 어느 호출이 아직 끝나지 않았는지 확인한다. 바깥 호출에서 사용하는 반환값과 안쪽 함수가 화면에 출력한 문구도 구분한다.

**실행 전 예측.** 수량을 읽기 전에 할인 출력이 나올 수 있는지 표시하고, 파일 끝까지 네 줄을 적는다.

```js
function quantity() {
  console.log('수량 읽기');
  return 3;
}
function price() {
  console.log('계산 시작');
  const n = quantity();
  console.log('수량 사용');
  return n * 500;
}
const total = price();
console.log(total);
```

```output
계산 시작
수량 읽기
수량 사용
1500
```

| 지금 실행하는 곳 | 아직 남은 호출 | 이번 출력 |
|---|---|---|
| price에 들어감 | 바깥 코드 → price | 계산 시작 |
| quantity에 들어감 | 바깥 코드 → price → quantity | 수량 읽기 |
| quantity가 반환함 | 바깥 코드 → price | 수량 사용 |
| price가 반환함 | 바깥 코드 | 1500 |

quantity가 반환하는 3은 price 가운데에서 쓰는 값이다. 호출한 자리는 아직 실행을 마치지 않았다. 최상위 코드의 total은 price가 반환한 1500을 받는다.

**바꿔 보기.** price의 console.log 바로 앞에 quantity()를 한 번 더 넣는다. 두 번째 호출에서 반환값을 어디에도 대입하지 않아도 함수 내부의 로그는 실행된다. 먼저 예상한 뒤 실제로 비교한다.

::interactive{name="call-stack" fallback="ch11_stack"}

그림에서 다음 단계로 넘어가기 전에 가장 위 호출을 말해 본다. 안쪽 호출이 끝날 때 스택에서 빠지는 이름과, 출력 목록에 남는 문장을 따로 읽는다.

::quiz{id="ch11-i01"}

## 11-3. 타이머를 예약한 뒤 실행하기

타이머를 설정하는 줄과 예약한 함수가 실제로 실행되는 줄을 나눠서 읽는다.

```js
console.log('시작');
setTimeout(() => console.log('타이머'), 0);
console.log('끝');
```

```output
시작
끝
타이머
```

지연값 0은 타이머 콜백을 지금 실행하라는 뜻이 아니다.

setTimeout 호출은 콜백을 예약하고 반환한다. Node는 현재 실행 중인 코드를 먼저 끝낸다. 이 예제는 출력의 순서를 보여 주며 실제 대기 시간을 재지 않는다. 브라우저에서는 타이머 콜백이 태스크(task)로 실행되고 Node에도 대응하는 타이머 처리 단계가 있다.

### 예약된 함수와 바로 부른 함수 비교하기

타이머의 콜백으로 함수 이름을 넘기면 실행 시점을 맡긴다. 이름 뒤에 괄호를 붙이면 그 자리에서 직접 호출한다. 두 줄을 바꾸어 실수하면 실행 시점만 달라지는 것이 아니라 전달되는 값도 달라진다.

**실행 전 예측.** 예약된 알림과 바로 호출한 알림 중 어느 것이 먼저 출력되는지 적는다.

```js
function report(label) {
  console.log(label);
}
console.log('시작');
setTimeout(() => report('예약 알림'), 0);
report('직접 알림');
console.log('끝');
```

```output
시작
직접 알림
끝
예약 알림
```

| 표현 | 지금 실행되는 부분 | 나중에 실행되는 부분 |
|---|---|---|
| report(문구) | report 함수 본문 | 없음 |
| () => report(문구) | 함수 값을 만듦 | 콜백이 불릴 때 report 실행 |
| setTimeout(콜백, 0) | 타이머를 예약 | 예약한 콜백 실행 |

setTimeout의 첫 인수에 report의 반환값을 넘기기 쉬운 이유는 함수 이름이 호출식에도 그대로 적히기 때문이다. 예약할 때 보고 싶은 코드는 화살표 함수 안에 둔다.

**디버깅.** 예약한 메시지가 동기 메시지보다 먼저 보이면 setTimeout의 괄호 안에 report 호출식을 직접 적었는지 확인한다. 실제 대기 시간은 이 실습의 판정에 쓰지 않는다.

**바꿔 보기.** 동기 호출을 두 줄로 늘린다. 타이머를 등록하는 줄은 그대로 두고도 예약 알림이 두 줄 뒤에 나오는지 확인한다.

::quiz{id="ch11-i02"}

## 11-4. Promise의 상태와 콜백

Promise는 나중에 완료될 수 있는 일의 결과를 나타낸다. 이미 성공한 Promise에도 then으로 값을 읽는 콜백을 등록할 수 있다.

```js
const receipt = Promise.resolve('접수');
receipt.then((value) => console.log(value));
console.log('등록 끝');
```

```output
등록 끝
접수
```

이미 성공한 Promise에 then을 붙여도 콜백은 현재 동기 코드 뒤에 실행된다.

결과가 아직 없으면 대기(pending), 성공하면 이행(fulfilled), 실패하면 거부(rejected)다. 이행과 거부를 합쳐 결정된 상태(settled)라고 한다. 예제의 Promise는 이미 이행했지만 then은 현재 코드가 실행 중인 자리에서 콜백을 바로 호출하지 않는다.

### 하나의 결과를 두 곳에서 읽기

이미 이행한 Promise를 두 콜백이 읽는다. 하나는 수량을 그대로 출력하고, 다른 하나는 단가를 곱해 메시지를 만든다.

**실행 전 예측.** 두 콜백이 이미 저장된 3을 각각 받는지, 첫 콜백이 두 번째의 값을 바꾸는지 판단한다.

```js
const order = Promise.resolve(3);
order.then((n) => {
  console.log('수량', n);
  return n + 1;
});
order.then((n) => console.log('합계', n * 500));
console.log('등록 완료');
```

```output
등록 완료
수량 3
합계 1500
```

| 연결한 자리 | 콜백이 읽는 값 | 다음 값의 위치 |
|---|---|---|
| 처음 order.then | 3 | 반환값 4는 첫 then이 만든 Promise |
| 두 번째 order.then | 3 | 같은 원래 Promise에 붙음 |
| 바깥 로그 | Promise 값을 읽지 않음 | 등록을 끝낸 사실만 출력 |

같은 Promise에 콜백을 둘 붙이는 것과 then().then()으로 잇는 일은 다르다. 원래 값 하나로 서로 다른 일을 시작하려면 같은 Promise에 붙이고, 첫 결과가 다음에 필요하면 첫 then이 돌려준 Promise를 사용한다.

**바꿔 보기.** 첫 호출을 const increased에 저장하고 두 번째 로그를 increased.then에 붙인다. 합계가 2000으로 바뀌는 이유를 인수가 어디에서 오는지 기준으로 설명한다.

**기록.** 동기 로그가 언제 나오는지와 각 콜백이 어떤 Promise에 붙었는지는 다른 질문이다. 둘을 한 줄에 설명하기 어려우면 연결부터 화살표로 그린다.

::quiz{id="ch11-i03"}

## 11-5. 마이크로태스크와 타이머 비교하기

같은 모듈에서 타이머와 Promise 콜백을 함께 예약한다. 둘 다 동기 코드보다 늦지만 실행 순서가 같은 것은 아니다.

```js
setTimeout(() => console.log('타이머'), 0);
Promise.resolve().then(() => console.log('Promise'));
console.log('동기');
```

```output
동기
Promise
타이머
```

이 예제에서는 동기 코드 다음에 Promise 마이크로태스크가 실행되고 그 뒤 타이머가 실행된다.

Promise 반응 콜백은 마이크로태스크(microtask)로 실행한다. 현재 실행이 끝났을 때 마이크로태스크 큐를 비운 뒤 타이머로 넘어간다. 콜백 안에서 추가한 마이크로태스크도 비울 대상이다. 이 예에서는 입출력을 함께 예약하거나 Node의 별도 큐를 섞지 않는다.

![현재 코드와 예약된 콜백](/figures/js/ch11_queues.svg)

그림 설명. 현재 동기 코드, Promise 마이크로태스크, 타이머 콜백.

### 마이크로태스크 안에서 다시 예약하기

첫 Promise에서 새 콜백을 예약한다. 타이머 등록 줄이 먼저 보이더라도 현재 마이크로태스크를 모두 마치는지 확인한다.

**실행 전 예측.** 중첩 예약을 넣으면 타이머와 다음 Promise 중 어느 메시지가 앞설지 정한다.

```js
setTimeout(() => console.log('타이머'), 0);
Promise.resolve().then(() => {
  console.log('첫 Promise');
  Promise.resolve().then(() => console.log('다음 Promise'));
});
console.log('동기');
```

```output
동기
첫 Promise
다음 Promise
타이머
```

| 방금 끝난 실행 | 마이크로태스크 | 타이머 |
|---|---|---|
| 동기 코드 | 첫 Promise | 대기 |
| 첫 Promise | 다음 Promise | 대기 |
| 다음 Promise | 비어 있음 | 실행 가능 |

::interactive{name="event-loop" fallback="ch11_queues"}

먼저 추가 예약 옵션을 끈 채 끝까지 진행한다. 처음으로 돌아가 옵션을 켠 다음, 기존 다이어그램에 어떤 콜백이 추가되는지 비교한다.

**디버깅.** 코드에서 등록 위치가 더 위에 있다는 이유로 항상 먼저 실행된다고 판단하면 서로 다른 종류의 대기를 하나로 섞은 것이다. 콜백의 종류와 현재 차례가 끝나는 지점을 따로 적는다.

### 마이크로태스크를 직접 예약하기

`queueMicrotask(콜백)`은 Promise를 만들지 않고 마이크로태스크 하나를 예약한다. 같은 마이크로태스크 큐에 들어가므로 Promise 콜백과는 예약한 순서대로 실행된다.

```js
setTimeout(() => console.log('타이머'), 0);
queueMicrotask(() => console.log('queueMicrotask'));
Promise.resolve().then(() => console.log('Promise'));
console.log('동기');
```

```output
동기
queueMicrotask
Promise
타이머
```

| 예약 방법 | 들어가는 곳 | 이 예의 순서 |
|---|---|---|
| 동기 코드 | 지금 실행 | 1 |
| `queueMicrotask`, Promise의 `then` | 마이크로태스크 큐 | 2, 3 (예약한 순서) |
| `setTimeout` | 타이머(태스크) | 4 |

면접에서는 "동기 → 마이크로태스크 전부 → 다음 태스크 하나" 순서를 묻는 경우가 많다. 사용자가 실제로 누른 클릭의 리스너도 태스크로 실행되므로 같은 규칙을 따른다. 10장의 `.click()`처럼 코드에서 부른 이벤트는 그 줄에서 바로 리스너를 실행한다는 점이 다르다. Node에는 `process.nextTick`이라는 별도 큐도 있다. CommonJS 파일에서는 이 큐가 Promise 콜백보다 먼저 비워지지만, `.mjs` 모듈의 최상위 코드에서는 순서가 달라질 수 있다. 실행 환경에 따라 달라지는 순서에 프로그램의 정확성을 기대지 않는다.

::quiz{id="ch11-i04"}

## 11-6. then이 반환한 값을 이어 받기

주문 수량을 숫자로 바꾸고 단가를 곱한다. 각 단계의 반환값이 다음 단계의 입력으로 들어가는지 확인한다.

```js
Promise.resolve('3')
  .then((text) => Number(text))
  .then((quantity) => quantity * 500)
  .then((total) => console.log(total));
```

```output
1500
```

then이 만든 새 Promise에 다음 then을 연결한다.

첫 콜백이 반환한 숫자 3으로 새 Promise가 이행하고, 다음 콜백이 반환한 1500이 그다음 입력이 된다. 중괄호로 콜백 본문을 쓰고 return을 빼면 전달되는 값은 undefined다. 원래 Promise의 결과인 문자열은 바뀌지 않는다.

### 함수 블록에서 return이 빠졌을 때

앞 단계에서 수량을 하나 늘린 뒤 합계를 내려 했다. 첫 콜백의 계산식은 평가되지만 다음 콜백이 받는 값은 따로 확인해야 한다.

**실행 전 예측.** 첫 단계에서 지정한 코드가 4를 전달하는지, 다음 단계 출력이 어떻게 되는지 적는다.

```js
Promise.resolve(3)
  .then((n) => {
    n + 1;
  })
  .then((n) => {
    console.log(n);
    console.log(n * 500);
  });
```

```output
undefined
NaN
```

| 콜백 본문 | 다음 단계에 전달하는 값 |
|---|---|
| n => n + 1 | 4 |
| n => { return n + 1; } | 4 |
| n => { n + 1; } | undefined |

합계가 NaN일 때 곱셈만 고치기보다 입력이 어디에서 왔는지부터 확인한다. 위 코드는 n에 500을 곱하는 계산 이전에 undefined를 받는다.

**고쳐 보기.** 첫 콜백에 return을 추가하면 다음 출력은 4와 2000이다. 표현식 본문으로 바꿔도 같은 결과가 나는지 대조한다.

**전이.** 03장에서 출력과 반환을 분리했다. Promise 체인도 화면에 어떤 문구가 보였는지와 다음 단계에 어떤 값이 전달됐는지를 나누어 읽는다.

::quiz{id="ch11-i05"}

## 11-7. Promise를 반환하는 콜백

어떤 단계는 즉시 값을 돌려줄 수 있지만, 다른 단계가 끝날 때까지 기다려야 할 수도 있다.

```js
function prepare() {
  return new Promise((resolve) => {
    setTimeout(() => resolve('준비'), 0);
  });
}
Promise.resolve()
  .then(() => prepare())
  .then((state) => console.log(state));
console.log('예약');
```

```output
예약
준비
```

콜백에서 Promise를 반환하면 다음 단계는 그 결과가 결정될 때까지 기다린다.

Promise 생성자에 넘긴 함수는 생성할 때 동기적으로 실행된다. 이 예에서는 그 함수가 타이머를 예약하고, 타이머가 실행될 때 resolve를 호출해 결과를 알린다. prepare를 호출만 하고 Promise를 반환하지 않으면 체인이 그 작업을 기다릴 근거가 없다.

### 내부 작업을 반환했을 때와 빠뜨렸을 때

두 함수 모두 prepare를 호출하더라도 외부 체인이 그 결과를 기다리는지에 차이가 생긴다. 하나를 먼저 실행하고 반환문을 지운 뒤 같은 결과인지 비교한다.

**실행 전 예측.** 준비 결과와 다음 단계가 받은 값의 위치를 각각 예상한다.

```js
const prepare = () => Promise.resolve('준비');
Promise.resolve()
  .then(() => { prepare(); })
  .then((state) => console.log('반환 없음', state));
Promise.resolve()
  .then(() => prepare())
  .then((state) => console.log('반환함', state));
```

```output
반환 없음 undefined
반환함 준비
```

| 동작 | 바깥 콜백의 반환 | 다음 단계 |
|---|---|---|
| 내부 호출만 함 | undefined | 내부의 이행 값과 연결되지 않음 |
| 내부 Promise 반환 | prepare()의 Promise | 이행 값 준비를 받음 |
| 일반 값 반환 | 해당 값 | 그 값으로 연결됨 |

두 체인의 로그는 이 예의 실행 결과다. 서로 연결되지 않은 작업들의 순서를 보장하는 규칙으로 사용하기보다, 각 체인에 연결된 반환값을 비교한다.

**고쳐 보기.** prepare를 타이머로 완료되는 Promise로 바꾼다. 정상 체인에서는 기다린 결과를 읽고, 반환을 빠뜨린 체인에서는 기다릴 근거가 없다는 설명은 그대로 적용한다.

**디버깅.** 다음 화면이 준비 전에 켜지면 단계 함수가 실제 무엇을 반환하는지 먼저 확인한다. Promise.resolve를 새로 덧붙이기 전에 필요한 작업의 Promise를 그대로 전달했는지 본다.

::quiz{id="ch11-i06"}

## 11-8. 거부된 결과를 처리하기

주문을 받을 수 없으면 성공 다음 처리를 건너뛰고 오류 메시지를 받는다. 08장의 try/catch와 달리 여기서는 Promise 체인에 catch를 붙인다.

```js
Promise.reject(new Error('수량 오류'))
  .then(() => console.log('저장'))
  .catch((error) => {
    console.log(error.message);
    return '다시 입력';
  })
  .then(console.log);
```

```output
수량 오류
다시 입력
```

거부된 Promise는 성공 콜백을 건너뛰고 연결된 catch에서 처리할 수 있다.

catch에서 정상 값을 반환하면 그다음 Promise는 이행해 성공 콜백을 실행한다. 실패를 계속 전달하려면 catch에서 다시 예외를 던지거나 거부된 Promise를 반환한다. new Error로 만든 값의 message는 08장에서 확인했다.

![결과에 따라 이어지는 Promise 체인](/figures/js/ch11_chain.svg)

그림 설명. 이행 → then으로 결과 전달, 거부 → catch로 원인 전달, 정상 값을 반환하면 다음 then 실행.

### 진짜 복구와 오류 다시 전달하기

같은 셈을 수행하다가 오류가 나면 안내문을 표시하고 흐름을 복구하거나, 원인을 추가해서 호출한 쪽에 다시 전달할 수 있다.

**실행 전 예측.** 중간 catch가 다시 던지면 마지막 then이 실행되는지 판단한다.

```js
Promise.reject(new Error('수량 오류'))
  .catch((error) => {
    console.log('확인', error.message);
    throw new Error('주문 보류');
  })
  .then(() => console.log('저장'))
  .catch((error) => console.log('최종', error.message));
```

```output
확인 수량 오류
최종 주문 보류
```

| catch 안에서 한 일 | 이어서 받을 결과 |
|---|---|
| 안내 값을 반환 | 다음 Promise가 이행 |
| 예외를 다시 던짐 | 다음 Promise가 거부 |
| 정상적으로 끝남 | undefined로 이행 |

Promise.reject는 Error 객체 외에도 문자열을 이유로 받을 수 있다. 여기서는 발생 위치와 메시지를 함께 확인하기 쉽게 Error를 사용했다. 원래 오류를 계속 전달하려면 throw error로 다시 던질 수 있다.

**바꿔 보기.** 중간 throw를 return으로 바꾼다. 오류 경로가 복구되면 저장 문구가 나오는지 확인한다. 실제 저장 여부는 복구한 값이 주문으로 쓸 수 있는지와 함께 판단한다.

**설명해 보기.** 저장 문구가 안 나온 원인을 catch가 없어서라고 말하면 중간 catch와 마지막 catch를 구별하지 못한다. 어느 단계가 실패를 다시 만들었는지를 찾아 말한다.

::quiz{id="ch11-i07"}

## 11-9. 현재 로그와 나중 로그를 구분하기

출력 순서를 확인할 때는 코드 줄의 위치만 보는 대신 지금 호출한 함수와 예약한 함수를 구분한다.

```js
new Promise((resolve) => {
  console.log('생성자');
  resolve();
}).then(() => console.log('then'));
console.log('바깥');
```

```output
생성자
바깥
then
```

Promise 생성자에 전달한 실행 함수는 생성 시점에 실행한다.

생성자 실행 함수와 then 콜백의 실행 시점이 다르다. 코드 오른쪽의 resolve 호출은 Promise 상태를 바꾸지만, 등록한 then 콜백을 그 자리에서 실행하지 않는다.

### 실행 함수·등록·알림을 따로 기록하기

Promise에 결과를 넣는 resolve를 호출하는 줄, 결과 처리 콜백을 등록하는 줄, 등록 뒤 실행하는 동기 코드를 하나의 예로 확인한다.

**실행 전 예측.** 생성자 안에서 resolve 다음에 작성한 로그와 then 로그의 순서를 먼저 적는다.

```js
const job = new Promise((resolve) => {
  console.log('생성');
  resolve(3);
  console.log('결과 전달 뒤');
});
job.then((n) => console.log('then', n));
console.log('등록 뒤');
```

```output
생성
결과 전달 뒤
등록 뒤
then 3
```

| 줄이 하는 일 | 정확히 확인할 점 |
|---|---|
| 생성자 실행 함수 | 만드는 시점에 실행함 |
| resolve(3) | Promise 결과를 이행 값 3으로 정함 |
| then 등록 | 새 콜백을 연결함 |
| then 콜백 | 나중에 3을 읽음 |

resolve를 호출하는 일은 생성자 안쪽 함수를 반환하는 일과 별개다. 호출 뒤에 이어지는 동기 구문이 있다면 그 구문도 실행된다.

**바꿔 보기.** resolve 바로 뒤에 return을 추가한다. 현재 함수에서 생략된 로그와 Promise에 저장된 결과를 각각 확인한다.

**쓰임.** 주문 값이 준비되는 자리에서 먼저 결과를 정하고, 화면 문구를 표시하는 코드는 then에서 그 결과를 읽는다. 둘을 섞으면 새 요청이나 오류 경로를 추가할 때 출력 위치를 찾기 어렵다.

::quiz{id="ch11-i08"}

### 주문 처리 결과를 한 흐름으로 따라가기

주문 수량을 받아 총액을 보여 준다. 문자열을 숫자로 바꾸고 유효한 수량이면 금액을 계산한다. 수량이 비어 있는 경우는 별도의 오류 경로로 보낸다. 자리를 나누어 기록하면 왜 화면에 두 문구가 동시에 뜨지 않는지 설명할 수 있다.

```js
function total(raw) {
  return Promise.resolve(raw)
    .then((value) => {
      if (value.trim() === '') throw new Error('수량 입력 필요');
      return Number(value);
    })
    .then((quantity) => quantity * 500);
}
const first = total('3');
first.then((amount) => console.log('합계', amount))
  .then(() => total(''))
  .catch((error) => console.log(error.message));
console.log('확인 시작');
```

```output
확인 시작
합계 1500
수량 입력 필요
```

| 입력 | 첫 변환 단계 | 성공 로그 | 실패 로그 |
|---|---|---|---|
| 3 | 숫자 3으로 바뀜 | 합계 1500 | 없음 |
| 빈 문자열 | 오류가 던져짐 | 없음 | 수량 입력 필요 |

두 번째 입력이 첫 번째의 뒤에서 시작하도록 체인으로 연결했다. 첫 값이 실패했다면 뒤의 성공 콜백은 건너뛴다. 이 예는 빈 입력을 잡는 데 집중한다. 숫자로 바꿀 수 없는 문자열을 검사하려면 Number 결과가 NaN인지도 확인할 수 있다.

### 처음 스스로 분석하는 순서

1. 동기 코드마다 언제 실행되는지 표시한다. 바깥 로그는 먼저 적는다.
2. Promise 콜백과 타이머 콜백을 다른 칸에 적는다.
3. then 콜백이 값을 반환하는지, Promise를 반환하는지, 예외를 던지는지 확인한다.
4. 실패 뒤 catch에서 어떤 값이나 오류를 돌려주는지 따라간다.
5. 한 줄씩 출력하고, 예측이 갈라진 최초의 줄을 설명한다.

### 자주 만나는 증상 비교

| 관찰한 결과 | 다시 볼 위치 | 다음에 할 작은 실험 |
|---|---|---|
| 다음 단계의 입력이 undefined | then 콜백의 return | 함께 출력한 값과 반환 값을 구분한다. |
| 타이머가 동기 출력 뒤에 나타남 | 예약한 함수의 실행 시점 | 예약 줄 앞뒤에 다른 로그를 넣는다. |
| 실패 뒤 then까지 실행됨 | catch가 정상 값을 반환했는지 | 다시 던지는 경우와 나란히 실행한다. |
| 다음 단계가 작업을 기다리지 않음 | 콜백이 반환하는 Promise | 호출만 하는 버전과 반환하는 버전을 비교한다. |

### 순서를 고를 때의 관찰 범위

동일한 코드에서 메시지를 하나씩 기록하면 순서를 설명할 수 있다. 서로 다른 요청이 언제 도착할지는 실제 환경에 따라 달라진다. 이 장의 예제는 Promise 마이크로태스크와 예약된 타이머를 같은 동기 실행 구간 안에서 비교한다.

| 결과가 달라 보일 때 | 먼저 통제할 조건 |
|---|---|
| 코드 실행을 반복했더니 로그 개수가 달라짐 | 이전에 켠 Node 실행이나 브라우저 페이지를 구분한다. |
| 타이머 시간만 바꿨더니 체인에서 받은 값이 달라짐 | 계산 함수의 반환 표현과 시작 위치가 함께 바뀌었는지 확인한다. |
| 두 주문 출력이 섞임 | 각 체인을 서로 기다리게 했는지, 두 작업을 독립적으로 시작했는지 적는다. |

### 스스로 확인하기

- 처음 만든 스택 그림에서 가장 위에 있는 함수가 어느 줄에 돌아갈지 말한다.
- 마이크로태스크에서 마이크로태스크를 추가하면 큐가 언제 비는지 설명한다.
- 계산, 기다림, 실패 복구에 해당하는 세 종류의 콜백을 각각 골라 다음 단계 값을 예측한다.
- 각 예제를 새 파일로 저장해 하나씩 실행한다. 여러 예제를 한 파일에 그대로 붙이면 서로 독립인 타이머와 Promise가 섞여 해석하기 어렵다.

## 11-10. 실습과 문제

문제본을 내려받아 TODO를 채우고 Node 또는 브라우저에서 실행한다. 각 파일 첫 줄의 실행 안내를 따른다.

| 번호 | 과제 | 문제본 | 해설본 |
|---|---|---|---|
| 01 | 호출 순서 기록 | [문제 01](/exercises/js/문제/ch11_01.mjs) | [해설 01](/exercises/js/해설/ch11_01.mjs) |
| 02 | 타이머 예약 | [문제 02](/exercises/js/문제/ch11_02.mjs) | [해설 02](/exercises/js/해설/ch11_02.mjs) |
| 03 | 성공한 결과 읽기 | [문제 03](/exercises/js/문제/ch11_03.mjs) | [해설 03](/exercises/js/해설/ch11_03.mjs) |
| 04 | 마이크로태스크와 타이머 | [문제 04](/exercises/js/문제/ch11_04.mjs) | [해설 04](/exercises/js/해설/ch11_04.mjs) |
| 05 | 체인에서 합계 만들기 | [문제 05](/exercises/js/문제/ch11_05.mjs) | [해설 05](/exercises/js/해설/ch11_05.mjs) |
| 06 | 반환된 Promise 기다리기 | [문제 06](/exercises/js/문제/ch11_06.mjs) | [해설 06](/exercises/js/해설/ch11_06.mjs) |
| 07 | 거부 후 복구 | [문제 07](/exercises/js/문제/ch11_07.mjs) | [해설 07](/exercises/js/해설/ch11_07.mjs) |
| 08 | 생성자 실행 시점 | [문제 08](/exercises/js/문제/ch11_08.mjs) | [해설 08](/exercises/js/해설/ch11_08.mjs) |

## 11-11. 다음 장으로

12장에서는 같은 Promise 처리를 async와 await로 읽고 로컬 서버의 응답을 다룬다. 실습 파일의 점검 코드에 나온 await는 그 장에서 설명한다.

## 11-12. 공식 문서

- [ECMAScript Promise 객체](https://tc39.es/ecma262/multipage/control-abstraction-objects.html#sec-promise-objects)
- [HTML 이벤트 루프](https://html.spec.whatwg.org/multipage/webappapis.html#event-loops)
- [Node.js 타이머](https://nodejs.org/docs/latest-v24.x/api/timers.html)
- [MDN queueMicrotask와 마이크로태스크 안내](https://developer.mozilla.org/en-US/docs/Web/API/HTML_DOM_API/Microtask_guide)
- [Node.js 이벤트 루프와 process.nextTick](https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick)
