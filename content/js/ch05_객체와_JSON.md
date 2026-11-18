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

![주문 객체의 속성 이름과 값이 짝을 이룬다](/figures/js/ch05_properties.svg)

그림 설명. product는 '연필', quantity는 3, unitPrice는 500이다. 이 객체에 note는 없어서 읽으면 undefined다.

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
