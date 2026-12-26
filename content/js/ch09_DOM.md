---
title: DOM
description: 문서 트리에서 요소를 찾아 읽고 내용을 바꾸거나 새 항목을 추가한다.
chapter: 9
order: 9
minutes: {read: 55, practice: 45}
prerequisites: [0, 3, 4, 8]
objectives:
  - {text: HTML 구조를 문서 트리의 부모와 자식 관계로 읽는다., check: quiz}
  - {text: 선택자로 한 요소나 여러 요소를 찾고 일치 결과가 없을 때를 처리한다., check: quiz}
  - {text: 텍스트와 HTML 속성과 CSS 클래스를 구분해 바꾼다., check: quiz}
  - {text: 새 요소를 만든 뒤 목록에 붙이고 필요한 요소를 제거한다., check: quiz}
---

## 9-1. 이 장에서 할 일

08장에서는 모듈 사이에서 함수를 공유하고 오류를 만나면 처리했다. 이번 장에서는 브라우저의 JavaScript 모듈로 도서관 열람실 안내판을 바꾼다. 입력은 HTML에 담긴 안내 문구와 좌석 수다. 출력은 문서에서 달라진 부분과 콘솔에 적은 점검값이다. 읽기 55분, 실습 45분을 잡는다.

| 작업 | 확인 방법 |
|---|---|
| 안내판 요소 선택 | 하나를 찾을 때와 여러 개를 찾을 때의 결과를 비교한다. |
| 문구와 상태 바꾸기 | 보이는 문구, HTML 속성, CSS 클래스가 가진 값을 각각 확인한다. |
| 목록에 항목 추가 | 요소를 만들고 붙이기 전후의 목록 길이를 비교한다. |

각 예제에서 HTML은 시작 문서다. 이어지는 JavaScript는 브라우저 모듈로 실행하고, 출력은 콘솔에서 확인한다. 직접 재현할 때는 HTML 조각과 `<script type="module">…</script>`을 이 순서로 한 HTML 파일에 저장해 브라우저에서 연다. 문서가 바뀌는 모습은 페이지에서, `console.log`의 결과는 개발자 도구의 콘솔에서 확인한다.

![안내판의 요소 및 텍스트 노드가 연결된 문서 트리](/figures/js/ch09_tree.svg)

그림 설명. 문서에서 section까지 내려가면 제목 h2와 목록 ul이 나온다. ul의 자식 li가 두 개이고 각 li 아래에 좌석 구역 이름이 들어 있다.

## 9-2. HTML에서 문서 트리 읽기

브라우저는 HTML을 읽어 문서 객체 모델(Document Object Model, DOM)을 만든다. DOM에서는 문서와 요소, 요소 안의 텍스트 등을 노드(node)라고 부른다. 아래 목록에서 `ul`은 두 `li`의 부모이고 두 `li`는 같은 부모를 둔 형제다.

```html
<section id="rooms">
  <h2>열람실</h2>
  <ul>
    <li>창가</li>
    <li>복도</li>
  </ul>
</section>
```

```js dom
const rooms = document.querySelector('#rooms');
const list = rooms.querySelector('ul');
console.log(list.parentElement.tagName);
console.log(list.children.length);
```

```output
SECTION
2
```

`document`는 이 페이지의 문서를 가리킨다. `parentElement`는 바로 위 부모 요소를 가리킨다. `children`에는 바로 아래 자식 요소만 들어간다. 따라서 목록 사이의 들여쓰기에서 생긴 공백 텍스트는 이 예에서 자식 요소로 세지 않는다. 콘솔의 `SECTION`은 HTML 요소의 `tagName`이 대문자로 표시된 결과다.

### 요소 수와 노드 수 비교하기

요소는 노드의 한 종류다. HTML을 줄 바꿔 쓰면 사이의 공백도 텍스트 노드로 들어갈 수 있다. 구역을 담는 `li`가 한 개일 때 두 개수가 어떻게 다른지 확인한다.

```html
<ul id="areas">
  <li>자료실</li>
</ul>
```

```js dom
const list = document.querySelector('#areas');
console.log('자식 요소 수', list.children.length);
console.log('자식 노드 수', list.childNodes.length);
console.log('첫 요소', list.children[0].tagName);
console.log('첫 노드의 글자가 공백뿐인가', list.childNodes[0].textContent.trim() === '');
```

```output
자식 요소 수 1
자식 노드 수 3
첫 요소 LI
첫 노드의 글자가 공백뿐인가 true
```

첫째 노드는 `li` 앞의 공백, 가운데 노드는 `li`, 마지막 노드는 `li` 뒤의 공백이다. HTML을 한 줄로 붙여 `<ul id="areas"><li>자료실</li></ul>`로 쓰면 자식 노드도 하나가 된다. 표시할 좌석 항목 수처럼 형식에 영향을 받으면 안 되는 값에는 `children.length`를 사용한다.

| 알고 싶은 관계 | 읽을 값 |
|---|---|
| 이 목록을 감싼 요소 | `list.parentElement` |
| 이 목록 바로 아래의 항목 요소 | `list.children` |
| 같은 목록에 들어 있는 항목 둘 | 항목 둘의 `parentElement`가 같은지 비교 |

::quiz{id="ch09-i01"}

## 9-3. 선택자로 요소 한 개 찾기

`querySelector`의 인수는 CSS 선택자 문자열이다. `#note`는 ID가 `note`인 요소를, `.open`은 클래스에 `open`이 들어 있는 요소를, `p`는 문단 요소를 찾는다. `querySelector`는 선택자에 맞는 첫 요소를 반환하며, 일치하는 요소가 없으면 `null`을 반환한다.

```html
<p id="note">열람실 안내</p>
<p class="open">창가 이용 가능</p>
<p class="open">복도 이용 가능</p>
```

```js dom
const note = document.querySelector('#note');
const firstOpen = document.querySelector('.open');
const absent = document.querySelector('#closed');

console.log(note.textContent);
console.log(firstOpen.textContent);
if (absent === null) {
  console.log('마감 안내 없음');
}
```

```output
열람실 안내
창가 이용 가능
마감 안내 없음
```

`null`인 값에서 `textContent`를 읽으면 08장에서 본 `TypeError`가 발생한다. 요소가 선택 사항인 화면에서는 `null`을 확인한 뒤 요소를 읽거나 바꾼다. 페이지에 꼭 있어야 할 요소라면 선택자의 철자와 실제 HTML을 먼저 대조한다.

### 화면에 꼭 있어야 할 요소 확인하기

필수 제목의 ID를 다르게 적은 페이지를 받았다고 하자. 선택 결과를 확인하는 조건이 없으면 글자를 바꾸는 줄에서 에러가 난다. 08장처럼 실패의 원인을 발견한 곳에서 의도를 담은 에러를 만들면, 선택자부터 확인할 수 있다.

```html
<h2 id="room-title">열람실</h2>
```

```js dom
function requireElement(selector) {
  const element = document.querySelector(selector);
  if (element === null) {
    throw new Error('필수 요소를 찾지 못했습니다. ' + selector);
  }
  return element;
}

try {
  const title = requireElement('#rooms-title');
  title.textContent = '남은 좌석';
} catch (error) {
  console.log(error.message);
}
console.log(requireElement('#room-title').textContent);
```

```output
필수 요소를 찾지 못했습니다. #rooms-title
열람실
```

`#rooms-title`의 `s`를 빼면 요소를 찾아 마지막 출력은 `남은 좌석`으로 바뀐다. 요소가 없을 때의 판단은 그 요소의 역할에 따라 달라진다.

| 상황 | 결과를 확인하는 방법 |
|---|---|
| 빈 목록에서는 도움말이 없을 수 있음 | 도움말 요소를 찾았을 때만 내용을 고친다. |
| 페이지가 작동하려면 목록이 필요함 | 목록 선택 결과가 `null`이면 ID와 스크립트를 넣은 페이지부터 확인한다. |
| 예상과 다른 첫 요소가 나옴 | ID라면 `#`, 클래스라면 `.`가 붙었는지 보고 같은 선택자에 맞는 요소 수를 센다. |

개발자 도구 콘솔에 먼저 `document.querySelector('#room-title')`만 입력해 본다. 그 응답에서 실제 대상 요소를 확인한 뒤, 속성을 읽거나 값을 대입하는 줄을 실행한다.

::quiz{id="ch09-i02"}

## 9-4. 여러 요소를 찾아 읽기

`querySelectorAll`은 선택자에 맞는 요소를 문서 순서대로 담은 `NodeList`를 반환한다. 일치하는 요소가 없으면 길이가 0인 `NodeList`가 반환된다. 배열을 읽을 때처럼 `length`를 확인하고 `for...of`로 순회할 수 있다.

```html
<ul id="floor-one">
  <li class="open">창가</li>
  <li>복도</li>
</ul>
<ul id="floor-two"><li class="open">자료실</li></ul>
```

```js dom
const floor = document.querySelector('#floor-one');
const openSeats = floor.querySelectorAll('.open');

console.log(document.querySelectorAll('.open').length);
console.log(openSeats.length);

for (const seat of openSeats) {
  console.log(seat.textContent);
}
```

```output
2
1
창가
```

호출을 `document`에서 시작하면 문서 전체에서 찾는다. `floor`에서 시작하면 1층 목록 안으로 탐색 범위를 좁힌다. `querySelectorAll`의 결과는 호출 시점에 일치한 요소들의 목록이다. 목록에 이후 추가된 요소까지 세려면 다시 조회한다.

### 한 번 선택한 목록과 다시 선택한 목록

조회한 목록을 변수에 담고 나중에 새 요소를 붙인다. 저장해 둔 목록과 새로 조회한 목록의 길이를 각각 예상한다.

```html
<ul id="floor"><li class="open">창가</li></ul>
```

```js dom
const floor = document.querySelector('#floor');
const snapshot = floor.querySelectorAll('.open');

const seat = document.createElement('li');
seat.classList.add('open');
seat.textContent = '자료실';
floor.append(seat);

console.log('처음 조회한 목록', snapshot.length);
console.log('새로 조회한 목록', floor.querySelectorAll('.open').length);

snapshot[0].textContent = '창가 동쪽';
console.log('처음 조회한 요소의 현재 글자', snapshot[0].textContent);
```

```output
처음 조회한 목록 1
새로 조회한 목록 2
처음 조회한 요소의 현재 글자 창가 동쪽
```

목록에 어떤 요소가 들어 있는지는 조회 시점에 정해진다. 그 목록이 가리키는 요소 자체에는 이후 바뀐 내용이 반영된다. 05장에서 이미 본 객체 참조와 같은 방식으로, 하나의 요소를 여러 곳에서 가리킬 수 있다.

첫 이용 가능 구역만 강조할 때는 `querySelector`로 충분하다. 모든 구역을 점검할 때는 `querySelectorAll`로 접근하고, 변경 뒤에 새로 조건을 만족하는 요소까지 세려면 변경 뒤에 조회한다.

::quiz{id="ch09-i03"}

## 9-5. 화면 문구를 글자로 바꾸기

`textContent`로 요소 안의 텍스트를 읽거나 바꾼다. `textContent`에 문자열을 대입하면 기존 자식 노드가 새 텍스트로 바뀐다. 대입한 문자열의 태그 모양도 일반 글자로 들어간다.

```html
<p id="note"><strong>점검 중</strong></p>
```

```js dom
const note = document.querySelector('#note');
console.log(note.textContent);

note.textContent = '창가 <이용 가능>';
console.log(note.textContent);
console.log(note.children.length);
```

```output
점검 중
창가 <이용 가능>
0
```

처음의 `strong`은 문구와 함께 교체됐다. 강조 요소를 유지해야 한다면 그 `strong`을 선택해 텍스트만 바꾼다. 글자로 보여 줄 입력에는 `textContent`를 사용한다.

**innerHTML과 비교하기.** `innerHTML`에 문자열을 대입하면 브라우저가 그 문자열을 HTML로 해석해 새 요소를 만든다. 사용자가 입력한 글을 `innerHTML`에 넣으면 그 안의 태그와 이벤트 속성이 실제로 동작할 수 있다. 다른 사람의 화면에서 공격 코드가 실행되는 이런 문제를 교차 사이트 스크립팅(cross-site scripting, XSS)이라고 한다. 이 교재에서는 화면 구조를 `createElement`로 만들고, 바깥에서 받은 문자열은 `textContent`로만 넣는다.

### 어느 요소에 대입할지 먼저 고르기

구역 이름 앞에 붙인 `strong`은 살려 두고 좌석 수 숫자만 바꾸고 싶다. 바꿀 값에 별도 `span`을 두면 읽을 위치와 대입할 위치가 명확해진다.

```html
<p id="status"><strong>창가</strong> 남은 좌석 <span id="remaining">1</span>석</p>
```

```js dom
const status = document.querySelector('#status');
const remaining = document.querySelector('#remaining');
console.log(status.textContent);

remaining.textContent = '3';

console.log(status.textContent);
console.log(status.children.length);
console.log(status.querySelector('strong').textContent);
```

```output
창가 남은 좌석 1석
창가 남은 좌석 3석
2
창가
```

`status.textContent`로 부모의 문구를 한 번에 읽을 수 있다. 속성에 값을 넣을 때는 바꾸고 싶은 범위의 요소를 선택한다. 이 예에서 `status.textContent = '3'`으로 바꾸면 `strong`과 `span`도 함께 사라진다.

직접 값을 `'<3>'`으로 바꿔 보자. 부모의 읽은 글자는 `창가 남은 좌석 <3>석`이고, `strong`과 `span`은 계속 두 개다. 이처럼 화면 문구와 강조 구조를 함께 확인하면 부모 전체를 잘못 바꾼 경우를 발견할 수 있다.

::quiz{id="ch09-i04"}

## 9-6. 속성과 클래스로 상태 표시하기

HTML 속성(attribute)은 시작 태그에 붙이는 값이다. 아래 안내판에서는 `data-area` 속성에 안내 구역을 저장한다. 현재 이용 상태는 CSS가 선택할 수 있도록 클래스로 표시한다.

```html
<style>.open { font-weight: bold; }</style>
<p id="note" class="seat closed" data-area="A">좌석 안내</p>
```

```js dom
const note = document.querySelector('#note');
console.log(note.getAttribute('data-area'));
note.setAttribute('data-area', 'B');
note.classList.remove('closed');
note.classList.add('open');

console.log(note.getAttribute('data-area'));
console.log(note.classList.contains('open'));
console.log(note.classList.contains('seat'));
```

```output
A
B
true
true
```

`getAttribute`는 속성 값을 문자열로 읽으며, 그 속성이 없으면 `null`을 반환한다. `setAttribute`는 속성을 추가하거나 값을 바꾼다. `classList.add`와 `classList.remove`는 지정한 클래스만 바꾸고 나머지 클래스는 유지한다. `classList.contains`로 지정한 클래스가 있는지 확인한다.

![요소의 보이는 문구와 속성 및 클래스를 바꾸는 방법](/figures/js/ch09_parts.svg)

그림 설명. 문구는 textContent, 구역 표시는 data-area 속성, 이용 상태는 classList를 통해 읽거나 바꾼다.

### 상태가 들어가는 자리를 나눠 읽기

한 요소에 보이는 글자, 검색에 쓸 값, CSS가 읽을 상태가 함께 있을 수 있다. 필요한 값을 기준으로 접근하는 속성이나 메서드를 고른다.

| 확인할 값 | 읽는 코드 | 바꾼 뒤 확인할 변화 |
|---|---|---|
| 좌석 안내 문구 | `note.textContent` | 요소 안의 글자 |
| 구역 코드 | `note.getAttribute('data-area')` | 시작 태그의 속성값 |
| 이용 가능 표시 | `note.classList.contains('open')` | 클래스 존재 여부와 그 클래스를 사용하는 CSS |

다음 안내판은 남은 좌석 수를 문구와 속성에 함께 적는다. 남은 좌석이 0인 값과 속성 자체가 없는 경우를 구분한다.

```html
<p id="seat" class="seat open" data-remaining="2">2석</p>
<p id="notice">점검 중</p>
```

```js dom
const seat = document.querySelector('#seat');
const notice = document.querySelector('#notice');

seat.setAttribute('data-remaining', '0');
seat.textContent = '마감';
seat.classList.remove('open');
seat.classList.add('closed');

const value = seat.getAttribute('data-remaining');
console.log(value, typeof value, Number(value));
console.log(notice.getAttribute('data-remaining') === null);
console.log(seat.textContent, seat.classList.contains('closed'));
```

```output
0 string 0
true
마감 true
```

좌석 수를 계산할 때는 속성이 있는지 먼저 살핀다. `Number(null)`도 0이므로 누락된 값을 곧바로 숫자로 바꾸면 마감 상태와 구별하기 어렵다. 화면 표시가 어긋났을 때는 속성, 문구, 클래스 중 어느 값만 바뀌었는지 개발자 도구의 요소 탭에서 확인한다.

::quiz{id="ch09-i05"}

## 9-7. 새 요소를 만들어 목록에 붙이기

`document.createElement('li')`로 목록 항목을 만든다. `createElement`로 만든 요소는 다른 요소에 붙이기 전까지 문서 트리에 들어 있지 않다. 문구를 채우고 `append`로 목록 끝에 붙인다.

```html
<ul id="room-list"><li>창가</li></ul>
```

```js dom
const list = document.querySelector('#room-list');
const item = document.createElement('li');
item.textContent = '복도';

console.log(list.children.length);
list.append(item);
console.log(list.children.length, list.lastElementChild.textContent);
item.remove();
console.log(list.children.length);
```

```output
1
2 복도
1
```

`lastElementChild`로 마지막 자식 요소를 찾을 수 있다. `remove`는 그 요소를 부모에서 떼어 낸다. 같은 요소 객체를 다시 `append`하면 그 요소가 옮겨지고, 새 항목이 필요하면 `createElement`를 다시 호출한다.

![요소 만들기와 텍스트 설정 및 목록 끝에 붙이기](/figures/js/ch09_append.svg)

그림 설명. 새 li에 복도라는 글자를 담은 뒤 ul 끝에 붙인다. 붙이기 전 목록 항목은 하나, 붙인 뒤에는 둘이다.

### 추가한 요소와 이동한 요소 비교하기

1층과 2층을 따로 두고 동일한 목록 항목을 차례로 두 곳에 붙인다. 각 목록에 복사본이 남는지, 한 곳에만 놓이는지 예상한다.

```html
<ul id="first"><li>창가</li></ul>
<ul id="second"><li>자료실</li></ul>
```

```js dom
const first = document.querySelector('#first');
const second = document.querySelector('#second');
const aisle = document.createElement('li');
aisle.textContent = '복도';

first.append(aisle);
console.log(first.children.length, second.children.length);
second.append(aisle);
console.log(first.children.length, second.children.length);
console.log(aisle.parentElement.id);
```

```output
2 1
1 2
second
```

두 번째 호출 뒤 `aisle`의 부모는 2층이다. 1층과 2층에 모두 복도가 필요하면 각 층에 필요한 `li`를 따로 만든다. 반복문에서 새 요소를 만들 때 길이가 예상보다 작다면, 한 요소를 반복문 바깥에서 만들고 그 객체만 옮기는 코드를 작성했는지 확인한다.

1. 2층에 붙인 뒤 `aisle.remove()`를 실행해 두 목록의 길이를 다시 읽는다.
2. 같은 객체를 1층에 붙인다. 해당 요소를 가리키던 변수는 계속 사용할 수 있으므로 원래 글자 `복도`도 남는다.
3. 1층과 2층에 복도 항목을 하나씩 두려면 새 항목을 어느 시점에 만들어야 하는지 설명한다.

::quiz{id="ch09-i06"}

## 9-8. 좌석 데이터로 안내판 채우기

04장의 배열에 구역 이름과 남은 좌석 수를 담는다. 03장처럼 상태 문구를 만드는 함수를 따로 두면, 문자열을 만드는 단계와 문서에 붙이는 단계를 각각 따라갈 수 있다.

```js
function seatLabel(area, remaining) {
  return remaining > 0 ? `${area} ${remaining}석` : `${area} 마감`;
}

console.log(seatLabel('창가', 2));
console.log(seatLabel('복도', 0));
```

```output
창가 2석
복도 마감
```

```html
<h2>남은 좌석</h2>
<ul id="board"></ul>
```

```js dom
function seatLabel(area, remaining) {
  return remaining > 0 ? `${area} ${remaining}석` : `${area} 마감`;
}

const rooms = [
  { area: '창가', remaining: 2 },
  { area: '복도', remaining: 0 }
];
const board = document.querySelector('#board');

for (const room of rooms) {
  const item = document.createElement('li');
  item.textContent = seatLabel(room.area, room.remaining);
  if (room.remaining > 0) {
    item.classList.add('open');
  }
  board.append(item);
}

console.log(board.children.length);
console.log(board.querySelector('.open').textContent);
```

```output
2
창가 2석
```

`seatLabel`은 받은 구역과 좌석 수로 표시할 문자열을 반환한다. 목록을 채우는 반복문에서는 배열의 각 항목마다 새 요소를 만들고 문구를 대입한다. 문자열 함수의 결과가 예상과 같다면, 요소를 잘못 고르거나 붙이지 않았는지 다음 단계에서 확인할 수 있다.

### 변경된 데이터로 같은 화면 다시 만들기

기존 화면에 바로 추가하는 구현은 처음 한 번에는 충분하다. 좌석 수를 바꾼 배열로 다시 표시할 때는 먼저 이전 항목을 비운다. 목록에서 `replaceChildren()`을 인수 없이 부르면 그 목록의 기존 자식 노드가 제거된다.

```html
<ul id="board"></ul>
```

```js dom
const board = document.querySelector('#board');

function renderSeats(rooms) {
  board.replaceChildren();
  for (const room of rooms) {
    const item = document.createElement('li');
    item.textContent = room.area + (room.remaining > 0 ? ' ' + room.remaining + '석' : ' 마감');
    if (room.remaining > 0) {
      item.classList.add('open');
    }
    board.append(item);
  }
}

renderSeats([
  { area: '창가', remaining: 2 },
  { area: '복도', remaining: 0 }
]);

renderSeats([
  { area: '창가', remaining: 0 },
  { area: '복도', remaining: 1 }
]);

console.log('항목 수', board.children.length);
console.log('첫 항목', board.children[0].textContent);
console.log('이용 가능', board.querySelector('.open').textContent);
```

```output
항목 수 2
첫 항목 창가 마감
이용 가능 복도 1석
```

함수를 두 번 호출한 결과에서 줄 수, 표시 순서와 상태 클래스가 모두 새 배열을 따른다. 첫 줄의 `replaceChildren()`을 빼고 실행하면 항목이 네 개로 늘고, 첫 `.open`이 옛 창가 항목을 가리킨다. 그 상태에서는 문구 계산을 고쳐도 오래된 항목이 계속 남는다.

::quiz{id="ch09-i07"}

## 9-9. 실습과 문제

문제본을 내려받아 `TODO`를 채운다. HTML 파일을 브라우저에서 열거나 수정 뒤 새로고침해 페이지와 콘솔을 확인한다. 08번의 문자열 함수는 `node ch09_08.mjs`로 실행한다.

| 번호 | 과제 | 문제본 | 해설본 |
|---|---|---|---|
| 01 | 부모와 자식 확인 | [문제 01](/exercises/js/문제/ch09_01.html) | [해설 01](/exercises/js/해설/ch09_01.html) |
| 02 | 첫 요소와 없는 요소 선택 | [문제 02](/exercises/js/문제/ch09_02.html) | [해설 02](/exercises/js/해설/ch09_02.html) |
| 03 | 선택 범위 좁히기 | [문제 03](/exercises/js/문제/ch09_03.html) | [해설 03](/exercises/js/해설/ch09_03.html) |
| 04 | 문구를 글자로 표시 | [문제 04](/exercises/js/문제/ch09_04.html) | [해설 04](/exercises/js/해설/ch09_04.html) |
| 05 | HTML 속성과 CSS 클래스 바꾸기 | [문제 05](/exercises/js/문제/ch09_05.html) | [해설 05](/exercises/js/해설/ch09_05.html) |
| 06 | 목록에 항목 붙이기 | [문제 06](/exercises/js/문제/ch09_06.html) | [해설 06](/exercises/js/해설/ch09_06.html) |
| 07 | 마감 항목 지우기 | [문제 07](/exercises/js/문제/ch09_07.html) | [해설 07](/exercises/js/해설/ch09_07.html) |
| 08 | 좌석 문구를 만드는 함수 | [문제 08](/exercises/js/문제/ch09_08.mjs) | [해설 08](/exercises/js/해설/ch09_08.mjs) |

### 실행 전에 준비된 문서 확인하기

직접 만든 HTML 파일이 빈 화면을 보인다면, 페이지를 만들고 바꾸는 단계를 따로 확인한다. 다음은 모듈이 제목을 고르기 전과 후의 값을 기록하는 가장 작은 예제다.

```html
<main id="guide">
  <h1 id="headline">열람실</h1>
  <p id="summary"></p>
</main>
```

```js dom
const guide = document.querySelector('#guide');
const headline = guide.querySelector('#headline');
const summary = guide.querySelector('#summary');

console.log(headline.textContent);
summary.textContent = headline.textContent + ' 안내를 확인하세요.';
console.log(summary.textContent);
console.log(guide.children.length);
```

```output
열람실
열람실 안내를 확인하세요.
2
```

먼저 스크립트 없이 HTML을 열어 제목 `열람실`이 보이는지 확인한다. 그다음 이 예제의 JavaScript를 `<script type="module">`과 `</script>` 사이에 넣고 HTML 아래에 붙인다. 새로고침했을 때 문단이 채워지고, 콘솔에 대입 전후에 읽은 값이 표시된다.

`type="module"` 스크립트는 `defer`를 붙인 스크립트처럼 문서를 끝까지 읽은 뒤 실행된다. 그래서 `<head>`에 두어도 본문의 요소를 찾을 수 있다. `type`도 `defer`도 없는 일반 스크립트를 `<head>`에 두면 아직 만들어지지 않은 요소를 찾다가 `null`을 받는다. 선택 결과가 `null`인데 철자가 맞다면 스크립트의 위치와 종류를 확인한다.

- 제목이 처음부터 보이지 않으면 열고 있는 파일과 HTML 내용을 확인한다.
- 제목은 보이지만 콘솔에 아무 출력이 없으면 브라우저 콘솔을 열고 파일의 스크립트 위치를 확인한다.
- 첫 출력에서 에러가 나면 `guide`와 `headline`을 순서대로 조회한다.
- 두 번째 출력까지 맞으면 요소 탭에서 `#summary`를 찾아 문단 내용이 있는지 살핀다. 문단 내용이 있는데 화면에서 보이지 않으면 똑같은 ID를 다른 요소에서도 쓰는지, CSS가 해당 영역을 숨기는지 확인한다.

### 응용 실습. 이용 가능 구역 수를 요약에 반영하기

실습을 마친 뒤 9-8에서 화면을 다시 만드는 예제를 복사한다. 안내판에는 모든 구역을 그대로 두고, 화면의 요약 문구에 이용 가능 구역 수만 표시한다.

1. 목록 바로 아래에 `<p id="summary"></p>`를 만든다.
2. `renderSeats`를 호출한 뒤 목록에서 `.open`인 항목을 다시 조회한다.
3. 조회 결과의 길이를 읽어 요약 문구를 `이용 가능 1곳`처럼 작성한다.
4. 데이터로 빈 배열을 주면 목록에서 모든 항목이 사라지고 요약이 `이용 가능 0곳`이 되는지 확인한다.
5. 빈 배열 다음에 1석과 2석인 구역 두 개를 넣으면 목록과 요약이 다시 채워지는지 확인한다.

| 관찰한 현상 | 먼저 대조할 값 |
|---|---|
| 같은 구역이 여러 줄로 남음 | 그리기 전에 목록을 비웠는지, 실제로 같은 목록을 비웠는지 |
| 꼭 한 줄만 나타남 | 반복할 때마다 새 `li`를 만드는지 |
| 목록은 맞고 요약만 틀림 | 클래스 표시 기준과 변경 뒤의 조회 개수 |
| 긴 문구에 태그가 화면에 쓰임 | 글자를 그대로 넣는 의도라면 `textContent`인지 |
| 빈 목록에서 예외가 생김 | 첫 일치 결과의 `null`과 복수 조회의 길이 0을 구분했는지 |

요약을 화면 그리기 함수에 넣을 수도 있고, 목록을 그린 뒤 따로 갱신할 수도 있다. 두 방식 모두 배열로 다시 그릴 때마다 요약이 새 결과를 읽어야 한다. 새 데이터 한 묶음을 추가할 때 이 두 단계가 어느 순서로 실행되는지 설명한다.

## 9-10. 다음 장으로

지금은 모듈이 실행되면 바로 안내판을 바꾼다. 10장에서는 버튼을 누르거나 폼을 제출했을 때 실행할 함수를 등록해, 안내판을 조작에 반응하게 만든다.

## 9-11. 공식 문서

- [WHATWG DOM의 노드](https://dom.spec.whatwg.org/#nodes)에서 문서 트리와 노드의 속성을 확인한다.
- [WHATWG DOM의 클래스 목록](https://dom.spec.whatwg.org/#interface-domtokenlist)에서 클래스 토큰을 읽고 바꾸는 메서드를 확인한다.
- [WHATWG HTML의 script 요소](https://html.spec.whatwg.org/multipage/scripting.html#the-script-element)에서 모듈 스크립트와 `defer`가 실행되는 시점을 확인한다.
- [MDN innerHTML](https://developer.mozilla.org/en-US/docs/Web/API/Element/innerHTML)의 보안 고려 사항에서 사용자 입력을 HTML로 넣을 때의 위험을 확인한다.
