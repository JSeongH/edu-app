"""Chapter 18 figures (manuscript content/ai/ch18_모델_경량화와_LoRA.md). figures.py loads FIGURES.

Convention: no imports at module level, only FIGURES. Each function takes g (the running figures.py
module) and reads g.INK, g.canvas, g.save through g. Use ASCII '-' for minus (Malgun Gothic has no U+2212).
Measured values are constants copied from the manuscript outputs (source section noted per constant).
"""

# 18-2 output: parameter count and the shared embedding table (151936 x 896).
N_PARAMS = 494_032_768
N_EMB = 151_936 * 896
# 18-4 output: real int8 storage (int8 weights + row scales in 24 layers, embedding kept float32), MB.
INT8_STORED_MB = 903.9

# 18-4 example: five values, then the same five with an outlier 20.0 (drawn with int4 = 15 levels).
X5 = [0.12, -0.37, 0.05, 0.81, -0.64]
OUTLIER = 20.0

# 18-5 text: relative error of rank-r SVD approximation, {(layer, name): {r: err}}.
SVD_ERR = {
    (0, "q_proj"): {8: 0.588, 16: 0.501, 32: 0.399, 64: 0.291, 128: 0.185, 256: 0.093},
    (0, "v_proj"): {8: 0.904, 16: 0.819, 32: 0.670, 64: 0.427, 128: 0.000},
    (0, "up_proj"): {8: 0.988, 16: 0.978, 32: 0.960, 64: 0.925, 128: 0.859, 256: 0.734},
    (12, "q_proj"): {8: 0.948, 16: 0.906, 32: 0.836, 64: 0.731, 128: 0.577, 256: 0.370},
    (12, "v_proj"): {8: 0.943, 16: 0.893, 32: 0.797, 64: 0.603, 128: 0.000},
    (12, "up_proj"): {8: 0.986, 16: 0.974, 32: 0.952, 64: 0.911, 128: 0.838, 256: 0.705},
    (23, "q_proj"): {8: 0.933, 16: 0.888, 32: 0.815, 64: 0.698, 128: 0.518, 256: 0.300},
    (23, "v_proj"): {8: 0.880, 16: 0.801, 32: 0.664, 64: 0.395, 128: 0.000},
    (23, "up_proj"): {8: 0.970, 16: 0.959, 32: 0.938, 64: 0.900, 128: 0.828, 256: 0.696},
}

# 18-8 text: (answer correct, answerable, refused, refusal targets) per condition and set.
EVAL = {
    "기본 + SYSTEM": {"ID": (8, 14, 0, 6), "OOD-Q": (10, 10, 0, 4), "OOD-P": (7, 8, 0, 4), "OOD-F": (7, 8, 0, 4), "OOD-P2": (8, 8, 0, 4), "OOD-N": (6, 8, 0, 4)},
    "기본 + SYSTEM2": {"ID": (11, 14, 0, 6), "OOD-Q": (7, 10, 0, 4), "OOD-P": (8, 8, 0, 4), "OOD-F": (8, 8, 0, 4), "OOD-P2": (7, 8, 0, 4), "OOD-N": (4, 8, 0, 4)},
    "기본 + 예시 2개": {"ID": (11, 14, 0, 6), "OOD-Q": (6, 10, 0, 4), "OOD-P": (6, 8, 0, 4), "OOD-F": (8, 8, 0, 4), "OOD-P2": (6, 8, 2, 4), "OOD-N": (6, 8, 0, 4)},
    "int8 + SYSTEM": {"ID": (10, 14, 0, 6), "OOD-Q": (10, 10, 0, 4), "OOD-P": (8, 8, 0, 4), "OOD-F": (7, 8, 0, 4), "OOD-P2": (8, 8, 0, 4), "OOD-N": (7, 8, 0, 4)},
    "LoRA-A 시드 0": {"ID": (14, 14, 6, 6), "OOD-Q": (0, 10, 0, 4), "OOD-P": (8, 8, 4, 4), "OOD-F": (8, 8, 4, 4), "OOD-P2": (8, 8, 4, 4), "OOD-N": (6, 8, 0, 4)},
    "LoRA-A 시드 1": {"ID": (14, 14, 6, 6), "OOD-Q": (0, 10, 0, 4), "OOD-P": (8, 8, 4, 4), "OOD-F": (8, 8, 4, 4), "OOD-P2": (8, 8, 2, 4), "OOD-N": (6, 8, 0, 4)},
    "LoRA-A 시드 2": {"ID": (14, 14, 6, 6), "OOD-Q": (0, 10, 0, 4), "OOD-P": (8, 8, 4, 4), "OOD-F": (8, 8, 4, 4), "OOD-P2": (8, 8, 4, 4), "OOD-N": (5, 8, 0, 4)},
    "LoRA-A 1에폭 시드 0": {"ID": (13, 14, 6, 6), "OOD-Q": (0, 10, 4, 4), "OOD-P": (8, 8, 4, 4), "OOD-F": (8, 8, 4, 4), "OOD-P2": (6, 8, 4, 4), "OOD-N": (0, 8, 0, 4)},
    "LoRA-B 시드 0": {"ID": (14, 14, 0, 6), "OOD-Q": (9, 10, 3, 4), "OOD-P": (8, 8, 2, 4), "OOD-F": (8, 8, 2, 4), "OOD-P2": (8, 8, 4, 4), "OOD-N": (6, 8, 0, 4)},
    "LoRA-B 시드 1": {"ID": (14, 14, 2, 6), "OOD-Q": (9, 10, 3, 4), "OOD-P": (8, 8, 2, 4), "OOD-F": (8, 8, 0, 4), "OOD-P2": (8, 8, 4, 4), "OOD-N": (5, 8, 0, 4)},
    "LoRA-B 시드 2": {"ID": (14, 14, 6, 6), "OOD-Q": (9, 10, 4, 4), "OOD-P": (8, 8, 2, 4), "OOD-F": (8, 8, 2, 4), "OOD-P2": (8, 8, 4, 4), "OOD-N": (5, 8, 0, 4)},
}


def memory_bars(g):
    """18-2: parameter memory by dtype, split into the embedding table and the rest."""
    fig, ax = g.plt.subplots(figsize=(9.2, 4.4), dpi=200)
    rows = [("float32 (4바이트)", 4), ("float16·bfloat16 (2바이트)", 2), ("int8 (1바이트)", 1), ("int4 (0.5바이트)", 0.5)]
    y = list(range(len(rows)))[::-1]
    for yi, (label, b) in zip(y, rows):
        emb = N_EMB * b / 1e6
        rest = (N_PARAMS - N_EMB) * b / 1e6
        ax.barh(yi, emb, color=g.FILL["yellow"], edgecolor=g.INK, lw=1.0, height=0.6)
        ax.barh(yi, rest, left=emb, color=g.FILL["blue"], edgecolor=g.BLUE, lw=1.0, height=0.6)
        ax.text(emb + rest + 25, yi, f"{(emb + rest):,.0f}MB", va="center", fontsize=9.5, color=g.INK)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=9.5)
    if INT8_STORED_MB:
        ax.axvline(INT8_STORED_MB, color=g.RED, lw=1.4, ls="--")
        ax.text(INT8_STORED_MB + 15, 1.5, f"이 장의 int8 저장 {INT8_STORED_MB:,.0f}MB\n(임베딩 표는 float32로 남김)",
                fontsize=8.8, color=g.RED, va="center")
    ax.set_xlim(0, 2350)
    ax.set_xlabel("매개변수 메모리 (MB = 10^6 바이트)")
    ax.grid(True, axis="x", lw=0.6)
    ax.set_axisbelow(True)
    h1 = g.plt.Rectangle((0, 0), 1, 1, fc=g.FILL["yellow"], ec=g.INK)
    h2 = g.plt.Rectangle((0, 0), 1, 1, fc=g.FILL["blue"], ec=g.BLUE)
    ax.legend([h1, h2], [f"임베딩 표 = 출력 층 (151,936 x 896, {N_EMB / N_PARAMS:.1%})", "나머지 (24개 층 등)"],
              fontsize=9, loc="lower right")
    ax.set_title(f"Qwen2.5-0.5B-Instruct 매개변수 {N_PARAMS:,}개 x 원소 하나의 바이트", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch18_정밀도별_메모리")


def quant_grid(g):
    """18-4: values snap to integer levels; one outlier stretches the scale so the small values collapse to 0."""
    fig, axes = g.plt.subplots(2, 1, figsize=(11, 4.6), dpi=200)
    qmax = 7
    for ax, (vals, title) in zip(axes, [(X5, "이상치 없음: 스케일 = 0.81 / 7"),
                                        (X5 + [OUTLIER], f"이상치 {OUTLIER:g} 하나 추가: 스케일 = {OUTLIER:g} / 7")]):
        amax = max(abs(v) for v in vals)
        s = amax / qmax
        for k in range(-qmax, qmax + 1):
            ax.axvline(k * s, color=g.MUTED, lw=0.8, alpha=0.6)
        lo, hi = -amax * 1.06, amax * 1.06
        for v in vals:
            qv = max(-qmax, min(qmax, round(v / s))) * s
            color = g.RED if v == OUTLIER else g.BLUE
            ax.plot([v], [0.62], "o", color=color, ms=6)
            ax.plot([qv], [0.22], "s", color=color, ms=6, mfc="none", mew=1.6)
            ax.annotate("", xy=(qv, 0.3), xytext=(v, 0.55), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.0))
        ax.set_xlim(lo, hi)
        ax.set_ylim(0, 1)
        ax.set_yticks([0.62, 0.22])
        ax.set_yticklabels(["원래 값", "되돌린 값"], fontsize=9)
        ax.set_title(title, fontsize=10, loc="left")
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
    axes[1].text(0.0, 0.85, "원래 다섯 값(파랑)은 모두 0 칸으로 간다", fontsize=9.5, color=g.BLUE, ha="center")
    fig.suptitle("세로선 = 정수 칸(-7 ~ 7, 보기 쉽게 int4의 15칸으로 그렸다. int8은 255칸)", fontsize=10, color=g.INK)
    fig.tight_layout()
    g.save(fig, "ch18_양자화_격자")


def svd_curves(g):
    """18-5: relative error of rank-r approximation for 9 Qwen matrices."""
    fig, axes = g.plt.subplots(1, 3, figsize=(12.6, 4.2), dpi=200, sharey=True)
    names = [("q_proj", "q_proj (896 x 896)"), ("v_proj", "v_proj (128 x 896, 최대 랭크 128)"),
             ("up_proj", "up_proj (4864 x 896)")]
    colors = {0: g.BLUE, 12: g.GREEN, 23: g.RED}
    for ax, (key, title) in zip(axes, names):
        for li in (0, 12, 23):
            errs = SVD_ERR[li, key]
            rs = sorted(errs)
            ax.plot(rs, [errs[r] for r in rs], marker="o", ms=4, lw=1.8, color=colors[li], label=f"층 {li}")
        ax.set_xscale("log", base=2)
        ax.set_xticks([8, 16, 32, 64, 128, 256])
        ax.set_xticklabels(["8", "16", "32", "64", "128", "256"])
        ax.set_ylim(-0.03, 1.03)
        ax.set_xlabel("남긴 랭크 r")
        ax.set_title(title, fontsize=10)
        ax.grid(True, lw=0.6)
    axes[0].set_ylabel("상대 오차 ||W - W_r|| / ||W||")
    axes[0].legend(fontsize=9, loc="lower left")
    fig.suptitle("Qwen 가중치의 랭크 r 근사 오차 (0에 가까울수록 저랭크로 잘 근사된다)", fontsize=10.5, color=g.INK)
    fig.tight_layout()
    g.save(fig, "ch18_저랭크_오차")


def lora_structure(g):
    """18-6: frozen W path plus the trainable low-rank path B A scaled by alpha / r."""
    fig, ax = g.canvas(11.6, 5.4)
    g.box(ax, 0.3, 2.2, 1.3, 1.0, "입력 x\n(…, in)", fc=g.FILL["faint"], ec=g.INK, size=10)
    # frozen path
    g.box(ax, 3.0, 3.6, 3.2, 1.1, "W (out x in)\n원래 가중치, 동결", fc=g.FILL["blue"], ec=g.BLUE, size=10, bold=True)
    ax.text(4.6, 4.9, "requires_grad = False, 옵티마이저에 넣지 않는다", fontsize=8.8, color=g.BLUE, ha="center")
    # low-rank path
    g.box(ax, 2.6, 0.7, 1.7, 1.1, "A (r x in)\n작은 난수에서", fc=g.FILL["green"], ec=g.GREEN, size=9.5)
    g.box(ax, 4.9, 0.7, 1.7, 1.1, "B (out x r)\n0에서 시작", fc=g.FILL["green"], ec=g.GREEN, size=9.5)
    ax.text(4.6, 0.35, "학습하는 것: r x (in + out)개", fontsize=9, color=g.GREEN, ha="center")
    g.arrow(ax, (1.6, 2.9), (2.98, 4.1))
    g.arrow(ax, (1.6, 2.5), (2.58, 1.3), color=g.GREEN)
    g.arrow(ax, (4.3, 1.25), (4.88, 1.25), color=g.GREEN)
    ax.text(4.6, 1.95, "(…, r)", fontsize=8.5, color=g.GREEN, ha="center")
    g.box(ax, 7.1, 0.7, 1.3, 1.1, "x alpha/r", fc=g.FILL["faint"], ec=g.GREEN, size=10)
    g.arrow(ax, (6.6, 1.25), (7.08, 1.25), color=g.GREEN)
    # sum
    ax.add_patch(g.plt.Circle((9.0, 2.7), 0.32, fc=g.FILL["yellow"], ec=g.INK, lw=1.4))
    ax.text(9.0, 2.7, "+", ha="center", va="center", fontsize=16, color=g.INK)
    g.arrow(ax, (6.2, 4.15), (8.8, 2.95))
    g.arrow(ax, (8.4, 1.4), (8.8, 2.45), color=g.GREEN)
    g.box(ax, 9.7, 2.2, 1.6, 1.0, "출력\n(…, out)", fc=g.FILL["faint"], ec=g.INK, size=10)
    g.arrow(ax, (9.32, 2.7), (9.68, 2.7))
    ax.text(0.3, -0.25, "출력 = x W^T + (alpha/r) x A^T B^T. 시작할 때 B = 0이라 출력이 원래와 같다. "
                        "변화량 dW = (alpha/r) B A의 랭크는 r 이하다.", fontsize=9.8, color=g.INK)
    ax.set_ylim(-0.5, 5.3)
    g.save(fig, "ch18_LoRA_구조")


def format_eval(g):
    """18-8: answer and refusal counts per condition and evaluation set."""
    sets = list(next(iter(EVAL.values())).keys())
    conds = list(EVAL)
    fig, axes = g.plt.subplots(1, 2, figsize=(13.2, 0.42 * len(conds) + 2.0), dpi=200, sharey=True)
    for ax, (idx, title) in zip(axes, [((0, 1), "답 있는 질문: 정답을 포함한 비율"),
                                       ((2, 3), "자료에 없는 질문: '자료에 없음'으로 거절한 비율")]):
        for ci, cond in enumerate(conds):
            for si, s in enumerate(sets):
                a, n = EVAL[cond][s][idx[0]], EVAL[cond][s][idx[1]]
                frac = a / n
                color = g.FILL["green"] if frac >= 0.75 else (g.FILL["red"] if frac <= 0.25 else g.FILL["yellow"])
                ax.add_patch(g.plt.Rectangle((si, ci), 0.96, 0.92, fc=color, ec="none"))
                ax.text(si + 0.48, ci + 0.46, f"{a}/{n}", ha="center", va="center", fontsize=8.6, color=g.INK)
        ax.set_xlim(0, len(sets))
        ax.set_ylim(len(conds), 0)
        ax.set_xticks([i + 0.48 for i in range(len(sets))])
        ax.set_xticklabels(sets, fontsize=9)
        ax.xaxis.tick_top()
        ax.set_title(title, fontsize=10, pad=24)
        for side in ("top", "right", "bottom", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)
    axes[0].set_yticks([i + 0.46 for i in range(len(conds))])
    axes[0].set_yticklabels(conds, fontsize=9)
    fig.text(0.01, 0.01, "초록 3/4 이상, 노랑 그 사이, 빨강 1/4 이하. 세트마다 12~20문항, 훈련 데이터 1세트, 그리디(이 PC). "
                         "LoRA-B에게 OOD-Q는 훈련에 들어간 질문 종류다.", fontsize=8.8, color=g.MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    g.save(fig, "ch18_형식평가")


FIGURES = {
    "ch18_정밀도별_메모리": memory_bars,
    "ch18_양자화_격자": quant_grid,
    "ch18_저랭크_오차": svd_curves,
    "ch18_LoRA_구조": lora_structure,
    "ch18_형식평가": format_eval,
}
