"""13장 핵심 그림: 이용률과 평균 대기(M/M/1 이론값, 시드 10개 평균, 시드 1).

    cd /home/user/edu-app && /usr/bin/python3.12 -I -X utf8 figures/arch/ch13_utilization_wait.py

원고 13-5절의 workload·fifo·mean_wait와 같은 계산(예열 2,000건을 뺀 20,000건, random()만 사용)으로
점을 찍고, 같은 폴더에 ch13_utilization_wait.svg를 쓴다. 표준 라이브러리만 쓴다.
"""
import math, random, statistics
from pathlib import Path

WARMUP, N = 2000, 20000
RHOS = (0.5, 0.7, 0.8, 0.9, 0.95)
SEEDS = range(1, 11)


def exp_sample(rng, rate):
    return -math.log(1.0 - rng.random()) / rate


def workload(seed, lam, n, mu=1.0):
    rng, t, arrivals, services = random.Random(seed), 0.0, [], []
    for _ in range(n):
        t += exp_sample(rng, lam)
        arrivals.append(t)
        services.append(exp_sample(rng, mu))
    return arrivals, services


def fifo(arrivals, services):
    free_at, done = 0.0, []
    for a, s in zip(arrivals, services):
        free_at = max(a, free_at) + s
        done.append(free_at)
    return done


def mean_wait(seed, rho):
    arr, svc = workload(seed, rho, WARMUP + N)
    waits = [d - a - s for d, a, s in zip(fifo(arr, svc), arr, svc)]
    return statistics.mean(waits[WARMUP:])


def theory(rho):
    return rho / (1 - rho)


# 그림 좌표: 그래프 영역 x 80~600(ρ 0~1), y 70~370(대기 0~20)
X0, X1, Y0, Y1, YMAX = 80, 600, 370, 70, 20


def px(rho):
    return X0 + (X1 - X0) * rho


def py(w):
    return Y0 - (Y0 - Y1) * w / YMAX


def build():
    one = {r: mean_wait(1, r) for r in RHOS}
    many = {r: statistics.mean(mean_wait(s, r) for s in SEEDS) for r in RHOS}
    for r in RHOS:
        print(f"{r} | 이론 {theory(r):.2f} | 시드 1 {one[r]:.2f} | 시드 1~10 평균 {many[r]:.2f}")

    curve = " ".join(f"{px(r):.1f},{py(theory(r)):.1f}" for r in (i / 200 for i in range(0, 191)))
    font = 'font-family="system-ui, Malgun Gothic, sans-serif"'
    parts = []
    for w in range(0, 21, 5):                       # 가로 격자와 세로축 눈금
        parts.append(f'<line x1="{X0}" y1="{py(w):.1f}" x2="{X1}" y2="{py(w):.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{X0 - 8}" y="{py(w) + 4:.1f}" font-size="12" text-anchor="end">{w}</text>')
    for i in range(0, 11, 2):                       # 가로축 눈금
        r = i / 10
        parts.append(f'<line x1="{px(r):.1f}" y1="{Y0}" x2="{px(r):.1f}" y2="{Y0 + 5}" stroke="#1f2d3a" stroke-width="1"/>')
        parts.append(f'<text x="{px(r):.1f}" y="{Y0 + 20}" font-size="12" text-anchor="middle">{r:.1f}</text>')
    parts.append(f'<line x1="{X0}" y1="{Y0}" x2="{X1}" y2="{Y0}" stroke="#1f2d3a" stroke-width="1.5"/>')
    parts.append(f'<line x1="{X0}" y1="{Y0}" x2="{X0}" y2="{Y1}" stroke="#1f2d3a" stroke-width="1.5"/>')
    parts.append(f'<line x1="{px(1):.1f}" y1="{Y0}" x2="{px(1):.1f}" y2="{Y1}" stroke="#718096" stroke-width="1.5" stroke-dasharray="6 5"/>')
    parts.append(f'<text x="{px(1) - 6:.1f}" y="{Y0 - 10}" font-size="12" text-anchor="end" fill="#718096">ρ = 1이면 끝없이 커진다</text>')
    parts.append(f'<polyline points="{curve}" fill="none" stroke="#2b6cb0" stroke-width="2.5"/>')
    for r in RHOS:
        parts.append(f'<circle cx="{px(r):.1f}" cy="{py(many[r]):.1f}" r="5" fill="#2f855a"/>')
        parts.append(f'<circle cx="{px(r):.1f}" cy="{py(one[r]):.1f}" r="6" fill="none" stroke="#c53030" stroke-width="2"/>')
    for r, dx, anchor in ((0.5, 0, "middle"), (0.8, -10, "end"), (0.9, -10, "end"), (0.95, -10, "end")):
        parts.append(f'<text x="{px(r) + dx:.1f}" y="{py(theory(r)) - 10:.1f}" font-size="12" text-anchor="{anchor}" fill="#2b6cb0">{theory(r):.0f}</text>')
    for r in (0.9, 0.95):
        parts.append(f'<text x="{px(r) + 10:.1f}" y="{py(one[r]) + 18:.1f}" font-size="12" fill="#c53030">{one[r]:.2f}</text>')
    parts.append(f'<text x="{(X0 + X1) / 2:.0f}" y="{Y0 + 42}" font-size="13" text-anchor="middle">이용률 ρ</text>')
    parts.append(f'<text x="24" y="{(Y0 + Y1) / 2:.0f}" font-size="13" text-anchor="middle" transform="rotate(-90 24 {(Y0 + Y1) / 2:.0f})">줄에서 기다린 평균 시간(평균 서비스 시간 단위)</text>')
    # 범례
    lx, ly = 110, 92
    parts.append(f'<rect x="{lx - 14}" y="{ly - 18}" width="236" height="78" rx="6" fill="#ffffff" stroke="#e2e8f0"/>')
    parts.append(f'<line x1="{lx}" y1="{ly - 4}" x2="{lx + 24}" y2="{ly - 4}" stroke="#2b6cb0" stroke-width="2.5"/>')
    parts.append(f'<text x="{lx + 32}" y="{ly}" font-size="12">이론값 ρ/(1−ρ)</text>')
    parts.append(f'<circle cx="{lx + 12}" cy="{ly + 18}" r="5" fill="#2f855a"/>')
    parts.append(f'<text x="{lx + 32}" y="{ly + 22}" font-size="12">시드 1~10 평균(예열 2,000건 제외)</text>')
    parts.append(f'<circle cx="{lx + 12}" cy="{ly + 40}" r="6" fill="none" stroke="#c53030" stroke-width="2"/>')
    parts.append(f'<text x="{lx + 32}" y="{ly + 44}" font-size="12">시드 1 하나</text>')

    desc = ("서버 하나에 요청이 무작위로 도착하는 M/M/1 대기열에서 이용률과 줄에서 기다린 평균 시간의 관계다. "
            "가로축은 이용률 ρ로 0에서 1까지, 세로축은 평균 대기로 0에서 20까지이고 단위는 평균 서비스 시간이다. "
            f"파란 실선은 이론값 ρ/(1−ρ)로 0에서 0.95까지 그렸고, 0.5에서 1, 0.8에서 4, 0.9에서 9, 0.95에서 19다. "
            "초록 점은 예열 2,000건을 빼고 20,000건을 잰 시드 1~10의 평균이다. "
            + ", ".join(f"{r}에서 {many[r]:.2f}" for r in RHOS) + "로 실선에 거의 붙어 있다. "
            "빨간 빈 동그라미는 시드 1 하나의 결과로 "
            + ", ".join(f"{r}에서 {one[r]:.2f}" for r in RHOS) + "다. 높은 이용률에서 이론값보다 눈에 띄게 낮다. "
            "오른쪽 회색 점선은 ρ = 1이고, 곡선은 0.8을 넘으며 가파르게 솟아 1에 가까울수록 끝없이 커진다.")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 430" role="img" aria-labelledby="title desc">\n'
           f'  <title id="title">이용률이 오르면 평균 대기는 가파르게 늘어난다</title>\n'
           f'  <desc id="desc">{desc}</desc>\n'
           f'  <rect width="640" height="430" rx="16" fill="#f7fafc"/>\n'
           f'  <g {font} fill="#1f2d3a">\n'
           f'    <text x="24" y="36" font-size="18" font-weight="700">이용률과 평균 대기(M/M/1)</text>\n'
           + "".join(f"    {p}\n" for p in parts) +
           '  </g>\n</svg>\n')
    out = Path(__file__).with_name("ch13_utilization_wait.svg")
    out.write_text(svg, encoding="utf-8")
    print("썼다:", out.name)


if __name__ == "__main__":
    build()
