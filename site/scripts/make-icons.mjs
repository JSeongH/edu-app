// 앱 아이콘(192·512·maskable 512)을 SVG 하나에서 만든다.  node scripts/make-icons.mjs
import sharp from 'sharp';
import { fileURLToPath } from 'node:url';
const out = new URL('../public/icons/', import.meta.url);
const svg = (pad) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<rect width="512" height="512" fill="#1d4faf"/>
<g transform="translate(${pad} ${pad}) scale(${(512 - 2 * pad) / 512})">
<path d="M128 72h256a16 16 0 0 1 16 16v336a16 16 0 0 1-16 16H128z" fill="#fff"/><path d="M128 72h36v368h-36a16 16 0 0 1-16-16V88a16 16 0 0 1 16-16z" fill="#ffe873"/><path d="M196 384h164" stroke="#b9c3d6" stroke-width="14" stroke-linecap="round"/><path d="M296 146c-48-10-84 22-82 70 2 44 36 68 76 64 42-4 64-36 58-76-6-36-38-58-78-48" fill="none" stroke="#d2342b" stroke-width="24" stroke-linecap="round"/>
</g></svg>`;
await sharp(Buffer.from(svg(24))).resize(192).png().toFile(fileURLToPath(new URL('icon-192.png', out)));
await sharp(Buffer.from(svg(24))).resize(512).png().toFile(fileURLToPath(new URL('icon-512.png', out)));
await sharp(Buffer.from(svg(80))).resize(512).png().toFile(fileURLToPath(new URL('icon-maskable-512.png', out)));
console.log('icons ok');
