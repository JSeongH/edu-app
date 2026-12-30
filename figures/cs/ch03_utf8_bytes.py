"""cs 3장 그림: 글자 '한'(U+D55C)을 UTF-8 3바이트로 바꾸는 과정. 실행하면 ch03_utf8_bytes.svg를 다시 쓴다.

    python3.12 figures/cs/ch03_utf8_bytes.py
"""
from pathlib import Path

CH = "한"
CP = ord(CH)
assert 0x800 <= CP <= 0xFFFF                       # 3바이트 범위
BITS = f"{CP:016b}"
GROUPS = [BITS[:4], BITS[4:10], BITS[10:]]          # 4, 6, 6비트
PREFIX = ["1110", "10", "10"]
BYTES = [int(p + g, 2) for p, g in zip(PREFIX, GROUPS)]
assert bytes(BYTES) == CH.encode("utf-8")
HEXES = [f"{b:02X}" for b in BYTES]

FONT = "system-ui, Malgun Gothic, sans-serif"
MONO = "ui-monospace, Menlo, Consolas, monospace"
FILLS = [("#bee3f8", "#2b6cb0"), ("#c6f6d5", "#2f855a"), ("#fefcbf", "#1f2d3a")]

out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 380" role="img" aria-labelledby="title desc">
  <title id="title">글자 {CH}의 UTF-8 인코딩</title>
  <desc id="desc">글자 {CH}의 코드 포인트는 U+{CP:04X}이고 16비트로 {' '.join(BITS[i:i + 4] for i in range(0, 16, 4))}이다. 이 비트를 앞에서부터 {GROUPS[0]}, {GROUPS[1]}, {GROUPS[2]}의 4, 6, 6비트로 나눈다. 첫 바이트 틀 1110 뒤에 {GROUPS[0]}을 넣어 {PREFIX[0]}{GROUPS[0]}, 곧 {HEXES[0]}가 된다. 둘째와 셋째 바이트는 틀 10 뒤에 6비트씩 넣어 {PREFIX[1]}{GROUPS[1]}({HEXES[1]})과 {PREFIX[2]}{GROUPS[2]}({HEXES[2]})가 된다. 결과는 {' '.join(HEXES)}의 3바이트다.</desc>
  <rect width="680" height="380" rx="16" fill="#f7fafc"/>
  <g font-family="{FONT}" fill="#1f2d3a">
    <text x="24" y="34" font-size="19" font-weight="700">"{CH}" = U+{CP:04X} → UTF-8 {' '.join(HEXES)}</text>
    <text x="24" y="70" font-size="14">코드 포인트 16비트를 4, 6, 6비트로 나눈다</text>''']
CW, X0, Y0 = 34, 68, 84
colors = [0] * 4 + [1] * 6 + [2] * 6
for i, b in enumerate(BITS):
    fill, stroke = FILLS[colors[i]]
    x = X0 + i * CW
    out.append(f'''    <rect x="{x}" y="{Y0}" width="{CW - 4}" height="40" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>
    <text x="{x + (CW - 4) / 2:.0f}" y="{Y0 + 27}" font-size="18" text-anchor="middle" font-family="{MONO}" font-weight="700">{b}</text>''')
for j, (a, n) in enumerate(((0, 4), (4, 6), (10, 6))):
    x1, x2 = X0 + a * CW, X0 + (a + n) * CW - 4
    out.append(f'''    <path d="M{x1} {Y0 + 50} v8 H{x2} v-8" fill="none" stroke="{FILLS[j][1]}" stroke-width="2"/>
    <text x="{(x1 + x2) / 2:.0f}" y="{Y0 + 76}" font-size="13" text-anchor="middle">{n}비트</text>''')
out.append(f'''    <text x="24" y="206" font-size="14">바이트 틀에 넣는다 (회색 = 정해진 틀, 색 = 코드 포인트 비트)</text>''')
BW, BY = 24, 222
x = 36
for k in range(3):
    start = x
    bits = PREFIX[k] + GROUPS[k]
    for i, b in enumerate(bits):
        if i < len(PREFIX[k]):
            fill, stroke = "#e2e8f0", "#718096"
        else:
            fill, stroke = FILLS[k]
        out.append(f'''    <rect x="{x}" y="{BY}" width="{BW - 3}" height="36" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>
    <text x="{x + (BW - 3) / 2:.1f}" y="{BY + 24}" font-size="15" text-anchor="middle" font-family="{MONO}">{b}</text>''')
        x += BW
    end = x - 3
    out.append(f'''    <text x="{(start + end) / 2:.0f}" y="{BY + 70}" font-size="20" text-anchor="middle" font-family="{MONO}" font-weight="700">{HEXES[k]}</text>
    <text x="{(start + end) / 2:.0f}" y="{BY + 94}" font-size="12" text-anchor="middle" fill="#718096">{k + 1}번째 바이트</text>''')
    x += 20
out.append(f'''    <text x="24" y="358" font-size="13" fill="#718096">첫 바이트 앞의 1이 셋이므로 3바이트 글자다. 이어지는 바이트는 모두 10으로 시작한다.</text>
  </g>
</svg>
''')
Path(__file__).with_suffix(".svg").write_text("\n".join(out), encoding="utf-8")
