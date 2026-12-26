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

### 숫자를 반환할 때와 Promise를 반환할 때

함수 안에서 계산한 숫자와 이미 진행하는 작업의 Promise를 각각 반환해 본다. 호출자에게 Promise가 생기는 과정과 기다린 다음의 값을 나눈다.

**실행 전 예측.** 두 결과가 Promise인지 확인하고, 기다린 뒤 각각 어떤 숫자가 나올지 적는다.

```js
async function localPrice() {
  return 500;
}
async function scheduledPrice() {
  const price = Promise.resolve(700);
  return price;
}
const first = localPrice();
const second = scheduledPrice();
console.log(first instanceof Promise, second instanceof Promise);
console.log(await first, await second);
```

```output
true true
500 700
```

| 함수 안에서 반환 | 호출 직후 | await 이후 |
|---|---|---|
| 숫자 500 | Promise | 500 |
| 700으로 이행하는 Promise | 그 결과를 따르는 Promise | 700 |
| 던진 오류 | 거부된 Promise | 오류가 발생 |

**흔한 실수.** async 함수를 부르고 곧바로 반환값에 수량을 곱하면, 계산에 필요한 숫자는 아직 꺼내지 않은 상태다. 변수 이름을 pendingPrice와 price로 나누면 어느 값에 await가 필요한지 보인다.

**바꿔 보기.** scheduledPrice에서 price를 숫자 700으로 바꿔 반환한다. 기다린 뒤 얻은 결과가 같더라도 함수 내부가 현재 작업을 반환하는지 직접 만든 숫자를 반환하는지 구분한다.

**적용.** 서버에서 받는 가격과 테스트에서 쓰는 고정 가격의 호출 방식을 같게 두면, 호출자가 둘 다 await로 읽을 수 있다.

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

### 중간에 멈춘 함수와 계속 실행하는 바깥 코드

두 함수가 같은 이행 결과를 기다린다. 각 함수는 await 앞에서는 즉시 로그를 남긴다. 바깥 로그를 어느 위치에서 적어야 하는지 생각한다.

**실행 전 예측.** A와 B의 시작 로그, 등록 종료 로그, 종료 로그의 순서를 표시한다.

```js
async function trace(label) {
  console.log(label, '시작');
  const ready = await Promise.resolve('준비');
  console.log(label, ready);
}
const first = trace('A');
const second = trace('B');
console.log('등록 끝');
await first;
await second;
```

```output
A 시작
B 시작
등록 끝
A 준비
B 준비
```

| 시점 | 현재 코드 | 이어서 할 일 |
|---|---|---|
| trace A 호출 | A 시작 출력 | A의 나머지 실행 예약 |
| trace B 호출 | B 시작 출력 | B의 나머지 실행 예약 |
| 최상위 코드 | 등록 끝 출력 | 완료를 기다림 |
| 예약된 실행 | 각각 준비 출력 | Promise 완료 |

**바꿔 보기.** const first를 만들자마자 await first를 넣고 B를 그 뒤에 부른다. 그러면 A 준비가 B 시작보다 먼저 출력된다. 메서드 이름은 그대로지만 호출하는 시점이 달라졌다.

이 예의 Promise는 이미 이행된 값으로 시작한다. 실제 요청의 이행 순서는 달라질 수 있다. 두 결과가 서로 의존하지 않을 때와 반드시 순서대로 실행해야 할 때를 분리한다.

**실행 위치 확인.** 일반 함수 몸체에서 await를 쓰면 이 장의 .mjs 최상위와 규칙이 다르다. async 함수 안인지 모듈 최상위인지 확인한다.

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

### 실패한 줄과 정리하는 줄 찾기

같은 처리 함수에 참과 거짓을 넣어 성공과 실패를 비교한다. 실패 시 주문 번호를 읽기 전에 중단되어도 처리 종료를 표시한다.

**실행 전 예측.** 두 호출에서 종료 문구가 총 몇 번 표시되는지 예측한다.

```js
async function reserve(available) {
  if (!available) throw new Error('품절');
  return 21;
}
async function processOrder(available) {
  try {
    const id = await reserve(available);
    console.log('접수', id);
  } catch (error) {
    console.log('보류', error.message);
  } finally {
    console.log('처리 종료');
  }
}
await processOrder(true);
await processOrder(false);
```

```output
접수 21
처리 종료
보류 품절
처리 종료
```

| 검사 항목 | 성공 | 실패 |
|---|---|---|
| await 이후의 try 로그 | 접수 번호 표시 | 실행하지 않음 |
| catch | 건너뜀 | 품절 안내 |
| finally | 실행 | 실행 |

**변형.** try에서 예약하는 Promise를 저장만 하고 기다리지 않는 코드는 나중에 생긴 거부가 그 자리에서 처리되지 않는다. 예제를 일부러 바꿀 때는 오류를 잡는 곳도 함께 두어 실행 환경의 미처리 거부와 예제의 표시를 구별한다.

**디버깅.** 실패가 났는데 화면 버튼이 계속 잠겨 있으면 정리 구문이 성공 경로에만 놓였는지 본다. finally는 두 경로에 공통인 상태 복구에 쓴다.

**디버깅.** 실패 후에도 접수 로그가 보이면 로그가 실패를 기다리는 await 앞에 있는지 확인한다. 처리 시작과 처리 성공에는 서로 다른 문구를 사용한다.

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

### URL 구성과 서버 정리 확인하기

응답으로 상태 200과 주문 예시를 보낸다. 주소 문자열, 요청의 경로, 응답 본문이 각각 다른 위치에서 사용되는 점을 읽는다.

**실행 전 예측.** 요청의 경로와 응답의 수량이 어디에서 결정되는지 적고 실행한다.

```js
import { createServer } from 'node:http';
const server = createServer((request, response) => {
  response.writeHead(200, { 'Content-Type': 'application/json' });
  response.end(JSON.stringify({ path: request.url, quantity: 4 }));
});
await new Promise((resolve, reject) => {
  server.once('error', reject);
  server.listen(0, '127.0.0.1', resolve);
});
try {
  const address = 'http://127.0.0.1:' + server.address().port + '/orders';
  const response = await fetch(address);
  const data = await response.json();
  console.log(response.status, response.ok, data.path, data.quantity);
} finally {
  await new Promise((resolve) => server.close(resolve));
}
```

```output
200 true /orders 4
```

| 값 | 만드는 곳 | 읽는 곳 |
|---|---|---|
| /orders | 클라이언트 주소 | 서버 request.url |
| 200 | 서버 writeHead | 클라이언트 response.status |
| 수량 4 | 서버 JSON 본문 | response.json 뒤 data.quantity |

이 코드는 127.0.0.1에서만 실행한다. 포트를 출력값에 넣지 않아 컴퓨터마다 고른 포트가 달라도 출력은 같다. Node에서 파일을 실행한 뒤 끝났는지 확인한다.

**실패를 찾는 순서.** 연결 오류는 주소와 서버 기동을 확인한다. 404처럼 응답이 왔다면 상태를 읽고 경로를 확인한다. json()에서 멈추면 본문이 유효한 JSON인지 본다.

**바꿔 보기.** /orders를 /offers로 바꾼다. 이 예에서는 서버가 받은 경로를 그대로 돌려주므로 출력에서 경로만 바뀐다. 특정 경로만 허용하려면 서버에 분기를 둬야 한다.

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

### 상태 성공과 JSON 성공을 따로 확인하기

외부 서버 없이 200 응답이면서 본문이 잘못된 상황을 만든다. 상태를 통과하더라도 데이터를 읽을 수 없을 수 있다.

**실행 전 예측.** 응답 상태와 받은 수량 중 어느 로그까지 찍히는지 예상한다.

```js
const response = new Response('아직 준비 중', { status: 200 });
console.log('응답 상태', response.ok);
try {
  const data = await response.json();
  console.log('받은 수량', data.quantity);
} catch (error) {
  console.log('본문 오류', error.name);
}
```

```output
응답 상태 true
본문 오류 SyntaxError
```

| 실패 종류 | 관찰할 값 | 처리 위치 |
|---|---|---|
| 연결 실패 | fetch 거부 | fetch를 기다리는 try/catch |
| HTTP 실패 | 상태 번호와 ok | Response를 받은 뒤 분기 |
| JSON 실패 | 본문 파싱 오류 | json()을 기다리는 try/catch |
| 데이터 형태 실패 | 필드의 종류 | 파싱된 값의 검증 |

**고쳐 보기.** `'아직 준비 중'`을 유효한 JSON으로 바꾼다. 예를 들어 `'{"quantity":3}'`을 주면 본문 오류 없이 숫자 3을 읽는다. 숫자처럼 보이는 문자열을 필드로 넣으면 JSON 파싱은 성공하더라도 계산 전에 형식을 확인해야 한다.

본문은 다시 읽을 수 있는 일반 문자열 변수와 다르게 한 번 소비하는 흐름이다. 이 장에서는 response.json()의 반환값을 변수에 저장하고 같은 값을 필요할 때 재사용한다.

**판정.** 실패 안내에 모두 네트워크 오류를 쓰면 상태·구문·형식 문제를 구별할 수 없다. 화면에는 간단한 문구를 주고, 개발 중에는 어느 단계가 실패했는지 로그를 적는다.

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

### 시작 순서·완료 순서·결과 순서 구분하기

두 독립 작업에 서로 다른 완료 방식을 사용한다. 첫 번째 작업은 타이머 뒤에, 두 번째 작업은 이미 이행한 값으로 시작한다.

**실행 전 예측.** 먼저 끝나는 작업과 Promise.all 결과의 첫 값을 따로 예상한다.

```js
const first = new Promise((resolve) => {
  setTimeout(() => { console.log('첫 작업 완료'); resolve('수량'); }, 0);
});
const second = Promise.resolve().then(() => {
  console.log('둘째 작업 완료');
  return '단가';
});
const [quantity, unit] = await Promise.all([first, second]);
console.log('결과', quantity, unit);
```

```output
둘째 작업 완료
첫 작업 완료
결과 수량 단가
```

| 관찰 | 이 예의 결과 |
|---|---|
| 생성 순서 | first, second |
| 완료 로그 | second, first |
| Promise.all 결과 | first의 값, second의 값 |

**디버깅.** 결과가 뒤집혔다고 느끼면 완료 로그의 순서와 배열을 만든 순서를 비교한다. 구조분해에서 왼쪽 이름을 바꿔 적으면 결과가 바뀐 것처럼 보이므로 이름이 어떤 위치와 대응하는지도 적는다.

**자료를 바꿔 보기.** Promise.all([second, first])로 바꾸면 완료 로그 순서는 같아도 결과 배열은 달라진다. 바깥 변수 이름도 새 순서에 맞춰 고친다.

**순서가 필요한 작업.** 주문 번호가 있어야 주소를 조회할 수 있다면 첫 결과를 받아야 다음 호출을 만들 수 있다. 둘 다 독립일 때만 먼저 시작한 뒤 모은다.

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

### 한 작업이 실패해도 이미 시작한 일 보기

먼저 실행 중인 타이머가 있고, 다른 작업은 즉시 거부된다. 전체 결과가 실패하는 시점과 개별 작업이 실제 끝나는 시점이 다르다.

**실행 전 예측.** 오류 안내와 이미 시작된 작업의 완료 가운데 무엇이 먼저 나올지 적는다.

```js
const waiting = new Promise((resolve) => {
  setTimeout(() => { console.log('수량 확인 끝'); resolve(3); }, 0);
});
try {
  await Promise.all([waiting, Promise.reject(new Error('단가 오류'))]);
} catch (error) {
  console.log(error.message);
}
await waiting;
console.log('모든 작업 정리');
```

```output
단가 오류
수량 확인 끝
모든 작업 정리
```

| 지점 | Promise.all | 독립 작업 |
|---|---|---|
| 단가 거부 | 거부됨 | 수량 확인은 남음 |
| catch 안내 | 오류를 받음 | 타이머는 여전히 대기 |
| waiting 이행 | 이미 실패한 결과는 그대로 | 수량 확인 종료 |

**흔한 실수.** 결과를 포기했다고 해서 서버에 보낸 요청이나 이미 시작한 타이머가 같이 멈추지는 않는다. 취소나 자원 정리는 별도의 동작으로 설계한다.

**바꿔 보기.** 실패 입력 대신 숫자 500으로 이행하는 Promise를 넣으면 두 값이 준비된 다음에만 정상 경로로 간다. 어느 경우에 catch가 실행되는지 확인한다.

**서술해 보기.** 일부 작업이 성공했는데 전체 합계가 확정되지 않는 이유를 각 결과가 필요한지 여부로 설명한다.

::quiz{id="ch12-i07"}

### all 말고 다른 방식으로 모으기

`Promise.all`은 모든 값이 필요할 때 쓴다. 실패한 작업이 있어도 나머지 결과를 보고 싶거나, 여러 곳 중 하나만 성공하면 될 때는 다른 정적 메서드를 고른다.

```js
const later = (value, ms) => new Promise((resolve) => setTimeout(() => resolve(value), ms));
const fail = (message, ms) =>
  new Promise((_, reject) => setTimeout(() => reject(new Error(message)), ms));

const settled = await Promise.allSettled([later('수량', 20), fail('단가 없음', 10)]);
console.log(settled.map((r) => r.status));
console.log(settled[0].value, settled[1].reason.message);

console.log(await Promise.any([fail('첫 창고 없음', 5), later('둘째 창고', 20)]));
try {
  await Promise.any([fail('A 없음', 5), fail('B 없음', 10)]);
} catch (error) {
  console.log(error.name, error.errors.length);
}

console.log(await Promise.race([later('느림', 20), later('빠름', 5)]));
```

```output
[ 'fulfilled', 'rejected' ]
수량 단가 없음
둘째 창고
AggregateError 2
빠름
```

| 메서드 | 이행하는 때 | 거부하는 때 |
|---|---|---|
| `Promise.all` | 모두 이행하면, 입력 순서의 값 배열로 | 하나라도 거부되면 바로 |
| `Promise.allSettled` | 모두 결정되면, `status`와 `value` 또는 `reason`을 담은 객체 배열로 | 거부하지 않는다 |
| `Promise.any` | 처음 이행한 하나의 값으로 | 모두 거부되면 `AggregateError`로 |
| `Promise.race` | 처음 결정된 것이 이행이면 그 값으로 | 처음 결정된 것이 거부면 그 이유로 |

`any`는 처음 **성공한** 값을, `race`는 성공이든 실패든 처음 **결정된** 결과를 따른다. 여러 작업 중 일부 실패를 화면에 따로 보여 줄 때는 `allSettled`의 `status`로 나눠 읽는다.

### 오래 걸리는 요청을 끊기

앞에서 본 것처럼 결과를 포기해도 요청은 저절로 멈추지 않는다. 요청을 실제로 멈추려면 `fetch`의 `signal` 옵션에 `AbortSignal`을 넘긴다. 아래 서버는 일부러 응답하지 않는다.

```js
import { createServer } from 'node:http';
const server = createServer(() => {
  // 응답을 보내지 않는 서버
});
await new Promise((resolve, reject) => {
  server.once('error', reject);
  server.listen(0, '127.0.0.1', resolve);
});
const url = 'http://127.0.0.1:' + server.address().port;
try {
  await fetch(url, { signal: AbortSignal.timeout(50) });
  console.log('응답 받음');
} catch (error) {
  console.log('시간 초과', error.name);
}
const controller = new AbortController();
const pending = fetch(url, { signal: controller.signal });
controller.abort();
try {
  await pending;
} catch (error) {
  console.log('직접 취소', error.name);
}
server.closeAllConnections();
await new Promise((resolve) => server.close(resolve));
console.log('서버 종료');
```

```output
시간 초과 TimeoutError
직접 취소 AbortError
서버 종료
```

`AbortSignal.timeout(밀리초)`는 정한 시간이 지나면 스스로 취소되는 신호를 만든다. 그때 `fetch`는 이름이 `TimeoutError`인 오류로 거부된다. `AbortController`는 취소할 시점을 코드가 정할 때 쓴다. `controller.abort()`를 부르면 같은 신호를 받은 `fetch`가 `AbortError`로 거부된다. 사용자가 다른 탭으로 옮겨 이전 검색 요청이 필요 없어진 경우가 그 예다. 마지막 두 줄은 응답하지 않는 서버의 연결까지 닫아 예제를 끝낸다.

| 오류 이름 | 원인 | 화면에서 할 일 |
|---|---|---|
| `TimeoutError` | 정한 시간이 지남 | 다시 시도 버튼을 보인다. |
| `AbortError` | 코드가 직접 취소함 | 대개 안내 없이 넘어간다. |
| `TypeError` | 연결 자체가 실패함 | 네트워크 상태를 안내한다. |

`AbortSignal.timeout`은 2024년부터 주요 브라우저에서 쓸 수 있고, Node에도 있다. 10장의 `addEventListener`도 `{ signal }` 옵션을 받아, 신호가 취소되면 리스너를 한꺼번에 떼어 낼 수 있다.

::quiz{id="ch12-i09"}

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

### 본문의 자료형도 확인하기

읽기 함수는 정상 응답에서 필요한 값을 검증한다. 이 예에서는 수량의 자료형과 범위를 확인하고, 화면에 표시할 내용은 호출한 쪽에서 결정한다.

**실행 전 예측.** 수량 3과 문자열 `'3'`을 보냈을 때 같은 경로로 들어가는지 확인한다.

```js
async function readQuantity(response) {
  if (!response.ok) throw new Error('HTTP ' + response.status);
  const data = await response.json();
  if (!data || typeof data.quantity !== 'number' || data.quantity < 0) {
    throw new Error('수량 형식 오류');
  }
  return data.quantity;
}
for (const body of ['{"quantity":3}', '{"quantity":"3"}']) {
  try {
    console.log('합계', (await readQuantity(new Response(body))) * 500);
  } catch (error) {
    console.log('안내', error.message);
  }
}
```

```output
합계 1500
안내 수량 형식 오류
```

| 입력 | JSON 여부 | 다음 처리 |
|---|---|---|
| 수량 3 | 유효 | 금액 계산 |
| 수량 문자열 3 | 유효 | 자료형 점검에서 실패 |
| 잘못된 JSON | 유효하지 않음 | 본문 파싱에서 실패 |

하나의 try에서 모든 단계를 기다리면서도 각 실패 원인은 다르게 표현할 수 있다. 이 예의 유효성 검사는 설명을 위해 숫자와 범위만 확인한다. 정수만 허용해야 한다면 별도 조건을 추가한다.

**전이.** 이 함수에 화면에 표시하는 일을 넣으면 실패 안내와 DOM 변경이 데이터 읽기와 섞인다. 반환값을 테스트하고, 호출자는 성공·실패에 따라 화면을 바꿀 수 있도록 두 역할을 나눈다.

**바꿔 보기.** quantity 속성이 없는 유효한 JSON과 quantity가 0인 JSON을 확인한다. 0은 숫자이며 오류 조건에 해당하지 않는다.

::quiz{id="ch12-i08"}

### 요청에서 안내까지 한 번에 확인하기

정상 상태, HTTP 오류, 자료형 오류의 처리 경로를 비교한다. 실제 요청을 보내기 전에 값 읽기와 실패 안내만 Response로 연습할 수 있다. 브라우저나 서버에서 응답할 본문을 바꿔도 각 경로의 의미는 같은 방식으로 설명한다.

```js
async function orderTotal(response) {
  if (!response.ok) throw new Error('HTTP ' + response.status);
  const order = await response.json();
  if (!order || typeof order.quantity !== 'number') throw new Error('수량 형식 오류');
  return order.quantity * 500;
}
const cases = [
  new Response('{"quantity":2}'),
  new Response('없음', { status: 404 }),
  new Response('{}'),
];
for (const response of cases) {
  try {
    console.log('합계', await orderTotal(response));
  } catch (error) {
    console.log('확인', error.message);
  }
}
```

```output
합계 1000
확인 HTTP 404
확인 수량 형식 오류
```

| 응답 | 통과한 단계 | 표시 결과 |
|---|---|---|
| 정상 수량 2 | 상태, JSON, 필드 검사 | 합계 1000 |
| 404 | 응답 수신 | HTTP 404 |
| 빈 객체 | 상태, JSON | 수량 형식 오류 |

### 요청 문제가 생겼을 때 적어 둘 것

1. 함수 이름이 무엇을 반환하는지 적는다. 호출 바로 뒤가 Promise인지 결과인지 구분한다.
2. 주소와 경로, 응답 상태, JSON 내용을 서로 다른 칸에 기록한다.
3. 읽기 실패 뒤 화면에 남겨야 할 내용과 다시 활성화해야 할 버튼을 따로 정한다.
4. 테스트에서는 실패 조건을 하나씩 바꾼다. 정답을 고치기 전에 어느 검사에서 멈췄는지 출력한다.

### 실습에서 확인할 조합

| 바꿀 입력 | 기대되는 관찰 | 관련 절 |
|---|---|---|
| 단가 생략과 0 | 두 값의 결과 차이 | 함수 매개변수 복습 |
| 응답 상태 404 | ok가 거짓이고 상태 404 | 응답 상태 |
| 유효하지 않은 JSON | 파싱에서 예외 | 본문 읽기 |
| 독립 작업 완료 순서 | 입력 배열의 순서는 유지 | Promise.all |
| 타이머가 시작된 뒤 다른 작업 실패 | 개별 실행은 계속될 수 있음 | 여러 작업 중 실패 |

이 장에서 가장 중요한 것은 await를 많이 쓰는 일이 아니라, 무엇을 기다리며 어디서 실패를 확인하는지 예측하는 일이다. 수량 데이터가 표시되는 자리까지 실제로 따라가 말할 수 있으면 13장의 로딩 안내를 읽을 준비가 된 것이다.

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
- [MDN Promise.allSettled](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise/allSettled)에서 `all`, `any`, `race`와의 차이를 확인한다.
- [MDN AbortSignal.timeout](https://developer.mozilla.org/en-US/docs/Web/API/AbortSignal/timeout_static)에서 시간 초과와 직접 취소의 오류 이름을 확인한다.
