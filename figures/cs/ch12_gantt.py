"""12장 핵심 그림: 같은 작업 묶음 W를 네 스케줄러로 실행한 간트 차트.

    python3.12 figures/cs/ch12_gantt.py   # figures/cs/ch12_gantt.svg를 다시 쓴다

스케줄러 코드는 원고 content/cs/ch12_CPU_스케줄링.md 12-2~5절과 같다. 그림의 숫자는 이 코드로 계산한다.
"""
from collections import deque
from pathlib import Path

W = [("A", 0, 6), ("B", 1, 3), ("C", 2, 1), ("D", 3, 4)]


def add(seg, name, start, end):
    if seg and seg[-1][0] == name and seg[-1][2] == start:
        seg[-1] = (name, seg[-1][1], end)
    else:
        seg.append((name, start, end))


def metrics(jobs, seg):
    table = {}
    for name, arrival, burst in jobs:
        mine = [s for s in seg if s[0] == name]
        first = min(s[1] for s in mine)
        done = max(s[2] for s in mine)
        table[name] = (done - arrival, done - arrival - burst, first - arrival)
    return table


def averages(jobs, seg):
    table = metrics(jobs, seg)
    return [sum(v[i] for v in table.values()) / len(table) for i in range(3)]


def fcfs(jobs):
    t, seg = 0, []
    for name, arrival, burst in sorted(jobs, key=lambda j: (j[1], j[0])):
        t = max(t, arrival)
        add(seg, name, t, t + burst)
        t += burst
    return seg


def sjf(jobs):
    left = sorted(jobs, key=lambda j: (j[1], j[0]))
    t, seg = 0, []
    while left:
        ready = [j for j in left if j[1] <= t]
        if not ready:
            t = left[0][1]
            continue
        j = min(ready, key=lambda j: (j[2], j[1], j[0]))
        add(seg, j[0], t, t + j[2])
        t += j[2]
        left.remove(j)
    return seg


def stcf(jobs):
    remaining = {name: burst for name, _, burst in jobs}
    t, seg = 0, []
    while any(remaining.values()):
        ready = [(remaining[n], a, n) for n, a, _ in jobs if a <= t and remaining[n] > 0]
        if ready:
            _, _, n = min(ready)
            add(seg, n, t, t + 1)
            remaining[n] -= 1
        t += 1
    return seg


def rr(jobs, q):
    order = sorted(jobs, key=lambda j: (j[1], j[0]))
    remaining = {name: burst for name, _, burst in jobs}
    queue, t, seg, i = deque(), 0, [], 0
    while i < len(order) or queue:
        while i < len(order) and order[i][1] <= t:
            queue.append(order[i][0])
            i += 1
        if not queue:
            t = order[i][1]
            continue
        n = queue.popleft()
        run = min(q, remaining[n])
        add(seg, n, t, t + run)
        t += run
        remaining[n] -= run
        while i < len(order) and order[i][1] <= t:
            queue.append(order[i][0])
            i += 1
        if remaining[n] > 0:
            queue.append(n)
    return seg


FILL = {"A": "#bee3f8", "B": "#c6f6d5", "C": "#fefcbf", "D": "#fed7d7"}
STROKE = {"A": "#2b6cb0", "B": "#2f855a", "C": "#718096", "D": "#c53030"}
ROWS = [("FCFS", fcfs(W)), ("SJF", sjf(W)), ("STCF", stcf(W)), ("RR q=2", rr(W, 2))]


def svg():
    cell, x0, y0, rh = 30, 96, 104, 52
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 400" role="img" aria-labelledby="title desc">',
        '  <title id="title">작업 넷을 네 스케줄러로 실행한 간트 차트</title>',
    ]
    desc = ["작업 A(0초 도착, 6초), B(1초, 3초), C(2초, 1초), D(3초, 4초)를 네 방식으로 실행했다. 가로축은 0초에서 14초다."]
    for name, seg in ROWS:
        tat, _, resp = averages(W, seg)
        order = ", ".join(f"{n} {s}~{e}초" for n, s, e in seg)
        desc.append(f"{name}: {order}. 평균 반환 {tat:.2f}초, 평균 응답 {resp:.2f}초.")
    out.append(f'  <desc id="desc">{" ".join(desc)}</desc>')
    out.append('  <rect width="680" height="400" rx="16" fill="#f7fafc"/>')
    out.append('  <g font-family="system-ui, Malgun Gothic, sans-serif" fill="#1f2d3a">')
    out.append('    <text x="24" y="36" font-size="19" font-weight="700">같은 작업 넷, 스케줄러 넷</text>')
    out.append('    <text x="24" y="60" font-size="13" fill="#718096">A: 0초 도착·6초  B: 1초·3초  C: 2초·1초  D: 3초·4초</text>')
    out.append(f'    <text x="{x0 + 14 * cell + 18}" y="{y0 - 12}" font-size="12" fill="#718096">평균 반환 · 응답</text>')
    for r, (name, seg) in enumerate(ROWS):
        y = y0 + r * rh
        out.append(f'    <text x="24" y="{y + 25}" font-size="14" font-weight="700">{name}</text>')
        for n, s, e in seg:
            out.append(f'    <rect x="{x0 + s * cell}" y="{y}" width="{(e - s) * cell}" height="36" fill="{FILL[n]}" stroke="{STROKE[n]}" stroke-width="1.5"/>')
            for k in range(s, e):
                out.append(f'    <text x="{x0 + k * cell + cell // 2}" y="{y + 24}" text-anchor="middle" font-size="13">{n}</text>')
        tat, _, resp = averages(W, seg)
        out.append(f'    <text x="{x0 + 14 * cell + 18}" y="{y + 24}" font-size="14">{tat:.2f} · {resp:.2f}</text>')
    ya = y0 + len(ROWS) * rh + 4
    out.append(f'    <path d="M{x0} {ya} H{x0 + 14 * cell}" fill="none" stroke="#718096" stroke-width="1"/>')
    for k in range(0, 15):
        x = x0 + k * cell
        out.append(f'    <path d="M{x} {ya} V{ya + 6}" fill="none" stroke="#718096" stroke-width="1"/>')
        if k % 2 == 0:
            out.append(f'    <text x="{x}" y="{ya + 22}" text-anchor="middle" font-size="12" fill="#718096">{k}</text>')
    out.append(f'    <text x="{x0 + 7 * cell}" y="{ya + 42}" text-anchor="middle" font-size="12" fill="#718096">시간(초)</text>')
    out.append('  </g>')
    out.append('</svg>')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    path = Path(__file__).with_name("ch12_gantt.svg")
    path.write_text(svg(), encoding="utf-8", newline="\n")
    for name, seg in ROWS:
        print(name, [round(v, 2) for v in averages(W, seg)])
