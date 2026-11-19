// 콜백 목록을 숨기고 등록·전송·개수를 제공한다. logger.write는 객체를 유지하도록 등록한다.

// === 문제 ===
function createNotifier() {
  /* TODO */ return { on() {}, emit() {}, count() { return 0; } };
}
function attach(notifier, logger) { notifier.on(/* TODO */ logger.write); }
// === 해설 ===
function createNotifier() {
  const listeners = [];
  return {
    on(fn) { listeners.push(fn); },
    emit(message) { for (const fn of listeners) fn(message); },
    count() { return listeners.length; },
  };
}
function attach(notifier, logger) { notifier.on(logger.write.bind(logger)); }
// === 끝 ===

await check('구독, 전송, 내부 목록', () => {
  const notifier = createNotifier();
  const logger = { lines: [], write(message) { this.lines.push(message); } };
  attach(notifier, logger);
  notifier.emit('첫째');
  notifier.emit('둘째');
  return [logger.lines, notifier.count(), 'listeners' in notifier];
}, [['첫째', '둘째'], 1, false]);
