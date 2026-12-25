// "Claude 잘 쓰기" 연습 프로젝트를 내려받을 zip으로 묶고, 시험 결과가 정해 둔 상태인지 검사한다.
//   node tools/build_claude_practice.mjs           exercises/claude/practice/{start,fixed} → site/public/exercises/claude/library-*.zip
//   node tools/build_claude_practice.mjs --check   쓰지 않고 시험 결과와 zip이 원본과 같은지만 본다
// zip은 압축 없이 고정 시각으로 만들어 같은 원본이면 늘 같은 파일이 된다.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { crc32 } from 'node:zlib';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SRC = path.join(ROOT, 'exercises/claude/practice');
const OUT = path.join(ROOT, 'site/public/exercises/claude');
const FILES = ['README.md', 'package.json', 'src/library.js', 'test/library.test.js'];
const EXPECT = {
	start: {
		total: 7,
		fail: ['예정일 당일에 반납하면 연체료가 없다', '하루 늦으면 연체료는 100원이다', '찾을 때 대소문자와 앞뒤 공백을 무시한다'],
	},
	fixed: { total: 8, fail: [] },
};
const problems = [];
const read = (kind, f) => Buffer.from(fs.readFileSync(path.join(SRC, kind, f), 'utf8').replace(/\r\n/g, '\n'));

function zip(entries) {
	const parts = [];
	const central = [];
	let offset = 0;
	for (const [name, data] of entries) {
		const n = Buffer.from(name);
		const h = Buffer.alloc(26); // 버전부터 extra 길이까지(로컬·중앙 머리글이 같이 쓴다)
		h.writeUInt16LE(20, 0);
		h.writeUInt16LE(0x0800, 2); // 이름은 UTF-8
		h.writeUInt16LE(0x5c21, 8); // 2026-01-01
		h.writeUInt32LE(crc32(data), 10);
		h.writeUInt32LE(data.length, 14);
		h.writeUInt32LE(data.length, 18);
		h.writeUInt16LE(n.length, 22);
		const local = Buffer.concat([Buffer.from('PK\x03\x04', 'latin1'), h, n, data]);
		const tail = Buffer.alloc(14);
		tail.writeUInt32LE(offset, 10);
		central.push(Buffer.concat([Buffer.from('PK\x01\x02\x14\x00', 'latin1'), h, tail, n]));
		parts.push(local);
		offset += local.length;
	}
	const dir = Buffer.concat(central);
	const end = Buffer.alloc(22);
	end.write('PK\x05\x06', 0, 'latin1');
	end.writeUInt16LE(entries.length, 8);
	end.writeUInt16LE(entries.length, 10);
	end.writeUInt32LE(dir.length, 12);
	end.writeUInt32LE(offset, 16);
	return Buffer.concat([...parts, dir, end]);
}

const env = { ...process.env };
delete env.NODE_TEST_CONTEXT;
delete env.NODE_OPTIONS;
for (const [kind, want] of Object.entries(EXPECT)) {
	const r = spawnSync(process.execPath, ['--test', '--test-reporter=tap'], { cwd: path.join(SRC, kind), env, encoding: 'utf8' });
	const lines = [...r.stdout.matchAll(/^ *(not )?ok \d+ - (.+)$/gm)].filter((m) => !/library\.test\.js$/.test(m[2]));
	const failed = lines.filter((m) => m[1]).map((m) => m[2].trim());
	if (lines.length !== want.total) problems.push(`${kind}: 시험 ${lines.length}개 ≠ ${want.total}개`);
	if (JSON.stringify(failed) !== JSON.stringify(want.fail)) problems.push(`${kind}: 실패한 시험이 정해 둔 목록과 다르다: ${failed.join(' / ') || '없음'}`);
	const readme = read(kind, 'README.md').toString();
	for (const name of want.fail) if (!readme.includes(`- ${name}\n`)) problems.push(`${kind}: README에 실패할 시험이 없다: ${name}`);
	if (!readme.includes(`시험 ${want.total}개`)) problems.push(`${kind}: README의 시험 수가 다르다`);
	console.log(`[${kind}] 시험 ${lines.length}개, 실패 ${failed.length}개(예상 ${want.fail.length}개)`);

	const file = path.join(OUT, `library-${kind}.zip`);
	const data = zip(FILES.map((f) => [`library-practice/${f}`, read(kind, f)]));
	if (process.argv.includes('--check')) {
		if (!fs.existsSync(file) || !fs.readFileSync(file).equals(data)) problems.push(`${kind}: zip이 원본과 다르다. node tools/build_claude_practice.mjs로 다시 만든다`);
	} else {
		fs.mkdirSync(OUT, { recursive: true });
		fs.writeFileSync(file, data);
	}
}
if (problems.length) {
	console.log(problems.join('\n'));
	process.exit(1);
}
console.log('통과');
