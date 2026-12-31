"""13장 그림: 참조열 1,2,3,4,1,2,5,1,2,3,4,5에서 프레임 수에 따른 FIFO·LRU 페이지 부재 수.

    python3.12 figures/cs/ch13_belady.py   # figures/cs/ch13_belady.svg를 다시 쓴다

fifo·lru는 원고 content/cs/ch13_가상_메모리와_페이징.md 13-6절과 같은 코드다.
"""
from collections import deque
from pathlib import Path

B = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
FRAMES = list(range(1, 7))


def fifo(refs, frames):
    mem, order, trace = set(), deque(), []
    for p in refs:
        if p in mem:
            trace.append("h")
            continue
        trace.append("m")
        if len(mem) == frames:
            mem.discard(order.popleft())
        mem.add(p)
        order.append(p)
    return "".join(trace)


def lru(refs, frames):
    recent, trace = [], []
    for p in refs:
        if p in recent:
            trace.append("h")
            recent.remove(p)
        else:
            trace.append("m")
            if len(recent) == frames:
                recent.pop(0)
        recent.append(p)
    return "".join(trace)


def svg():
    F = [fifo(B, f).count("m") for f in FRAMES]
    L = [lru(B, f).count("m") for f in FRAMES]
    x0, y0, w, h = 90, 320, 500, 240          # 그래프 영역: 왼쪽 아래 (x0, y0)
    def px(f):
        return x0 + (f - 1) * w / (len(FRAMES) - 1)
    def py(m):
        return y0 - m * h / 12
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 400" role="img" aria-labelledby="title desc">',
        '  <title id="title">프레임 수에 따른 FIFO와 LRU의 페이지 부재 수</title>',
        f'  <desc id="desc">참조열 1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5를 처리할 때 프레임 수 1부터 6까지의 페이지 부재 수다. '
        f'FIFO는 {", ".join(map(str, F))}로 프레임 3에서 4로 늘릴 때 9에서 10으로 올라간다. '
        f'LRU는 {", ".join(map(str, L))}로 한 번도 올라가지 않는다.</desc>',
        '  <rect width="680" height="400" rx="16" fill="#f7fafc"/>',
        '  <g font-family="system-ui, Malgun Gothic, sans-serif" fill="#1f2d3a">',
        '    <text x="24" y="36" font-size="19" font-weight="700">프레임을 늘렸는데 FIFO의 부재가 늘었다</text>',
    ]
    for m in range(0, 13, 2):
        y = py(m)
        out.append(f'    <path d="M{x0} {y:.1f} H{x0 + w}" fill="none" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'    <text x="{x0 - 10}" y="{y + 4:.1f}" text-anchor="end" font-size="12" fill="#718096">{m}</text>')
    for f in FRAMES:
        out.append(f'    <text x="{px(f):.1f}" y="{y0 + 22}" text-anchor="middle" font-size="12" fill="#718096">{f}</text>')
    out.append(f'    <path d="M{x0} {y0} H{x0 + w}" fill="none" stroke="#718096" stroke-width="1.5"/>')
    out.append(f'    <path d="M{x0} {y0} V{y0 - h}" fill="none" stroke="#718096" stroke-width="1.5"/>')
    out.append(f'    <text x="{x0 + w / 2:.0f}" y="{y0 + 46}" text-anchor="middle" font-size="13">프레임 수(개)</text>')
    out.append(f'    <text x="30" y="{y0 - h / 2:.0f}" text-anchor="middle" font-size="13" transform="rotate(-90 30 {y0 - h / 2:.0f})">페이지 부재 수(번)</text>')
    for vals, color, dash in [(F, "#c53030", ""), (L, "#2b6cb0", ' stroke-dasharray="7 5"')]:
        d = " ".join(f"{'M' if i == 0 else 'L'}{px(f):.1f} {py(v):.1f}" for i, (f, v) in enumerate(zip(FRAMES, vals)))
        out.append(f'    <path d="{d}" fill="none" stroke="{color}" stroke-width="3"{dash}/>')
        for f, v in zip(FRAMES, vals):
            out.append(f'    <circle cx="{px(f):.1f}" cy="{py(v):.1f}" r="5" fill="{color}"/>')
    out.append(f'    <text x="{px(3) - 8:.1f}" y="{py(F[2]) + 22:.1f}" text-anchor="end" font-size="13" fill="#c53030" font-weight="700">FIFO 9</text>')
    out.append(f'    <text x="{px(4) + 10:.1f}" y="{py(F[3]) - 10:.1f}" font-size="13" fill="#c53030" font-weight="700">FIFO 10</text>')
    out.append(f'    <text x="{px(4) - 10:.1f}" y="{py(L[3]) + 22:.1f}" text-anchor="end" font-size="13" fill="#2b6cb0" font-weight="700">LRU 8</text>')
    out.append('    <rect x="470" y="56" width="16" height="4" fill="#c53030"/>')
    out.append('    <text x="494" y="62" font-size="13">FIFO</text>')
    out.append('    <rect x="550" y="56" width="16" height="4" fill="#2b6cb0"/>')
    out.append('    <text x="574" y="62" font-size="13">LRU(점선)</text>')
    out.append('  </g>')
    out.append('</svg>')
    return "\n".join(out) + "\n", F, L


if __name__ == "__main__":
    text, F, L = svg()
    Path(__file__).with_name("ch13_belady.svg").write_text(text, encoding="utf-8", newline="\n")
    print("FIFO", F)
    print("LRU ", L)
