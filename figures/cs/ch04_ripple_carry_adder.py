"""cs 4장 그림: 4비트 리플 캐리 가산기로 11 + 6을 더하는 예. 실행하면 ch04_ripple_carry_adder.svg를 다시 쓴다.

    python3.12 figures/cs/ch04_ripple_carry_adder.py
"""
from pathlib import Path

A, B, WIDTH = 11, 6, 4


def full_adder(a, b, c):
    s1 = a ^ b
    return s1 ^ c, (a & b) | (s1 & c)


a_bits = [(A >> i) & 1 for i in range(WIDTH)]
b_bits = [(B >> i) & 1 for i in range(WIDTH)]
cin, s_bits, carries = 0, [], []
for a, b in zip(a_bits, b_bits):
    s, cin = full_adder(a, b, cin)
    s_bits.append(s)
    carries.append(cin)
total = sum(s << i for i, s in enumerate(s_bits)) + (cin << WIDTH)
assert total == A + B

FONT = "system-ui, Malgun Gothic, sans-serif"
MONO = "ui-monospace, Menlo, Consolas, monospace"
BOX_W, BOX_H, GAP, Y = 104, 70, 46, 150
X_RIGHT = 630                                   # 0번 칸의 오른쪽 끝


def box_x(i):                                   # i번 비트 칸의 왼쪽 x(0번이 오른쪽)
    return X_RIGHT - BOX_W - i * (BOX_W + GAP)


s_text = "".join(map(str, s_bits[::-1]))
c_text = ", ".join(map(str, carries))
out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 380" role="img" aria-labelledby="title desc">
  <title id="title">4비트 리플 캐리 가산기: {A} + {B}</title>
  <desc id="desc">전가산기 FA 네 개가 오른쪽 0번 비트부터 왼쪽 3번 비트까지 한 줄로 이어져 있다. 위에서 a = {A:04b}, b = {B:04b}의 비트가 칸마다 들어오고, 0번 칸의 오른쪽에서 자리올림 입력 0이 들어온다. 0번부터 3번 칸이 내보내는 자리올림은 차례로 {c_text}이고 각각 왼쪽 칸으로 넘어간다. 아래로 나오는 합 비트는 높은 자리부터 {s_text}이고, 3번 칸의 자리올림 {carries[-1]}이 맨 왼쪽으로 나온다. 결과는 {carries[-1]}×16 + {int(s_text, 2)} = {total}이다.</desc>
  <rect width="680" height="380" rx="16" fill="#f7fafc"/>
  <g font-family="{FONT}" fill="#1f2d3a">
    <text x="24" y="34" font-size="19" font-weight="700">자리올림이 오른쪽에서 왼쪽으로 번져 간다: {A} + {B} = {total}</text>
    <text x="24" y="62" font-size="13" fill="#718096">a = {A:04b}, b = {B:04b} (오른쪽이 0번 비트)</text>''']
for i in range(WIDTH):
    x = box_x(i)
    cx = x + BOX_W / 2
    out.append(f'''    <text x="{cx - 22:.0f}" y="98" font-size="13" text-anchor="middle">a{i}={a_bits[i]}</text>
    <text x="{cx + 22:.0f}" y="98" font-size="13" text-anchor="middle">b{i}={b_bits[i]}</text>
    <path d="M{cx - 22:.0f} 106 V{Y - 8}" fill="none" stroke="#1f2d3a" stroke-width="1.5"/>
    <path d="M{cx - 22:.0f} {Y} l-5 -9 h10 z" fill="#1f2d3a"/>
    <path d="M{cx + 22:.0f} 106 V{Y - 8}" fill="none" stroke="#1f2d3a" stroke-width="1.5"/>
    <path d="M{cx + 22:.0f} {Y} l-5 -9 h10 z" fill="#1f2d3a"/>
    <rect x="{x}" y="{Y}" width="{BOX_W}" height="{BOX_H}" rx="10" fill="#bee3f8" stroke="#2b6cb0" stroke-width="2"/>
    <text x="{cx:.0f}" y="{Y + 32}" font-size="16" text-anchor="middle" font-weight="700">FA {i}번</text>
    <text x="{cx:.0f}" y="{Y + 54}" font-size="12" text-anchor="middle" fill="#718096">전가산기</text>
    <path d="M{cx:.0f} {Y + BOX_H} V{Y + BOX_H + 34}" fill="none" stroke="#2f855a" stroke-width="2"/>
    <path d="M{cx:.0f} {Y + BOX_H + 42} l-5 -9 h10 z" fill="#2f855a"/>
    <rect x="{cx - 34:.0f}" y="{Y + BOX_H + 46}" width="68" height="34" rx="6" fill="#c6f6d5" stroke="#2f855a" stroke-width="1.5"/>
    <text x="{cx:.0f}" y="{Y + BOX_H + 68}" font-size="15" text-anchor="middle" font-family="{MONO}" font-weight="700">s{i}={s_bits[i]}</text>''')
    # 자리올림 화살표: i번 칸의 왼쪽으로
    x_from, x_to = x, x - GAP
    color = "#c53030" if carries[i] else "#718096"
    out.append(f'''    <path d="M{x_from} {Y + BOX_H / 2:.0f} H{x_to + 8}" fill="none" stroke="{color}" stroke-width="2.5"/>
    <path d="M{x_to} {Y + BOX_H / 2:.0f} l9 -5 v10 z" fill="{color}"/>
    <text x="{(x_from + x_to) / 2:.0f}" y="{Y + BOX_H / 2 - 8:.0f}" font-size="13" text-anchor="middle" font-family="{MONO}" fill="{color}" font-weight="700">c={carries[i]}</text>''')
out.append(f'''    <path d="M{X_RIGHT + 40} {Y + BOX_H / 2:.0f} H{X_RIGHT + 8}" fill="none" stroke="#718096" stroke-width="2.5"/>
    <path d="M{X_RIGHT} {Y + BOX_H / 2:.0f} l9 -5 v10 z" fill="#718096"/>
    <text x="{X_RIGHT + 22}" y="{Y + BOX_H / 2 - 8:.0f}" font-size="13" text-anchor="middle" font-family="{MONO}" fill="#718096">0</text>
    <text x="24" y="356" font-size="15">합 비트(높은 자리부터) <tspan font-family="{MONO}" font-weight="700">{s_text}</tspan>, 마지막 자리올림 <tspan font-family="{MONO}" font-weight="700">{carries[-1]}</tspan> → {carries[-1]}×16 + {int(s_text, 2)} = {total}</text>
  </g>
</svg>
''')
Path(__file__).with_suffix(".svg").write_text("\n".join(out), encoding="utf-8")
