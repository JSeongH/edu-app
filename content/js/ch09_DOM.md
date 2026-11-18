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

## 9-10. 다음 장으로

지금은 모듈이 실행되면 바로 안내판을 바꾼다. 10장에서는 버튼을 누르거나 폼을 제출했을 때 실행할 함수를 등록해, 안내판을 조작에 반응하게 만든다.

## 9-11. 공식 문서

- [WHATWG DOM의 노드](https://dom.spec.whatwg.org/#nodes)에서 문서 트리와 노드의 속성을 확인한다.
- [WHATWG DOM의 클래스 목록](https://dom.spec.whatwg.org/#interface-domtokenlist)에서 클래스 토큰을 읽고 바꾸는 메서드를 확인한다.
