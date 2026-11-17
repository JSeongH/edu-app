// 공유 미리보기 이미지(og:image, 1200×630)를 SVG 하나에서 만든다(SEO-04).  node scripts/make-og.mjs
// 한글은 이 PC의 맑은 고딕으로 그린다. 결과 PNG를 저장소에 넣는다(아이콘과 같은 방식).
import sharp from 'sharp';
import { fileURLToPath } from 'node:url';
const font = "Malgun Gothic, 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif";
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
<rect width="1200" height="630" fill="#1b1f3b"/>
<g transform="translate(90 175) scale(0.55)">
<path d="M96 120h150c22 0 34 12 34 34v250c0-20-14-30-34-30H96z" fill="#f4f1e8"/>
<path d="M416 120H266c-22 0-34 12-34 34v250c0-20 14-30 34-30h150z" fill="#d9d4c3"/>
<text x="256" y="300" font-family="Segoe UI, Arial, sans-serif" font-size="120" font-weight="700" text-anchor="middle" fill="#1b1f3b">AI</text>
</g>
<text x="400" y="290" font-family="${font}" font-size="96" font-weight="700" fill="#f4f1e8">복습 노트</text>
<text x="404" y="370" font-family="${font}" font-size="40" fill="#d9d4c3">AI 기초 · 원고 · 퀴즈 · 간격 반복</text>
<text x="404" y="520" font-family="Segoe UI, Arial, sans-serif" font-size="30" fill="#9aa0c3">edu-app.pages.dev</text>
</svg>`;
await sharp(Buffer.from(svg)).png().toFile(fileURLToPath(new URL('../public/og.png', import.meta.url)));
console.log('og ok');
