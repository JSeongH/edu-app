import { spawnSync } from 'node:child_process';
import { expect, test } from 'vitest';
import { queueFrames, stackFrames, thisResults } from '../../src/components/interactive/js-traces';

function nodeOutput(code: string) {
	const result = spawnSync(process.execPath, ['--input-type=module', '-'], { input: code, encoding: 'utf8', timeout: 5_000 });
	expect(result.stderr).toBe('');
	expect(result.status).toBe(0);
	return result.stdout.trim();
}

test('호출 모양과 정의 18개를 실제 ES 모듈의 this와 대조한다', () => {
	const actual = nodeOutput(`
		const dog = {};
		const definitions = [
			{ hello: function () { return this; } },
			{ hello() { return this; } },
			{ hello: () => this },
		];
		const matrix = definitions.map((cat) => {
			const calls = [
				() => cat.hello(),
				() => { const f = cat.hello; return f(); },
				() => cat.hello.call(dog),
				() => cat.hello.bind(dog)(),
				() => new cat.hello(),
				() => [1].map(cat.hello)[0],
			];
			return calls.map((call) => {
				try {
					const value = call();
					if (value === cat) return 'cat';
					if (value === dog) return 'dog';
					if (value === undefined) return 'undefined';
					return '새 객체';
				} catch (error) {
					return error.name;
				}
			});
		});
		console.log(JSON.stringify(matrix));
	`);
	expect(JSON.parse(actual)).toEqual(thisResults);
});

test('호출 스택의 최종 출력이 실제 호출 순서와 일치한다', () => {
	const actual = nodeOutput(`
		function pack() { console.log('포장'); }
		function order() { console.log('주문 시작'); pack(); console.log('주문 끝'); }
		order(); console.log('파일 끝');
	`);
	expect(actual.split(/\r?\n/)).toEqual(stackFrames.at(-1)?.output);
});

test.each([false, true])('마이크로태스크 추가 여부(%s)의 실행 순서를 대조한다', (nested) => {
	const actual = nodeOutput(`
		setTimeout(() => console.log('타이머'), 0);
		Promise.resolve().then(() => {
			console.log('첫 Promise');
			if (${nested}) Promise.resolve().then(() => console.log('다음 Promise'));
		});
		console.log('동기');
	`);
	expect(actual.split(/\r?\n/)).toEqual(queueFrames(nested).at(-1)?.output);
});
