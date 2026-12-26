---
title: 객체와 JSON
description: 주문을 이름 있는 속성으로 묶고, 중첩 데이터를 복사해 JSON으로 주고받는다.
chapter: 5
order: 5
minutes: {read: 55, practice: 45}
prerequisites: [1, 2, 3, 4]
objectives:
  - {text: 객체를 만들고 속성을 읽거나 추가한다., check: quiz}
  - {text: 속성 단축과 메서드 단축 문법을 읽고 메서드를 호출한다., check: quiz}
  - {text: 같은 객체를 가리키는 대입과 얕은 복사를 구분한다., check: quiz}
  - {text: 중첩 값의 복사 범위를 확인한다., check: quiz}
  - {text: 객체 구조분해로 속성을 읽고 이름과 기본값을 정한다., check: quiz}
  - {text: JSON 문자열과 자바스크립트 값을 서로 변환한다., check: quiz}
---

## 5-1. 이 장에서 할 일

04장에서는 수량을 배열에 담아 위치로 읽었다. 이번 장에서는 상품명, 수량, 단가에 각각 이름을 붙여 한 건의 주문을 표현한다. 수정용 복사본을 만든 뒤 전송할 내용을 JSON 문자열로 바꾼다. 읽기 55분, 실습 45분을 잡는다. 각 코드 블록은 `.mjs` 파일에 저장해 Node에서 따로 실행한다.

| 할 일 | 확인할 결과 |
|---|---|
| 이름이 있는 속성을 읽는다. | 고정 이름, 변수에 넣은 이름, 없는 속성의 결과를 비교한다. |
| 객체 두 개의 참조와 복사를 추적한다. | 한쪽을 수정했을 때 다른 쪽에서 보이는 값을 예상한다. |
| 필요한 속성만 꺼내 저장한다. | 구조분해한 값과 JSON 왕복 결과를 확인한다. |

![주문 객체의 속성 이름과 값이 짝을 이룬다](/figures/js/ch05_properties.svg)

그림 설명. product는 '연필', quantity는 3, unitPrice는 500이다. 이 객체에 note는 없어서 읽으면 undefined다.

## 5-2. 속성 이름으로 읽기

연필 주문에는 상품명 '연필', 수량 3, 단가 500이 있다. 중괄호 안에 이름과 값을 짝지어 객체(object)를 만든다. 실행하기 전에 세 출력이 각각 어느 속성을 읽는지 짚어 본다.

```js
const order = { product: '연필', quantity: 3, unitPrice: 500 };
const field = 'unitPrice';
console.log(order);
console.log(order.quantity, order[field]);
console.log(order.note);
```

```output
{ product: '연필', quantity: 3, unitPrice: 500 }
3 500
undefined
```

중괄호로 직접 객체를 만드는 표기를 객체 리터럴(object literal)이라고 한다. `quantity: 3`에서 `quantity`는 속성 이름이고, 3은 속성에 담은 값이다. 점 표기 `order.quantity`는 이름이 'quantity'인 속성을 읽는다. 대괄호 표기 `order[field]`는 `field`의 값 'unitPrice'를 속성 이름으로 사용한다. 이 객체에 없는 `note`를 읽으면 `undefined`가 나온다.

### 직접 정한 이름과 변수에서 읽은 이름

송장 화면은 사용자가 요청한 속성을 표시한다. `field`라는 이름의 속성도 주문에 들어 있다. 아래 두 접근식이 같은 값을 읽는지 먼저 예상한다.

```js
const order = {
  product: '연필',
  quantity: 3,
  field: '직접 붙인 메모',
};

const field = 'quantity';
console.log(order.field);
console.log(order[field]);
console.log(order['field']);

const columns = ['product', 'quantity', 'note'];
for (const column of columns) {
  console.log(column, order[column]);
}
```

```output
직접 붙인 메모
3
직접 붙인 메모
product 연필
quantity 3
note undefined
```

`order.field`와 `order['field']`는 같은 이름을 읽는다. `order[field]`에서 따옴표 없는 `field`는 변수를 읽는 식이다. `columns`처럼 여러 이름을 배열로 받을 때는 대괄호 안에서 각 이름을 읽는다.

### 없는 값과 0을 표시할 때

```js
const order = { quantity: 0, note: '' };

console.log(order.quantity ?? '수량 없음');
console.log(order.quantity || '수량 없음');
console.log(order.note ?? '메모 없음');
console.log(order.delivery ?? '배송 정보 없음');
```

```output
0
수량 없음

배송 정보 없음
```

출력의 세 번째 줄은 빈 문자열이다. 02장의 `??`는 속성 값이 `undefined` 또는 `null`일 때만 대체값을 사용한다. 수량 0이나 빈 메모를 입력값으로 인정하는 화면이라면 빈 값 검사와 참 같은 값 검사를 구분한다. 위 예에서 첫 줄과 둘째 줄이 갈리는 이유를 찾으면 어떤 연산자를 쓸지 정할 수 있다.

### 주문 목록을 속성 이름별로 묶기

04장의 배열에 주문 객체를 여러 개 담았다. ES2024의 `Object.groupBy(배열, 콜백)`은 콜백이 돌려준 문자열을 속성 이름으로 삼아 원소를 배열로 모은다. 묶은 결과에서 대괄호 표기로 각 묶음을 읽는다.

```js
const orders = [
  { product: '연필', quantity: 2 },
  { product: '공책', quantity: 12 },
  { product: '지우개', quantity: 15 },
];
const groups = Object.groupBy(orders, (order) => (order.quantity >= 10 ? '묶음' : '일반'));
console.log(Object.keys(groups));
console.log(groups['묶음'].map((order) => order.product));
console.log(groups['일반'].length);
```

```output
[ '일반', '묶음' ]
[ '공책', '지우개' ]
1
```

속성 이름은 원소를 처음 만난 순서로 생긴다. 첫 주문이 일반이므로 `'일반'`이 먼저다. 결과 객체는 프로토타입이 없는 객체라 `console.log(groups)`로 출력하면 앞에 `[Object: null prototype]`이 붙는다. 묶음 이름이 문자열이 아닌 값이어야 하면 같은 방식의 `Map.groupBy`를 쓴다. `Object.groupBy`는 Node 21 이상과 2024년 이후의 주요 브라우저에서 쓸 수 있다.

::quiz{id="ch05-i01"}

## 5-3. 속성 추가와 메서드 호출

이미 있는 변수에서 상품명을 읽어 객체를 만들고, 나중에 수량과 배송 메모를 채운다. 마지막에는 주문을 표시하는 함수를 객체 안에 둔다.

```js
const product = '연필';
const order = {
  product,
  quantity: 3,
  label() {
    return this.product;
  }
};

order.quantity = 4;
order.note = '문 앞';
console.log(order.quantity, order.note);
console.log(order.label());
```

```output
4 문 앞
연필
```

객체 리터럴 안의 `product`는 `product: product`의 단축 표기다. 앞의 `product`는 속성 이름이고, 뒤의 `product`는 값을 읽을 변수다. 이 예에서 `order.quantity = 4`는 기존 속성을 바꾼다. `order.note = '문 앞'`은 없던 속성을 추가한다.

함수를 담은 속성을 메서드(method)라고 한다. `label() { ... }`은 객체 리터럴의 메서드 단축 문법이다. `order.label()`에서는 메서드 본문의 `this.product`가 주문 객체의 상품명을 읽는다. `this`가 어떤 객체를 가리키는지 정하는 규칙은 06장에서 다룬다.

### 주문 객체를 만드는 두 가지 표기

상품 이름과 수량을 이미 변수로 가지고 있다. 주문 객체를 만드는 두 함수에서 이름이 반복되는 위치를 찾아보자.

```js
function makeLong(product, quantity) {
  return {
    product: product,
    quantity: quantity,
  };
}

function makeShort(product, quantity) {
  return { product, quantity };
}

const first = makeLong('연필', 3);
const second = makeShort('연필', 3);

console.log(first.product, first.quantity);
console.log(second.product, second.quantity);
```

```output
연필 3
연필 3
```

변수 이름과 속성 이름이 같은 자리는 단축 표기를 쓸 수 있다. 속성 이름을 `product`로 유지하면서 값을 읽을 변수 이름을 `selected`로 바꾼다면 `product: selected`라고 적는다. `{ selected }`라고 쓰면 만든 객체에서 읽어야 할 속성 이름도 `selected`가 된다.

### 저장한 함수와 호출 결과 구분하기

```js
const order = {
  product: '지우개',
  label(product) {
    return '상품 ' + product;
  },
};

const savedText = order.label(order.product);
order.product = '연필';

console.log(typeof order.label);
console.log(savedText);
console.log(order.label(order.product));
```

```output
function
상품 지우개
상품 연필
```

`order.label`을 읽으면 함수 값이다. `order.label(order.product)`를 실행하면 그 순간 읽은 상품명을 인수로 넘겨 새 문자열을 만든다. 이미 만든 문자열은 이후 상품명을 바꿔도 유지된다. 메서드를 객체 밖으로 전달할 때 어떤 일이 생기는지는 06장에서 확인한다.

::quiz{id="ch05-i02"}

## 5-4. 같은 객체를 가리키는 두 이름

대기 중인 주문을 검토용 변수에도 담아 본다. 검토용 변수로 바꾼 수량을 주문 변수로 읽으면 어떤 값일까?

```js
const order = { product: '연필', quantity: 3 };
const review = order;
review.quantity = 6;
console.log(order.quantity, review.quantity);
console.log(order === review);
console.log(order === { product: '연필', quantity: 6 });
```

```output
6 6
true
false
```

`const review = order`로 대입하면 두 이름이 같은 객체를 가리킨다. 한쪽에서 속성을 바꾸면 다른 쪽에서도 바뀐 값을 읽는다. 객체끼리 `===`로 비교하면 같은 객체를 가리킬 때만 참이다. 마지막 줄의 리터럴은 속성과 값이 같아도 새 객체를 만든다.

![order와 review가 한 주문 객체를 공유한다](/figures/js/ch05_reference.svg)

그림 설명. order와 review가 같은 주문 객체를 가리킨다. review.quantity를 6으로 바꾸면 order.quantity도 같은 속성에서 6을 읽는다.

### 원래 주문을 수정하는 함수 읽기

목록에 넣을 표시 이름을 보완하는 함수에 주문 객체를 넘긴다. 호출 뒤 처음 이름으로 상태를 읽으면 어떤 수량이 나올까?

```js
function updateQuantity(record, quantity) {
  record.quantity = quantity;
  return record;
}

const original = { product: '연필', quantity: 3 };
const result = updateQuantity(original, 7);

console.log(original.quantity, result.quantity);
console.log(original === result);
console.log(original === { product: '연필', quantity: 7 });
```

```output
7 7
true
false
```

함수의 매개변수 `record`가 처음에는 `original`과 같은 객체를 가리킨다. 그래서 속성을 수정하면 두 이름으로 읽는 값이 함께 바뀐다. 별도 리터럴의 내용은 같아도 세 번째 비교는 거짓이다.

### 변수에 새 객체를 대입하는 경우

```js
const original = { product: '연필', quantity: 3 };
let review = original;

review.quantity = 5;
console.log(original.quantity, review.quantity, original === review);

review = { product: '연필', quantity: 9 };
console.log(original.quantity, review.quantity, original === review);
```

```output
5 5 true
5 9 false
```

| 실행한 줄 | 바뀌는 위치 | 두 변수가 가리키는 객체 |
|---|---|---|
| `review.quantity = 5` | 공유하던 객체의 `quantity` | 동일 |
| `review = { ... }` | `review`에 들어 있는 객체 값 | 서로 다름 |

첫 번째 변경에서 `original`을 `const`로 만들었어도 속성은 바뀐다. 변경을 추적할 때 등호의 왼쪽이 변수 이름인지, 객체의 속성 접근식인지부터 확인한다.

::quiz{id="ch05-i03"}

## 5-5. 펼쳐서 새 객체 만들기

수정본에서 수량과 배송 도시를 모두 바꾼다. 먼저 객체 스프레드로 바깥 객체만 만든 결과를 확인한다.

```js
const order = { quantity: 3, delivery: { city: '서울' } };
const draft = { ...order, quantity: 6 };
draft.delivery.city = '인천';
console.log(order.quantity, draft.quantity);
console.log(order.delivery.city, draft.delivery.city);
console.log(order === draft, order.delivery === draft.delivery);
```

```output
3 6
인천 인천
false true
```

`{ ...order, quantity: 6 }`은 새 객체에 `order`의 속성을 펼친 뒤 `quantity`를 6으로 정한다. 같은 이름을 다시 쓰면 뒤에 적은 값이 최종 값이다. 객체 스프레드는 바깥 속성의 값을 새 객체에 담는 얕은 복사(shallow copy)다. 객체를 담은 속성은 복사본에서도 같은 중첩 객체를 가리킨다. 따라서 바깥의 수량은 복사본에서만 달라지고, 중첩된 배송 도시는 양쪽에서 달라진다.

### 펼치는 순서로 어느 값이 남는지 확인하기

기본 수량과 배송 메모를 정하고, 주문에 저장된 값이 있으면 우선 사용한다. 기본값을 뒤에 썼을 때도 같은 결과가 나오는지 예상한다.

```js
const defaults = { quantity: 1, note: '메모 없음' };
const order = { product: '연필', quantity: 4 };

const forDisplay = { ...defaults, ...order };
const reversed = { ...order, ...defaults };

console.log(forDisplay.product, forDisplay.quantity, forDisplay.note);
console.log(reversed.product, reversed.quantity, reversed.note);
console.log(order.note);
```

```output
연필 4 메모 없음
연필 1 메모 없음
undefined
```

수량이 두 번 나오므로 뒤의 스프레드에 든 수량이 남는다. 처음 객체에는 `note`가 없으며 결과 객체에서만 기본 메모를 읽는다. 값이 `undefined`인 `note` 속성이 실제로 주문에 들어 있다면 그 속성도 스프레드에 포함된다.

### 바깥 값과 안쪽 값의 수정 결과 비교하기

```js
const order = { quantity: 4, delivery: { city: '서울' } };
const draft = { ...order };

draft.quantity = 6;
console.log(order.quantity, draft.quantity);

draft.delivery.city = '대전';
console.log(order.delivery.city, draft.delivery.city);

draft.delivery = { city: '인천' };
console.log(order.delivery.city, draft.delivery.city);
```

```output
4 6
대전 대전
대전 인천
```

| 대입 | 찾아가는 대상 | 원본의 상태 |
|---|---|---|
| `draft.quantity = 6` | 새 바깥 객체의 `quantity` | 4 유지 |
| `draft.delivery.city = '대전'` | 두 객체가 가리키는 배송 객체의 `city` | 대전으로 바뀜 |
| `draft.delivery = { city: '인천' }` | 새 바깥 객체의 `delivery` 속성 | 기존 배송 객체의 대전 유지 |

`draft.delivery`가 새 객체를 가리키기 시작해도 앞에서 공유 객체에 가한 변경은 되돌아가지 않는다. 원본을 남겨야 한다면 중첩 값을 수정하기 전에 복사한다.

::quiz{id="ch05-i04"}

## 5-6. 중첩 값도 분리해서 복사하기

바꿀 중첩 속성이 `delivery`임을 알고 있다면 그 객체도 따로 펼친다. 중첩된 주문 데이터를 통째로 복사하는 `structuredClone`과 두 결과를 비교한다.

```js
const order = { quantity: 3, delivery: { city: '서울' } };
const draft = { ...order, delivery: { ...order.delivery } };
const snapshot = structuredClone(order);
draft.delivery.city = '인천';
snapshot.delivery.city = '대전';
console.log(order.delivery.city, draft.delivery.city, snapshot.delivery.city);
console.log(order.delivery === draft.delivery, order.delivery === snapshot.delivery);
```

```output
서울 인천 대전
false false
```

`{ ...order.delivery }`가 새 배송 객체를 만들어서 첫 번째 복사본의 도시를 바꿔도 원래 주문의 도시는 유지된다. 이 방법으로 다른 중첩 속성도 독립시키려면 복사할 속성마다 별도로 펼친다. 깊은 복사(deep copy)는 중첩된 데이터까지 새로 복사하는 방법이다. `structuredClone`은 이 예의 중첩 객체도 새로 복사한다. 함수처럼 이 API가 복사할 수 없는 값이 포함되면 오류가 난다.

### 수정하는 경로만 복사하기

배송 도시를 바꾸지만 주문 품목 배열의 값은 읽기만 한다. 배송 객체만 별도로 복사한 경우와 주문 데이터를 통째로 복사한 경우를 비교한다.

```js
const order = {
  delivery: { city: '서울', note: '문 앞' },
  quantities: [2, 4],
};

const cityDraft = {
  ...order,
  delivery: { ...order.delivery, city: '대전' },
};
const snapshot = structuredClone(order);

console.log(order.delivery.city, cityDraft.delivery.city);
console.log(cityDraft.delivery.note);
console.log(cityDraft.quantities === order.quantities);
console.log(snapshot.quantities === order.quantities);

snapshot.quantities.push(8);
console.log(order.quantities, snapshot.quantities);
```

```output
서울 대전
문 앞
true
false
[ 2, 4 ] [ 2, 4, 8 ]
```

바꿀 경로가 `delivery.city`임을 알면 새 바깥 객체와 새 배송 객체를 구성할 수 있다. 위 코드에서는 기존 배송 메모도 유지한다. `quantities`를 나중에 추가로 고쳐야 한다면 `cityDraft`의 품목 배열이 원본과 연결돼 있다는 점을 확인한다. `snapshot`의 배열에서는 독립적으로 원소를 추가할 수 있다.

### 복사하기 전 고칠 위치 그리기

1. 원본의 바깥 속성에 밑줄을 긋는다.
2. 실제로 수정할 속성까지 점을 따라간다.
3. 경로를 따라 수정의 영향을 분리할 객체를 고른다.

예를 들어 `delivery`에 주소 객체가 더 들어 있고 `delivery.address.zip`을 수정한다면, 배송 객체의 스프레드만으로 주소 객체는 분리되지 않는다. 주소도 별도로 복사하거나 이 예처럼 중첩 데이터에 `structuredClone`을 사용한다. 동작을 담은 함수가 있는 객체에서는 지원 여부를 확인하거나 복사할 데이터 속성을 직접 선택한다.

::quiz{id="ch05-i05"}

## 5-7. 속성을 변수로 꺼내기

송장에 필요한 수량과 메모를 꺼낸다. 수량을 `count`라는 이름으로 담고 메모가 없으면 '미입력'을 쓴다. 메모를 일부러 비워 `null`을 담아 둔 경우도 살펴본다.

```js
const order = { product: '연필', quantity: 3 };
const { product, quantity: count, note = '미입력' } = order;
const { note: cleared = '미입력' } = { note: null };
console.log(product, count, note);
console.log(cleared);
```

```output
연필 3 미입력
null
```

객체 구조분해는 속성 이름으로 값을 꺼낸다. `quantity: count`는 `quantity` 속성의 값을 `count`에 담는다. 구조분해의 기본값은 읽은 값이 `undefined`일 때 사용한다. 따라서 속성이 없으면 '미입력'을 쓰고, 속성의 값이 `null`이면 `null`을 그대로 사용한다.

### 기본값이 적용되는 세 가지 입력 비교하기

송장 메모가 빠졌을 때는 안내 문구를 사용한다. `null`은 메모를 지웠다는 뜻으로 보존하고, 빈 문자열도 입력으로 남긴다. 아래 표의 각 행과 출력을 연결하자.

```js
const orders = [
  { quantity: 3 },
  { quantity: 3, note: undefined },
  { quantity: 3, note: null },
  { quantity: 3, note: '' },
];

for (const order of orders) {
  const { quantity: count, note = '미입력' } = order;
  console.log(count, '[' + note + ']');
}
```

```output
3 [미입력]
3 [미입력]
3 [null]
3 []
```

| 메모 상태 | 읽은 값 | 기본값 사용 |
|---|---|---|
| 속성이 빠짐 | `undefined` | 사용 |
| `undefined`를 저장함 | `undefined` | 사용 |
| `null`을 저장함 | `null` | 유지 |
| 빈 문자열을 저장함 | `''` | 유지 |

구조분해 선언 안의 `quantity: count`는 이름을 바꾸는 표기다. 값을 읽어 온 뒤 `count`로 사용하며, 객체 속성의 이름은 `quantity`로 남는다.

### 구조분해 기본값과 ?? 비교하기

```js
const order = { note: null };
const { note = '미입력' } = order;
const displayNote = order.note ?? '미입력';

console.log(note, displayNote);
```

```output
null 미입력
```

`null`을 보존할지 안내 문구로 바꿀지에 따라 선택한다. 구조분해 문장의 기본값은 `undefined`에서만 적용된다. 두 값 모두를 대체하려면 02장의 `??`가 맞는지 확인한다.

::quiz{id="ch05-i06"}

## 5-8. 객체와 JSON 문자열 오가기

주문을 프로그램 밖으로 전달하려면 텍스트가 필요할 때가 있다. JSON은 중첩 객체, 배열, 문자열, 숫자, 불리언, `null` 같은 데이터를 적는 텍스트 형식이다. 코드에서 전송 직전 값과 복원한 값의 자료형을 읽어 본다.

```js
const order = { product: '연필', quantity: 3, note: undefined };
const text = JSON.stringify(order);
const decoded = JSON.parse(text);
console.log(text);
console.log(typeof text, typeof decoded);
console.log(decoded.quantity, 'note' in decoded);
```

```output
{"product":"연필","quantity":3}
string object
3 false
```

`JSON.stringify`는 이 객체를 JSON 문자열로 바꾼다. JSON 텍스트에서 속성 이름과 문자열 값은 큰따옴표로 표시한다. JSON 텍스트에는 `undefined`를 쓸 수 없다. 변환할 때 값이 `undefined`인 객체 속성은 생략된다. `'note' in decoded`는 이 예에서 `note` 속성이 있는지 확인하며, 결과는 `false`다.

`JSON.parse`는 올바른 JSON 문자열을 읽어 자바스크립트 값으로 바꾼다. 이 예에서는 주문 객체가 만들어진다. 문자열이 JSON 문법에 맞지 않으면 `SyntaxError`가 난다.

![주문 객체가 JSON 문자열을 거쳐 다시 객체가 되는 과정](/figures/js/ch05_json.svg)

그림 설명. JSON.stringify를 호출하면 수량이 담긴 객체에서 JSON 문자열이 나온다. JSON.parse를 호출하면 문자열을 읽어 수량이 담긴 객체를 만든다.

### 자바스크립트 리터럴과 JSON 문법 비교하기

자바스크립트에서 쓴 주문 객체와 전송할 문자열을 구분한다. 아래 첫 로그에서 왼쪽 값과 오른쪽 값의 자료형을 각각 예상한다.

```js
const order = { quantity: 2, note: null, paid: false };
const text = JSON.stringify(order);
const decoded = JSON.parse(text);

console.log(typeof order, typeof text);
console.log(text);
console.log(decoded.quantity, decoded.note, decoded.paid);
```

```output
object string
{"quantity":2,"note":null,"paid":false}
2 null false
```

| 값 | 나타내는 방식 |
|---|---|
| 자바스크립트 객체 리터럴 | `{ quantity: 2 }` |
| 같은 주문의 JSON 텍스트 | `{"quantity":2}` |
| 자바스크립트 문자열에 담은 JSON | `'{"quantity":2}'` |

마지막 행의 작은따옴표는 자바스크립트 문자열을 감싸는 기호다. 문자열 안의 속성 이름에는 JSON 문법에 맞는 큰따옴표가 들어 있다. JSON 텍스트를 직접 만들기보다 이미 만든 객체를 `JSON.stringify`로 넘기면 속성 이름과 문자열의 따옴표를 직접 조립할 일이 줄어든다.

### null, undefined, 빠진 속성 확인하기

```js
const order = { quantity: 3, note: undefined, delivery: null };
const text = JSON.stringify(order);
const decoded = JSON.parse(text);

console.log(text);
console.log('note' in order, 'note' in decoded);
console.log('delivery' in decoded, decoded.delivery);
```

```output
{"quantity":3,"delivery":null}
true false
true null
```

입력 객체에 존재하던 `note`는 문자열 생성 단계에서 생략된다. `delivery`는 값 `null`과 함께 전달된다. 전송한 문자열에서 값이 사라졌다면 복원부터 의심하기 전에 `JSON.stringify`가 만든 텍스트를 확인한다.

::quiz{id="ch05-i07"}

## 5-9. 받은 주문을 수정해 다시 보내기

배송 도시를 고치는 동안 처음 받은 주문도 남겨 둔다. 코드를 읽고 처음 도시와 전송할 도시를 각각 예상한다.

```js
const received = '{"product":"연필","quantity":3,"delivery":{"city":"서울"}}';
const order = JSON.parse(received);
const updated = structuredClone(order);
updated.delivery.city = '대전';
console.log(order.delivery.city, updated.delivery.city);
console.log(JSON.stringify(updated));
```

```output
서울 대전
{"product":"연필","quantity":3,"delivery":{"city":"대전"}}
```

받은 주문을 객체로 읽고 복사본의 도시만 바꿨다. 마지막 줄에서 전송용 JSON 문자열을 만든다. JSON으로 표현할 수 있는 값의 범위를 확인하고 복사와 문자열 변환에 각각 맞는 도구를 고른다.

### 이전 주문과 수정본을 함께 남기기

전송용 주문을 만들 때는 발송 지역과 주문 금액을 수정본에만 반영한다. 두 속성에 사용하는 복사 방식과 로그의 위치를 구분해 보자.

```js
function prepareShipment(received, city) {
  const order = JSON.parse(received);
  const shipment = structuredClone(order);

  shipment.delivery.city = city;
  shipment.total = shipment.quantity * shipment.unitPrice;

  return [order, JSON.stringify(shipment)];
}

const received =
  '{"quantity":3,"unitPrice":500,"delivery":{"city":"서울","note":"문 앞"}}';
const [original, shipmentText] = prepareShipment(received, '대전');
const arrival = JSON.parse(shipmentText);
const { total, delivery } = arrival;

console.log(original.delivery.city, original.total);
console.log(shipmentText);
console.log(total, delivery.city, delivery.note);
```

```output
서울 undefined
{"quantity":3,"unitPrice":500,"delivery":{"city":"대전","note":"문 앞"},"total":1500}
1500 대전 문 앞
```

| 확인할 값 | 확인할 시점 | 기대 결과 |
|---|---|---|
| 처음 배송 도시 | 수정본 변경을 마친 뒤 | 서울 |
| 수정한 배송 도시 | 전송 문자열을 다시 읽은 뒤 | 대전 |
| 수정 전후의 배송 메모 | 전송 문자열을 다시 읽은 뒤 | 문 앞 |
| 집계한 금액 | 수정본을 JSON으로 바꾸기 직전 | 1500 |

처음 도시까지 대전으로 바뀌면 복사 방식부터 확인한다. 배송 메모가 사라지면 기존 배송 객체 전체를 새 도시 하나만 담은 객체로 바꿨는지 살펴본다. 금액은 계산을 마친 뒤 문자열로 변환한 결과에 들어간다.

### 복사와 전송 단계 바꿔 보기

1. `structuredClone(order)`를 `{ ...order }`로 바꾼다. 두 도시가 모두 대전이 되는지 확인한다.
2. 원래 코드로 돌아가 `shipment.delivery.note = undefined`를 넣는다. `arrival`에서 배송 메모 속성이 생략되는지 확인한다.
3. `undefined` 대신 `null`을 넣는다. 같은 이름의 속성이 JSON과 복원된 객체에 남는지 확인한다.

세 변경 중 첫 번째는 원본 보존에, 나머지는 전송할 데이터에 영향을 준다. 실제 프로젝트에서 복사본과 전송 내용을 확인할 때도 각 단계의 값을 따로 읽는다.

::quiz{id="ch05-i08"}

## 5-10. 실습과 문제

문제본의 `TODO`를 채운 뒤 Node로 실행한다. 도시나 수량이 예상과 다르면 원래 객체와 새 객체의 어느 단계가 바뀌었는지 확인한다.

| 번호 | 과제 | 문제본 | 해설본 |
|---|---|---|---|
| 01 | 변수로 정한 속성 읽기 | [문제 01](/exercises/js/문제/ch05_01.mjs) | [해설 01](/exercises/js/해설/ch05_01.mjs) |
| 02 | 주문 객체와 메서드 만들기 | [문제 02](/exercises/js/문제/ch05_02.mjs) | [해설 02](/exercises/js/해설/ch05_02.mjs) |
| 03 | 같은 객체의 수량 바꾸기 | [문제 03](/exercises/js/문제/ch05_03.mjs) | [해설 03](/exercises/js/해설/ch05_03.mjs) |
| 04 | 수량만 바꾼 얕은 복사본 만들기 | [문제 04](/exercises/js/문제/ch05_04.mjs) | [해설 04](/exercises/js/해설/ch05_04.mjs) |
| 05 | 중첩 배송 정보 복사하기 | [문제 05](/exercises/js/문제/ch05_05.mjs) | [해설 05](/exercises/js/해설/ch05_05.mjs) |
| 06 | 구조분해로 송장 내용 꺼내기 | [문제 06](/exercises/js/문제/ch05_06.mjs) | [해설 06](/exercises/js/해설/ch05_06.mjs) |
| 07 | 주문을 JSON 문자열로 만들기 | [문제 07](/exercises/js/문제/ch05_07.mjs) | [해설 07](/exercises/js/해설/ch05_07.mjs) |
| 08 | 받은 주문을 수정해 다시 보내기 | [문제 08](/exercises/js/문제/ch05_08.mjs) | [해설 08](/exercises/js/해설/ch05_08.mjs) |

## 5-11. 다음 장으로

06장에서는 메서드가 `this.product`를 읽을 때 `this`가 정해지는 과정을 확인한다. 변수 이름을 찾는 위치와 메서드를 호출하는 모양을 각각 따라간다.

## 5-12. 공식 문서

- [ECMAScript 객체 초기화식](https://tc39.es/ecma262/#sec-object-initializer)
- [ECMAScript 속성 접근](https://tc39.es/ecma262/#sec-property-accessors)
- [ECMAScript JSON 객체](https://tc39.es/ecma262/#sec-json-object)
- [Node.js structuredClone](https://nodejs.org/api/globals.html#structuredclonevalue-options)
- [MDN Object.groupBy](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Object/groupBy)에서 묶음 결과의 형태와 지원 범위를 확인한다.
