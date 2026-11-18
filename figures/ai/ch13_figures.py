"""13장 그림(원고 content/ai/ch13_시퀀스와_RNN.md). figures.py가 읽어 FIGURES에 합친다.

규약: 이 파일은 import 없이 FIGURES만 둔다. 함수는 인수 g(실행 중인 figures.py 모듈)를 받아
g.INK·g.canvas·g.save처럼 늘 g.로 읽는다. 필요한 라이브러리는 함수 안에서 import한다.
학습·측정 수치는 원고의 sample 출력(작성 PC, 2026-11-18)을 상수로 옮겼고, 출처 절과 블록을 함수마다 적었다.
"""

# 원고 13-5절 "측정" sample(check_snippets 블록 27)과 13-7절 ⑧ sample(블록 47): 첫 입력 기울기, 시드 0·1·2
# (MAN-13-A02 반영 뒤 재측정: 입력은 시드별 전용 생성기라 같은 시드의 RNN·LSTM이 같은 입력을 받는다)
GRAD = {
    "RNN": {5: [1.2e-01, 2.0e-01, 9.1e-02], 10: [2.9e-03, 6.5e-03, 5.2e-03],
            20: [5.8e-06, 7.0e-06, 4.2e-06], 40: [3.3e-11, 3.4e-11, 6.9e-12]},
    "LSTM": {5: [4.0e-02, 6.4e-02, 6.1e-02], 10: [3.2e-03, 7.9e-03, 4.9e-03],
             20: [1.7e-05, 7.7e-05, 4.6e-05], 40: [8.5e-10, 9.2e-09, 6.7e-09]},
}
# 원고 13-8절 ⑥ sample(블록 61): 기억 과제 평가 정확도, 시드 0·1·2
MEMORY = {
    "RNN": {5: [1.0, 1.0, 1.0], 10: [1.0, 0.771, 0.703], 20: [0.828, 0.104, 0.808]},
    "LSTM": {5: [1.0, 1.0, 1.0], 10: [0.694, 1.0, 1.0], 20: [0.097, 0.110, 0.094]},
}
# 원고 13-10절 "같은 분할에서 비교하고, 테스트는 한 번" sample(블록 86): (검증, 테스트)
NSMC = [("최빈 라벨", 0.501, 0.496), ("단어 주머니\n+로지스틱(C=1)", 0.689, 0.682),
        ("평균 임베딩\n(lr=0.003)", 0.686, 0.676), ("LSTM\n(lr=0.01)", 0.652, 0.661)]
# 원고 13-6절 첫 코드 블록의 ids_pad (B, L) = (3, 5)
IDS_PAD = [[3, 5, 2, 0, 0], [4, 1, 0, 0, 0], [2, 2, 6, 1, 3]]


def _cell(g, ax, x, y, w, h, text, fc, ec=None, size=10, bold=False, hatch=None):
    ax.add_patch(g.plt.Rectangle((x, y), w, h, fc=fc, ec=ec or g.FILL["edge"], lw=1.2, hatch=hatch))
    if text != "":
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=g.INK,
                fontweight="bold" if bold else "normal")


def _sub(g, ax, x, y, base, sub, size=12):
    """아래 첨자에 빼기가 든 기호(c_{t-1}). mathtext의 빼기(U+2212)는 Malgun Gothic에 없어 글자 둘로 쓴다."""
    ax.text(x, y, f"${base}$", fontsize=size, va="center", color=g.INK)
    ax.text(x + 0.12, y - 0.07, sub, fontsize=size * 0.7, va="center", color=g.INK)


def _log_ticks(ax, lo, hi):
    """로그 눈금을 1e-12처럼 ASCII로 적는다(mathtext 빼기 기호가 깨지지 않게, figures.py log_c_ticks와 같은 이유)."""
    ticks = [10.0 ** k for k in range(lo, hi + 1, 2)]
    ax.set_yticks(ticks); ax.set_yticklabels([f"1e{k}" if k else "1" for k in range(lo, hi + 1, 2)], fontsize=9.5)
    ax.minorticks_off()


def _circle(g, ax, x, y, text, r=0.22, size=13):
    ax.add_patch(g.plt.Circle((x, y), r, fc=g.FILL["faint"], ec=g.INK, lw=1.4))
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=g.INK)


def right_reading(g):
    """원고 13-2절: 단어 다섯 개를 왼쪽부터 읽으며 같은 상자(같은 가중치)가 요약(은닉 상태)을 넘긴다."""
    words = ["철수", "가", "영희", "를", "도왔다"]
    fig, ax = g.canvas(11.6, 3.8)
    x0, step, bw, by, bh = 1.3, 1.75, 1.05, 1.55, 0.85
    ax.text(0.25, by + bh / 2, "$h_0=0$", fontsize=10.5, va="center", color=g.MUTED)
    g.arrow(ax, (0.95, by + bh / 2), (x0 - 0.04, by + bh / 2), color=g.MUTED)
    for k, w in enumerate(words):
        x = x0 + k * step
        g.box(ax, x, by, bw, bh, "같은\n가중치", fc=g.FILL["blue"], size=10)
        ax.text(x + bw / 2, 0.45, w, ha="center", va="center", fontsize=12, fontweight="bold", color=g.INK)
        g.arrow(ax, (x + bw / 2, 0.7), (x + bw / 2, by - 0.04))
        if k < len(words) - 1:
            g.arrow(ax, (x + bw + 0.04, by + bh / 2), (x + step - 0.04, by + bh / 2), color=g.BLUE)
            ax.text(x + bw + (step - bw) / 2, by + bh / 2 + 0.2, f"$h_{k + 1}$", ha="center", fontsize=11,
                    color=g.BLUE)
    xe = x0 + 4 * step + bw
    g.arrow(ax, (xe + 0.04, by + bh / 2), (xe + 0.6, by + bh / 2), color=g.BLUE)
    ax.text(xe + 0.32, by + bh / 2 + 0.2, "$h_5$", ha="center", fontsize=11, color=g.BLUE)
    g.box(ax, xe + 0.65, by + 0.05, 1.25, bh - 0.1, "판단\n(분류)", fc=g.FILL["green"], size=10.5, bold=True)
    ax.text(0.25, 3.4, "왼쪽에서 오른쪽으로 한 단어씩 읽으며 요약(은닉 상태 h)을 오른쪽으로 넘긴다",
            fontsize=10.5, color=g.INK)
    ax.text(0.25, 3.0, "다섯 상자는 모두 같은 가중치를 쓴다(같은 색). 마지막 요약으로 판단한다.",
            fontsize=10, color=g.MUTED)
    g.save(fig, "ch13_오른쪽읽기")


def embedding_lookup(g):
    """원고 13-3절 첫 코드 블록: "나는 사과 를 먹었다"의 ID [1, 5, 2, 3], V=7, E=3, torch.manual_seed(0)의 Embedding."""
    import matplotlib.colors as mcolors
    import torch
    from torch import nn
    torch.manual_seed(0)
    W = nn.Embedding(7, 3).weight.detach().numpy()            # 원고와 같은 시드·같은 크기
    ids = [1, 5, 2, 3]
    words = ["나는", "사과", "를", "먹었다"]
    vocab = ["0 패딩", "1 나는", "2 를", "3 먹었다", "4 바나나", "5 사과", "6 샀다"]
    palette = ["#a0aec0", "#3182ce", "#38a169", "#d69e2e", "#805ad5", "#e53e3e", "#dd6b20"]
    color = [mcolors.to_rgba(c, 0.32) for c in palette]
    cw, ch = 0.42, 0.42
    fig, ax = g.canvas(11.5, 4.6)
    top = 3.75
    # 원-핫 (4, 7)
    ox = 1.25
    ax.text(ox, top + 0.3, "원-핫 (4×7)", fontsize=10.5, fontweight="bold", color=g.INK)
    for r, i in enumerate(ids):
        ax.text(ox - 0.1, top - (r + 0.5) * ch, words[r], ha="right", va="center", fontsize=10, color=g.INK)
        for c in range(7):
            _cell(g, ax, ox + c * cw, top - (r + 1) * ch, cw, ch, "1" if c == i else "0",
                  color[i] if c == i else g.FILL["faint"], bold=(c == i))
    for c in range(7):
        ax.text(ox + (c + 0.5) * cw, top - 4 * ch - 0.2, str(c), ha="center", fontsize=9, color=g.MUTED)
    ax.text(ox + 3.5 * cw, top - 4 * ch - 0.5, "열 번호 = ID", ha="center", fontsize=9, color=g.MUTED)
    ax.text(ox + 7 * cw + 0.3, top - 2 * ch, "@", fontsize=16, ha="center", va="center", color=g.INK)
    # 가중치 (7, 3)
    wx, wcw = ox + 7 * cw + 1.45, 0.62
    ax.text(wx, top + 0.3, "가중치 (7×3)", fontsize=10.5, fontweight="bold", color=g.INK)
    for r in range(7):
        ax.text(wx - 0.1, top - (r + 0.5) * ch, vocab[r], ha="right", va="center", fontsize=9, color=g.INK)
        for c in range(3):
            _cell(g, ax, wx + c * wcw, top - (r + 1) * ch, wcw, ch, f"{W[r, c]:.2f}".replace("−", "-"), color[r], size=9)
    rx = wx + 3 * wcw + 0.3
    ax.text(rx + 0.2, top - 2 * ch, "=", fontsize=16, ha="center", va="center", color=g.INK)
    # 결과 (4, 3)
    rx += 0.55
    ax.text(rx, top + 0.3, "결과 (4×3)", fontsize=10.5, fontweight="bold", color=g.INK)
    for r, i in enumerate(ids):
        for c in range(3):
            _cell(g, ax, rx + c * wcw, top - (r + 1) * ch, wcw, ch, f"{W[i, c]:.2f}", color[i], size=9)
        ax.text(rx + 3 * wcw + 0.1, top - (r + 0.5) * ch, f"= {i}번 행", va="center", fontsize=9.5, color=g.INK)
    ax.text(0.2, 0.25, "원-핫의 1이 가리키는 가중치 행이 그대로 결과 행이 된다: 곱셈 = 행 하나 고르기 = nn.Embedding 조회",
            fontsize=10, color=g.MUTED)
    g.save(fig, "ch13_임베딩조회")


def time_unroll(g):
    """원고 13-5절: 순환 층을 네 시점으로 펼치면 같은 W_h가 시점 사이 화살표마다 쓰인다."""
    from matplotlib.patches import FancyArrowPatch
    fig, ax = g.canvas(12, 4.2)
    # 왼쪽: 접힌 순환 층
    g.box(ax, 0.6, 1.7, 1.0, 0.8, "$h$", fc=g.FILL["blue"], size=14)
    ax.add_patch(FancyArrowPatch((1.45, 2.5), (0.75, 2.5), connectionstyle="arc3,rad=1.6", arrowstyle="-|>",
                                 mutation_scale=14, color=g.BLUE, lw=1.6))
    ax.text(1.1, 3.35, "$W_h$", ha="center", fontsize=12, color=g.BLUE)
    ax.text(1.1, 0.45, "$x$", ha="center", va="center", fontsize=13, color=g.INK)
    g.arrow(ax, (1.1, 0.7), (1.1, 1.66))
    ax.text(1.25, 1.1, "$W_x$", fontsize=11, color=g.INK)
    ax.text(1.95, 2.1, "=", fontsize=20, ha="center", va="center", color=g.INK)
    ax.text(0.3, 3.85, "순환 층", fontsize=10.5, fontweight="bold", color=g.INK)
    ax.text(3.0, 3.85, "시간축으로 펼친 모습: 칸 사이 화살표가 모두 같은 $W_h$", fontsize=10.5,
            fontweight="bold", color=g.INK)
    # 오른쪽: 펼친 네 칸
    x0, step = 3.6, 1.85
    ax.text(2.95, 2.1, "$h_0=0$", fontsize=10, va="center", ha="right", color=g.MUTED)
    for k in range(4):
        x = x0 + k * step
        g.box(ax, x, 1.7, 1.0, 0.8, f"$h_{k + 1}$", fc=g.FILL["blue"], size=13)
        ax.text(x + 0.5, 0.45, f"$x_{k + 1}$", ha="center", va="center", fontsize=13, color=g.INK)
        g.arrow(ax, (x + 0.5, 0.7), (x + 0.5, 1.66))
        ax.text(x + 0.62, 1.1, "$W_x$", fontsize=10.5, color=g.INK)
        xa = x - step + 1.0 if k else 3.0
        g.arrow(ax, (xa + 0.04, 2.1), (x - 0.04, 2.1), color=g.BLUE)
        ax.text((xa + x) / 2, 2.25, "$W_h$", ha="center", fontsize=11, color=g.BLUE)
    xe = x0 + 3 * step + 1.0
    g.arrow(ax, (xe + 0.04, 2.1), (xe + 0.55, 2.1))
    g.box(ax, xe + 0.6, 1.75, 0.9, 0.7, "손실", fc=g.FILL["red"], size=11, bold=True)
    g.arrow(ax, (xe + 0.5, 3.0), (x0 + 0.2, 3.0), color=g.RED, ls="--")
    ax.text((xe + x0) / 2 + 0.3, 3.15, "역전파: 가로 화살표를 거꾸로 따라간다", ha="center", fontsize=10, color=g.RED)
    g.save(fig, "ch13_시간펼치기")


def grad_length(g):
    """원고 13-5절·13-7절 ⑧: 첫 입력 기울기(로그 축) vs 길이. 값은 GRAD(블록 27·47의 sample)."""
    import numpy as np
    fig, ax = g.plt.subplots(figsize=(7.6, 4.4), dpi=200)
    Ts = [5, 10, 20, 40]
    means = {}
    for (name, color, mk, dx) in [("RNN", g.BLUE, "o", -0.6), ("LSTM", g.RED, "s", 0.6)]:
        m = [float(np.mean(GRAD[name][T])) for T in Ts]
        means[name] = m
        for T in Ts:
            ax.scatter([T + dx] * 3, GRAD[name][T], color=color, marker=mk, s=26, alpha=0.75, zorder=3)
        lab = "RNN" if name == "RNN" else "LSTM(기본 초기화)"
        ax.plot(Ts, m, color=color, lw=2.2, marker=mk, ms=7, label=f"{lab}: {m[0]:.2g} → {m[-1]:.1e}", zorder=2)
    ax.set_yscale("log")
    ax.set_ylim(1e-12, 1)
    _log_ticks(ax, -12, 0)
    ax.set_xticks(Ts)
    ax.set_xlabel("길이 T"); ax.set_ylabel("첫 입력 기울기 노름의 배치 평균 (로그 축)")
    ax.grid(True, lw=0.6, which="major")
    ax.legend(fontsize=10, loc="lower left")
    ax.set_title("첫 입력 기울기와 길이 (점: 시드 0·1·2, 선: 시드 평균, 작성 PC 실측)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch13_기울기_길이")
    return means


def padding_trap(g):
    """원고 13-6절 첫 코드 블록의 ids_pad: 마지막 실제 시점(lengths-1 = 2, 1, 4)과 [:, -1](시점 4)."""
    fig, ax = g.canvas(9, 4.1)
    cw, ch, x0, top = 0.95, 0.62, 2.3, 3.2
    for c in range(5):
        ax.text(x0 + (c + 0.5) * cw, top + 0.22, f"시점 {c}", ha="center", fontsize=10, color=g.INK)
    for r, row in enumerate(IDS_PAD):
        n = sum(v != 0 for v in row)
        ax.text(x0 - 0.15, top - (r + 0.5) * ch, f"문장 {r} (길이 {n})", ha="right", va="center", fontsize=10,
                color=g.INK)
        y = top - (r + 1) * ch
        for c, v in enumerate(row):
            if v:
                _cell(g, ax, x0 + c * cw, y, cw, ch, str(v), g.FILL["blue"], bold=True, size=11)
            else:
                _cell(g, ax, x0 + c * cw, y, cw, ch, "0", g.FILL["faint"], ec=g.MUTED, hatch="///", size=10)
                ax.annotate("", (x0 + c * cw + 0.2, y + ch - 0.08), (x0 + c * cw - 0.2, y + ch - 0.08),
                            arrowprops=dict(arrowstyle="->", color=g.RED, lw=1.2))
        last = n - 1
        ax.add_patch(g.plt.Rectangle((x0 + last * cw + 0.04, y + 0.04), cw - 0.08, ch - 0.08, fill=False,
                                     ec=g.GREEN, lw=2.6))
        ax.add_patch(g.plt.Rectangle((x0 + 4 * cw, y), cw, ch, fill=False, ec=g.RED, lw=2.2, ls="--"))
    ax.text(0.2, 0.95, "초록 실선: 마지막 실제 시점 lengths - 1 = [2, 1, 4]", fontsize=10.5, color=g.GREEN,
            fontweight="bold")
    ax.text(0.2, 0.55, "빨강 점선: output[:, -1] = 모든 문장의 시점 4 (문장 0·1에서는 패딩)", fontsize=10.5,
            color=g.RED, fontweight="bold")
    ax.text(0.2, 0.15, "빗금 = 패딩 0. 칸 위 작은 화살표: 패딩 시점에서도 상태가 갱신된다", fontsize=10, color=g.MUTED)
    g.save(fig, "ch13_패딩_함정")


def lstm_cell(g):
    """원고 13-7절 ③④: 셀 상태 경로(곱하기·더하기만)와 세 게이트·후보."""
    fig, ax = g.canvas(11, 5.3)
    ax.add_patch(g.plt.Rectangle((1.3, 0.55), 8.2, 3.95, fill=False, ec=g.MUTED, lw=1.4, ls="--"))
    yc = 3.75
    # 셀 상태 경로
    _sub(g, ax, 0.35, yc, "c", "t-1")
    g.arrow(ax, (0.95, yc), (3.08, yc), color=g.GREEN)
    _circle(g, ax, 3.3, yc, r"$\odot$")
    g.arrow(ax, (3.52, yc), (5.58, yc), color=g.GREEN)
    _circle(g, ax, 5.8, yc, "+")
    g.arrow(ax, (6.02, yc), (10.4, yc), color=g.GREEN)
    ax.text(10.45, yc, "$c_t$", fontsize=12, va="center", color=g.INK)
    ax.text(4.55, yc + 0.32, "셀 상태 경로: 곱하기와 더하기만", ha="center", fontsize=10.5, color=g.GREEN,
            fontweight="bold")
    # 입력: h_{t-1}, x_t → 아래 가로선
    yb = 0.95
    _sub(g, ax, 0.2, yb, "h", "t-1")
    ax.text(0.62, yb, ", $x_t$", fontsize=12, va="center", color=g.INK)
    ax.plot([1.2, 7.4], [yb, yb], color=g.INK, lw=1.6)
    gates = [(3.3, "f 망각", g.FILL["red"]), (4.65, "i 입력", g.FILL["blue"]),
             (6.0, "g 후보", g.FILL["yellow"]), (7.4, "o 출력", g.FILL["green"])]
    for x, name, fc in gates:
        g.arrow(ax, (x, yb), (x, 1.43))
        fn = "tanh" if name.startswith("g") else r"$\sigma$"
        g.box(ax, x - 0.5, 1.45, 1.0, 0.75, f"{fn}\n{name}", fc=fc, size=10.5)
    g.arrow(ax, (3.3, 2.22), (3.3, yc - 0.24))                 # f → ⊙
    _circle(g, ax, 5.3, 2.85, r"$\odot$")                       # i ⊙ g
    g.arrow(ax, (4.75, 2.22), (5.13, 2.7))
    g.arrow(ax, (5.9, 2.22), (5.47, 2.7))
    g.arrow(ax, (5.3, 3.07), (5.6, yc - 0.2))
    ax.text(4.35, 2.95, r"$i \odot g$", fontsize=11, color=g.INK)
    # 출력: c_t → tanh → ⊙ o → h_t
    g.arrow(ax, (8.75, yc), (8.75, 3.27))
    g.box(ax, 8.3, 2.7, 0.9, 0.55, "tanh", fc=g.FILL["faint"], size=10.5)
    g.arrow(ax, (8.75, 2.68), (8.75, 2.07))
    _circle(g, ax, 8.75, 1.85, r"$\odot$")
    g.arrow(ax, (7.9, 1.85), (8.53, 1.85))
    g.arrow(ax, (8.97, 1.85), (10.4, 1.85), color=g.BLUE)
    ax.text(10.45, 1.85, "$h_t$", fontsize=12, va="center", color=g.BLUE)
    ax.text(0.2, 5.0, r"LSTM 한 시점: 세 게이트($\sigma$)와 후보(tanh), 네 가중치 묶음", fontsize=10.5,
            fontweight="bold", color=g.INK)
    g.save(fig, "ch13_LSTM_셀")


def memory_task(g):
    """원고 13-8절 ⑥: 기억 과제 평가 정확도(시드 0·1·2). 값은 MEMORY(블록 61의 sample)."""
    import numpy as np
    fig, ax = g.plt.subplots(figsize=(7.4, 4.4), dpi=200)
    Ts = [5, 10, 20]
    pos = {5: 0, 10: 1, 20: 2}
    for name, color, mk, dx in [("RNN", g.BLUE, "o", -0.15), ("LSTM", g.RED, "s", 0.15)]:
        for T in Ts:
            acc = MEMORY[name][T]
            x = pos[T] + dx
            ax.scatter([x - 0.04, x, x + 0.04], acc, color=color, marker=mk, s=40, alpha=0.85, zorder=3,
                       label=name if T == 5 else None)
            m = float(np.mean(acc))
            ax.plot([x - 0.1, x + 0.1], [m, m], color=color, lw=2.6, zorder=2)
            ax.text(x, -0.07, f"{m:.3f}", ha="center", fontsize=9.5, color=color)
    ax.axhline(0.1, color=g.MUTED, lw=1.3, ls="--")
    ax.text(-0.45, 0.13, "우연 수준 0.1", fontsize=9.5, color=g.MUTED, ha="left")
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["T=5", "T=10", "T=20"])
    ax.set_xlim(-0.5, 2.5); ax.set_ylim(-0.12, 1.08)
    ax.set_xlabel("숫자열 길이 T"); ax.set_ylabel("평가 정확도")
    ax.grid(True, axis="y", lw=0.6)
    ax.legend(fontsize=10, loc="center left")
    ax.set_title("첫 숫자 기억 과제 (점: 시드 0·1·2, 가로 막대와 숫자: 시드 평균, 작성 PC 실측)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch13_기억과제")


def nsmc_compare(g):
    """원고 13-10절: NSMC 네 모델의 검증 정확도(막대)와 테스트 정확도(점). 값은 NSMC(블록 86의 sample)."""
    fig, ax = g.plt.subplots(figsize=(7.6, 4.4), dpi=200)
    xs = list(range(len(NSMC)))
    colors = [g.MUTED, g.BLUE, g.GREEN, g.RED]
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    for x, (name, va, te), c in zip(xs, NSMC, colors):
        ax.bar(x - 0.08, va, width=0.5, color=c, alpha=0.75)
        ax.text(x - 0.08, va + 0.03, f"검증 {va:.3f}", ha="center", fontsize=10, color=g.INK, fontweight="bold")
        ax.scatter([x + 0.3], [te], color=g.INK, s=30, zorder=3)       # 막대 바로 오른쪽: 테스트
        ax.text(x + 0.3, te - 0.07, f"{te:.3f}", ha="center", fontsize=9, color=g.INK)
    handles = [Patch(fc="none", ec=g.INK, lw=1.2, label="막대: 검증 정확도"),          # 색 없는 범례(막대 색과 무관)
               Line2D([], [], marker="o", ls="none", color=g.INK, label="점: 테스트 정확도")]
    ax.axhline(0.5, color=g.MUTED, lw=1.3, ls="--")
    handles.append(Line2D([], [], ls="--", color=g.MUTED, lw=1.3, label="점선: 우연 수준 0.5"))
    ax.set_xticks(xs); ax.set_xticklabels([n for n, _, _ in NSMC], fontsize=10)
    ax.set_ylim(0, 1); ax.set_ylabel("정확도")
    ax.grid(True, axis="y", lw=0.6)
    ax.legend(handles=handles, fontsize=9.5, loc="upper left")
    ax.set_title("NSMC 감정 분류 (검증 2,000·테스트 10,000건, 시드 0, 작성 PC 실측)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch13_NSMC비교")


FIGURES = {
    "ch13_오른쪽읽기": right_reading,
    "ch13_임베딩조회": embedding_lookup,
    "ch13_시간펼치기": time_unroll,
    "ch13_기울기_길이": grad_length,
    "ch13_패딩_함정": padding_trap,
    "ch13_LSTM_셀": lstm_cell,
    "ch13_기억과제": memory_task,
    "ch13_NSMC비교": nsmc_compare,
}
