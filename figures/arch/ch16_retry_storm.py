"""16장 핵심 그림: 결제 회사가 10초 멈춘 뒤 재시도 정책마다 결제 회사에 간 초당 시도 수.

    cd /home/user/edu-app && /usr/bin/python3.12 -I -X utf8 figures/arch/ch16_retry_storm.py

원고 16-6절의 storm 함수와 같은 계산(시드 16, 주문 초당 3건, 결제 회사 한 건 0.2초로 초당 5건,
시간 제한 2초, 주문마다 최대 3번 시도, 60~70초 멈춤)으로 10초마다의 평균 초당 시도 수를 구하고,
같은 폴더에 ch16_retry_storm.svg를 쓴다. 표준 라이브러리만 쓴다.
"""
import heapq, math, random
from collections import deque
from pathlib import Path


def exp_sample(rng, rate):
    return -math.log(1.0 - rng.random()) / rate

def storm(policy, fail_rate=0.0, outage=None, seed=16, seconds=300, rate=3, service=0.2,
          timeout=2.0, tries=3, budget=None):
    """결제 회사(한 줄, 한 건 0.2초, 초당 5건)를 웹 앱이 부른다. (주문 수, 성공 수, 초별 시도 수)."""
    rng, jitter = random.Random(seed), random.Random(seed + 1)   # 도착·실패용, 지터용
    sends, t, n = [], exp_sample(rng, rate), 0
    while t < seconds:
        heapq.heappush(sends, (t, n, 1))                 # (보내는 시각, 주문 번호, 몇 번째 시도)
        n, t = n + 1, t + exp_sample(rng, rate)
    free, ok, per_sec, recent = 0.0, 0, [0] * seconds, deque()
    while sends:
        t, order, k = heapq.heappop(sends)
        if t < seconds:
            per_sec[int(t)] += 1
        recent.append((t, k > 1))                        # 최근 10초의 시도(재시도인가)
        while recent[0][0] < t - 10:
            recent.popleft()
        start = max(t, free)                             # 줄을 선다. 시간 초과로 떠난 시도도 결제 회사는 처리한다
        if outage and outage[0] <= start < outage[1]:
            start = outage[1]                            # 멈춘 동안에는 처리하지 않는다
        free = start + service
        if free - t <= timeout and rng.random() >= fail_rate:
            ok += 1
            continue
        failed_at = min(free, t + timeout)               # 실패를 안 시각: 오류 응답이나 시간 초과
        if policy == "재시도 없음" or k == tries:
            continue
        if budget is not None:
            retries = sum(r for _, r in recent)
            if retries >= budget * (len(recent) - retries):
                continue                                 # 재시도 예산을 다 썼다: 실패를 그대로 돌려준다
        wait = 0.0 if policy == "즉시 재시도" else jitter.uniform(0, min(8.0, 1.0 * 2 ** (k - 1)))
        heapq.heappush(sends, (failed_at + wait, order, k + 1))
    return n, ok, per_sec


SERIES = [  # (이름, 정책, 예산, 색, 점선 무늬, 굵기)
    ("재시도 없음", "재시도 없음", None, "#718096", "", 2.5),
    ("즉시 재시도", "즉시 재시도", None, "#c53030", "", 3),
    ("백오프+지터", "백오프+지터", None, "#2b6cb0", "6 4", 3),
    ("백오프+지터 + 재시도 예산 10%", "백오프+지터", 0.1, "#2f855a", "", 3),
]
X0, X1, Y0, Y1 = 80, 700, 380, 100      # 가로 0~300초, 세로 0~14건/초


def px(sec):
    return X0 + (X1 - X0) * sec / 300


def py(v):
    return Y0 - (Y0 - Y1) * v / 14


def build():
    font = 'font-family="system-ui, Malgun Gothic, sans-serif"'
    p, summary = [], []
    p.append(f'<rect x="{px(60):.1f}" y="{Y1}" width="{px(70) - px(60):.1f}" height="{Y0 - Y1}" fill="#fed7d7"/>')
    p.append(f'<text x="{px(65):.1f}" y="{Y1 - 8}" font-size="12" text-anchor="middle" fill="#c53030">60~70초 멈춤</text>')
    for v in (0, 2, 4, 6, 8, 10, 12, 14):
        p.append(f'<line x1="{X0}" y1="{py(v):.1f}" x2="{X1}" y2="{py(v):.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        p.append(f'<text x="{X0 - 8}" y="{py(v) + 4:.1f}" font-size="12" text-anchor="end">{v}</text>')
    for s in range(0, 301, 60):
        p.append(f'<line x1="{px(s):.1f}" y1="{Y0}" x2="{px(s):.1f}" y2="{Y0 + 5}" stroke="#1f2d3a" stroke-width="1"/>')
        p.append(f'<text x="{px(s):.1f}" y="{Y0 + 20}" font-size="12" text-anchor="middle">{s}</text>')
    p.append(f'<line x1="{X0}" y1="{Y0}" x2="{X1}" y2="{Y0}" stroke="#1f2d3a" stroke-width="1.5"/>')
    p.append(f'<line x1="{X0}" y1="{Y0}" x2="{X0}" y2="{Y1}" stroke="#1f2d3a" stroke-width="1.5"/>')
    p.append(f'<line x1="{X0}" y1="{py(5):.1f}" x2="{X1}" y2="{py(5):.1f}" stroke="#1f2d3a" stroke-width="1.5" stroke-dasharray="3 4"/>')
    p.append(f'<text x="{X1 - 4}" y="{py(5) - 6:.1f}" font-size="12" text-anchor="end">결제 회사가 처리할 수 있는 양: 초당 5건</text>')
    for name, policy, budget, color, dash, width in SERIES:
        n, ok, per_sec = storm(policy, outage=(60, 70), budget=budget)
        avg = [sum(per_sec[s:s + 10]) / 10 for s in range(0, 300, 10)]
        pts = " ".join(f"{px(s + 5):.1f},{py(v):.1f}" for s, v in zip(range(0, 300, 10), avg))
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        p.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"{dash_attr}/>')
        summary.append((name, ok / n, max(avg), avg[-1], color, dash, width))
        print(name, f"{ok / n:.1%}", [round(v, 1) for v in avg])
    p.append(f'<text x="{(X0 + X1) / 2:.0f}" y="{Y0 + 42}" font-size="13" text-anchor="middle">흐른 시간(초)</text>')
    p.append(f'<text x="24" y="{(Y0 + Y1) / 2:.0f}" font-size="13" text-anchor="middle" transform="rotate(-90 24 {(Y0 + Y1) / 2:.0f})">결제 회사에 간 시도(초당, 10초 평균)</text>')
    for i, (name, rate, peak, last, color, dash, width) in enumerate(summary):
        lx, ly = 90 + 320 * (i % 2), 450 + 22 * (i // 2)
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        p.append(f'<line x1="{lx}" y1="{ly}" x2="{lx + 28}" y2="{ly}" stroke="{color}" stroke-width="{width}"{dash_attr}/>')
        p.append(f'<text x="{lx + 36}" y="{ly + 4}" font-size="12">{name}: 성공 {rate:.1%}</text>')
    lines = " ".join(f"{name}은 주문의 {rate:.1%}가 성공했고, 10초 평균이 가장 높을 때 초당 {peak:.1f}건, 마지막 10초에 초당 {last:.1f}건이다."
                     for name, rate, peak, last, *_ in summary)
    desc = ("16-6절 재시도 폭증 시뮬레이션(시드 16, 주문 초당 3건, 결제 회사는 한 줄로 한 건 0.2초씩 처리해 초당 5건, 시간 제한 2초, "
            "주문마다 최대 3번 시도)에서 60~70초에 결제 회사가 멈춘 경우의 선 그래프다. 가로축은 흐른 시간 0~300초, "
            "세로축은 결제 회사에 간 시도 수를 10초마다 평균한 초당 건수 0~14다. 60~70초 구간은 옅은 빨간 칸으로 칠했다. "
            "초당 5건 높이에 검은 점선으로 결제 회사가 처리할 수 있는 양을 그었다. 선은 넷이다. 회색 실선은 재시도 없음, "
            "빨간 실선은 즉시 재시도, 파란 점선은 지수 백오프와 지터, 초록 실선은 지수 백오프와 지터에 재시도 예산 10%를 더한 것이다. "
            f"{lines} 빨간 선과 파란 선은 멈춤이 끝난 뒤에도 점선 위에 머물러 내려오지 않고, 회색 선과 초록 선은 점선 아래로 돌아온다. "
            "맨 아래 범례는 네 선의 색과 성공 비율을 적었다.")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 500" role="img" aria-labelledby="title desc">\n'
           f'  <title id="title">결제 회사가 10초 멈춘 뒤 재시도 정책마다 결제 회사에 간 시도 수(16장)</title>\n'
           f'  <desc id="desc">{desc}</desc>\n'
           f'  <rect width="760" height="500" rx="16" fill="#f7fafc"/>\n'
           f'  <g {font} fill="#1f2d3a">\n'
           f'    <text x="24" y="36" font-size="18" font-weight="700">재시도 폭증: 멈춤은 10초, 과부하는 끝나지 않는다</text>\n'
           f'    <text x="24" y="58" font-size="12" fill="#718096">시드 16, 주문 초당 3건, 결제 회사 초당 5건, 시간 제한 2초, 주문마다 최대 3번 시도</text>\n'
           + "".join(f"    {x}\n" for x in p) +
           '  </g>\n</svg>\n')
    out = Path(__file__).with_name("ch16_retry_storm.svg")
    out.write_text(svg, encoding="utf-8")
    print("썼다:", out.name)


if __name__ == "__main__":
    build()
