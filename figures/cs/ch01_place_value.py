"""cs 1장 그림: 8비트 182의 자릿값과 4비트 묶음. 실행하면 같은 폴더의 ch01_place_value.svg를 다시 쓴다.

    python3.12 figures/cs/ch01_place_value.py
"""
from pathlib import Path

VALUE = 182
BITS = [(VALUE >> k) & 1 for k in range(7, -1, -1)]          # 왼쪽(7번)부터
PLACES = [2 ** k for k in range(7, -1, -1)]
TERMS = [p for b, p in zip(BITS, PLACES) if b]
assert sum(TERMS) == VALUE
NIBBLES = [VALUE >> 4, VALUE & 0xF]
HEX = "".join(format(n, "x") for n in NIBBLES)
assert int(HEX, 16) == VALUE

FONT = "system-ui, Malgun Gothic, sans-serif"
MONO = "ui-monospace, Menlo, Consolas, monospace"
X0, W = 64, 68                                            # 첫 칸 x, 칸 폭

bits_text = "".join(map(str, BITS))
terms_text = " + ".join(map(str, TERMS))
out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 400" role="img" aria-labelledby="title desc">
  <title id="title">8비트 {bits_text}의 자릿값과 16진수 묶음</title>
  <desc id="desc">8비트 {bits_text}의 각 칸 위에 자리 번호 7부터 0, 아래에 자릿값 128, 64, 32, 16, 8, 4, 2, 1이 적혀 있다. 비트가 1인 칸은 파란색이다. 1인 칸의 자릿값 {terms_text}를 더하면 {VALUE}다. 아래 묶음은 두 개다. 앞 4비트 {bits_text[:4]} = {NIBBLES[0]} → 16진수 {HEX[0]}. 뒤 4비트 {bits_text[4:]} = {NIBBLES[1]} → 16진수 {HEX[1]}. 두 자리를 이어 쓴 것이 {VALUE}의 16진수 표기(0x{HEX})다.</desc>
  <rect width="680" height="400" rx="16" fill="#f7fafc"/>
  <g font-family="{FONT}" fill="#1f2d3a">
    <text x="24" y="34" font-size="19" font-weight="700">자릿값을 더하면 {VALUE}, 4비트씩 묶으면 0x{HEX}</text>
    <text x="24" y="78" font-size="13" fill="#718096">자리 번호</text>
    <text x="24" y="122" font-size="13" fill="#718096">비트</text>
    <text x="24" y="168" font-size="13" fill="#718096">자릿값</text>''']
for i, (b, p) in enumerate(zip(BITS, PLACES)):
    x = X0 + 30 + i * W
    fill, stroke = ("#bee3f8", "#2b6cb0") if b else ("#ffffff", "#718096")
    out.append(f'''    <text x="{x + W / 2 - 4:.0f}" y="78" font-size="13" text-anchor="middle" fill="#718096">{7 - i}</text>
    <rect x="{x}" y="90" width="{W - 8}" height="46" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="2"/>
    <text x="{x + W / 2 - 4:.0f}" y="121" font-size="22" text-anchor="middle" font-family="{MONO}" font-weight="700">{b}</text>
    <text x="{x + W / 2 - 4:.0f}" y="168" font-size="14" text-anchor="middle" font-family="{MONO}"{' font-weight="700"' if b else ' fill="#718096"'}>{p}</text>''')
out.append(f'''    <text x="94" y="206" font-size="15">1인 칸의 자릿값을 더한다:</text>
    <text x="94" y="232" font-size="16" font-family="{MONO}" font-weight="700">{terms_text} = {VALUE}</text>''')
for j in range(2):
    x = X0 + 30 + j * 4 * W
    wid = 4 * W - 8
    cx = x + wid / 2
    out.append(f'''    <path d="M{x} 256 v10 h{wid} v-10" fill="none" stroke="#2f855a" stroke-width="2"/>
    <rect x="{x + 20}" y="282" width="{wid - 40}" height="44" rx="8" fill="#c6f6d5" stroke="#2f855a" stroke-width="2"/>
    <text x="{cx:.0f}" y="310" font-size="15" text-anchor="middle" font-family="{MONO}">{bits_text[4 * j:4 * j + 4]} = {NIBBLES[j]} → {HEX[j]}</text>''')
out.append(f'''    <text x="94" y="362" font-size="15">16진수 한 자리 = 4비트(니블). 그래서 {VALUE} = <tspan font-family="{MONO}" font-weight="700">0x{HEX}</tspan></text>
  </g>
</svg>
''')
Path(__file__).with_suffix(".svg").write_text("\n".join(out), encoding="utf-8")
