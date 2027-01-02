"""19장 핵심 그림: 카나리 비율 계단과 되돌리기 시점.

    cd /home/user/edu-app && /usr/bin/python3.12 -I -X utf8 figures/arch/ch19_canary_rollback.py

원고 19-4절의 canary 함수와 같은 계산(시드 19, 나쁜 판 오류율 3%, 옛 판 0.5%, 단계 10분)으로
단계마다의 카나리 요청·오류 수를 구하고, 같은 폴더에 ch19_canary_rollback.svg를 쓴다. 표준 라이브러리만 쓴다.
"""
import random
from pathlib import Path

RPS = 201_000 / 86_400
WINDOW = round(RPS * 600)
BASE_ERR, MIN_N, MARGIN = 0.005, 300, 0.01
STAGES = (1, 5, 25, 50)


def canary(seed, canary_err, stages=STAGES):
    rng = random.Random(seed)
    rows = []
    for pct in stages:
        cn = ce = tn = te = 0
        for _ in range(WINDOW):
            if rng.random() < pct / 100:
                cn += 1
                ce += rng.random() < canary_err
            else:
                tn += 1
                te += rng.random() < BASE_ERR
        if cn < MIN_N:
            verdict = "표본 부족"
        elif ce / cn > te / tn + MARGIN:
            verdict = "되돌리기"
        else:
            verdict = "다음 단계"
        rows.append((pct, cn, ce, tn, te, verdict))
        if verdict == "되돌리기":
            break
    return rows


X0, X1, Y0, Y1 = 90, 690, 380, 100       # 가로 0~40분, 세로 0~100%


def px(minute):
    return X0 + (X1 - X0) * minute / 40


def py(pct):
    return Y0 - (Y0 - Y1) * pct / 100


def build():
    rows = canary(19, 0.03)
    for r in rows:
        print(r)
    min_pct = MIN_N / WINDOW * 100
    back_at = 10 * len(rows)
    font = 'font-family="system-ui, Malgun Gothic, sans-serif"'
    p = []
    short = [i for i, r in enumerate(rows) if r[5] == "표본 부족"]
    if short:
        p.append(f'<rect x="{px(0):.1f}" y="{Y1}" width="{px(10 * len(short)) - px(0):.1f}" height="{Y0 - Y1}" fill="#e2e8f0"/>')
        p.append(f'<text x="{(px(0) + px(10 * len(short))) / 2:.1f}" y="{Y1 + 20}" font-size="12" text-anchor="middle" fill="#718096">표본 부족(판정 못 함)</text>')
    for v in (0, 25, 50, 75, 100):
        p.append(f'<line x1="{X0}" y1="{py(v):.1f}" x2="{X1}" y2="{py(v):.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        p.append(f'<text x="{X0 - 8}" y="{py(v) + 4:.1f}" font-size="12" text-anchor="end">{v}%</text>')
    for m in (0, 10, 20, 30, 40):
        p.append(f'<line x1="{px(m):.1f}" y1="{Y0}" x2="{px(m):.1f}" y2="{Y0 + 5}" stroke="#1f2d3a" stroke-width="1"/>')
        p.append(f'<text x="{px(m):.1f}" y="{Y0 + 20}" font-size="12" text-anchor="middle">{m}</text>')
    p.append(f'<line x1="{X0}" y1="{Y0}" x2="{X1}" y2="{Y0}" stroke="#1f2d3a" stroke-width="1.5"/>')
    p.append(f'<line x1="{X0}" y1="{Y0}" x2="{X0}" y2="{Y1}" stroke="#1f2d3a" stroke-width="1.5"/>')
    # 가장 작은 의미 있는 비율
    p.append(f'<line x1="{X0}" y1="{py(min_pct):.1f}" x2="{X1}" y2="{py(min_pct):.1f}" stroke="#718096" stroke-width="1.2" stroke-dasharray="3 4"/>')
    p.append(f'<text x="{X0 + 6}" y="{py(min_pct) + 16:.1f}" font-size="12" fill="#718096">300건을 채우는 가장 작은 비율 {min_pct:.1f}%</text>')
    # 계획(회색 점선 계단)
    plan = []
    for i, pct in enumerate(STAGES):
        plan += [f"{px(10 * i):.1f},{py(pct):.1f}", f"{px(10 * (i + 1)):.1f},{py(pct):.1f}"]
    plan.append(f"{px(40):.1f},{py(100):.1f}")
    p.append(f'<polyline points="{" ".join(plan)}" fill="none" stroke="#718096" stroke-width="2" stroke-dasharray="7 5"/>')
    p.append(f'<text x="{px(40) - 8:.1f}" y="{py(100) + 16:.1f}" font-size="12" text-anchor="end" fill="#718096">계획: 40분에 100%</text>')
    # 실제(파란 실선)
    real = []
    for i, r in enumerate(rows):
        real += [f"{px(10 * i):.1f},{py(r[0]):.1f}", f"{px(10 * (i + 1)):.1f},{py(r[0]):.1f}"]
    p.append(f'<polyline points="{" ".join(real)}" fill="none" stroke="#2b6cb0" stroke-width="3"/>')
    p.append(f'<line x1="{px(back_at):.1f}" y1="{py(rows[-1][0]):.1f}" x2="{px(back_at):.1f}" y2="{Y0}" stroke="#c53030" stroke-width="3"/>')
    p.append(f'<line x1="{px(back_at):.1f}" y1="{Y0 - 1.5}" x2="{px(40):.1f}" y2="{Y0 - 1.5}" stroke="#c53030" stroke-width="3"/>')
    p.append(f'<text x="{px(back_at) + 8:.1f}" y="{py(12):.1f}" font-size="13" font-weight="700" fill="#c53030">{back_at}분: 되돌리기 → 0%</text>')
    # 단계 글
    for i, (pct, cn, ce, tn, te, verdict) in enumerate(rows):
        y = py(pct) - 30 if pct >= 25 else Y1 + 60 + 40 * i
        cx = (px(10 * i) + px(10 * (i + 1))) / 2
        p.append(f'<text x="{cx:.1f}" y="{y:.1f}" font-size="12" text-anchor="middle">{pct}%: 카나리 {cn}건, 오류 {ce}</text>')
        p.append(f'<text x="{cx:.1f}" y="{y + 15:.1f}" font-size="12" text-anchor="middle">대조군 {tn}건, 오류 {te}</text>')
    p.append(f'<text x="{(X0 + X1) / 2:.0f}" y="{Y0 + 42}" font-size="13" text-anchor="middle">배포를 시작한 뒤 흐른 시간(분)</text>')
    p.append(f'<text x="24" y="{(Y0 + Y1) / 2:.0f}" font-size="13" text-anchor="middle" transform="rotate(-90 24 {(Y0 + Y1) / 2:.0f})">새 판이 받는 요청의 비율</text>')
    # 범례
    lx, ly = 110, 450
    p.append(f'<line x1="{lx}" y1="{ly}" x2="{lx + 28}" y2="{ly}" stroke="#718096" stroke-width="2" stroke-dasharray="7 5"/>')
    p.append(f'<text x="{lx + 36}" y="{ly + 4}" font-size="12">계획한 단계(10분씩)</text>')
    p.append(f'<line x1="{lx + 190}" y1="{ly}" x2="{lx + 218}" y2="{ly}" stroke="#2b6cb0" stroke-width="3"/>')
    p.append(f'<text x="{lx + 226}" y="{ly + 4}" font-size="12">실제로 간 길</text>')
    p.append(f'<line x1="{lx + 330}" y1="{ly}" x2="{lx + 358}" y2="{ly}" stroke="#c53030" stroke-width="3"/>')
    p.append(f'<text x="{lx + 366}" y="{ly + 4}" font-size="12">되돌린 뒤(0%)</text>')
    p.append(f'<rect x="{lx + 470}" y="{ly - 7}" width="24" height="14" fill="#e2e8f0"/>')
    p.append(f'<text x="{lx + 502}" y="{ly + 4}" font-size="12">표본 부족 단계</text>')

    stage_text = " ".join(f"{r[0]}% 단계는 카나리 {r[1]}건 중 오류 {r[2]}건, 대조군 {r[3]}건 중 오류 {r[4]}건, 판정 '{r[5]}'." for r in rows)
    desc = ("19-4절 카나리 시뮬레이션(시드 19, 새 판 오류율 3%, 옛 판 0.5%, 한 단계 10분 동안 전체 요청 "
            f"{WINDOW}건)의 계단 그래프다. 가로축은 배포를 시작한 뒤 흐른 시간 0~40분, 세로축은 새 판이 받는 요청의 비율 0~100%다. "
            "회색 점선 계단은 계획으로 1%, 5%, 25%, 50%에 10분씩 머문 뒤 40분에 100%가 된다. "
            f"파란 실선 계단은 실제로 간 길이다. {stage_text} "
            f"0~{10 * len(short)}분 구간은 회색 바탕으로 칠하고 '표본 부족(판정 못 함)'이라고 적었다. "
            f"가로 회색 점선은 한 단계에 카나리 300건을 채우는 가장 작은 비율 {min_pct:.1f}%다. "
            f"{back_at}분에 빨간 세로선이 비율을 0%로 내리고, 그 뒤 40분까지 빨간 선이 0%에 붙어 있다. 빨간 글은 '{back_at}분: 되돌리기 → 0%'다. "
            "맨 아래 범례는 계획한 단계(회색 점선), 실제로 간 길(파란 실선), 되돌린 뒤(빨간 실선), 표본 부족 단계(회색 칸)를 풀이한다.")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 480" role="img" aria-labelledby="title desc">\n'
           f'  <title id="title">카나리 비율을 단계별로 올리다 25% 단계에서 되돌린다(19장)</title>\n'
           f'  <desc id="desc">{desc}</desc>\n'
           f'  <rect width="760" height="480" rx="16" fill="#f7fafc"/>\n'
           f'  <g {font} fill="#1f2d3a">\n'
           f'    <text x="24" y="36" font-size="18" font-weight="700">카나리 단계와 되돌리기 시점</text>\n'
           f'    <text x="24" y="58" font-size="12" fill="#718096">시드 19, 새 판 오류율 3%, 옛 판 0.5%. 카나리 300건 이상이고 대조군보다 1%p 넘게 높으면 되돌린다</text>\n'
           + "".join(f"    {x}\n" for x in p) +
           '  </g>\n</svg>\n')
    out = Path(__file__).with_name("ch19_canary_rollback.svg")
    out.write_text(svg, encoding="utf-8")
    print("썼다:", out.name)


if __name__ == "__main__":
    build()
