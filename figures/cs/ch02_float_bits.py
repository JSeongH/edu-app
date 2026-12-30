"""cs 2장 그림: IEEE 754 binary64의 비트 배치와 세 수의 칸 값. 실행하면 ch02_float_bits.svg를 다시 쓴다.

    python3.12 figures/cs/ch02_float_bits.py
"""
import struct
from pathlib import Path

FONT = "system-ui, Malgun Gothic, sans-serif"
MONO = "ui-monospace, Menlo, Consolas, monospace"
BIAS = 1023


def fields(x):
    (u,) = struct.unpack(">Q", struct.pack(">d", x))
    return u >> 63, (u >> 52) & 0x7FF, u & ((1 << 52) - 1)


EXAMPLES = [1.0, -6.5, 0.1]
rows = []
for x in EXAMPLES:
    s, e, f = fields(x)
    assert (-1) ** s * (1 + f / 2 ** 52) * 2.0 ** (e - BIAS) == x
    rows.append((x, s, e, e - BIAS, f"{f:052b}"[:12]))

out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 360" role="img" aria-labelledby="title desc">
  <title id="title">배정밀도 실수의 64비트 배치</title>
  <desc id="desc">64비트가 왼쪽부터 부호 1비트, 지수 11비트, 가수 52비트로 나뉜다. 지수 칸에는 실제 지수에 1023을 더한 값이 들어간다. 아래 표는 세 수의 칸 값이다. {rows[0][0]}은 부호 {rows[0][1]}, 지수 칸 {rows[0][2]}, 실제 지수 {rows[0][3]}이다. {rows[1][0]}은 부호 {rows[1][1]}, 지수 칸 {rows[1][2]}, 실제 지수 {rows[1][3]}이다. {rows[2][0]}은 부호 {rows[2][1]}, 지수 칸 {rows[2][2]}, 실제 지수 {rows[2][3]}이다. 가수 열은 52비트 중 앞 12비트를 보인다. 맨 아래 식은 값 = (-1)의 부호 제곱 × (1 + 가수/2^52) × 2^(지수 칸 − 1023)이다.</desc>
  <rect width="680" height="360" rx="16" fill="#f7fafc"/>
  <g font-family="{FONT}" fill="#1f2d3a">
    <text x="24" y="34" font-size="19" font-weight="700">binary64: 부호 1 + 지수 11 + 가수 52 = 64비트</text>
    <rect x="24" y="56" width="70" height="44" rx="6" fill="#fed7d7" stroke="#c53030" stroke-width="2"/>
    <text x="59" y="83" font-size="14" text-anchor="middle" font-weight="700">부호</text>
    <rect x="98" y="56" width="190" height="44" rx="6" fill="#bee3f8" stroke="#2b6cb0" stroke-width="2"/>
    <text x="193" y="83" font-size="14" text-anchor="middle" font-weight="700">지수 칸 (바이어스 1023)</text>
    <rect x="292" y="56" width="364" height="44" rx="6" fill="#c6f6d5" stroke="#2f855a" stroke-width="2"/>
    <text x="474" y="83" font-size="14" text-anchor="middle" font-weight="700">가수의 소수 부분</text>
    <text x="59" y="118" font-size="12" text-anchor="middle" fill="#718096">1비트 (63번)</text>
    <text x="193" y="118" font-size="12" text-anchor="middle" fill="#718096">11비트 (62~52번)</text>
    <text x="474" y="118" font-size="12" text-anchor="middle" fill="#718096">52비트 (51~0번)</text>

    <text x="24" y="156" font-size="13" font-weight="700">값</text>
    <text x="110" y="156" font-size="13" font-weight="700">부호</text>
    <text x="150" y="156" font-size="13" font-weight="700">지수 칸</text>
    <text x="322" y="156" font-size="13" font-weight="700">실제 지수</text>
    <text x="400" y="156" font-size="13" font-weight="700">가수 앞 12비트</text>
    <path d="M24 166 H656" fill="none" stroke="#718096" stroke-width="1"/>''']
for i, (x, s, e, real, frac) in enumerate(rows):
    y = 192 + i * 32
    out.append(f'''    <g font-family="{MONO}" font-size="14">
      <text x="24" y="{y}">{x}</text>
      <text x="122" y="{y}" text-anchor="middle">{s}</text>
      <text x="150" y="{y}">{e:011b} = {e}</text>
      <text x="352" y="{y}" text-anchor="middle">{real}</text>
      <text x="400" y="{y}">{frac}…</text>
    </g>''')
out.append(f'''    <rect x="24" y="288" width="632" height="48" rx="8" fill="#ffffff" stroke="#1f2d3a" stroke-width="1.5"/>
    <text x="340" y="318" font-size="15" text-anchor="middle" font-family="{MONO}">값 = (-1)^부호 × (1 + 가수/2^52) × 2^(지수 칸 − 1023)</text>
  </g>
</svg>
''')
Path(__file__).with_suffix(".svg").write_text("\n".join(out), encoding="utf-8")
