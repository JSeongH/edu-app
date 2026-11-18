---
title: "스코프·클로저·this"
description: 함수가 쓰는 이름과 호출에서 받는 객체를 찾는다.
chapter: 6
order: 6
minutes:
  read: 60
  practice: 60
prerequisites: [1, 2, 3, 4, 5]
objectives:
  - text: 스코프에 따라 이름을 찾는다.
    check: quiz
  - text: 정의 위치에서 바깥 이름을 찾는다.
    check: quiz
  - text: 클로저의 상태를 추적한다.
    check: quiz
  - text: 반복문의 상태 공유를 판단한다.
    check: quiz
  - text: 함수와 호출에 따라 this를 판단한다.
    check: quiz
  - text: 콜백을 넘길 때 객체를 유지한다.
    check: quiz
  - text: 상태를 감출 때 적절한 문법을 선택한다.
    check: quiz
---

## 6-1. 이름과 호출을 구분하기

함수를 읽을 때는 두 가지 질문을 나눠서 한다. **이름을 어디에서 찾는가?** 그리고 **이 함수가 이번 호출에서 어떤 객체를 `this`로 받는가?** 앞 질문은 코드를 쓴 위치를 보고 답하고, 뒤 질문은 일반 함수의 호출식을 보고 답한다.

| 이 장에서 할 일 | 확인 방법 |
|---|---|
| 같은 이름이 여러 번 나오면 어떤 선언을 읽는지 찾는다. | 예제에서 값을 읽는 줄에 밑줄을 긋고 가장 가까운 선언을 확인한다. |
| 반환된 함수가 어떤 바깥 변수를 계속 쓰는지 찾는다. | 카운터를 두 개 만든 뒤 번갈아 호출해 값이 따로 변하는지 확인한다. |
| 메서드 호출과 분리 호출의 결과를 설명한다. | 함수가 같아도 어떤 호출에서 객체를 받는지 표시한다. |

예제는 Node에서 `.mjs` 파일로 실행한다. 변수 선언, 함수 반환, 객체와 메서드 문법은 01~05장에서 익혔다고 가정한다. 간단히 복습하면 `{ label: '북쪽' }`은 `label` 속성이 있는 객체이고, `obj.label`은 그 속성을 읽는다는 정도면 시작할 수 있다.

## 6-2. 안쪽에서 바깥쪽 이름 찾기

이름을 쓸 수 있는 범위를 **스코프(scope)**라고 한다. 코드에 `label`이 두 번 선언돼 있다. 각 출력 줄에서 어느 선언을 읽을지 먼저 골라 보자.

```js
const label = '바깥';
{
  const label = '안쪽';
  console.log(label);
}
console.log(label);
```

```output
안쪽
바깥
```

블록 안에서는 더 가까운 안쪽 선언을 읽는다. 안쪽 이름이 바깥 이름을 **가리는 것**을 섀도잉(shadowing)이라고 한다. 블록을 나와 읽으면 바깥 선언이 그대로 남아 있다.

::quiz{id="ch06-i01"}

## 6-3. 블록, 함수, 모듈 최상위

`let`과 `const`는 블록 안에 선언하면 그 블록 안에서 쓴다. 함수 안에서 쓴 `var`는 안쪽 블록을 넘어서 같은 함수 안에서 접근할 수 있다. 아래 두 이름 중 블록을 나와서도 읽을 수 있는 이름을 골라 보자.

```js
function inspect() {
  if (true) {
    var functionOnly = '함수';
    const blockOnly = '블록';
    console.log(blockOnly);
  }
  console.log(functionOnly);
}
inspect();
```

```output
블록
함수
```

앞의 예에서 블록 밖의 `blockOnly`처럼 현재 스코프에서 찾을 수 없는 이름을 `typeof`로 확인하면 문자열 `"undefined"`가 나온다. 그 이름을 직접 읽으면 `ReferenceError`가 난다.

`.mjs` 파일의 맨 바깥은 **모듈 최상위**다. 이 위치의 선언과 전역 객체(`globalThis`)를 구분한다. 예를 들어 다음 코드에서 `chapter06Local`은 모듈의 이름이며, 이 선언 때문에 전역 객체에 같은 이름의 속성이 생기지 않는다.

```js
var chapter06Local = '모듈 안';
console.log(chapter06Local);
console.log(globalThis.chapter06Local);
console.log(this);
```

```output
모듈 안
undefined
undefined
```

여기서 마지막 줄은 **모듈 최상위의 `this`**를 읽는다. 6-7에서는 함수 **안**의 `this`를 다루므로, 결과가 같아 보여도 어디에서 읽는지 먼저 본다.

::quiz{id="ch06-i02"}

## 6-4. 함수가 읽는 바깥 이름

함수 안에 선언이 없으면, 함수가 **정의된 위치**에서 바깥쪽으로 이름을 찾는다. `report()`를 부르는 곳에도 `label`이 있다. 어느 값이 나올까?

```js
const label = '정의한 곳';
function report() {
  return label;
}

function run() {
  const label = '호출한 곳';
  return report();
}
console.log(run());
```

```output
정의한 곳
```

`report`는 `run` 안에서 실행되지만 `run` 안에 정의돼 있지 않다. 그래서 `run`의 지역 변수를 읽을 수 없다. **함수의 중괄호를 코드에서 어디에 썼는지**를 따라가는 것이 이름 찾기의 기준이다.

![이름을 찾는 방향](/figures/js/ch06_scope.svg)

::quiz{id="ch06-i03"}

## 6-5. 함수가 돌아간 뒤에도 읽는 변수

함수를 반환했을 때 그 함수가 정의된 곳의 변수를 계속 읽고 바꿀 수 있다. 함수와 그런 바깥 환경의 연결을 **클로저(closure)**라고 한다.

```js
function makeCounter() {
  let count = 0;
  return function next() {
    count = count + 1;
    return count;
  };
}

const first = makeCounter();
console.log(first());
console.log(first());
```

```output
1
2
```

`makeCounter()`는 이미 끝났지만 반환된 `next`는 그 호출에서 만든 `count`에 계속 접근한다. 첫 호출이 바꾼 값으로부터 두 번째 호출이 이어진다. **클로저는 이전 값을 복사해 두는 방식이 아니다.** 이 예에서는 같은 변수에 다시 접근한다.

![호출마다 생기는 상태](/figures/js/ch06_closure.svg)

::quiz{id="ch06-i04"}

## 6-6. 서로 다른 상태와 공유하는 상태

공장을 두 번 호출하면 각 호출에서 변수를 하나씩 만든다. 반대로 이미 받은 함수를 다른 변수에 담으면 같은 함수가 같은 변수에 접근한다.

```js
function makeCounter() {
  let count = 0;
  return function next() {
    count = count + 1;
    return count;
  };
}

const first = makeCounter();
const second = makeCounter();
const same = first;
console.log(first(), second(), same(), second());
```

```output
1 1 2 2
```

출력을 왼쪽부터 따라가면 `first`와 `same`은 한 카운터를, `second`는 다른 카운터를 바꾼다. 판단이 어려우면 먼저 **공장 호출 횟수**를 세고, 반환된 각 함수가 어떤 호출에서 만들어졌는지 표시한다.

### 반복문에서 만들어지는 함수

아직 호출하지 않은 함수를 배열에 세 개 넣는다. 첫 번째 배열과 두 번째 배열에서 각 함수가 무엇을 읽는지 예측한다.

```js
const shared = [];
const separate = [];
for (var i = 0; i < 3; i += 1) {
  shared.push(() => i);
}
for (let j = 0; j < 3; j += 1) {
  separate.push(() => j);
}

console.log(shared[0](), shared[1](), shared[2]());
console.log(separate[0](), separate[1](), separate[2]());
```

```output
3 3 3
0 1 2
```

`var` 반복의 함수들은 같은 `i`를 읽는다. 호출할 때는 반복이 끝나 `i`가 3이다. 이 `for`문에서 `let j`를 머리 부분에 선언하면 반복마다 바인딩, 즉 이름과 값의 연결이 따로 생긴다. 따라서 각 함수가 나중에 읽는 `j`가 서로 다르다.


![반복에서 만드는 함수](/figures/js/ch06_loop.svg)

::quiz{id="ch06-i05"}

## 6-7. this는 어떤 객체를 받는가

6-4에서는 함수가 **정의된 곳**으로 가서 보통 이름을 찾았다. 지금부터는 일반 함수 안의 `this`를 읽는다. 같은 함수를 두 객체에 넣었을 때 어느 이름이 출력될까?

```js
function readLabel() {
  return this.label;
}
const north = { label: '북쪽', readLabel };
const south = { label: '남쪽', readLabel };

console.log(north.readLabel(), south.readLabel());
```

```output
북쪽 남쪽
```

`north.readLabel()`에서는 `north`가, `south.readLabel()`에서는 `south`가 `this`가 된다. 두 속성은 같은 함수를 담고 있다. **이 예의 일반 함수에서 `this`가 가리키는 객체는 호출식이 정한다.** 점이 여러 개라면 마지막 메서드를 꺼내는 객체를 찾는다. `shelf.box.who()`의 경우 `shelf.box`다.

다음에는 같은 함수를 변수에 꺼내 놓고 부른다. `standalone`을 만들 때 함수 값이 어디에서 왔는지 기억하더라도, 호출식 `standalone()`에 객체가 보이는지 먼저 살펴보자.

```js
const shelf = {
  label: '선반',
  box: {
    label: '상자',
    who() {
      return this === undefined ? '대상 없음' : this.label;
    },
  },
};

const standalone = shelf.box.who;
console.log(shelf.box.who());
console.log(standalone());
```

```output
상자
대상 없음
```

`.mjs`의 함수 본문은 자동으로 엄격 모드에서 실행된다. 위처럼 객체 없이 일반 호출하면 엄격 모드 일반 함수의 `this`는 `undefined`다. 예제가 먼저 `undefined`인지 확인하는 이유는 결과를 두 줄로 비교할 수 있게 하기 위해서다. 이 확인 없이 `this.label`을 읽으면 `TypeError`가 난다. 이는 함수 안에서 벌어진 일이며, 모듈 맨 바깥의 `this`를 읽었던 6-3과 구분한다.

### 확인 문제

1. 위 예제에서 `const other = { label: '서랍', who: shelf.box.who };`를 추가한 뒤 `other.who()`를 부르면 어떤 값이 나올까? 함수를 만든 위치와 호출 위치를 각각 짚어 보자.
2. `const choose = first;`처럼 6-6의 카운터 함수를 변수에 담는 경우와, `const standalone = shelf.box.who;`처럼 메서드를 변수에 담는 경우를 비교하자. 왜 하나는 이전 상태를 이어 쓰고 다른 하나는 객체를 잃는가?

### 풀이 확인

1. `서랍`이 출력된다. `other.who()`라는 호출이 `other`를 넘긴다.
2. 카운터는 **정의된 환경의 `count`**를 찾아 쓴다. 메서드 안에서는 **호출할 때 받은 `this`**를 사용한다. 메서드를 `standalone()`으로 부르면 그 호출은 객체를 넘기지 않는다.

[ECMAScript 호출식의 평가](https://tc39.es/ecma262/multipage/ecmascript-language-expressions.html#sec-evaluatecall) · [일반 함수의 this 바인딩](https://tc39.es/ecma262/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarycallbindthis)

::quiz{id="ch06-i06"}

::quiz{id="ch06-i07"}

## 6-8. this를 직접 정하기

객체에 메서드를 넣어 두지 않아도 호출하면서 객체를 넘길 수 있다. `call`에는 첫 인수로 객체를 주고, 뒤에 함수 인수를 하나씩 적는다. `apply`에는 인수들을 배열처럼 담아서 넘길 수 있다. `bind`는 그 자리에서 함수를 실행하지 않고, 뒤에 불렀을 때 쓸 객체를 정한 새 함수를 반환한다.

```js
function greet(word, ending) {
  return word + ' ' + this.label + ending;
}
const north = { label: '북쪽' };
const south = { label: '남쪽' };

console.log(greet.call(north, '안녕', '!'));
console.log(greet.apply(south, ['반가워', '.']));
const fixed = greet.bind(north);
console.log(fixed.call(south, '다시', '?'));
```

```output
안녕 북쪽!
반가워 남쪽.
다시 북쪽?
```

마지막 줄은 `fixed`를 호출한다. `fixed`가 이미 `north`를 받도록 묶여 있어서, 일반 호출에서 `call(south, ...)`로 넘긴 객체가 원래 함수의 `this`를 바꾸지 않는다.

`new`를 지원하는 함수는 **새 객체를 초기화하는 용도**로 호출할 수도 있다. 다음 함수는 기존 객체의 점 뒤에서 실행되는 대신 새로 만들어진 객체에 값을 채운다.

```js
function Point(x, y) {
  this.x = x;
  this.y = y;
}
const point = new Point(2, 3);
console.log(point.x, point.y);

try {
  Point(2, 3);
} catch (error) {
  console.log(error.name);
}
```

```output
2 3
TypeError
```

이 `Point`는 별도 객체를 반환하지 않으므로 `new`가 만든 객체를 결과로 받는다. `new`를 빼면 일반 호출이다. 엄격 모드에서 `this`가 `undefined`이므로 속성을 쓸 수 없다. 에러 이름만 확인하는 `try/catch`의 사용법은 08장에서 다룬다. 화살표 함수와 객체의 메서드 단축 문법으로 만든 함수는 `new`의 대상으로 쓸 수 없다.

::quiz{id="ch06-i08"}

## 6-9. 화살표 함수는 바깥 this를 사용한다

04장에서 다루는 `map`은 각 원소에 콜백을 적용해 새 배열을 만든다. `console.log(...배열)`은 배열의 원소를 각각 인수로 전달한다. 장 끝 문제에서는 이 두 동작으로 화살표 함수가 만든 값을 확인한다.

화살표 함수는 호출할 때 쓸 자체 `this`를 만들지 않는다. 바깥에서 잡은 `this`를 이어 쓴다. 그래서 메서드 안에서 만든 화살표 함수를 나중에 불러도, 이 예에서는 메서드가 받은 객체를 계속 읽는다.

```js
const board = {
  label: '게시판',
  makeReader() {
    return () => this.label;
  },
};
const read = board.makeReader();
console.log(read());
console.log(read.call({ label: '서랍' }));
```

```output
게시판
게시판
```

`makeReader()`를 호출할 때는 `board`가 점 앞에 있으므로 `this`가 `board`다. 반환된 화살표는 그 `this`를 사용한다. 반대로 모듈 최상위에서 객체 리터럴의 속성에 화살표 함수를 바로 넣으면, 그 화살표가 읽는 바깥 `this`는 모듈 최상위의 `undefined`다. 객체 이름을 앞에 붙여 호출해도 바뀌지 않는다.

```js
const board = {
  read: () => this,
};
console.log(board.read());
```

```output
undefined
```

일반적인 호출을 읽을 때는 먼저 함수가 화살표인지 확인한다. 일반 함수라면 `new`를 썼는지, 이미 `bind`된 함수인지, `call`·`apply`로 객체를 넘겼는지 본다. 그런 경우가 아니면 `obj.fn()`인지 `fn()`인지 구분한다.

![호출 방식을 따라 this 찾기](/figures/js/ch06_calls.svg)

[호출 방식을 골라 this 결과 확인하기](/exercises/js/this-rules.html)

::quiz{id="ch06-i09"}

## 6-10. 콜백에서 잃어버린 this 되찾기

다른 함수에 전달한 함수가 나중에 불리면 콜백(callback)으로 동작한다. 호출하는 쪽이 `fn()`을 쓴다면 객체에서 메서드를 꺼내 전달해도 그 객체까지 전달되지는 않는다.

```js
function twice(fn) {
  fn();
  fn();
}
const counter = {
  count: 0,
  increment() {
    this.count = this.count + 1;
  },
};

try {
  twice(counter.increment);
} catch (error) {
  console.log(error.name, counter.count);
}

twice(() => counter.increment());
console.log(counter.count);

twice(counter.increment.bind(counter));
console.log(counter.count);
```

```output
TypeError 0
2
4
```

화살표로 감싼 방법은 콜백이 실행될 때 `counter.increment()`를 다시 쓴다. `bind`를 쓰면 어느 곳에서 콜백을 불러도 `counter`를 사용한다. `map`이나 `forEach`처럼 콜백의 `this`를 따로 받는 배열 메서드를 사용할 때는 그 인수 자리에도 객체를 줄 수 있다.

**선택 문제**  첫 번째 실패를 확인한 뒤, 화살표와 `bind`의 실행 순서를 바꾸면 각 출력은 어떻게 될까? 각각을 실행하기 직전의 `counter.count`를 먼저 적어 본다.

::quiz{id="ch06-i10"}

## 6-11. 자주 나는 문제

| 증상 | 먼저 확인할 점 |
|---|---|
| 함수가 호출한 곳의 변수를 읽을 줄 알았는데 다른 값이 나왔다. | 함수 본문이 쓰인 위치에서 바깥 방향으로 선언을 찾는다. |
| 반복이 끝난 뒤 함수가 모두 같은 숫자를 출력한다. | 반복 변수의 바인딩을 모든 함수가 공유하는지 확인한다. |
| 객체에서 꺼낸 메서드를 불렀더니 `TypeError`가 났다. | 호출식에서 객체가 전달되는지 확인한다. |
| 화살표를 메서드처럼 불렀는데 `this`가 비어 있다. | 화살표가 정의될 때의 바깥 `this`를 찾는다. |
| 생성자 함수를 불렀는데 속성을 쓸 수 없다. | 호출 앞에 `new`가 있는지 확인한다. |

## 6-12. 선택 기준표

| 상황 | 선택 | 이유 |
|---|---|---|
| 같은 이름을 블록 안에만 둔다. | `let` 또는 `const` | 선언을 쓸 범위를 블록으로 제한한다. 재대입이 없다면 `const`를 쓴다. |
| 반환 뒤에도 감춰 둔 값을 갱신한다. | 클로저 | 반환한 함수가 호출 시 만든 변수를 계속 읽고 쓸 수 있다. |
| 호출마다 앞의 객체를 사용한다. | 일반 메서드 | 같은 함수를 여러 객체의 메서드로 쓸 수 있다. |
| 콜백에 전달할 때 객체를 유지한다. | 화살표로 감싸 호출하거나 `bind` | 감싸기는 인수를 조정하기 쉽고, `bind`는 고정된 함수를 계속 쓰기 좋다. |

## 6-13. 실습과 문제

결과를 먼저 예측한다. 수정 실습에서는 바꾼 줄과 달라진 이유도 적는다.

| 번호 | 과제 | 문제본 | 해설본 |
|---|---|---|---|
| 01 | 스코프 예측 | [문제 01](/exercises/js/문제/ch06_01.mjs) | [해설 01](/exercises/js/해설/ch06_01.mjs) |
| 02 | 가려진 합계 | [문제 02](/exercises/js/문제/ch06_02.mjs) | [해설 02](/exercises/js/해설/ch06_02.mjs) |
| 03 | 독립 카운터 | [문제 03](/exercises/js/문제/ch06_03.mjs) | [해설 03](/exercises/js/해설/ch06_03.mjs) |
| 04 | 한 번만 실행 | [문제 04](/exercises/js/문제/ch06_04.mjs) | [해설 04](/exercises/js/해설/ch06_04.mjs) |
| 05 | 비공개 지갑 | [문제 05](/exercises/js/문제/ch06_05.mjs) | [해설 05](/exercises/js/해설/ch06_05.mjs) |
| 06 | 반복문 클로저 | [문제 06](/exercises/js/문제/ch06_06.mjs) | [해설 06](/exercises/js/해설/ch06_06.mjs) |
| 07 | 콜백과 this | [문제 07](/exercises/js/문제/ch06_07.mjs) | [해설 07](/exercises/js/해설/ch06_07.mjs) |
| 08 | 네 가지 호출 예측 | [문제 08](/exercises/js/문제/ch06_08.mjs) | [해설 08](/exercises/js/해설/ch06_08.mjs) |
| 09 | 생성자와 화살표 | [문제 09](/exercises/js/문제/ch06_09.mjs) | [해설 09](/exercises/js/해설/ch06_09.mjs) |
| 10 | 구독 함수 묶음 | [문제 10](/exercises/js/문제/ch06_10.mjs) | [해설 10](/exercises/js/해설/ch06_10.mjs) |

## 6-14. 공식 문서

- [ECMAScript Environment Records](https://tc39.es/ecma262/multipage/executable-code-and-execution-contexts.html#sec-environment-records)
- [ECMAScript 호출식의 평가](https://tc39.es/ecma262/multipage/ecmascript-language-expressions.html#sec-evaluatecall)
- [ECMAScript 일반 함수의 this 바인딩](https://tc39.es/ecma262/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarycallbindthis)
