// 공유 미리보기 이미지(og:image, 1200×630)를 SVG 하나에서 만든다(SEO-04).  node scripts/make-og.mjs
// 한글은 이 PC의 맑은 고딕으로 그린다. 결과 PNG를 저장소에 넣는다(아이콘과 같은 방식).
import sharp from 'sharp';
import { fileURLToPath } from 'node:url';
const font = "Malgun Gothic, 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif";
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
<rect width="1200" height="630" fill="#1d4faf"/>
<g transform="translate(90 175) scale(0.55)">
<path d="M128 72h256a16 16 0 0 1 16 16v336a16 16 0 0 1-16 16H128z" fill="#fff"/><path d="M128 72h36v368h-36a16 16 0 0 1-16-16V88a16 16 0 0 1 16-16z" fill="#ffe873"/><path d="M196 384h164" stroke="#b9c3d6" stroke-width="14" stroke-linecap="round"/><path d="M296 146c-48-10-84 22-82 70 2 44 36 68 76 64 42-4 64-36 58-76-6-36-38-58-78-48" fill="none" stroke="#d2342b" stroke-width="24" stroke-linecap="round"/>
</g>
<text x="400" y="290" font-family="${font}" font-size="96" font-weight="700" fill="#ffffff">복습 노트</text>
<text x="404" y="370" font-family="${font}" font-size="40" fill="#dde8fb">읽고, 풀고, 잊을 때쯤 다시 푼다</text>
<text x="404" y="520" font-family="Segoe UI, Arial, sans-serif" font-size="30" fill="#b9cdf3">edu-app.pages.dev</text>
</svg>`;
await sharp(Buffer.from(svg)).png().toFile(fileURLToPath(new URL('../public/og.png', import.meta.url)));
console.log('og ok');
