// Astro security.csp는 is:inline 스크립트(Starlight 테마·사이드바 등)를 해시하지 않는다.
// 빌드가 끝나면 HTML마다 인라인 스크립트의 sha256을 계산해 그 페이지 CSP meta의 script-src에 더한다.
// 서비스 워커가 미리 저장할 HTML의 해시를 계산하기 전에 돌아야 하므로 AstroPWA보다 앞에 둔다.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

function htmlFiles(dir) {
	return fs.readdirSync(dir, { withFileTypes: true }).flatMap((d) => {
		const p = path.join(dir, d.name);
		return d.isDirectory() ? htmlFiles(p) : d.name.endsWith('.html') ? [p] : [];
	});
}

export default function cspInlineHashes() {
	return {
		name: 'csp-inline-hashes',
		hooks: {
			'astro:build:done': ({ dir, logger }) => {
				let pages = 0;
				for (const file of htmlFiles(fileURLToPath(dir))) {
					let html = fs.readFileSync(file, 'utf8');
					const meta = html.match(/(<meta http-equiv="content-security-policy" content=")([^"]*)(")/);
					if (!meta) continue;
					const hashes = new Set();
					for (const m of html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)) {
						hashes.add(`'sha256-${crypto.createHash('sha256').update(m[1]).digest('base64')}'`);
					}
					const policy = meta[2].replace(/script-src ([^;]*)/, (all, list) => {
						const have = new Set(list.split(/\s+/));
						const add = [...hashes].filter((h) => !have.has(h));
						return add.length ? `script-src ${list} ${add.join(' ')}` : all;
					});
					if (policy !== meta[2]) {
						html = html.replace(meta[0], meta[1] + policy + meta[3]);
						fs.writeFileSync(file, html);
						pages++;
					}
				}
				logger.info(`인라인 스크립트 해시를 CSP에 더한 페이지 ${pages}개`);
			},
		},
	};
}
