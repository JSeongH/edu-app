// 잔액을 숨긴 지갑을 만들고, 잔액이 부족하면 false를 반환한다.

// === 문제 ===
function makeWallet(start) {
  /* TODO */ return { deposit() {}, withdraw() {}, get() { return start; } };
}
// === 해설 ===
function makeWallet(start) {
  let balance = start;
  return {
    deposit(amount) { balance += amount; },
    withdraw(amount) {
      if (amount > balance) return false;
      balance -= amount;
      return true;
    },
    get() { return balance; },
  };
}
// === 끝 ===

const wallet = makeWallet(5);
wallet.deposit(4);
await check('잔액과 공개 범위', [wallet.withdraw(12), wallet.withdraw(2), wallet.get(), 'balance' in wallet],
  [false, true, 7, false]);
