"""17장 그림: 기준값별 탐지·오탐·미탐 표. 실행하면 같은 폴더의 ch17_detection_tradeoff.svg를 다시 쓴다.

    python3.12 -I figures/netsec/ch17_detection_tradeoff.py

수치는 원고 17-7절의 events와 evaluate()와 같은 규칙으로 계산한다.
"""
from pathlib import Path

EVENTS = [
    ("10.0.0.5", 12, True, "빠른 대입"),
    ("10.0.0.6", 4, True, "느린 대입"),
    ("10.0.0.7", 3, False, "오타 세 번"),
    ("10.0.0.8", 6, False, "비밀번호 잊음"),
    ("10.0.0.9", 1, False, "실패 한 번"),
]
THRESHOLDS = (3, 5, 10)
STYLE = {  # 판정: (채움, 테두리, 글자)
    "탐지": ("#c6f6d5", "#2f855a", "탐지"),
    "오탐": ("#fed7d7", "#c53030", "오탐"),
    "미탐": ("#fefcbf", "#1f2d3a", "미탐"),
    "통과": ("#e2e8f0", "#718096", "정상 통과"),
}


def verdict(fails, attack, k):
    alert = fails >= k
    if alert and attack:
        return "탐지"
    if alert:
        return "오탐"
    if attack:
        return "미탐"
    return "통과"


def build():
    w, x0, col_w, y0, row_h = 680, 250, 140, 96, 44
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 420" role="img" aria-labelledby="title desc">',
        '  <title id="title">로그인 실패 기준값별 탐지·오탐·미탐</title>',
    ]
    sums = {k: {v: 0 for v in STYLE} for k in THRESHOLDS}
    for _, fails, attack, _ in EVENTS:
        for k in THRESHOLDS:
            sums[k][verdict(fails, attack, k)] += 1
    desc = "10분 동안 로그인 실패가 k번 이상이면 경보를 내는 규칙을 다섯 출발지(공격 2, 정상 3)에 적용한 결과다. "
    desc += " ".join(
        f"k={k}: 탐지 {s['탐지']}, 오탐 {s['오탐']}, 미탐 {s['미탐']}, 정상 통과 {s['통과']}." for k, s in sums.items()
    )
    desc += " 기준을 올리면 오탐이 줄고 미탐이 는다."
    out.append(f"  <desc id=\"desc\">{desc}</desc>")
    out.append(f'  <rect width="{w}" height="420" rx="16" fill="#f7fafc"/>')
    out.append('  <g font-family="system-ui, Malgun Gothic, sans-serif" fill="#1f2d3a">')
    out.append('    <text x="24" y="34" font-size="19" font-weight="700">기준값 k를 올리면 오탐은 줄고 미탐은 는다</text>')
    out.append('    <text x="24" y="58" font-size="13">규칙: 10분 동안 로그인 실패가 k번 이상이면 경보</text>')
    out.append(f'    <text x="24" y="{y0 - 12}" font-size="13" font-weight="700">출발지(실패 수, 실제)</text>')
    for j, k in enumerate(THRESHOLDS):
        cx = x0 + j * col_w + col_w / 2
        out.append(f'    <text x="{cx:.0f}" y="{y0 - 12}" text-anchor="middle" font-size="14" font-weight="700">k = {k}</text>')
    for i, (src, fails, attack, note) in enumerate(EVENTS):
        y = y0 + i * row_h
        label = "공격" if attack else "정상"
        out.append(f'    <text x="24" y="{y + 20}" font-size="12" font-family="ui-monospace, Menlo, Consolas, monospace">{src}</text>')
        out.append(f'    <text x="24" y="{y + 36}" font-size="11">실패 {fails}번 · {label} · {note}</text>')
        for j, k in enumerate(THRESHOLDS):
            fill, stroke, text = STYLE[verdict(fails, attack, k)]
            x = x0 + j * col_w + 6
            out.append(f'    <rect x="{x}" y="{y + 4}" width="{col_w - 12}" height="{row_h - 8}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
            out.append(f'    <text x="{x + (col_w - 12) / 2:.0f}" y="{y + 27}" text-anchor="middle" font-size="13">{text}</text>')
    y = y0 + len(EVENTS) * row_h + 12
    out.append(f'    <path d="M24 {y - 4} H656" stroke="#718096" stroke-width="1"/>')
    out.append(f'    <text x="24" y="{y + 20}" font-size="13" font-weight="700">합계</text>')
    for j, k in enumerate(THRESHOLDS):
        s = sums[k]
        cx = x0 + j * col_w + col_w / 2
        out.append(f'    <text x="{cx:.0f}" y="{y + 20}" text-anchor="middle" font-size="12">탐지 {s["탐지"]} · 오탐 {s["오탐"]}</text>')
        out.append(f'    <text x="{cx:.0f}" y="{y + 38}" text-anchor="middle" font-size="12">미탐 {s["미탐"]} · 통과 {s["통과"]}</text>')
    out.append("  </g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    Path(__file__).with_suffix(".svg").write_text(build(), encoding="utf-8")
