// 원고 감시(sync --watch)와 Astro 개발 서버를 함께 띄운다.
import { spawn } from 'node:child_process';
const run = (args) => spawn(process.execPath, args, { stdio: 'inherit' });
const watcher = run(['scripts/sync-content.mjs', '--watch']);
const astro = run(['node_modules/astro/bin/astro.mjs', 'dev', ...process.argv.slice(2)]);
const stop = () => { watcher.kill(); astro.kill(); };
process.on('SIGINT', stop);
astro.on('exit', stop);
