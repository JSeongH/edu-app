"""14장 그림(원고 content/ai/ch14_트랜스포머.md). figures.py가 읽어 FIGURES에 합친다.

규약: 이 파일은 import 없이 FIGURES만 둔다. 함수는 인수 g(실행 중인 figures.py 모듈)를 받아
g.INK·g.canvas·g.save처럼 늘 g.로 읽는다. 필요한 라이브러리는 함수 안에서 import한다.
빼기 기호는 ASCII '-'로 쓴다(Malgun Gothic에 U+2212 글리프가 없다). 아래첨자·√는 mathtext로 쓴다.
측정 그림의 수치는 원고 sample 출력의 글자를 그대로 옮긴 상수다(출처 절을 상수마다 적는다).
"""

# 원고 14-3절 "손계산: 위치 3개, 길이 2" output: 위치 2의 질의, 키·값, 점수 행 2, 가중치 행 2, 출력 행 2
GLANCE_QUERY = "[1, 1]"
GLANCE_KEYS = ["[1, 0]", "[0, 2]", "[1, 1]"]
GLANCE_VALUES = ["[1, 0]", "[0, 1]", "[5, 5]"]
GLANCE_SCORES = ["1", "2", "2"]
GLANCE_WEIGHTS = [("0.155", 0.155), ("0.422", 0.422), ("0.422", 0.422)]
GLANCE_OUT = "[2.267, 2.534]"

# 원고 14-4절 sample: 최대 가중치 평균(나누기 전 / √d로 나눈 뒤), d = 4, 16, 64, 256
SCALE_D = [4, 16, 64, 256]
SCALE_BEFORE = [("0.493", 0.493), ("0.729", 0.729), ("0.866", 0.866), ("0.934", 0.934)]
SCALE_AFTER = [("0.305", 0.305), ("0.316", 0.316), ("0.319", 0.319), ("0.319", 0.319)]

# 원고 14-11절 sample: 첫 입력 기울기 / 마지막 입력 기울기, T = 5, 10, 20, 40, 시드 0·1·2
GRAD_TS = [5, 10, 20, 40]
GRAD_RATIO = {
    "RNN": {0: [7.4e-02, 4.8e-03, 8.3e-06, 7.7e-11], 1: [7.1e-02, 2.1e-03, 3.5e-06, 1.2e-11],
            2: [4.0e-02, 1.1e-03, 1.3e-06, 1.9e-12]},
    "LSTM": {0: [8.1e-02, 5.0e-03, 2.4e-05, 1.4e-09], 1: [1.2e-01, 1.6e-02, 2.0e-04, 3.7e-08],
             2: [7.8e-02, 4.8e-03, 4.4e-05, 5.4e-09]},
    "인코더 블록": {0: [5.7e-02, 3.4e-02, 1.8e-02, 8.3e-03], 1: [8.2e-02, 4.0e-02, 2.0e-02, 9.7e-03],
               2: [8.6e-02, 4.5e-02, 2.2e-02, 1.0e-02]},
}
GRAD_LAST_LABEL = {"RNN": "7.7e-11", "LSTM": "1.4e-09", "인코더 블록": "8.3e-03"}   # seed 0 at T = 40, as printed

# 원고 14-12절 sample: 평가 정확도, 시드 0·1·2 순서
FIRST_ACC = {   # "첫 숫자 기억: 길이 10·20·40"
    10: {"RNN": [0.204, 0.9, 1.0], "LSTM": [1.0, 1.0, 1.0], "트랜스포머": [1.0, 1.0, 1.0],
         "위치 없음": [0.272, 0.283, 0.274]},
    20: {"RNN": [0.557, 0.656, 0.187], "LSTM": [0.097, 0.101, 0.09], "트랜스포머": [1.0, 1.0, 1.0],
         "위치 없음": [0.221, 0.221, 0.229]},
    40: {"RNN": [0.163, 0.102, 0.122], "LSTM": [0.102, 0.111, 0.091], "트랜스포머": [1.0, 1.0, 1.0],
         "위치 없음": [0.177, 0.176, 0.175]},
}
ORDER_FREE = {10: ("0.277", 0.277), 20: ("0.222", 0.222), 40: ("0.184", 0.184)}   # "위치 없음은 어디까지" 기대값
COUNT40_ACC = {"트랜스포머": [1.0, 1.0, 1.0], "위치 없음": [1.0, 1.0, 1.0]}            # "숫자 1의 개수"
PARITY20_ACC = {"RNN": [0.513, 0.487, 0.486], "LSTM": [0.513, 0.487, 0.513],
                "트랜스포머": [0.487, 0.997, 0.998]}                                  # "패리티"

# 원고 14-13절 sample: 평가 모드 실행 시간(ms), L = 128, 256, 512, 1024
COST_L = [128, 256, 512, 1024]
COST_ENC = [("1.0", 1.0), ("2.6", 2.6), ("7.8", 7.8), ("37.8", 37.8)]
COST_LSTM = [("1.3", 1.3), ("2.7", 2.7), ("4.9", 4.9), ("9.4", 9.4)]


def _np_softmax(S):
    import numpy as np
    e = np.exp(S - S.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def _blend(g, frac):
    """FILL faint(0) -> BLUE(1) linear blend for weight cells, theme aware."""
    from matplotlib.colors import to_rgb
    a, b = to_rgb(g.FILL["faint"]), to_rgb(g.BLUE)
    return tuple(x + (y - x) * frac for x, y in zip(a, b))


def _hidden_cell(g, ax, x, y, c):
    """masked cell: background colour with two diagonal strokes (drawn, not a hatch pattern)."""
    ax.add_patch(g.plt.Rectangle((x, y), c, c, fc=g.FILL["edge"], ec=g.MUTED, lw=0.6))
    for k in (0.33, 0.67):
        ax.plot([x + c * k - c * 0.2, x + c * k + c * 0.2], [y + c * 0.2, y + c * 0.8], color=g.MUTED, lw=0.9)


def rnn_vs_attention(g):
    """원고 14-2절: 순환 층은 상자 다섯 개를 화살표 4개로 잇고, 어텐션은 모든 위치 쌍을 선 하나로 잇는다."""
    import math
    from matplotlib.patches import Circle, Arc
    fig, ax = g.canvas(11.2, 4.6)
    # left: recurrent layer
    ax.text(0.3, 4.25, "순환 층", fontsize=13, fontweight="bold", color=g.INK)
    xs = [0.55 + i * 1.0 for i in range(5)]
    bw, by, bh = 0.62, 2.0, 0.62
    for i, x in enumerate(xs):
        g.box(ax, x, by, bw, bh, "", fc=g.FILL["blue"], ec=g.BLUE)
        g.arrow(ax, (x + bw / 2, 1.2), (x + bw / 2, by - 0.03), color=g.MUTED)
        ax.text(x + bw / 2, 0.95, f"$x_{i}$", ha="center", va="center", fontsize=12, color=g.INK)
        if i < 4:
            g.arrow(ax, (x + bw + 0.02, by + bh / 2), (xs[i + 1] - 0.02, by + bh / 2), color=g.RED)
            ax.text(x + bw + 0.19, by + bh / 2 + 0.17, str(i + 1), ha="center", fontsize=9.5, color=g.RED)
    # bracket over the chain
    y_br = 3.05
    ax.plot([xs[0] + bw / 2, xs[0] + bw / 2, xs[-1] + bw / 2, xs[-1] + bw / 2],
            [by + bh + 0.1, y_br, y_br, by + bh + 0.1], color=g.RED, lw=1.3)
    ax.text((xs[0] + xs[-1] + bw) / 2, y_br + 0.15, "$x_0$에서 마지막 상자까지 화살표 4개 (T - 1개)",
            ha="center", fontsize=10.5, color=g.RED)
    ax.text(0.3, 0.3, "앞 상태를 기다려 하나씩 차례로 계산한다.", fontsize=10, color=g.MUTED)
    # divider
    ax.plot([5.75, 5.75], [0.3, 4.3], color=g.GRAY, lw=1.2)
    # right: attention
    ax.text(6.05, 4.25, "어텐션", fontsize=13, fontweight="bold", color=g.INK)
    cx, cy, r = 8.55, 2.3, 1.25
    pts = [(cx + r * math.cos(math.pi / 2 + 2 * math.pi * k / 5), cy + r * math.sin(math.pi / 2 + 2 * math.pi * k / 5))
           for k in range(5)]
    for i in range(5):
        for j in range(i + 1, 5):
            hot = (i, j) == (0, 4)
            ax.plot([pts[i][0], pts[j][0]], [pts[i][1], pts[j][1]], color=g.RED if hot else g.MUTED,
                    lw=2.4 if hot else 1.1, zorder=1)
    for k, (px, py) in enumerate(pts):
        # small self loop pointing away from the centre
        ang = math.atan2(py - cy, px - cx)
        lx, ly = px + 0.33 * math.cos(ang), py + 0.33 * math.sin(ang)
        ax.add_patch(Arc((lx, ly), 0.36, 0.36, color=g.MUTED, lw=1.1, zorder=1))
        ax.add_patch(Circle((px, py), 0.25, fc=g.FILL["blue"], ec=g.BLUE, lw=1.4, zorder=3))
        ax.text(px, py, f"$x_{k}$", ha="center", va="center", fontsize=11.5, color=g.INK, zorder=4)
    ax.text(10.15, 3.55, "위치 0 - 위치 4:\n경로 길이 1 (선 하나)", fontsize=10, color=g.RED, va="center",
            ha="left")
    ax.text(6.05, 0.3, "점수(질의 → 키 연결)의 수: 5 × 5 = 25", fontsize=10.5, color=g.INK)
    ax.set_xlim(0, 11.6)
    ax.set_ylim(0.0, 4.6)
    g.save(fig, "ch14_순환과_어텐션")


def attention_at_a_glance(g):
    """원고 14-3절 손계산의 위치 2: 질의 [1, 1] · 키 셋 → 점수 1·2·2 → 소프트맥스 0.155·0.422·0.422 → 값의 가중합."""
    fig, ax = g.canvas(11.4, 5.0)
    ky = [3.75, 2.75, 1.75]                                      # centre y of key / value rows
    # query
    g.box(ax, 0.2, 2.45, 1.35, 0.85, f"질의 (위치 2)\n{GLANCE_QUERY}", fc=g.FILL["yellow"], size=10.5, bold=True)
    # keys and dot products
    kx, kw, kh = 2.75, 1.25, 0.6
    for k, (y, key, s) in enumerate(zip(ky, GLANCE_KEYS, GLANCE_SCORES)):
        ax.plot([1.55, kx], [2.875, y], color=g.MUTED, lw=1.3, zorder=1)
        g.box(ax, kx, y - kh / 2, kw, kh, f"키 {k}  {key}", fc=g.FILL["blue"], ec=g.BLUE, size=10)
        ax.text(kx + kw + 0.12, y, f"내적 {s}", va="center", fontsize=10.5, color=g.BLUE, fontweight="bold")
    # softmax bars
    bx0, base, scale, bwid = 5.35, 1.35, 3.3, 0.42
    g.arrow(ax, (4.95, 2.75), (5.25, 2.75), color=g.INK)
    for k, (lab, w) in enumerate(GLANCE_WEIGHTS):
        x = bx0 + k * 0.62
        ax.add_patch(g.plt.Rectangle((x, base), bwid, w * scale, fc=g.FILL["green"], ec=g.GREEN, lw=1.4))
        ax.text(x + bwid / 2, base + w * scale + 0.08, lab, ha="center", va="bottom", fontsize=10, color=g.INK)
        ax.text(x + bwid / 2, base - 0.18, f"키 {k}", ha="center", va="top", fontsize=9, color=g.MUTED)
    ax.plot([bx0 - 0.08, bx0 + 2 * 0.62 + bwid + 0.08], [base, base], color=g.INK, lw=1.2)
    ax.text(bx0 + 0.83, 3.35, "소프트맥스\n합 = 1", ha="center", va="bottom", fontsize=10.5, color=g.GREEN,
            fontweight="bold")
    # values and weighted sum
    vx, vw = 7.65, 1.25
    ox, oy = 9.95, 2.75
    for k, (y, val, (lab, w)) in enumerate(zip(ky, GLANCE_VALUES, GLANCE_WEIGHTS)):
        g.box(ax, vx, y - kh / 2, vw, kh, f"값 {k}  {val}", fc=g.FILL["red"], ec=g.RED, size=10)
        ax.add_patch(g.FancyArrowPatch((vx + vw + 0.03, y), (ox - 0.05, oy), arrowstyle="-|>", mutation_scale=12,
                                       color=g.GREEN, lw=1.0 + 9 * w, zorder=2))
        ax.text(vx + vw + 0.08, y + (-0.2 if k == 2 else 0.2), f"× {lab}", fontsize=9.5,
                color=g.GREEN, ha="left", va="top" if k == 2 else "bottom")
    g.box(ax, ox, oy - 0.45, 1.3, 0.9, f"출력\n{GLANCE_OUT}", fc=g.FILL["green"], ec=g.GREEN, size=10.5, bold=True)
    # stage labels
    stages = [(3.4, "① 점수: 질의 · 키 (내적)"), (6.2, "② 비율: 소프트맥스"), (9.3, "③ 가중합: 비율 × 값")]
    for x, t in stages:
        ax.text(x, 0.55, t, ha="center", fontsize=10.5, color=g.INK)
    for a, b in [(4.75, 5.15), (7.3, 7.75)]:
        g.arrow(ax, (a, 0.62), (b, 0.62), color=g.MUTED)
    ax.text(0.2, 0.05, "점수 → 비율 → 가중합. 숫자는 14-3절 손계산과 같다.", fontsize=10, color=g.MUTED)
    ax.set_xlim(0, 11.4)
    ax.set_ylim(-0.1, 4.6)
    g.save(fig, "ch14_어텐션_한눈에")


def scaling(g):
    """원고 14-4절 sample: d별 소프트맥스 최대 가중치 평균, 나누기 전(빨강)·√d로 나눈 뒤(파랑)."""
    fig, ax = g.plt.subplots(figsize=(7.2, 4.4), dpi=200)
    ax.plot(SCALE_D, [v for _, v in SCALE_BEFORE], color=g.RED, lw=2.2, marker="o", ms=6, label="나누기 전")
    ax.plot(SCALE_D, [v for _, v in SCALE_AFTER], color=g.BLUE, lw=2.2, marker="s", ms=6,
            label="$\\sqrt{d}$로 나눈 뒤")
    for d, (lab, v) in zip(SCALE_D, SCALE_BEFORE):
        ax.text(d, v + 0.035, lab, ha="center", fontsize=9.5, color=g.RED)
    for d, (lab, v) in zip(SCALE_D, SCALE_AFTER):
        ax.text(d, v - 0.075, lab, ha="center", fontsize=9.5, color=g.BLUE)
    ax.axhline(0.1, color=g.MUTED, lw=1.2, ls="--")
    ax.text(3.4, 0.115, "고르게 볼 때 0.1", fontsize=9, color=g.MUTED)
    ax.set_xscale("log", base=2)
    ax.set_xticks(SCALE_D)
    ax.set_xticklabels([str(d) for d in SCALE_D])
    ax.minorticks_off()
    ax.set_xlim(3, 340)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("질의·키 벡터의 길이 d (로그 눈금)")
    ax.set_ylabel("최대 가중치 평균 (키 10개)")
    ax.grid(True, lw=0.6)
    ax.legend(fontsize=9.5, loc="center right")
    ax.set_title("키 10개에 대한 소프트맥스 최대 가중치의 평균 (실행 PC 관측)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch14_스케일링")


def masks(g):
    """원고 14-5절: X = default_rng(1).normal(size=(5, 4))의 자기 어텐션 가중치(√d로 나눔).
    마스크 없음 / 패딩 가리기(ids = [3, 5, 2, 0, 0]) / 인과 마스크(np.triu(k=1)). 가운데 격자 값은 14-5절 output과 같다."""
    import numpy as np
    X = np.random.default_rng(1).normal(size=(5, 4))
    S = X @ X.T / np.sqrt(4)
    pad_hide = np.broadcast_to(np.array([3, 5, 2, 0, 0]) == 0, (5, 5))
    causal = np.triu(np.ones((5, 5), dtype=bool), k=1)
    grids = [("마스크 없음", "모든 칸을 본다", np.zeros((5, 5), dtype=bool)),
             ("패딩 가리기", "위치 3·4가 패딩: 열 3·4를 가림", pad_hide),
             ("인과 마스크", "대각선 위 10칸(미래)을 가림", causal)]
    fig, ax = g.canvas(11.4, 4.9)
    c = 0.5
    for n, (title, sub, hide) in enumerate(grids):
        A = _np_softmax(np.where(hide, -np.inf, S))
        x0, top = 0.95 + n * 3.65, 3.65
        ax.text(x0 + 2.5 * c, top + 0.85, title, ha="center", fontsize=12, fontweight="bold", color=g.INK)
        ax.text(x0 + 2.5 * c, top + 0.5, sub, ha="center", fontsize=9.5, color=g.MUTED)
        for j in range(5):
            ax.text(x0 + (j + 0.5) * c, top + 0.15, str(j), ha="center", fontsize=9, color=g.MUTED)
        for i in range(5):
            ax.text(x0 - 0.15, top - (i + 0.5) * c, str(i), ha="right", va="center", fontsize=9, color=g.MUTED)
            for j in range(5):
                y = top - (i + 1) * c
                if hide[i, j]:
                    _hidden_cell(g, ax, x0 + j * c, y, c)
                else:
                    ax.add_patch(g.plt.Rectangle((x0 + j * c, y), c, c, fc=_blend(g, float(A[i, j])),
                                                 ec=g.FILL["edge"], lw=1.2))
        ax.add_patch(g.plt.Rectangle((x0, top - 5 * c), 5 * c, 5 * c, fill=False, ec=g.INK, lw=1.0))
    # axis captions and legend
    ax.text(0.2, 0.55, "행: 질의 위치 0~4    열: 키 위치 0~4    색이 진할수록 어텐션 가중치가 크다 (행마다 합 1)",
            fontsize=10, color=g.INK)
    lx, ly = 0.2, 0.0
    _hidden_cell(g, ax, lx, ly, 0.28)
    ax.text(lx + 0.45, ly + 0.14, "가린 칸 (가중치 0)", va="center", fontsize=10, color=g.INK)
    for k in range(6):
        ax.add_patch(g.plt.Rectangle((3.6 + k * 0.32, ly), 0.32, 0.28, fc=_blend(g, k / 5), ec=g.FILL["edge"], lw=0.8))
    ax.text(3.5, ly + 0.14, "0", ha="right", va="center", fontsize=9.5, color=g.INK)
    ax.text(3.6 + 6 * 0.32 + 0.1, ly + 0.14, "1  어텐션 가중치", va="center", fontsize=9.5, color=g.INK)
    ax.set_xlim(0, 11.4)
    ax.set_ylim(-0.15, 4.75)
    g.save(fig, "ch14_마스크")


def multi_head(g):
    """원고 14-7절: 다중 헤드 어텐션의 shape 흐름."""
    fig, ax = g.canvas(13.0, 4.4)
    h, w, y = 0.9, 1.15, 2.1                                     # box height, width, bottom
    mid = y + h / 2

    def stack(x, text, fill="blue", ec=None):
        for k in (2, 1):                                         # two shadows: three branches q, k, v
            ax.add_patch(g.FancyBboxPatch((x + 0.07 * k, y + 0.07 * k), w, h,
                                          boxstyle="round,pad=0.02,rounding_size=0.08",
                                          fc=g.FILL[fill], ec=ec or g.BLUE, lw=1.0))
        g.box(ax, x, y, w, h, text, fc=g.FILL[fill], ec=ec or g.BLUE, size=9.5)

    xs = [0.15, 1.95, 3.75, 5.55, 7.45, 9.5, 11.6]
    g.box(ax, xs[0], y, w, h, "입력\n(B, L, E)", fc=g.FILL["yellow"], size=10, bold=True)
    stack(xs[1], "질의·키·값\n각 (B, L, E)")
    stack(xs[2], "(B, L, h, d)")
    stack(xs[3], "(B, h, L, d)")
    # heads in the middle
    hx, hw, hh = xs[4], 1.5, 0.78
    for k, (lab, yy) in enumerate([("헤드 0", 3.05), ("헤드 1", 2.17), ("…", 1.29)]):
        if lab == "…":
            ax.text(hx + hw / 2, yy + 0.35, "$\\vdots$  헤드 h개", ha="center", va="center", fontsize=10,
                    color=g.INK)
            continue
        g.box(ax, hx, yy, hw, hh, f"{lab}\n점수 (B, h, L, L)\n소프트맥스", fc=g.FILL["green"], ec=g.GREEN, size=8.8)
    g.box(ax, xs[5], y, w + 0.35, h, "(B, L, h, d)\n→ (B, L, E)", fc=g.FILL["faint"], ec=g.INK, size=9.5)
    g.box(ax, xs[6], y, w, h, "출력\n(B, L, E)", fc=g.FILL["yellow"], size=10, bold=True)
    links = [(xs[0] + w, xs[1], "in_proj"), (xs[1] + w + 0.14, xs[2], "reshape"),
             (xs[2] + w + 0.14, xs[3], "축 1과 2를\n바꿈"), (xs[3] + w + 0.14, hx, ""),
             (hx + hw, xs[5], "잇기"), (xs[5] + w + 0.35, xs[6], "out_proj")]
    for a, b, lab in links:
        g.arrow(ax, (a + 0.03, mid), (b - 0.03, mid), color=g.INK)
        if lab:
            ax.text((a + b) / 2, mid + 0.95 if "\n" in lab else mid + 0.75, lab, ha="center", va="center",
                    fontsize=9.5, color=g.BLUE, fontweight="bold")
    ax.text(xs[1], 1.3, "겹친 상자: 질의·키·값 세 갈래", fontsize=9, color=g.MUTED)
    ax.text(0.15, 0.45, "E = h × d, 예: 8 = 2 × 4", fontsize=11.5, color=g.INK, fontweight="bold")
    ax.text(4.0, 0.45, "NumPy: reshape(B, L, h, d).transpose(0, 2, 1, 3)    torch: .transpose(1, 2)",
            fontsize=9.5, color=g.MUTED)
    ax.set_xlim(0, 13.0)
    ax.set_ylim(0.2, 4.2)
    g.save(fig, "ch14_다중헤드")


def positional_encoding(g):
    """원고 14-8절: sinusoid_pe(64, 16) 히트맵(위치 0~63 × 열 0~15). 원고 식 그대로 NumPy로 계산한다."""
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap
    max_len, d = 64, 16
    pos = np.arange(max_len)[:, None].astype(float)
    two_k = np.arange(0, d, 2).astype(float)
    angle = pos / 10000 ** (two_k / d)
    pe = np.zeros((max_len, d))
    pe[:, 0::2] = np.sin(angle)
    pe[:, 1::2] = np.cos(angle)
    cmap = LinearSegmentedColormap.from_list("pe", [g.BLUE, g.FILL["faint"], g.RED])
    fig, ax = g.plt.subplots(figsize=(6.4, 5.6), dpi=200)
    im = ax.imshow(pe, cmap=cmap, vmin=-1, vmax=1, aspect="auto", interpolation="nearest",
                   extent=(-0.5, d - 0.5, max_len - 0.5, -0.5))
    ax.set_xticks(range(d))
    ax.set_xticklabels([str(k) for k in range(d)], fontsize=8.5)
    ax.set_yticks([0, 8, 16, 24, 32, 40, 48, 56, 63])
    ax.set_xlabel("열 번호 (짝수 열 sin, 홀수 열 cos)")
    ax.set_ylabel("위치 번호 (0부터)")
    cb = fig.colorbar(im, ax=ax, ticks=[-1, 0, 1], fraction=0.05, pad=0.03)
    cb.ax.set_yticklabels(["-1", "0", "1"])
    cb.outline.set_edgecolor(g.MUTED)
    ax.set_title("sinusoid_pe(64, 16): 왼쪽 열은 빠르게, 오른쪽 열은 느리게 변한다\n위치 0 = [0, 1, 0, 1, …]",
                 fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch14_위치인코딩")


def norm_axes(g):
    """원고 14-9절: (B, L, E) 상자에서 배치 정규화(특성 하나의 B·L개)와 레이어 정규화(위치 하나의 E개)."""
    from matplotlib.patches import Polygon
    fig, ax = g.canvas(11.0, 5.4)
    nE, nL, nB = 4, 3, 3
    cw, ch, dx, dy = 0.62, 0.52, 0.3, 0.24                       # cell size and depth offset per B layer

    def cube(x0, y0, hot):
        """front face at b = 0; columns = E, rows = L (row 0 on top); depth = B going up-right."""
        # top face (row 0 of every B layer)
        for b in range(nB - 1, -1, -1):
            for e in range(nE):
                bx, by = x0 + e * cw + b * dx, y0 + nL * ch + b * dy
                on = hot("top", b, 0, e)
                ax.add_patch(Polygon([(bx, by), (bx + cw, by), (bx + cw + dx, by + dy), (bx + dx, by + dy)],
                                     closed=True, fc=g.FILL["red"] if on else g.FILL["faint"], ec=g.MUTED, lw=0.8))
        # right face (last E column of every B layer)
        for b in range(nB - 1, -1, -1):
            for l in range(nL):
                bx, by = x0 + nE * cw + b * dx, y0 + (nL - 1 - l) * ch + b * dy
                on = hot("side", b, l, nE - 1)
                ax.add_patch(Polygon([(bx, by), (bx + dx, by + dy), (bx + dx, by + ch + dy), (bx, by + ch)],
                                     closed=True, fc=g.FILL["red"] if on else g.FILL["faint"], ec=g.MUTED, lw=0.8))
        # front face
        for l in range(nL):
            for e in range(nE):
                on = hot("front", 0, l, e)
                ax.add_patch(g.plt.Rectangle((x0 + e * cw, y0 + (nL - 1 - l) * ch), cw, ch,
                                             fc=g.FILL["red"] if on else g.FILL["faint"], ec=g.MUTED, lw=0.8))
        # axis labels
        g.arrow(ax, (x0, y0 - 0.2), (x0 + nE * cw, y0 - 0.2), color=g.INK)
        ax.text(x0 + nE * cw / 2, y0 - 0.45, "E (특성)", ha="center", va="center", fontsize=10, color=g.INK)
        g.arrow(ax, (x0 - 0.2, y0 + nL * ch), (x0 - 0.2, y0), color=g.INK)
        ax.text(x0 - 0.32, y0 + nL * ch / 2, "L (위치)", ha="right", va="center", fontsize=10, color=g.INK)
        g.arrow(ax, (x0 - 0.12, y0 + nL * ch + 0.12), (x0 - 0.12 + nB * dx, y0 + nL * ch + 0.12 + nB * dy),
                color=g.INK)
        ax.text(x0 - 0.2 + nB * dx / 2, y0 + nL * ch + 0.32 + nB * dy / 2, "B (표본)", ha="right", va="bottom",
                fontsize=10, color=g.INK)

    k = 1                                                        # highlighted feature (BN) / position (LN)
    cube(0.9, 1.9, lambda face, b, l, e: e == k)                 # BN: feature k over all b and l
    cube(6.55, 1.9, lambda face, b, l, e: face == "front" and l == k)   # LN: (b = 0, l = 1), all E cells
    ax.text(2.15, 4.95, "배치 정규화", ha="center", fontsize=13, fontweight="bold", color=g.INK)
    ax.text(7.8, 4.95, "레이어 정규화", ha="center", fontsize=13, fontweight="bold", color=g.INK)
    ax.text(4.45, 2.75, "특성마다\nB·L개로\n평균·분산", fontsize=10.5, color=g.RED, va="center")
    ax.text(10.1, 2.75, "위치마다\nE개로\n평균·분산", fontsize=10.5, color=g.RED, va="center")
    ax.plot([5.65, 5.65], [0.1, 5.2], color=g.GRAY, lw=1.2)
    example = "[1, 2, 3, 6] → [-1.069, -0.535, 0.0, 1.604]"
    ax.text(0.3, 0.75, example, fontsize=10.5, color=g.INK)
    ax.text(0.3, 0.3, "네 값 = 표본 네 개 (11-9절, 훈련 모드)", fontsize=10, color=g.MUTED)
    ax.text(6.0, 0.75, example, fontsize=10.5, color=g.INK)
    ax.text(6.0, 0.3, "네 값 = 한 위치의 특성 네 개", fontsize=10, color=g.MUTED)
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0.1, 5.3)
    g.save(fig, "ch14_정규화_축")


def encoder_block(g):
    """원고 14-10절: post-norm 블록과 pre-norm 블록. 초록 선이 잔차 연결(지름길)."""
    from matplotlib.patches import Circle
    fig, ax = g.canvas(10.6, 8.2)
    bw = 2.6

    def plus(x, y):
        ax.add_patch(Circle((x, y), 0.2, fc=g.FILL["faint"], ec=g.INK, lw=1.5, zorder=4))
        ax.text(x, y, "+", ha="center", va="center", fontsize=14, color=g.INK, zorder=5)

    def column(cx, parts, title, sub):
        """parts: list of ('box', text, fill, ec) / ('plus',) / ('split',) from bottom to top, with y."""
        ax.text(cx, 7.75, title, ha="center", fontsize=13, fontweight="bold", color=g.INK)
        ax.text(cx, 7.4, sub, ha="center", fontsize=9.5, color=g.MUTED)
        prev = None
        for kind, y, *rest in parts:
            if kind == "io":
                g.box(ax, cx - 1.0, y, 2.0, 0.5, rest[0], fc=g.FILL["yellow"], size=10)
                top, bot = y + 0.5, y
            elif kind == "box":
                text, fill, ec = rest
                g.box(ax, cx - bw / 2, y, bw, 0.62, text, fc=g.FILL[fill], ec=ec, size=10)
                top, bot = y + 0.62, y
            elif kind == "plus":
                plus(cx, y)
                top, bot = y + 0.2, y - 0.2
            elif kind == "split":
                ax.plot([cx], [y], marker="o", ms=5, color=g.INK)
                top, bot = y, y
            if prev is not None and bot > prev:
                g.arrow(ax, (cx, prev), (cx, bot), color=g.INK) if kind != "split" else \
                    ax.plot([cx, cx], [prev, bot], color=g.INK, lw=1.6)
            prev = top

    def shortcut(cx, y0, y1):
        xs = cx - bw / 2 - 0.45
        ax.plot([cx, xs, xs], [y0, y0, y1], color=g.GREEN, lw=2.6, zorder=1)
        g.arrow(ax, (xs, y1), (cx - 0.21, y1), color=g.GREEN)

    a = 2.85
    column(a, [("io", 0.2, "입력 x  (B, L, d)"), ("split", 1.15), ("box", 1.55, "다중 헤드 어텐션", "blue", g.BLUE),
               ("plus", 2.65), ("box", 3.1, "레이어 정규화 1", "red", g.RED), ("split", 4.15),
               ("box", 4.55, "피드포워드 층\nLinear → ReLU → Linear", "green", g.INK), ("plus", 5.65),
               ("box", 6.1, "레이어 정규화 2", "red", g.RED)],
           "post-norm", "덧셈 뒤에 레이어 정규화 (원 논문, 기본값)")
    g.arrow(ax, (a, 6.72), (a, 6.98), color=g.INK)
    ax.text(a, 7.08, "출력 (B, L, d)", ha="center", fontsize=10, color=g.INK, fontweight="bold")
    shortcut(a, 1.15, 2.65)
    shortcut(a, 4.15, 5.65)

    b = 7.9
    column(b, [("io", 0.2, "입력 x  (B, L, d)"), ("split", 1.05), ("box", 1.35, "레이어 정규화 1", "red", g.RED),
               ("box", 2.25, "다중 헤드 어텐션", "blue", g.BLUE), ("plus", 3.3), ("split", 3.85),
               ("box", 4.15, "레이어 정규화 2", "red", g.RED),
               ("box", 5.05, "피드포워드 층\nLinear → ReLU → Linear", "green", g.INK), ("plus", 6.1)],
           "pre-norm", "가지 앞에 레이어 정규화 (norm_first=True)")
    g.arrow(ax, (b, 6.3), (b, 6.98), color=g.INK)
    ax.text(b, 7.08, "출력 (B, L, d)", ha="center", fontsize=10, color=g.INK, fontweight="bold")
    shortcut(b, 1.05, 3.3)
    shortcut(b, 3.85, 6.1)
    ax.plot([5.35, 5.35], [0.1, 7.9], color=g.GRAY, lw=1.2)
    ax.plot([0.25, 0.75], [-0.25, -0.25], color=g.GREEN, lw=2.6)
    ax.text(0.85, -0.25, "잔차 연결(지름길). pre-norm의 지름길 선은 레이어 정규화를 거치지 않고 출력까지 곧장 이어진다",
            va="center", fontsize=10, color=g.INK)
    ax.set_xlim(0, 10.6)
    ax.set_ylim(-0.5, 8.0)
    g.save(fig, "ch14_인코더블록")


def grad_vs_length(g):
    """원고 14-11절 sample: 첫 입력 / 마지막 입력 기울기의 비 vs 길이 T. 시드 0은 선, 시드 1·2는 옅은 점."""
    fig, ax = g.plt.subplots(figsize=(7.4, 4.8), dpi=200)
    styles = [("RNN", g.BLUE, "o"), ("LSTM", g.RED, "s"), ("인코더 블록", g.GREEN, "^")]
    for name, color, mk in styles:
        data = GRAD_RATIO[name]
        ax.plot(GRAD_TS, data[0], color=color, lw=2.2, marker=mk, ms=6, label=f"{name} (시드 0)")
        for s, dx in [(1, -0.6), (2, 0.6)]:
            ax.plot([t + dx for t in GRAD_TS], data[s], ls="none", marker=mk, ms=5, color=color, alpha=0.35)
    for name, color, _ in styles:
        y = GRAD_RATIO[name][0][-1]
        ax.text(41.5, y, GRAD_LAST_LABEL[name], fontsize=9.5, color=color, va="center")
    ax.set_yscale("log")
    ax.set_ylim(1e-12, 3)
    exps = [0, -2, -4, -6, -8, -10, -12]
    ax.set_yticks([10.0 ** e for e in exps])
    ax.set_yticklabels(["1"] + [f"$10^{{{e}}}$" for e in exps[1:]])
    ax.minorticks_off()
    ax.set_xticks(GRAD_TS)
    ax.set_xlim(2, 48)
    ax.set_xlabel("길이 T")
    ax.set_ylabel("첫 입력 기울기 / 마지막 입력 기울기 (로그 눈금)")
    ax.text(3, 3e-12, "절댓값은 모델끼리 비교하지 않는다, 이 조건의 관측", fontsize=9, color=g.MUTED)
    ax.grid(True, lw=0.6)
    ax.legend(fontsize=9, loc="center left")
    ax.set_title("길이에 따른 첫 입력 기울기의 비 (학습 전, 실행 PC 관측)\n옅은 점: 시드 1·2", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch14_기울기_길이")


def memory_tasks(g):
    """원고 14-12절 sample: (가) 첫 숫자 기억 T = 10·20·40, (나) 숫자 1의 개수 T = 40, (다) 패리티 T = 20."""
    fig, axes = g.plt.subplots(1, 3, figsize=(12.4, 4.6), dpi=200, gridspec_kw={"width_ratios": [2.6, 1, 1.3]})
    style = {"RNN": (g.BLUE, "o"), "LSTM": (g.RED, "s"), "트랜스포머": (g.GREEN, "^"), "위치 없음": (g.MUTED, "D")}
    spread = (-0.045, 0.0, 0.045)

    def dots(ax, x, accs, name, label):
        color, mk = style[name]
        ax.plot([x + d for d in spread], accs, ls="none", marker=mk, ms=6.5, color=color, alpha=0.85,
                label=label)

    ax = axes[0]
    offs = {"RNN": -0.33, "LSTM": -0.13, "트랜스포머": 0.07, "위치 없음": 0.25}
    for k, T in enumerate([10, 20, 40]):
        for name, dx in offs.items():
            dots(ax, k + dx, FIRST_ACC[T][name], name, name if k == 0 else None)
        lab, v = ORDER_FREE[T]
        ax.plot([k + 0.34, k + 0.48], [v, v], color=g.INK, lw=2.0)
        ax.text(k + 0.41, v + 0.025, lab, fontsize=8.5, color=g.INK, va="bottom", ha="center")
    ax.plot([], [], color=g.INK, lw=2.0, label="순서 없는 최대 (평가셋 기대값)")
    ax.axhline(0.1, color=g.MUTED, lw=1.2, ls="--")
    ax.text(-0.48, 0.035, "찍기 수준 0.1", fontsize=8.5, color=g.MUTED)
    ax.set_xticks(range(3))
    ax.set_xticklabels(["T = 10", "T = 20", "T = 40"])
    ax.set_xlim(-0.55, 2.7)
    ax.set_title("(가) 첫 숫자 기억", fontsize=10.5)
    ax.set_ylabel("평가 정확도")
    ax.legend(fontsize=8, loc="lower right", bbox_to_anchor=(0.995, 0.3))

    ax = axes[1]
    for k, name in enumerate(["트랜스포머", "위치 없음"]):
        dots(ax, k, COUNT40_ACC[name], name, None)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["트랜스포머", "위치 없음"], fontsize=9)
    ax.set_xlim(-0.6, 1.6)
    ax.set_title("(나) 숫자 1의 개수 (T = 40)", fontsize=10.5)

    ax = axes[2]
    for k, name in enumerate(["RNN", "LSTM", "트랜스포머"]):
        dots(ax, k, PARITY20_ACC[name], name, None)
    ax.axhline(0.5, color=g.MUTED, lw=1.2, ls="--")
    ax.text(-0.55, 0.43, "찍기 수준 0.5", fontsize=8.5, color=g.MUTED)
    ax.annotate("0.487", (2.0 - 0.045, 0.487), (1.45, 0.3), fontsize=9, color=g.GREEN,
                arrowprops=dict(arrowstyle="->", color=g.GREEN))
    ax.text(1.62, 0.9, "0.997·0.998", fontsize=9, color=g.GREEN)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["RNN", "LSTM", "트랜스포머"], fontsize=9)
    ax.set_xlim(-0.6, 2.6)
    ax.set_title("(다) 패리티 (T = 20)", fontsize=10.5)
    for ax in axes:
        ax.set_ylim(0, 1.08)
        ax.grid(True, axis="y", lw=0.6)
    for ax in axes[1:]:
        ax.set_yticklabels([])
    fig.suptitle("기억 과제의 평가 정확도: 점 하나 = 시드 하나 (시드 0·1·2, 1,500스텝, 실행 PC 관측)", fontsize=10.5)
    fig.tight_layout()
    g.save(fig, "ch14_기억과제")


def cost(g):
    """원고 14-13절 sample: 길이 L에 따른 평가 모드 실행 시간(ms), 인코더 블록 (64, 4, 128) 대 LSTM(64, 64), 로그-로그."""
    fig, ax = g.plt.subplots(figsize=(7.2, 4.6), dpi=200)
    ax.plot(COST_L, [v for _, v in COST_ENC], color=g.GREEN, lw=2.2, marker="^", ms=6, label="인코더 블록")
    ax.plot(COST_L, [v for _, v in COST_LSTM], color=g.RED, lw=2.2, marker="s", ms=6, label="LSTM")
    # labels: at each L the lower line gets its label below, the upper one above
    for L, (lab_e, ve), (lab_l, vl) in zip(COST_L, COST_ENC, COST_LSTM):
        up_e = ve > vl
        ax.text(L, ve * (1.22 if up_e else 1 / 1.22), lab_e, ha="center", va="bottom" if up_e else "top",
                fontsize=9.5, color=g.GREEN)
        ax.text(L, vl * (1 / 1.22 if up_e else 1.22), lab_l, ha="center", va="top" if up_e else "bottom",
                fontsize=9.5, color=g.RED)
    # reference slopes (not fitted), drawn low so they stay apart from the measured points
    ax.plot([128, 1024], [0.25, 0.25 * 8], color=g.MUTED, lw=1.1, ls="--")
    ax.plot([128, 1024], [0.25, 0.25 * 64], color=g.MUTED, lw=1.1, ls=":")
    ax.text(1100, 0.25 * 8, "기울기 1\n(길이에 비례)", fontsize=8.5, color=g.MUTED, va="center")
    ax.text(1100, 0.25 * 64, "기울기 2\n(길이의 제곱에 비례)", fontsize=8.5, color=g.MUTED, va="center")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(COST_L)
    ax.set_xticklabels([str(L) for L in COST_L])
    ax.set_yticks([0.2, 0.5, 1, 2, 5, 10, 20, 50])
    ax.set_yticklabels(["0.2", "0.5", "1", "2", "5", "10", "20", "50"])
    ax.minorticks_off()
    ax.set_xlim(100, 2600)
    ax.set_ylim(0.15, 80)
    ax.set_xlabel("길이 L (로그 눈금)")
    ax.set_ylabel("실행 시간 ms (로그 눈금)")
    ax.grid(True, lw=0.6)
    ax.legend(fontsize=9.5, loc="upper left")
    ax.set_title("평가 모드 실행 시간, 배치 8 (실행 PC 관측)\n만나는 길이는 PC·구현·스레드 수마다 다르다", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch14_비용")


FIGURES = {
    "ch14_순환과_어텐션": rnn_vs_attention,
    "ch14_어텐션_한눈에": attention_at_a_glance,
    "ch14_스케일링": scaling,
    "ch14_마스크": masks,
    "ch14_다중헤드": multi_head,
    "ch14_위치인코딩": positional_encoding,
    "ch14_정규화_축": norm_axes,
    "ch14_인코더블록": encoder_block,
    "ch14_기울기_길이": grad_vs_length,
    "ch14_기억과제": memory_tasks,
    "ch14_비용": cost,
}
