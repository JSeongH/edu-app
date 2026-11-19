"""13장 그림(원고 content/ai/ch13_시퀀스와_RNN.md). figures.py가 읽어 FIGURES에 합친다.

규약: 이 파일은 import 없이 FIGURES만 둔다. 함수는 인수 g(실행 중인 figures.py 모듈)를 받아
g.INK·g.canvas·g.save처럼 늘 g.로 읽는다. 필요한 라이브러리는 함수 안에서 import한다.
빼기 기호는 ASCII '-'로 쓴다(Malgun Gothic에 U+2212 글리프가 없다). 아래첨자는 mathtext로 쓴다.
"""

# 원고 13-5절 sample: first_last_grad(nn.RNN, T, seed)의 첫 입력 기울기(시드 0·1·2, T = 5, 10, 20, 40)
RNN_FIRST = {0: [1.2e-01, 2.9e-03, 5.8e-06, 3.3e-11],
             1: [2.0e-01, 6.5e-03, 7.0e-06, 3.4e-11],
             2: [9.1e-02, 5.2e-03, 4.2e-06, 6.9e-12]}
# 원고 13-7절 sample: first_last_grad(nn.LSTM, T, seed)의 첫 입력 기울기
LSTM_FIRST = {0: [4.0e-02, 3.2e-03, 1.7e-05, 8.5e-10],
              1: [6.4e-02, 7.9e-03, 7.7e-05, 9.2e-09],
              2: [6.1e-02, 4.9e-03, 4.6e-05, 6.7e-09]}
# 원고 13-7절 sample: ideal_first_grad(T)(이상화 LSTM, 시드 0)
IDEAL_FIRST = [1.7334, 1.7334, 1.7334, 1.7334]
# 원고 13-8절 "같은 조건에서 RNN과 LSTM 비교" sample: 평가 정확도, 시드 0·1·2 순서
MEMORY_ACC = {(5, "RNN"): [1.0, 1.0, 1.0], (5, "LSTM"): [1.0, 1.0, 1.0],
              (10, "RNN"): [0.2, 0.9, 1.0], (10, "LSTM"): [1.0, 1.0, 1.0],
              (20, "RNN"): [0.56, 0.66, 0.19], (20, "LSTM"): [0.1, 0.1, 0.09]}
# 원고 13-10절 "같은 분할·어휘·절단에서 비교" sample: 검증 정확도
NSMC_ACC = [("최빈 라벨", [0.501]),
            ("단어 주머니\n+ 로지스틱(C=1)", [0.689]),
            ("평균 임베딩", [0.686, 0.689, 0.69]),
            ("임베딩 + LSTM", [0.652, 0.664, 0.678])]


def _vec(g, ax, x, y, n=3, fill="blue", zero=False, w=0.13):
    """작은 벡터(칸 n개)를 (x, y) 왼쪽 아래 기준으로 그린다. zero면 칸마다 0."""
    for k in range(n):
        ax.add_patch(g.plt.Rectangle((x + k * w, y), w, w, fc=g.FILL["faint" if zero else fill],
                                     ec=g.MUTED if zero else g.BLUE, lw=0.9))
        if zero:
            ax.text(x + (k + 0.5) * w, y + w / 2, "0", ha="center", va="center", fontsize=6.5, color=g.INK)


def read_left_to_right(g):
    """원고 13-2절: 단어를 왼쪽부터 하나씩 읽으며 같은 상자가 요약(은닉 상태)을 갱신한다."""
    words = ["철수", "가", "영희", "를", "도왔다"]
    fig, ax = g.canvas(11.2, 4.1)
    bw, bh, by = 1.2, 0.9, 1.5                                   # box width, height, bottom
    xs = [1.7 + i * 1.75 for i in range(len(words))]
    mid = by + bh / 2
    for i, (x, w) in enumerate(zip(xs, words)):
        ax.text(x, 3.15, w, ha="center", va="center", fontsize=13, fontweight="bold", color=g.INK)
        g.arrow(ax, (x, 2.9), (x, by + bh + 0.03), color=g.MUTED)
        g.box(ax, x - bw / 2, by, bw, bh, "같은 가중치", fc=g.FILL["blue"], ec=g.BLUE, size=10.5)
        if i + 1 < len(words):                                   # summary passed to the next box
            g.arrow(ax, (x + bw / 2, mid), (xs[i + 1] - bw / 2, mid), color=g.INK)
            _vec(g, ax, x + bw / 2 + 0.085, mid + 0.07)
            ax.text(x + 0.875, mid - 0.25, f"$h_{i + 1}$", ha="center", fontsize=10, color=g.INK)
    # h0 = 0 on the left
    _vec(g, ax, 0.42, mid + 0.07, zero=True)
    g.arrow(ax, (0.3, mid), (xs[0] - bw / 2, mid), color=g.INK)
    ax.text(0.62, mid - 0.25, "$h_0$ = 0", ha="center", fontsize=10, color=g.INK)
    # last summary goes to Linear
    xl = xs[-1] + bw / 2
    ax.plot([xl, 10.25], [mid, mid], color=g.RED, lw=1.8)
    g.arrow(ax, (10.25, mid), (10.25, 2.72), color=g.RED)
    _vec(g, ax, xl + 0.12, mid + 0.07, fill="red")
    ax.text(xl + 0.32, mid - 0.25, "$h_5$", ha="center", fontsize=10, color=g.RED)
    g.box(ax, 9.7, 2.75, 1.1, 0.55, "Linear", fc=g.FILL["red"], ec=g.RED, size=11)
    ax.text(10.25, 3.62, "분류 점수", ha="center", fontsize=11, fontweight="bold", color=g.RED)
    g.arrow(ax, (10.25, 3.31), (10.25, 3.5), color=g.RED)
    ax.text(0.3, 0.85, "상자는 모두 같은 가중치로 \"이전 요약 + 지금 단어\"를 받아 새 요약(은닉 상태)을 낸다.",
            fontsize=10.5, color=g.INK)
    ax.text(0.3, 0.4, "마지막 요약 $h_5$가 문장 전체를 대표한다. 같은 단어라도 앞에서 읽은 것이 다르면 요약이 달라진다.",
            fontsize=10.5, color=g.MUTED)
    ax.set_ylim(0.2, 4.0)
    g.save(fig, "ch13_오른쪽읽기")


def embedding_lookup(g):
    """원고 13-3절: "사과"(ID 5)의 원-핫 (1×7) × W (7×4) = W의 5번 행. W는 원고와 같이 seed 0의 randn(7, 4)."""
    import torch
    torch.manual_seed(0)
    W = torch.randn(7, 4)
    ids = 5
    out = (torch.eye(7)[[ids]] @ W)[0]
    assert torch.equal(out, W[ids])
    fig, ax = g.canvas(10.2, 4.8)
    num = lambda v: f"{v:.2f}".replace("−", "-")
    # one-hot (1×7)
    ow, oh, ox, oy = 0.36, 0.42, 0.3, 2.95                      # cell width, height, left, bottom
    ax.text(ox, 3.75, "\"사과\"의 원-핫 (1×7)", fontsize=11, fontweight="bold", color=g.INK)
    for k in range(7):
        on = k == ids
        ax.add_patch(g.plt.Rectangle((ox + k * ow, oy), ow, oh, fc=g.FILL["yellow" if on else "faint"],
                                     ec=g.FILL["edge"], lw=1.2))
        ax.text(ox + (k + 0.5) * ow, oy + oh / 2, "1" if on else "0", ha="center", va="center", fontsize=11,
                color=g.INK, fontweight="bold" if on else "normal")
        ax.text(ox + (k + 0.5) * ow, oy + oh + 0.12, str(k), ha="center", fontsize=8.5, color=g.MUTED)
    ax.text(ox + 3.5 * ow, oy - 0.3, "5번 칸만 1", ha="center", fontsize=9.5, color=g.MUTED)
    ax.text(3.15, oy + oh / 2, "×", fontsize=18, ha="center", va="center", color=g.INK)
    # W (7×4)
    cw, ch, mx, mtop = 0.62, 0.38, 3.75, 3.95
    ax.text(mx, mtop + 0.2, "가중치 W (7×4)", fontsize=11, fontweight="bold", color=g.INK)
    for r in range(7):
        ax.text(mx - 0.15, mtop - (r + 0.5) * ch, str(r), ha="right", va="center", fontsize=9,
                color=g.BLUE if r == ids else g.MUTED, fontweight="bold" if r == ids else "normal")
        for c in range(4):
            ax.add_patch(g.plt.Rectangle((mx + c * cw, mtop - (r + 1) * ch), cw, ch,
                                         fc=g.FILL["blue" if r == ids else "faint"], ec=g.FILL["edge"], lw=1.2))
            ax.text(mx + (c + 0.5) * cw, mtop - (r + 0.5) * ch, num(W[r, c].item()), ha="center", va="center",
                    fontsize=9, color=g.INK, fontweight="bold" if r == ids else "normal")
    row_y = mtop - (ids + 1) * ch
    ax.add_patch(g.plt.Rectangle((mx, row_y), 4 * cw, ch, fill=False, ec=g.BLUE, lw=2.2))
    ax.text(6.55, oy + oh / 2, "=", fontsize=18, ha="center", va="center", color=g.INK)
    # result (1×4)
    rx = 6.9
    ax.text(rx, 3.75, "결과 (1×4) = W의 5번 행", fontsize=11, fontweight="bold", color=g.INK)
    for c in range(4):
        ax.add_patch(g.plt.Rectangle((rx + c * cw, oy), cw, oh, fc=g.FILL["green"], ec=g.FILL["edge"], lw=1.2))
        ax.text(rx + (c + 0.5) * cw, oy + oh / 2, num(out[c].item()), ha="center", va="center", fontsize=9.5,
                color=g.INK, fontweight="bold")
    ax.add_patch(g.plt.Rectangle((rx, oy), 4 * cw, oh, fill=False, ec=g.GREEN, lw=2.2))
    g.arrow(ax, (mx + 4 * cw + 0.05, row_y + ch / 2), (rx + 0.6, oy - 0.04), color=g.BLUE)
    # direct lookup by ID
    g.box(ax, 0.3, 0.75, 1.5, 0.6, "ID 5", fc=g.FILL["yellow"], size=12, bold=True)
    g.arrow(ax, (1.82, 1.05), (mx - 0.42, row_y + ch / 2), color=g.GREEN)
    ax.text(2.0, 0.95, "곱하지 않고\nID로 5번 행을 바로 조회", fontsize=10, color=g.GREEN, va="top")
    ax.text(0.3, 0.2, "원-핫 × 행렬은 행 하나를 고르는 것과 같다. nn.Embedding은 이 조회를 하는 층이다.",
            fontsize=10.5, color=g.INK)
    ax.set_ylim(0.05, 4.4)
    g.save(fig, "ch13_임베딩조회")
    return [round(v, 4) for v in out.tolist()]


def unroll(g):
    """원고 13-5절: 순환 층(상자 하나 + 되돌아오는 화살표)을 시점 1~4로 펼친 그림. 같은 W_x·W_h·b, 역전파 방향."""
    from matplotlib.patches import FancyArrowPatch
    fig, ax = g.canvas(11.6, 5.0)
    bw, by, bh = 1.15, 1.45, 1.0
    # folded form
    g.box(ax, 0.4, by, 1.2, bh, "순환 층\n$W_x, W_h, b$", fc=g.FILL["blue"], ec=g.BLUE, size=10)
    ax.add_patch(FancyArrowPatch((1.45, by + bh), (0.55, by + bh), connectionstyle="arc3,rad=1.3",
                                 arrowstyle="-|>", mutation_scale=14, color=g.INK, lw=1.6))
    ax.text(1.0, by + bh + 0.72, "$h$를 다음 시점으로", ha="center", fontsize=9, color=g.INK)
    g.arrow(ax, (1.0, 0.75), (1.0, by - 0.03), color=g.MUTED)
    ax.text(1.0, 0.5, "$x_t$", ha="center", fontsize=11, color=g.INK)
    g.arrow(ax, (1.9, by + bh / 2), (2.7, by + bh / 2), color=g.MUTED)
    ax.text(2.3, by + bh / 2 + 0.15, "펼치면", ha="center", fontsize=10, color=g.MUTED)
    # unrolled
    xs = [3.75 + i * 1.95 for i in range(4)]
    mid = by + bh / 2
    ax.text(3.05, mid + 0.15, "$h_0$=0", ha="center", fontsize=10, color=g.INK)
    g.arrow(ax, (2.85, mid), (xs[0] - 0.02, mid), color=g.INK)
    for i, x in enumerate(xs):
        g.box(ax, x, by, bw, bh, f"시점 {i + 1}\n$W_x, W_h, b$", fc=g.FILL["blue"], ec=g.BLUE, size=10)
        g.arrow(ax, (x + bw / 2, 0.75), (x + bw / 2, by - 0.03), color=g.MUTED)
        ax.text(x + bw / 2, 0.5, f"$x_{i + 1}$", ha="center", fontsize=11, color=g.INK)
        nxt = xs[i + 1] if i + 1 < len(xs) else x + bw + 0.75
        g.arrow(ax, (x + bw + 0.02, mid), (nxt - 0.02, mid), color=g.INK)
        ax.text((x + bw + nxt) / 2, mid + 0.12, f"$h_{i + 1}$", ha="center", fontsize=10.5, color=g.INK)
    # one shared set of weights, dotted to every box
    wx, wy, ww, wh = 6.15, 4.05, 3.3, 0.55
    for x in xs:
        ax.plot([x + bw / 2, wx + ww / 2], [by + bh, wy], color=g.MUTED, lw=1.1, ls=(0, (2, 3)), zorder=1)
    g.box(ax, wx, wy, ww, wh, "가중치 한 벌: $W_x$, $W_h$, $b$", fc=g.FILL["yellow"], size=10.5)
    # backprop from right to left, above the boxes
    ax.add_patch(FancyArrowPatch((xs[-1] + bw, 3.0), (xs[0], 3.0), arrowstyle="-|>", mutation_scale=15,
                                 color=g.RED, lw=2.0, zorder=5))
    ax.text(xs[0], 3.15, "역전파: 오른쪽에서 왼쪽으로 상자를 하나씩 거슬러 간다", fontsize=9.5, color=g.RED, zorder=5,
            bbox=dict(fc=g.FILL["edge"], ec="none", pad=1.5))
    ax.text(0.4, 0.0, "같은 가중치가 L번 쓰이고, 기울기는 L개 상자를 거쳐 돌아온다(그림은 L = 4).",
            fontsize=10.5, color=g.INK)
    ax.set_ylim(-0.15, 4.75)
    g.save(fig, "ch13_시간펼치기")


def grad_vs_length(g):
    """원고 13-5·13-7절 sample: 첫 입력 기울기(배치 평균 L2 노름) vs 길이 T. 시드 0은 선, 시드 1·2는 옅은 점."""
    Ts = [5, 10, 20, 40]
    fig, ax = g.plt.subplots(figsize=(7.4, 4.6), dpi=200)
    for data, color, mk, name in [(RNN_FIRST, g.BLUE, "o", "RNN"), (LSTM_FIRST, g.RED, "s", "기본 초기화 LSTM")]:
        ax.plot(Ts, data[0], color=color, lw=2.2, marker=mk, ms=6, label=f"{name} (시드 0)")
        for s, dx in [(1, -0.5), (2, 0.5)]:
            ax.plot([t + dx for t in Ts], data[s], ls="none", marker=mk, ms=5, color=color, alpha=0.35)
    ax.plot(Ts, IDEAL_FIRST, color=g.GREEN, lw=2.2, ls="--", marker="^", ms=6, label="이상화 LSTM (실제 LSTM 아님)")
    ax.set_yscale("log")
    ax.set_ylim(1e-12, 1e1)
    exps = [1, -1, -3, -5, -7, -9, -11]
    ax.set_yticks([10.0 ** e for e in exps])
    ax.set_yticklabels([f"$10^{{{e}}}$" for e in exps])     # plain mathtext (DejaVu has the minus glyph)
    ax.minorticks_off()
    ax.set_xticks(Ts)
    ax.set_xlim(2, 43)
    ax.set_xlabel("길이 T")
    ax.set_ylabel("첫 입력의 기울기 크기 (로그 눈금)")
    ax.annotate("약 1.73으로 일정", (40, IDEAL_FIRST[-1]), (27, 0.03), fontsize=9.5, color=g.GREEN,
                arrowprops=dict(arrowstyle="->", color=g.GREEN))
    ax.annotate("$3.3 \\times 10^{-11}$", (40, RNN_FIRST[0][-1]), (30, 1e-12 * 5), fontsize=9.5, color=g.BLUE,
                arrowprops=dict(arrowstyle="->", color=g.BLUE))
    ax.annotate("$8.5 \\times 10^{-10}$", (40, LSTM_FIRST[0][-1]), (30, 3e-6), fontsize=9.5, color=g.RED,
                arrowprops=dict(arrowstyle="->", color=g.RED))
    ax.grid(True, lw=0.6)
    ax.legend(fontsize=9, loc="lower left")
    ax.set_title("길이에 따른 첫 입력 기울기 (은닉 32, 기본 초기화, 작성 PC 실측)\n옅은 점: 시드 1·2", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch13_기울기_길이")


def padding_trap(g):
    """원고 13-6절: 오른쪽 패딩 ID 배열 3줄. [:, -1]은 마지막 칸(패딩), lengths - 1은 마지막 실제 칸."""
    from matplotlib.patches import Circle
    rows = [[3, 5, 2, 0, 0], [4, 1, 6, 2, 7], [5, 2, 0, 0, 0]]
    fig, ax = g.canvas(9.6, 6.2)
    cw, ch, gap, x0 = 0.62, 0.5, 0.13, 1.4
    step = 1.6
    lengths = []
    for c in range(5):
        ax.text(x0 + c * (cw + gap) + cw / 2, 5.55, f"인덱스 {c}", ha="center", fontsize=9.5, color=g.MUTED)
    for r, ids in enumerate(rows):
        top = 4.75 - r * step                                    # top edge of the id cells
        n = sum(v != 0 for v in ids)
        lengths.append(n)
        ax.text(0.2, top - ch / 2, f"문장 {r}", va="center", fontsize=10.5, fontweight="bold", color=g.INK)
        for c, v in enumerate(ids):
            x = x0 + c * (cw + gap)
            pad = v == 0
            ax.add_patch(g.plt.Rectangle((x, top - ch), cw, ch, fc=g.GRAY if pad else g.FILL["blue"],
                                         ec=g.FILL["edge"], lw=1.2))
            ax.text(x + cw / 2, top - ch / 2, str(v), ha="center", va="center", fontsize=11,
                    color=g.MUTED if pad else g.INK)
            ax.add_patch(Circle((x + cw / 2, top + 0.27), 0.13, fc=g.FILL["yellow" if pad else "green"],
                                ec=g.INK if pad else g.GREEN, lw=1.2))
            if c > 0:
                g.arrow(ax, (x - gap - cw / 2 + 0.15, top + 0.27), (x + cw / 2 - 0.15, top + 0.27), color=g.MUTED)
        # green: last real step
        xg = x0 + (n - 1) * (cw + gap) + cw / 2
        g.arrow(ax, (xg, top - ch - 0.5), (xg, top - ch - 0.04), color=g.GREEN)
        ax.add_patch(g.plt.Rectangle((x0 + (n - 1) * (cw + gap), top - ch), cw, ch, fill=False, ec=g.GREEN, lw=2.4))
        last_col = n == len(ids)                                 # label left of the arrow when it would hit the red box
        ax.text(xg - 0.12 if last_col else xg + 0.12, top - ch - 0.38, f"lengths - 1 = {n - 1}", fontsize=9.5,
                color=g.GREEN, fontweight="bold", ha="right" if last_col else "left")
        ax.text(5.35, top - ch / 2, f"lengths = {n}", va="center", fontsize=10, color=g.INK)
    # red: last column for every row
    xr = x0 + 4 * (cw + gap)
    ax.add_patch(g.plt.Rectangle((xr - 0.06, 4.75 - 2 * step - ch - 0.06), cw + 0.12, 2 * step + ch + 0.5,
                                 fill=False, ec=g.RED, lw=2.2, ls="--"))
    g.arrow(ax, (xr + cw + 0.75, 5.55), (xr + cw + 0.1, 5.2), color=g.RED)
    ax.text(xr + cw + 0.8, 5.55, "[:, -1] = 모든 문장의 인덱스 4", fontsize=10, color=g.RED, fontweight="bold", va="center")
    # legend
    ax.add_patch(Circle((6.95, 4.0), 0.13, fc=g.FILL["green"], ec=g.GREEN, lw=1.2))
    ax.text(7.15, 4.0, "실제 단어 칸의 은닉 상태", va="center", fontsize=9.5, color=g.INK)
    ax.add_patch(Circle((6.95, 3.6), 0.13, fc=g.FILL["yellow"], ec=g.INK, lw=1.2))
    ax.text(7.15, 3.6, "패딩 칸에서도 상태가 갱신된다", va="center", fontsize=9.5, color=g.INK)
    ax.add_patch(g.plt.Rectangle((6.82, 3.07), 0.26, 0.22, fc=g.GRAY, ec=g.FILL["edge"]))
    ax.text(7.15, 3.18, "패딩 ID 0", va="center", fontsize=9.5, color=g.INK)
    ax.text(0.2, -0.15, "문장 0·2에서 [:, -1]은 패딩 칸을, lengths - 1은 마지막 실제 단어를 가리킨다.",
            fontsize=10.5, color=g.INK)
    ax.set_ylim(-0.35, 5.85)
    g.save(fig, "ch13_패딩_함정")
    return lengths


def lstm_cell(g):
    """원고 13-7절: LSTM 한 시점. 위쪽 셀 상태 길에는 곱(망각 게이트)과 덧셈만 있다."""
    from matplotlib.patches import Circle
    fig, ax = g.canvas(10.2, 5.4)
    ax.add_patch(g.plt.Rectangle((0.9, 0.85), 7.9, 3.75, fill=False, ec=g.MUTED, lw=1.2, ls=(0, (4, 3))))
    yc = 4.0                                                     # cell-state line
    xf, xp, xo = 2.45, 4.6, 7.85                                 # forget ⊙, +, output branch

    def op(x, y, s, color=None):
        ax.add_patch(Circle((x, y), 0.2, fc=g.FILL["faint"], ec=color or g.INK, lw=1.6, zorder=4))
        ax.text(x, y, s, ha="center", va="center", fontsize=12, color=color or g.INK, zorder=5)

    ax.plot([0.25, 9.75], [yc, yc], color=g.GREEN, lw=4, zorder=2)
    g.arrow(ax, (9.3, yc), (9.8, yc), color=g.GREEN)
    ax.text(0.25, yc + 0.22, "$c_{t-1}$", fontsize=12, color=g.GREEN)
    ax.text(9.4, yc + 0.22, "$c_t$", fontsize=12, color=g.GREEN)
    op(xf, yc, "$\\odot$", g.GREEN)
    op(xp, yc, "+", g.GREEN)
    ax.text((xf + xp) / 2, yc + 0.3, "셀 상태의 길: 곱과 덧셈만", ha="center", fontsize=10, color=g.GREEN)
    # gates
    gates = [("$\\sigma$", "망각 $f_t$", 1.9, "blue"), ("$\\sigma$", "입력 $i_t$", 3.25, "blue"),
             ("tanh", "후보 $g_t$", 4.6, "yellow"), ("$\\sigma$", "출력 $o_t$", 6.05, "blue")]
    gw, gh, gy = 1.1, 0.8, 1.55
    for fn, name, x, fill in gates:
        g.box(ax, x, gy, gw, gh, f"{fn}\n{name}", fc=g.FILL[fill], ec=g.BLUE if fill == "blue" else g.INK, size=10)
        g.arrow(ax, (x + gw / 2, 1.15), (x + gw / 2, gy - 0.02), color=g.MUTED)
    # inputs x_t and h_{t-1} feed every gate
    ax.plot([0.25, 6.6], [1.15, 1.15], color=g.MUTED, lw=1.6)
    ax.text(0.25, 1.3, "$h_{t-1}$", fontsize=12, color=g.INK)
    ax.plot([1.35, 1.35], [0.3, 1.15], color=g.MUTED, lw=1.6)
    ax.text(1.5, 0.35, "$x_t$", fontsize=12, color=g.INK)
    # f -> cell ⊙
    g.arrow(ax, (xf, gy + gh), (xf, yc - 0.21), color=g.BLUE)
    # i ⊙ g -> +
    xig, yig = xp, 3.05
    op(xig, yig, "$\\odot$")
    g.arrow(ax, (3.25 + gw / 2, gy + gh), (xig - 0.16, yig - 0.12), color=g.BLUE)
    g.arrow(ax, (4.6 + gw / 2, gy + gh), (xig + 0.16, yig - 0.12), color=g.INK)
    g.arrow(ax, (xig, yig + 0.2), (xp, yc - 0.21), color=g.INK)
    ax.text(xig + 0.3, yig, "$i_t \\odot g_t$", fontsize=10, color=g.INK, va="center")
    # output branch: tanh(c_t) ⊙ o_t -> h_t
    ax.plot([xo, xo], [yc, 3.4], color=g.GREEN, lw=1.6)
    g.box(ax, xo - 0.4, 2.85, 0.8, 0.5, "tanh", fc=g.FILL["yellow"], size=10)
    g.arrow(ax, (xo, 2.85), (xo, 2.18), color=g.INK)
    op(xo, 1.97, "$\\odot$")
    g.arrow(ax, (6.05 + gw / 2, gy + gh), (xo - 0.2, 2.0), color=g.BLUE)
    g.arrow(ax, (xo + 0.2, 1.97), (9.8, 1.97), color=g.RED)
    ax.text(9.3, 2.12, "$h_t$", fontsize=12, color=g.RED)
    ax.text(0.25, -0.05, "$c_t = f_t \\odot c_{t-1} + i_t \\odot g_t$,   $h_t = o_t \\odot \\tanh(c_t)$.   "
                         "셀 상태의 길에는 $W_h$ 곱과 tanh가 없다.", fontsize=10.5, color=g.INK)
    ax.set_ylim(-0.25, 4.75)
    g.save(fig, "ch13_LSTM_셀")


def memory_task(g):
    """원고 13-8절 "같은 조건에서 RNN과 LSTM 비교" sample: 길이별 평가 정확도(RNN·LSTM, 시드 0·1·2), 가로 막대는 세 시드 평균."""
    import numpy as np
    fig, ax = g.plt.subplots(figsize=(7.2, 4.4), dpi=200)
    Ts = [5, 10, 20]
    for k, T in enumerate(Ts):
        for name, dx, color, mk in [("RNN", -0.18, g.BLUE, "o"), ("LSTM", 0.18, g.RED, "s")]:
            acc = MEMORY_ACC[(T, name)]
            xs = [k + dx + j for j in (-0.06, 0.0, 0.06)]          # small spread so overlapping seeds stay visible
            ax.plot(xs, acc, ls="none", marker=mk, ms=7, color=color, alpha=0.85,
                    label=f"{name} (시드 0·1·2)" if k == 0 else None)
            m = float(np.mean(acc))
            ax.plot([k + dx - 0.12, k + dx + 0.12], [m, m], color=color, lw=2.6)
    ax.axhline(0.1, color=g.MUTED, lw=1.2, ls="--")
    ax.text(-0.45, 0.125, "찍기 수준 0.1", fontsize=9, color=g.MUTED)
    ax.annotate("LSTM 세 시드 모두 학습 실패\n(평가 손실 2.31, log 10 근처)", (2.18, 0.1), (1.05, 0.3), fontsize=9,
                color=g.RED, arrowprops=dict(arrowstyle="->", color=g.RED))
    ax.annotate("RNN 0.20·0.90·1.00", (0.82, 0.2), (0.25, 0.45), fontsize=9, color=g.BLUE,
                arrowprops=dict(arrowstyle="->", color=g.BLUE))
    ax.set_xticks(range(len(Ts)))
    ax.set_xticklabels([f"T = {T}" for T in Ts])
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylim(0, 1.08)
    ax.set_xlabel("길이 T (정답은 첫 숫자)")
    ax.set_ylabel("평가 정확도")
    ax.grid(True, axis="y", lw=0.6)
    ax.legend(fontsize=9, loc="center left")
    ax.set_title("첫 숫자 기억 과제 (1,500스텝, 가로 막대 = 세 시드 평균, 작성 PC 실측)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch13_기억과제")


def nsmc_compare(g):
    """원고 13-10절 sample: NSMC 검증 정확도. 시드 3개인 모델은 막대 = 평균, 점 = 시드별 값."""
    import numpy as np
    fig, ax = g.plt.subplots(figsize=(7.2, 4.4), dpi=200)
    colors = [g.MUTED, g.BLUE, g.GREEN, g.RED]
    fills = ["faint", "blue", "green", "red"]
    means = []
    for k, ((name, accs), color, fill) in enumerate(zip(NSMC_ACC, colors, fills)):
        m = float(np.mean(accs))
        means.append(round(m, 3))
        ax.bar(k, m - 0.4, bottom=0.4, width=0.6, color=g.FILL[fill], edgecolor=color, lw=1.6)
        if len(accs) > 1:
            ax.plot([k - 0.12, k, k + 0.12], accs, ls="none", marker="o", ms=6, color=color)
            label = f"평균 {m:.3f}\n(" + ", ".join(f"{a:.3f}" for a in accs) + ")"
        else:
            label = f"{m:.3f}"
        ax.text(k, max(accs) + 0.008, label, ha="center", va="bottom", fontsize=8.5, color=g.INK)
    ax.axhline(0.5, color=g.MUTED, lw=1.2, ls="--")
    ax.text(-0.42, 0.493, "찍기 수준 0.5", va="top", fontsize=9, color=g.MUTED)
    ax.set_xticks(range(len(NSMC_ACC)))
    ax.set_xticklabels([n if k < 2 else n + "\n(시드 0·1·2)" for k, (n, _) in enumerate(NSMC_ACC)], fontsize=9.5)
    ax.set_ylim(0.4, 0.76)
    ax.set_ylabel("검증 정확도")
    ax.grid(True, axis="y", lw=0.6)
    ax.set_title("NSMC 검증 정확도 (훈련 6,000 / 검증 2,000, 어휘 3,002, 30단어, 작성 PC 실측)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch13_NSMC비교")
    return means


FIGURES = {
    "ch13_오른쪽읽기": read_left_to_right,
    "ch13_임베딩조회": embedding_lookup,
    "ch13_시간펼치기": unroll,
    "ch13_기울기_길이": grad_vs_length,
    "ch13_패딩_함정": padding_trap,
    "ch13_LSTM_셀": lstm_cell,
    "ch13_기억과제": memory_task,
    "ch13_NSMC비교": nsmc_compare,
}
