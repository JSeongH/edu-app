"""14장 핵심 그림: 캐시 어사이드 흐름(왼쪽)과 적중률에 따른 평균 지연(오른쪽).

    python3.12 figures/arch/ch14_cache_aside.py   # figures/arch/ch14_cache_aside.svg를 다시 쓴다

평균 지연 식과 가정(캐시 1ms, 원본 40ms, 피크 검색 초당 200,000 × 0.20 / 3600회)은
원고 content/arch/ch14_캐시.md 14-3절과 같다. 그림의 숫자는 이 코드로 계산한다.
"""
from pathlib import Path

CACHE_MS, ORIGIN_MS = 1, 40          # 가정
PEAK_RPS = 200_000 * 0.20 / 3600     # 피크 검색, 초당
POINTS = (0, 0.5, 0.9, 0.99, 1)

INK, BLUE, RED, GREEN, MUTED, GRAY = "#1f2d3a", "#2b6cb0", "#c53030", "#2f855a", "#718096", "#e2e8f0"
FAINT, WHITE = "#f7fafc", "#ffffff"
FONT = "system-ui, Malgun Gothic, sans-serif"


def avg_latency(h):
    return h * CACHE_MS + (1 - h) * ORIGIN_MS


def num(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s


# 그래프 영역
X0, X1, Y0, Y1 = 540, 860, 96, 316      # Y0: 40ms, Y1: 0ms


def px(h):
    return X0 + h * (X1 - X0)


def py(ms):
    return Y1 - ms / ORIGIN_MS * (Y1 - Y0)


def build():
    rows = [(h, avg_latency(h), PEAK_RPS * (1 - h)) for h in POINTS]
    desc_rows = ", ".join(f"적중률 {h:.0%}에서 평균 {num(a)}ms·원본 요청 초당 {o:.2f}회" for h, a, o in rows)
    desc = (
        "두 부분으로 된 그림이다. 왼쪽은 캐시 어사이드의 흐름이다. 위에 흰 바탕 파란 테두리의 둥근 상자 웹 앱"
        "([컨테이너: Python 웹 애플리케이션], catalog 모듈의 get_book과 update_price)이 있다. 웹 앱 상자 안 왼쪽 아래에 "
        "회색 테두리 칸 캐시([웹 앱 메모리 안], TTL 60초, 1ms 가정)가 있고, 웹 앱 아래에 파란 테두리 원통 데이터베이스"
        "([컨테이너: 관계형 DB], 원본인 catalog 표, 40ms 가정)가 있다. 웹 앱의 코드에서 캐시로, 웹 앱에서 데이터베이스로 한 방향 실선 화살표가 있다. "
        "파란 글은 읽기 순서다. ① 캐시에서 찾는다, 적중이면 돌려준다. ② 실패면 원본에서 읽는다. ③ 캐시에 넣고 돌려준다. "
        "빨간 글은 쓰기 순서다. ⓐ 원본을 먼저 고친다. ⓑ 그다음 캐시의 그 항목을 지운다. "
        "왼쪽 맨 아래 범례는 둥근 흰 상자가 앱 컨테이너, 원통이 데이터 저장소 컨테이너, 회색 테두리 칸이 앱 메모리 안의 캐시, 실선 한 방향 화살표가 동기 호출이라고 적는다. "
        "오른쪽은 캐시 지연 1ms, 원본 지연 40ms(가정)일 때 적중률에 따른 평균 지연 그래프다. "
        "가로축은 적중률 0~100%, 세로축은 평균 지연 0~40ms이고, 평균 지연은 40ms에서 1ms로 내려가는 직선이다. "
        f"그래프 아래 표는 피크 검색 초당 {PEAK_RPS:.2f}회(가정)에서의 값이다: {desc_rows}. "
        "맨 아래 글은 적중률 90%에서 99%로 오를 때 평균은 4.9ms에서 1.39ms로 줄지만 원본 요청은 10분의 1이 된다는 것이다."
    )
    o = []
    w = o.append
    w('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 560" role="img" aria-labelledby="title desc">')
    w('  <title id="title">캐시 어사이드의 읽기·쓰기 흐름과 적중률에 따른 평균 지연</title>')
    w(f'  <desc id="desc">{desc}</desc>')
    w('  <defs>')
    w('    <marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">')
    w(f'      <path d="M0 0 L10 5 L0 10 z" fill="{INK}"/>')
    w('    </marker>')
    w('  </defs>')
    w(f'  <rect width="900" height="560" rx="16" fill="{FAINT}"/>')
    w(f'  <g font-family="{FONT}" fill="{INK}">')
    w('    <text x="24" y="36" font-size="19" font-weight="700">캐시 어사이드와 적중률</text>')
    w(f'    <text x="24" y="58" font-size="12" fill="{MUTED}">왼쪽: 앱이 캐시와 원본을 직접 오간다(14-4절). 오른쪽: 적중률과 평균 지연(14-3절, 수치는 가정).</text>')
    # 왼쪽: 흐름(4장 4-5절 표기: 앱 컨테이너는 흰 바탕 파란 테두리, 저장소는 원통, 동기 호출은 한 방향 실선)
    w(f'    <rect x="30" y="84" width="412" height="226" rx="10" fill="{WHITE}" stroke="{BLUE}" stroke-width="1.6"/>')
    w('    <text x="236" y="110" font-size="15" font-weight="700" text-anchor="middle">웹 앱</text>')
    w('    <text x="236" y="128" font-size="12" text-anchor="middle">[컨테이너: Python 웹 애플리케이션]</text>')
    w('    <text x="236" y="145" font-size="11" text-anchor="middle">catalog 모듈: get_book, update_price</text>')
    w(f'    <rect x="46" y="196" width="176" height="96" rx="6" fill="{WHITE}" stroke="{MUTED}" stroke-width="1.2"/>')
    w('    <text x="134" y="224" font-size="15" font-weight="700" text-anchor="middle">캐시</text>')
    w('    <text x="134" y="244" font-size="12" text-anchor="middle">[웹 앱 메모리 안]</text>')
    w('    <text x="134" y="262" font-size="11" text-anchor="middle">TTL 60초</text>')
    w('    <text x="134" y="278" font-size="11" text-anchor="middle">빠르다(1ms, 가정)</text>')
    cx, top, bot, rx, ry = 320, 350, 430, 104, 14
    w(f'    <path d="M{cx - rx} {top} V{bot} A{rx} {ry} 0 0 0 {cx + rx} {bot} V{top}" fill="{WHITE}" stroke="{BLUE}" stroke-width="1.6"/>')
    w(f'    <ellipse cx="{cx}" cy="{top}" rx="{rx}" ry="{ry}" fill="{WHITE}" stroke="{BLUE}" stroke-width="1.6"/>')
    w(f'    <text x="{cx}" y="384" font-size="14" font-weight="700" text-anchor="middle">데이터베이스</text>')
    w(f'    <text x="{cx}" y="402" font-size="12" text-anchor="middle">[컨테이너: 관계형 DB]</text>')
    w(f'    <text x="{cx}" y="419" font-size="11" text-anchor="middle">원본: catalog 표, 40ms(가정)</text>')
    w(f'    <g fill="none" stroke="{INK}" stroke-width="1.6" marker-end="url(#head)">')
    w('      <path d="M134 154 L134 190"/>')
    w('      <path d="M320 310 L320 330"/>')
    w('    </g>')
    w('    <g font-size="12">')
    w(f'      <text x="238" y="210" fill="{BLUE}">① 캐시에서 찾는다.</text>')
    w(f'      <text x="238" y="226" fill="{BLUE}">적중이면 돌려준다</text>')
    w(f'      <text x="238" y="250" fill="{BLUE}">③ 실패였으면 넣고</text>')
    w(f'      <text x="238" y="266" fill="{BLUE}">돌려준다</text>')
    w(f'      <text x="238" y="290" fill="{RED}">ⓑ 그다음 지운다</text>')
    w(f'      <text x="36" y="338" fill="{BLUE}">② 실패면 원본에서 읽는다</text>')
    w(f'      <text x="36" y="356" fill="{RED}">ⓐ 쓰기는 원본을 먼저</text>')
    w(f'      <text x="36" y="372" fill="{RED}">고친다</text>')
    w('    </g>')
    w(f'    <text x="30" y="462" font-size="12" fill="{BLUE}">읽기: 적중 ① / 실패 ① → ② → ③</text>')
    w(f'    <text x="30" y="482" font-size="12" fill="{RED}">쓰기: ⓐ → ⓑ (순서를 바꾸면 옛 값이 더 자주 남는다)</text>')
    w(f'    <g font-size="11" fill="{MUTED}">')
    w('      <text x="30" y="506">범례: 둥근 흰 상자(파란 테두리) = 앱 컨테이너, 원통 = 데이터 저장소</text>')
    w('      <text x="30" y="522">회색 테두리 칸 = 앱 메모리 안의 캐시</text>')
    w('      <text x="30" y="538">실선 한 방향 화살표 = 동기 호출</text>')
    w('    </g>')
    w(f'    <line x1="462" y1="84" x2="462" y2="540" stroke="{GRAY}" stroke-width="1.2"/>')
    # 오른쪽: 그래프
    for ms in (0, 10, 20, 30, 40):
        y = py(ms)
        w(f'    <line x1="{X0}" y1="{y:.1f}" x2="{X1}" y2="{y:.1f}" stroke="{GRAY}" stroke-width="1"/>')
        w(f'    <text x="{X0 - 8}" y="{y + 4:.1f}" font-size="11" text-anchor="end" fill="{MUTED}">{ms}</text>')
    for pct in (0, 25, 50, 75, 100):
        x = px(pct / 100)
        w(f'    <text x="{x:.1f}" y="{Y1 + 18}" font-size="11" text-anchor="middle" fill="{MUTED}">{pct}%</text>')
    w(f'    <line x1="{X0}" y1="{Y1}" x2="{X1}" y2="{Y1}" stroke="{INK}" stroke-width="1.2"/>')
    w(f'    <line x1="{X0}" y1="{Y0}" x2="{X0}" y2="{Y1}" stroke="{INK}" stroke-width="1.2"/>')
    w(f'    <text x="{(X0 + X1) / 2:.0f}" y="{Y1 + 38}" font-size="12" text-anchor="middle">적중률</text>')
    w(f'    <text x="{X0 - 40}" y="{Y0 - 12}" font-size="12">평균 지연(ms)</text>')
    w(f'    <line x1="{px(0):.1f}" y1="{py(avg_latency(0)):.1f}" x2="{px(1):.1f}" y2="{py(avg_latency(1)):.1f}" stroke="{BLUE}" stroke-width="2.4"/>')
    for h, a, _ in rows:
        w(f'    <circle cx="{px(h):.1f}" cy="{py(a):.1f}" r="4" fill="{BLUE}"/>')
    for h, dx, dy, anchor in ((0, 10, 22, "start"), (0.5, 10, -8, "start"), (0.9, -8, 18, "end")):
        w(f'    <text x="{px(h) + dx:.1f}" y="{py(avg_latency(h)) + dy:.1f}" font-size="12" text-anchor="{anchor}">{h:.0%}: {num(avg_latency(h))}ms</text>')
    # 표
    ty = 384
    cols = (490, 630, 760)
    w(f'    <rect x="478" y="{ty - 20}" width="400" height="{24 + 20 * len(rows)}" rx="6" fill="{WHITE}" stroke="{GRAY}" stroke-width="1"/>')
    for x, head in zip(cols, ("적중률", "평균 지연", "원본 요청(초당)")):
        w(f'    <text x="{x}" y="{ty}" font-size="12" font-weight="700">{head}</text>')
    for i, (h, a, orig) in enumerate(rows):
        y = ty + 20 * (i + 1)
        color = GREEN if h in (0.9, 0.99) else INK
        w(f'    <text x="{cols[0]}" y="{y}" font-size="12" fill="{color}">{h:.0%}</text>')
        w(f'    <text x="{cols[1]}" y="{y}" font-size="12" fill="{color}">{num(a)}ms</text>')
        w(f'    <text x="{cols[2]}" y="{y}" font-size="12" fill="{color}">{orig:.2f}</text>')
    w(f'    <text x="478" y="{ty + 20 * len(rows) + 34}" font-size="12" fill="{GREEN}">90% → 99%: 평균은 4.9ms → 1.39ms, 원본 요청은 10분의 1</text>')
    w('  </g>')
    w('</svg>')
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    out = Path(__file__).with_suffix(".svg")
    out.write_text(build(), encoding="utf-8")
    print("wrote", out.name)
