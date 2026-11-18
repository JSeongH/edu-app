---
title: async await와 fetch
description: Promise를 await로 읽고 로컬 HTTP 응답과 실패를 처리한다.
chapter: 12
order: 12
minutes: {read: 55, practice: 45}
prerequisites: [4, 5, 8, 11]
objectives:
  - {text: "async의 반환과 await 이후 실행 순서를 설명한다.", check: quiz}
  - {text: "try/catch와 finally로 비동기 오류를 처리한다.", check: quiz}
  - {text: "로컬 HTTP 응답의 상태와 JSON 본문을 확인한다.", check: quiz}
  - {text: "독립 작업을 시작하고 Promise.all로 결과를 모은다.", check: quiz}
---

## 12-1. 이 장에서 할 일

11장에서 then과 catch를 이용해 Promise를 연결했다. 이번에는 async 함수 안에서 await를 사용하고 내 컴퓨터 안의 작은 서버에서 JSON을 읽는다. 읽기 55분, 실습 45분을 잡는다.

| 학습 목표 | 확인할 곳 |
|---|---|
| async의 반환과 await 이후 실행 순서를 설명한다. | async 함수의 반환값, await 전후를 나눠 읽기 |
| try/catch와 finally로 비동기 오류를 처리한다. | 거부된 작업을 try/catch로 처리하기 |
| 로컬 HTTP 응답의 상태와 JSON 본문을 확인한다. | 내 컴퓨터에서 요청과 응답 확인하기, 응답 상태와 요청 실패 구별하기, 네트워크와 화면 코드의 책임 나누기 |
| 독립 작업을 시작하고 Promise.all로 결과를 모은다. | 독립 작업을 시작하고 결과 모으기, 여러 작업 중 하나가 실패하는 경우 |

![await의 실행 흐름](/figures/js/ch12_await.svg)

그림 설명. async 함수가 Promise를 반환한다, await에서 현재 함수의 나머지를 미룬다, 이행하면 값을 받고 거부되면 오류를 받는다.

## 12-2. async 함수의 반환값

11장에서 Promise.resolve로 이행 값을 만들었다. async 함수에서는 일반 값을 반환해도 호출한 쪽은 Promise를 받는다.

```js
async function total(quantity) {
  return quantity * 500;
}
const pending = total(3);
console.log(pending instanceof Promise);
console.log(await pending);
```

```output
true
1500
```

async 함수가 일반 값을 반환하면 호출의 Promise는 그 값으로 이행한다.

1500을 호출 직후의 변수에 그대로 담는 대신 그 결과를 나타내는 Promise를 담는다. instanceof Promise는 해당 값이 이 환경에서 Promise인지 확인한다. 예제는 Node에서 .mjs 파일로 실행하므로 파일 최상위에서도 await를 쓸 수 있다.

::quiz{id="ch12-i01"}

## 12-3. await 전후를 나눠 읽기

await를 만난 자리와 바깥쪽에서 이어지는 코드를 구분한다. 이미 이행한 Promise를 기다리는 예제다.

```js
async function prepare() {
  console.log('안쪽 시작');
  await Promise.resolve();
  console.log('안쪽 끝');
}
const job = prepare();
console.log('바깥');
await job;
```

```output
안쪽 시작
바깥
안쪽 끝
```

await는 현재 async 함수의 나머지 실행을 잠시 미루고 바깥 호출은 이어질 수 있게 한다.

prepare는 첫 await까지 실행하고 호출한 쪽으로 제어를 넘긴다. 바깥 로그가 출력된 뒤 준비 함수의 나머지가 이어진다. await를 사용해 기다리는 현재 코드와, 기다리는 동안 실행할 수 있는 다른 작업을 구분한다.

::quiz{id="ch12-i02"}

## 12-4. 거부된 작업을 try/catch로 처리하기

08장의 try/catch는 실행 중 던진 오류를 처리했다. 거부된 Promise를 await하면 현재 위치에서 오류가 던져져 같은 문법으로 처리할 수 있다.

```js
async function reserve() { throw new Error('재고 부족'); }
try {
  const result = await reserve();
  console.log(result);
} catch (error) {
  console.log(error.message);
} finally {
  console.log('예약 처리 끝');
}
```

```output
재고 부족
예약 처리 끝
```

같은 try 블록 안에서 거부된 Promise를 await하면 catch에서 그 실패를 받을 수 있다.

reserve 내부의 throw는 호출의 Promise를 거부한다. await가 거부 이유를 던지면 try의 나머지 줄은 건너뛰고 catch가 받는다. finally는 성공과 실패 어느 쪽이든 정리할 때 사용한다. try에서 Promise를 만들기만 하고 기다리지 않는다면 나중에 일어나는 거부는 이 catch가 처리하지 않는다.

::quiz{id="ch12-i03"}

## 12-5. 내 컴퓨터에서 요청과 응답 확인하기

외부 서비스 없이 Node 내장 HTTP 서버를 띄운다. 서버는 같은 컴퓨터 안의 127.0.0.1에서만 받고, 포트 0을 전달해 사용 가능한 포트를 운영체제가 고르게 한다. 파일을 .mjs로 저장해 실행한다.

```js
import { createServer } from 'node:http';
const server = createServer((request, response) => {
  response.setHeader('Content-Type', 'application/json');
  response.end(JSON.stringify({ quantity: 3 }));
});
await new Promise((resolve, reject) => {
  server.once('error', reject);
  server.listen(0, '127.0.0.1', resolve);
});
try {
  const url = 'http://127.0.0.1:' + server.address().port;
  const response = await fetch(url);
  if (!response.ok) throw new Error('HTTP ' + response.status);
  const payload = await response.json();
  console.log(response.status, payload.quantity);
} finally {
  await new Promise((resolve) => server.close(resolve));
}
```

```output
200 3
```

fetch가 이행하면 Response를 받고, JSON 본문은 response.json()으로 따로 읽는다.

fetch를 먼저 기다려 HTTP 상태를 확인하고, 이어서 본문을 JSON으로 읽는 Promise를 기다린다. 여기서 JSON은 05장에서 배운 데이터 문자열 형식이다. server.close를 finally에 둬 응답 처리에서 오류가 나도 서버를 닫는다. 서버 설정과 본문을 보내는 부분은 제공 코드이며, 이 장에서 바꿔 볼 대상은 상태 검사와 본문 읽기다.

![로컬 요청에서 값을 받는 순서](/figures/js/ch12_http.svg)

그림 설명. 127.0.0.1로 fetch 요청, Response의 상태 코드와 ok 확인, JSON 본문을 읽어 quantity 확인.

::quiz{id="ch12-i04"}

## 12-6. 응답 상태와 요청 실패 구별하기

서버가 404로 답하면 통신 자체는 응답을 돌려줬다. 다른 서버가 없는 경로에 404로 응답한다고 가정하고, 실제 네트워크 없이 Response만 만들어 확인한다.

```js
const response = new Response('없음', { status: 404 });
console.log(response.ok, response.status);
const available = new Response('{}', { status: 200 });
console.log(available.ok);
```

```output
false 404
true
```

HTTP 404 응답을 받았다는 사실만으로 fetch의 Promise가 거부되지는 않는다.

Response.ok는 200부터 299까지 참이다. 응답이 실패 상태라면 상태를 확인하는 코드가 직접 예외를 던질 수 있다. 연결이 실패하거나 요청을 취소하면 fetch 자체가 거부될 수 있다. response.json()은 잘못된 JSON을 읽으면 별도로 거부되므로 상태가 성공이라고 본문까지 맞는 것은 아니다.

::quiz{id="ch12-i05"}

## 12-7. 독립 작업을 시작하고 결과 모으기

주문 수량과 단가를 독립적으로 읽을 수 있다고 하자. 두 작업을 시작한 뒤 값의 위치가 무엇을 의미하는지 확인한다.

```js
const quantity = Promise.resolve(3);
const price = new Promise((resolve) => setTimeout(() => resolve(500), 0));
const [n, unit] = await Promise.all([quantity, price]);
console.log(n, unit, n * unit);
```

```output
3 500 1500
```

Promise.all의 결과 배열은 완료 순서와 관계없이 입력의 순서를 따른다.

두 작업의 Promise를 배열에 차례로 넣는다. 모두 이행하면 구조분해로 첫 값과 둘째 값을 읽는다. 작업을 시작하는 것은 앞의 호출이며 Promise.all은 각 결과를 모은다. 뒤 작업에 앞 작업의 결과가 필요하다면 첫 작업을 먼저 await하고 그 값을 다음 호출에 넘긴다.

![여러 값을 입력 순서로 모은다](/figures/js/ch12_all.svg)

그림 설명. 입력 1: 수량 요청, 입력 2: 단가 요청, 출력: 수량과 단가 순서대로.

::quiz{id="ch12-i06"}

## 12-8. 여러 작업 중 하나가 실패하는 경우

합계에 필요한 값 중 하나를 읽지 못할 수 있다. 결과를 모으는 Promise가 어떻게 끝나는지 확인한다.

```js
try {
  await Promise.all([Promise.resolve(3), Promise.reject(new Error('단가 없음'))]);
  console.log('합계');
} catch (error) {
  console.log(error.message);
}
```

```output
단가 없음
```

입력 중 하나가 거부되면 Promise.all이 반환한 Promise도 거부된다.

try의 두 번째 줄에 도달하기 전에 await가 실패한다. Promise.all이 거부돼도 이미 시작된 다른 작업을 자동 취소하지 않는다. 각각의 결과가 모두 필요할 때 all을 쓰고, 실패 이후 어떤 작업을 정리해야 하는지 따로 판단한다.

::quiz{id="ch12-i07"}

## 12-9. 네트워크와 화면 코드의 책임 나누기

응답을 읽는 함수는 값을 반환하고, 그 함수를 호출하는 코드는 성공 문구나 실패 안내를 표시한다. 직접 생성한 Response로 본문 처리만 살펴본다.

```js
async function readQuantity(response) {
  if (!response.ok) throw new Error('HTTP ' + response.status);
  const data = await response.json();
  return data.quantity;
}
const response = new Response(JSON.stringify({ quantity: 3 }));
console.log(await readQuantity(response));
```

```output
3
```

상태 검사를 통과한 뒤 JSON 본문을 읽는다.

응답에서 값을 읽는 함수와 사용자가 볼 문구를 정하는 코드를 나누면, 본문 읽기를 실제 서버 없이도 확인할 수 있다. 13장에서는 같은 처리를 버튼 이벤트와 연결하고 실패가 있어도 이미 입력한 목록을 보존한다.

::quiz{id="ch12-i08"}

## 12-10. 실습과 문제

문제본을 내려받아 TODO를 채우고 Node 또는 브라우저에서 실행한다. 각 파일 첫 줄의 실행 안내를 따른다.

| 번호 | 과제 | 문제본 | 해설본 |
|---|---|---|---|
| 01 | async 함수 결과 | [문제 01](/exercises/js/문제/ch12_01.mjs) | [해설 01](/exercises/js/해설/ch12_01.mjs) |
| 02 | await로 값 받기 | [문제 02](/exercises/js/문제/ch12_02.mjs) | [해설 02](/exercises/js/해설/ch12_02.mjs) |
| 03 | 거부 이유 읽기 | [문제 03](/exercises/js/문제/ch12_03.mjs) | [해설 03](/exercises/js/해설/ch12_03.mjs) |
| 04 | 응답 성공 상태 | [문제 04](/exercises/js/문제/ch12_04.mjs) | [해설 04](/exercises/js/해설/ch12_04.mjs) |
| 05 | HTTP 오류 분기 | [문제 05](/exercises/js/문제/ch12_05.mjs) | [해설 05](/exercises/js/해설/ch12_05.mjs) |
| 06 | JSON 본문 읽기 | [문제 06](/exercises/js/문제/ch12_06.mjs) | [해설 06](/exercises/js/해설/ch12_06.mjs) |
| 07 | 병렬 결과 모으기 | [문제 07](/exercises/js/문제/ch12_07.mjs) | [해설 07](/exercises/js/해설/ch12_07.mjs) |
| 08 | 여러 결과 중 실패 정리 | [문제 08](/exercises/js/문제/ch12_08.mjs) | [해설 08](/exercises/js/해설/ch12_08.mjs) |

## 12-11. 다음 장으로

13장에서는 버튼을 누르면 기본 목록을 가져오고, 실패했을 때의 안내와 이미 입력한 항목을 함께 관리하는 브라우저 앱을 만든다.

## 12-12. 공식 문서

- [ECMAScript async 함수](https://tc39.es/ecma262/multipage/ecmascript-language-functions-and-classes.html#sec-async-function-definitions)
- [Fetch 표준](https://fetch.spec.whatwg.org/)
- [Node.js HTTP 서버](https://nodejs.org/docs/latest-v24.x/api/http.html)
