"""18장 핵심 그림: 한 달 동안 남은 오류 예산과 경보가 시작된 시각.

    cd /home/user/edu-app && /usr/bin/python3.12 -I -X utf8 figures/arch/ch18_error_budget_burn.py

원고 18-6절·18-7절과 같은 계산(시드 1, 주문 요청 하루 1,000건, SLO 99.9%, 사고 A·B)으로
시간마다 남은 예산과 경보 시작 시각을 구하고, 같은 폴더에 ch18_error_budget_burn.svg를 쓴다. 표준 라이브러리만 쓴다.
"""
import math
import random
from pathlib import Path

MONTH = 30 * 24 * 60
DAY = 24 * 60
SLO = 0.999
DAY_ORDERS = 1000
INCIDENTS = {"A": (8 * DAY + 14 * 60, 8 * DAY + 14 * 60 + 15), "B": (19 * DAY, 23 * DAY)}


def exp_sample(rng, rate):
    return -math.log(1.0 - rng.random()) / rate


def fail_prob(t):
    if INCIDENTS["A"][0] <= t < INCIDENTS["A"][1]:
        return 1.0
    if INCIDENTS["B"][0] <= t < INCIDENTS["B"][1]:
        return 0.005
    return 0.0002


def month_of_orders(seed):
    rng, reqs = random.Random(seed), []
    t = exp_sample(rng, DAY_ORDERS / DAY)
    while t < MONTH:
        reqs.append((t, rng.random() < fail_prob(t)))
        t += exp_sample(rng, DAY_ORDERS / DAY)
    return reqs


def burn_series(reqs, window):
    total, bad = [0] * (MONTH + 1), [0] * (MONTH + 1)
    for t, failed in reqs:
        total[int(t) + 1] += 1
        bad[int(t) + 1] += failed
    for m in range(1, MONTH + 1):
        total[m] += total[m - 1]
        bad[m] += bad[m - 1]
    out = []
    for m in range(1, MONTH + 1):
        n = total[m] - total[max(0, m - window)]
        out.append((bad[m] - bad[max(0, m - window)]) / n / (1 - SLO) if n else 0.0)
    return out


def starts(reqs, long_w, short_w, threshold):
    """경보가 시작된 분과, 그 분이 사고에 딸렸는지(사고 시작~끝+긴 창)."""
    lb, sb = burn_series(reqs, long_w), burn_series(reqs, short_w)
    out, firing = [], False
    for m in range(MONTH):
        fire = lb[m] >= threshold and sb[m] >= threshold
        if fire and not firing:
            hit = any(s <= m <= e + long_w for s, e in INCIDENTS.values())
            out.append((m, hit))
        firing = fire
    return out


X0, X1, Y0, Y1 = 90, 700, 400, 120      # 가로 0~30일, 세로 −20~100%


def px(minute):
    return X0 + (X1 - X0) * minute / MONTH


def py(pct):
    return Y0 - (Y0 - Y1) * (pct + 20) / 120


def when(m):
    return f"{m // DAY + 1}일 {m % DAY // 60:02d}:{m % 60:02d}"


def build():
    reqs = month_of_orders(1)
    budget = (1 - SLO) * len(reqs)
    used, i, remain = 0, 0, []
    for hour in range(0, MONTH + 1, 60):
        while i < len(reqs) and reqs[i][0] < hour:
            used += reqs[i][1]
            i += 1
        remain.append((hour, 100 * (1 - used / budget)))
    page6 = starts(reqs, 360, 30, 6)
    page1_out = [m for m, hit in starts(reqs, 60, 5, 14.4) if not hit]
    print("6시간 창 긴급 경보 시작", [when(m) for m, _ in page6])
    print("1시간 창 사고 밖 경보", [when(m) for m in page1_out])
    print("30일 끝 남은 예산", round(remain[-1][1]))
    font = 'font-family="system-ui, Malgun Gothic, sans-serif"'
    p = []
    a0, a1 = INCIDENTS["A"]
    b0, b1 = INCIDENTS["B"]
    p.append(f'<rect x="{px(b0):.1f}" y="{Y1}" width="{px(b1) - px(b0):.1f}" height="{Y0 - Y1}" fill="#fefcbf"/>')
    p.append(f'<rect x="{px(a0) - 2:.1f}" y="{Y1}" width="4" height="{Y0 - Y1}" fill="#fed7d7"/>')
    p.append(f'<text x="{px(a0) + 6:.1f}" y="{Y1 + 36}" font-size="12" fill="#c53030">사고 A: 9일 14:00, 15분 전부 실패</text>')
    p.append(f'<text x="{(px(b0) + px(b1)) / 2:.1f}" y="{Y1 + 16}" font-size="12" text-anchor="middle">사고 B: 20~23일, 0.5% 실패</text>')
    for v in (-20, 0, 20, 40, 60, 80, 100):
        p.append(f'<line x1="{X0}" y1="{py(v):.1f}" x2="{X1}" y2="{py(v):.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        p.append(f'<text x="{X0 - 8}" y="{py(v) + 4:.1f}" font-size="12" text-anchor="end">{v}%</text>')
    p.append(f'<line x1="{X0}" y1="{py(0):.1f}" x2="{X1}" y2="{py(0):.1f}" stroke="#718096" stroke-width="1.5"/>')
    for d in (1, 5, 10, 15, 20, 25, 30):
        x = px((d - 1) * DAY) if d < 30 else px(MONTH)
        label = d if d < 30 else "30일 끝"
        p.append(f'<line x1="{x:.1f}" y1="{Y0}" x2="{x:.1f}" y2="{Y0 + 5}" stroke="#1f2d3a" stroke-width="1"/>')
        p.append(f'<text x="{x:.1f}" y="{Y0 + 20}" font-size="12" text-anchor="middle">{label}</text>')
    p.append(f'<line x1="{X0}" y1="{Y0}" x2="{X1}" y2="{Y0}" stroke="#1f2d3a" stroke-width="1.5"/>')
    p.append(f'<line x1="{X0}" y1="{Y0}" x2="{X0}" y2="{Y1}" stroke="#1f2d3a" stroke-width="1.5"/>')
    pts = " ".join(f"{px(h):.1f},{py(r):.1f}" for h, r in remain)
    p.append(f'<polyline points="{pts}" fill="none" stroke="#2b6cb0" stroke-width="2.5"/>')
    for m, _ in page6:
        x = px(m)
        p.append(f'<polygon points="{x - 6:.1f},{Y1 - 24} {x + 6:.1f},{Y1 - 24} {x:.1f},{Y1 - 12}" fill="#c53030"/>')
    for m in page1_out:
        x = px(m)
        p.append(f'<rect x="{x - 1.5:.1f}" y="{Y1 - 46}" width="3" height="14" fill="#718096"/>')
    p.append(f'<text x="{X1 + 6}" y="{Y1 - 14}" font-size="11" fill="#c53030">6시간 창</text>')
    p.append(f'<text x="{X1 + 6}" y="{Y1 - 35}" font-size="11" fill="#718096">1시간 창</text>')
    p.append(f'<text x="{(X0 + X1) / 2:.0f}" y="{Y0 + 42}" font-size="13" text-anchor="middle">날짜(30일 창)</text>')
    p.append(f'<text x="28" y="{(Y0 + Y1) / 2:.0f}" font-size="13" text-anchor="middle" transform="rotate(-90 28 {(Y0 + Y1) / 2:.0f})">남은 오류 예산</text>')
    lx, ly = 100, 470
    p.append(f'<line x1="{lx}" y1="{ly}" x2="{lx + 28}" y2="{ly}" stroke="#2b6cb0" stroke-width="2.5"/>')
    p.append(f'<text x="{lx + 36}" y="{ly + 4}" font-size="12">남은 예산(허용 실패 {budget:.1f}건 기준)</text>')
    p.append(f'<polygon points="{lx + 300},{ly - 6} {lx + 312},{ly - 6} {lx + 306},{ly + 6}" fill="#c53030"/>')
    p.append(f'<text x="{lx + 320}" y="{ly + 4}" font-size="12">6시간 창 긴급 경보 시작</text>')
    p.append(f'<rect x="{lx + 490}" y="{ly - 7}" width="3" height="14" fill="#718096"/>')
    p.append(f'<text x="{lx + 500}" y="{ly + 4}" font-size="12">1시간 창, 사고 밖 경보</text>')
    desc = ("18-6절과 18-7절의 한 달 시뮬레이션(시드 1, 주문 API 요청 하루 1,000건, SLO 30일 99.9%, "
            f"요청 {len(reqs)}건, 허용 실패 {budget:.1f}건)의 꺾은선 그래프다. 가로축은 1일부터 30일 끝까지, "
            "세로축은 남은 오류 예산 −20%에서 100%다. 파란 실선이 시간마다 남은 예산이다. "
            "9일 14:00의 좁은 빨간 띠는 결제 회사가 15분 동안 멈춘 사고 A로, 예산이 100%에서 73%로 한 번에 떨어진다. "
            "20일부터 23일까지의 노란 띠는 주문의 0.5%가 실패한 사고 B로, 예산이 66%에서 천천히 줄어 23일 11시에 0%를 지나고 "
            f"30일 끝에 {remain[-1][1]:.0f}%가 된다. 그래프 위의 빨간 삼각형은 6시간 창 긴급 경보가 시작된 시각("
            + ", ".join(when(m) for m, _ in page6) + ")이고, 그 위 회색 막대는 1시간 창 긴급 경보가 사고 밖에서 시작된 시각("
            + ", ".join(when(m) for m in page1_out) + ")이다. 맨 아래 범례가 세 표시를 풀이한다.")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 500" role="img" aria-labelledby="title desc">\n'
           f'  <title id="title">한 달 동안 남은 오류 예산과 경보 시작 시각(18장)</title>\n'
           f'  <desc id="desc">{desc}</desc>\n'
           f'  <rect width="780" height="500" rx="16" fill="#f7fafc"/>\n'
           f'  <g {font} fill="#1f2d3a">\n'
           f'    <text x="24" y="36" font-size="18" font-weight="700">주문 API의 오류 예산 소진</text>\n'
           f'    <text x="24" y="58" font-size="12" fill="#718096">시드 1, 하루 1,000건, SLO 99.9%. 평소 실패 0.02%, 사고 A와 B는 가정</text>\n'
           + "".join(f"    {x}\n" for x in p) +
           '  </g>\n</svg>\n')
    out = Path(__file__).with_name("ch18_error_budget_burn.svg")
    out.write_text(svg, encoding="utf-8")
    print("썼다:", out.name)


if __name__ == "__main__":
    build()
