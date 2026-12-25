import assert from 'node:assert/strict';
import { test } from 'node:test';
import { dueDate, lateFee, popularBooks, searchBooks } from '../src/library.js';

const books = () => [
  { title: 'Node.js 입문', loans: 3 },
  { title: '파이썬 첫걸음', loans: 9 },
  { title: 'Git 연습', loans: 5 },
];

test('반납 예정일은 빌린 날에서 14일 뒤다', () => {
  assert.equal(dueDate('2026-01-25'), '2026-02-08');
});

test('일찍 반납하면 연체료가 없다', () => {
  assert.equal(lateFee('2026-02-08', '2026-02-05'), 0);
});

test('예정일 당일에 반납하면 연체료가 없다', () => {
  assert.equal(lateFee('2026-02-08', '2026-02-08'), 0);
});

test('하루 늦으면 연체료는 100원이다', () => {
  assert.equal(lateFee('2026-02-08', '2026-02-09'), 100);
});

test('제목에 들어 있는 낱말로 찾는다', () => {
  assert.deepEqual(searchBooks(books(), '파이썬').map((b) => b.title), ['파이썬 첫걸음']);
});

test('찾을 때 대소문자와 앞뒤 공백을 무시한다', () => {
  assert.deepEqual(searchBooks(books(), ' node ').map((b) => b.title), ['Node.js 입문']);
});

test('많이 빌린 책부터 정한 수만큼 보여 준다', () => {
  assert.deepEqual(popularBooks(books(), 2).map((b) => b.title), ['파이썬 첫걸음', 'Git 연습']);
});

test('인기 책을 골라도 원래 목록의 순서는 그대로다', () => {
  const list = books();
  popularBooks(list, 2);
  assert.deepEqual(list, books());
});
