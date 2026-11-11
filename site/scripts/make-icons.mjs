// 앱 아이콘(192·512·maskable 512)을 SVG 하나에서 만든다.  node scripts/make-icons.mjs
import sharp from 'sharp';
import { fileURLToPath } from 'node:url';
const out = new URL('../public/icons/', import.meta.url);
const svg = (pad) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<rect width="512" height="512" fill="#1b1f3b"/>
<g transform="translate(${pad} ${pad}) scale(${(512 - 2 * pad) / 512})">
<path d="M96 120h150c22 0 34 12 34 34v250c0-20-14-30-34-30H96z" fill="#f4f1e8"/>
<path d="M416 120H266c-22 0-34 12-34 34v250c0-20 14-30 34-30h150z" fill="#d9d4c3"/>
<text x="256" y="300" font-family="Segoe UI, Arial, sans-serif" font-size="120" font-weight="700" text-anchor="middle" fill="#1b1f3b">AI</text>
</g></svg>`;
await sharp(Buffer.from(svg(24))).resize(192).png().toFile(fileURLToPath(new URL('icon-192.png', out)));
await sharp(Buffer.from(svg(24))).resize(512).png().toFile(fileURLToPath(new URL('icon-512.png', out)));
await sharp(Buffer.from(svg(80))).resize(512).png().toFile(fileURLToPath(new URL('icon-maskable-512.png', out)));
console.log('icons ok');
