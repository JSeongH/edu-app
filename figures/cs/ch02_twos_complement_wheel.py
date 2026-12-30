"""cs 2장 그림: 4비트 패턴 16개의 부호 없는 값과 2의 보수 값. 실행하면 ch02_twos_complement_wheel.svg를 다시 쓴다.

    python3.12 figures/cs/ch02_twos_complement_wheel.py
"""
import math
from pathlib import Path

N = 4
SIZE = 1 << N
CX, CY = 340, 280
R_PAT, R_IN, R_OUT = 150, 104, 196
FONT = "system-ui, Malgun Gothic, sans-serif"
MONO = "ui-monospace, Menlo, Consolas, monospace"


def signed(u):
    return u - SIZE if u >> (N - 1) else u


def at(r, k):
    """패턴 k의 위치. 1111과 0000 사이 경계가 맨 아래, 시계 방향으로 1씩 커진다."""
    theta = math.radians(180 + (k + 0.5) * 360 / SIZE)
    return CX + r * math.sin(theta), CY - r * math.cos(theta)


rows = [(k, f"{k:0{N}b}", k, signed(k)) for k in range(SIZE)]
assert [r[3] for r in rows] == list(range(0, 8)) + list(range(-8, 0))

out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 530" role="img" aria-labelledby="title desc">
  <title id="title">4비트 패턴의 부호 없는 값과 2의 보수 값</title>
  <desc id="desc">4비트 패턴 16개가 원 위에 시계 방향으로 놓여 있고 1을 더하면 한 칸 시계 방향으로 간다. 맨 아래 경계의 왼쪽에서 0000부터 시작해 원의 왼쪽 반을 타고 올라가, 0111이 맨 위 경계 바로 왼쪽에 온다. 1000은 맨 위 경계 바로 오른쪽에서 시작해 오른쪽 반을 타고 내려온다. 안쪽 숫자는 부호 없는 값 0부터 15, 바깥 숫자는 2의 보수 값으로 0000부터 0111까지 0부터 7, 1000부터 1111까지 -8부터 -1이다. 맨 아래 경계에서 1111 다음이 0000이라 부호 없는 값이 15에서 0으로 돌아가고 자리올림이 생긴다. 맨 위 경계에서 0111 다음이 1000이라 부호 있는 값이 7에서 -8로 뒤집히는 오버플로가 생긴다.</desc>
  <rect width="680" height="530" rx="16" fill="#f7fafc"/>
  <g font-family="{FONT}" fill="#1f2d3a">
    <text x="24" y="32" font-size="19" font-weight="700">4비트 16칸: 같은 패턴, 두 가지 읽기</text>
    <rect x="24" y="48" width="14" height="14" rx="3" fill="#bee3f8" stroke="#2b6cb0"/>
    <text x="46" y="60" font-size="13">안쪽: 부호 없는 값</text>
    <rect x="24" y="70" width="14" height="14" rx="3" fill="#fefcbf" stroke="#1f2d3a"/>
    <text x="46" y="82" font-size="13">바깥: 2의 보수 값</text>
    <circle cx="{CX}" cy="{CY}" r="{R_PAT}" fill="none" stroke="#e2e8f0" stroke-width="30"/>
    <text x="{CX}" y="{CY - 6}" font-size="14" text-anchor="middle">1을 더하면</text>
    <text x="{CX}" y="{CY + 14}" font-size="14" text-anchor="middle">시계 방향 한 칸</text>''']
for k, pat, u, s in rows:
    px, py = at(R_PAT, k)
    ix, iy = at(R_IN, k)
    ox, oy = at(R_OUT, k)
    neg = s < 0
    out.append(f'''    <text x="{px:.1f}" y="{py + 5:.1f}" font-size="14" text-anchor="middle" font-family="{MONO}" font-weight="700">{pat}</text>
    <text x="{ix:.1f}" y="{iy + 5:.1f}" font-size="14" text-anchor="middle" fill="#2b6cb0">{u}</text>
    <text x="{ox:.1f}" y="{oy + 5:.1f}" font-size="15" text-anchor="middle" font-weight="700"{' fill="#c53030"' if neg else ''}>{s}</text>''')
# 경계 표시: 위(0111→1000), 아래(1111→0000)
for y0, y1, label, ly in ((CY - R_OUT - 14, CY - R_IN + 22, "0111 → 1000: 부호 있는 값 7 → -8 (오버플로)", CY - R_OUT - 22),
                          (CY + R_IN - 22, CY + R_OUT + 14, "1111 → 0000: 부호 없는 값 15 → 0 (자리올림)", CY + R_OUT + 36)):
    out.append(f'''    <path d="M{CX} {y0} V{y1}" fill="none" stroke="#c53030" stroke-width="2.5" stroke-dasharray="6 4"/>
    <text x="{CX}" y="{ly}" font-size="13" text-anchor="middle" fill="#c53030" font-weight="700">{label}</text>''')
out.append('''  </g>
</svg>
''')
Path(__file__).with_suffix(".svg").write_text("\n".join(out), encoding="utf-8")
