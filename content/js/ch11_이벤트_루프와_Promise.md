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

::quiz{id="ch11-i08"}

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
