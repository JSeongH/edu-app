// 작은 도서관의 대출 규칙. 규칙 설명은 README.md에 있다.
export const LOAN_DAYS = 14;
export const FEE_PER_DAY = 100;

const DAY_MS = 24 * 60 * 60 * 1000;

// 날짜는 모두 'YYYY-MM-DD' 문자열로 주고받는다.
function daysBetween(from, to) {
  return Math.round((Date.parse(to) - Date.parse(from)) / DAY_MS);
}

export function dueDate(borrowedOn) {
  const date = new Date(`${borrowedOn}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + LOAN_DAYS);
  return date.toISOString().slice(0, 10);
}

export function lateFee(dueOn, returnedOn) {
  const late = daysBetween(dueOn, returnedOn);
  return Math.max(0, late) * FEE_PER_DAY;
}

export function searchBooks(books, keyword) {
  const wanted = keyword.trim().toLowerCase();
  return books.filter((book) => book.title.toLowerCase().includes(wanted));
}

export function popularBooks(books, count) {
  return [...books].sort((a, b) => b.loans - a.loans).slice(0, count);
}
