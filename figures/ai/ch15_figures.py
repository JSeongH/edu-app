"""Chapter 15 figures (manuscript content/ai/ch15_사전학습과_전이학습.md). figures.py loads FIGURES.

Convention: no imports at module level, only FIGURES. Each function takes g (the running figures.py
module) and reads g.INK, g.canvas, g.save through g. Use ASCII '-' for minus (Malgun Gothic has no U+2212).
Measured values are constants copied from the manuscript sample outputs (source section noted per constant).
"""

METHODS = ["처음부터", "무작위 고정", "사전학습 고정", "일부 해제", "전체 1e-3", "전체 1e-4"]

# 15-6 sample "n = …" table: per-seed test accuracy (seeds 0..4) for each method and n.
ACC = {
    ("처음부터", 20): [0.75, 0.82, 0.731, 0.758, 0.736],
    ("무작위 고정", 20): [0.728, 0.812, 0.73, 0.772, 0.741],
    ("사전학습 고정", 20): [0.802, 0.834, 0.71, 0.808, 0.779],
    ("일부 해제", 20): [0.794, 0.833, 0.711, 0.816, 0.792],
    ("전체 1e-3", 20): [0.797, 0.832, 0.716, 0.811, 0.794],
    ("전체 1e-4", 20): [0.726, 0.696, 0.698, 0.741, 0.734],
    ("처음부터", 100): [0.808, 0.843, 0.812, 0.842, 0.826],
    ("무작위 고정", 100): [0.804, 0.838, 0.814, 0.832, 0.816],
    ("사전학습 고정", 100): [0.859, 0.866, 0.814, 0.854, 0.854],
    ("일부 해제", 100): [0.856, 0.856, 0.82, 0.858, 0.858],
    ("전체 1e-3", 100): [0.85, 0.856, 0.817, 0.858, 0.855],
    ("전체 1e-4", 100): [0.806, 0.782, 0.795, 0.812, 0.816],
    ("처음부터", 500): [0.882, 0.862, 0.887, 0.882, 0.894],
    ("무작위 고정", 500): [0.839, 0.868, 0.866, 0.864, 0.87],
    ("사전학습 고정", 500): [0.866, 0.858, 0.88, 0.876, 0.869],
    ("일부 해제", 500): [0.884, 0.888, 0.896, 0.889, 0.903],
    ("전체 1e-3", 500): [0.866, 0.888, 0.898, 0.888, 0.894],
    ("전체 1e-4", 500): [0.884, 0.874, 0.872, 0.882, 0.888],
}

# 15-7 sample cost table: (label, trainable params, median seconds, test accuracy), seed 0, n = 500.
COST = [("처음부터", 2818, 4.89, 0.8815), ("전체 1e-3", 2818, 8.05, 0.8660),
        ("사전학습 고정(매 스텝 통과)", 1570, 4.30, 0.8665), ("저장한 특징 + 토치 머리", 1570, 0.81, 0.8665),
        ("저장한 특징 + 로지스틱", 785, 0.22, 0.8640)]

# 15-8 sample curve: mean validation accuracy over seeds 0..4 every 60 steps (60..1200), n = 20.
CURVE_STEPS = list(range(60, 1201, 60))
CURVE = {
    "0.001": [0.8, 0.802, 0.802, 0.802, 0.802, 0.802, 0.802, 0.802, 0.802, 0.801, 0.801, 0.801, 0.8, 0.8, 0.8, 0.799, 0.799, 0.799, 0.799, 0.799],
    "0.0001": [0.737, 0.768, 0.784, 0.794, 0.799, 0.801, 0.799, 0.8, 0.799, 0.8, 0.799, 0.8, 0.8, 0.799, 0.799, 0.799, 0.8, 0.799, 0.799, 0.799],
}


def data_split(g):
    """15-3: train 60,000 -> source 8 classes 48,000 / target 2 classes 12,000 -> val 2,000 + pool 10,000."""
    fig, ax = g.canvas(12, 5.2)
    # train column
    ax.text(0.2, 4.85, "훈련 이미지 60,000장", fontsize=11, fontweight="bold", color=g.INK)
    g.box(ax, 0.2, 1.55, 2.2, 3.1, "8클래스\n48,000장\n(풀오버·코트 제외)", fc=g.FILL["blue"], ec=g.BLUE, size=10)
    g.box(ax, 0.2, 0.35, 2.2, 1.1, "대상 2클래스\n12,000장", fc=g.FILL["red"], ec=g.RED, size=10)
    # source uses
    g.arrow(ax, (2.5, 3.6), (3.4, 3.6), color=g.BLUE)
    g.box(ax, 3.5, 3.05, 3.4, 1.1, "사전학습: 12장 CNN, 8클래스 머리\n라벨을 0~7로 다시 매김, 5에폭", fc=g.FILL["blue"], ec=g.BLUE, size=9.5)
    g.arrow(ax, (2.5, 2.3), (3.4, 2.3), color=g.BLUE)
    g.box(ax, 3.5, 1.75, 3.4, 1.1, "표준화 통계(평균 0.2623,\n표준편차 0.3452): 모든 방식이 쓴다", fc=g.FILL["faint"], ec=g.BLUE, size=9.5)
    # target uses
    g.arrow(ax, (2.5, 0.9), (3.4, 0.9), color=g.RED)
    g.box(ax, 3.5, 0.35, 1.6, 1.1, "검증 2,000장\n(클래스마다 1,000)", fc=g.FILL["yellow"], ec=g.RED, size=9)
    g.box(ax, 5.3, 0.35, 1.6, 1.1, "저장소 10,000장\n→ 클래스마다 n장", fc=g.FILL["red"], ec=g.RED, size=9)
    ax.text(3.5, 0.1, "검증: 쌍 고르기, 스텝 곡선 분석", fontsize=8.5, color=g.MUTED)
    ax.text(5.3, -0.15, "n = 20·100·500, 표본 시드 100 + s", fontsize=8.5, color=g.MUTED)
    # test column
    ax.text(8.0, 4.85, "테스트 이미지 10,000장", fontsize=11, fontweight="bold", color=g.INK)
    g.box(ax, 8.0, 1.55, 1.6, 3.1, "8클래스\n8,000장", fc=g.FILL["blue"], ec=g.BLUE, size=10)
    g.box(ax, 8.0, 0.35, 1.6, 1.1, "대상 2클래스\n2,000장", fc=g.FILL["red"], ec=g.RED, size=10)
    g.arrow(ax, (9.7, 3.1), (10.2, 3.1), color=g.BLUE)
    ax.text(10.3, 3.1, "사전학습 모델\n정확도 확인", fontsize=9.5, va="center", color=g.INK)
    g.arrow(ax, (9.7, 0.9), (10.2, 0.9), color=g.RED)
    ax.text(10.3, 0.9, "최종 표에만\n(시드 5개)", fontsize=9.5, va="center", color=g.INK)
    ax.text(0.2, -0.55, "사전학습 쪽(파랑)과 대상 쪽(빨강)은 이미지가 겹치지 않는다. 대상 클래스는 사전학습에 넣지 않는다(누수 방지).",
            fontsize=9.5, color=g.MUTED)
    ax.set_ylim(-0.75, 5.2)
    g.save(fig, "ch15_데이터_분할")


def structure(g):
    """15-5: feature extractor (layers 0-6) and head (layer 7); which part each method loads, freezes, trains."""
    fig, ax = g.canvas(14.6, 6.0)
    layers = ["0 Conv2d\n1→8", "1 ReLU", "2 MaxPool", "3 Conv2d\n8→16", "4 ReLU", "5 MaxPool", "6 Flatten"]
    w, h, gap = 0.82, 0.8, 0.08

    def row(y, head_text, head_fill, title, note, feat_fill):
        ax.text(0.2, y + h + 0.32, title, fontsize=10.5, fontweight="bold", color=g.INK)
        x = 0.2
        for t in layers:
            g.box(ax, x, y, w, h, t, fc=g.FILL[feat_fill], ec=g.BLUE, size=7.8)
            x += w + gap
        ax.add_patch(g.plt.Rectangle((0.14, y - 0.08), x - 0.14, h + 0.16, fill=False, ec=g.BLUE, lw=1.6, ls="--"))
        ax.text(0.2 + (x - 0.2) / 2, y - 0.3, "특징 추출기 model[:7]  출력 (B, 784)  매개변수 1,248개", fontsize=8.8,
                ha="center", color=g.BLUE)
        g.arrow(ax, (x, y + h / 2), (x + 0.35, y + h / 2), color=g.INK)
        g.box(ax, x + 0.4, y, 1.25, h, head_text, fc=g.FILL[head_fill], ec=g.RED, size=8.8, bold=True)
        ax.text(x + 0.4 + 0.62, y - 0.3, note, fontsize=8.8, ha="center", color=g.RED)
        return x

    x_end = row(4.3, "7 Linear\n(784, 8)", "red", "사전학습 모델(8클래스)", "머리 6,280개", "blue")
    row(1.75, "7 Linear\n(784, 2)", "green", "새 과제 모델(2클래스)", "새 머리 1,570개", "blue")
    g.arrow(ax, (3.3, 4.12), (3.3, 2.95), color=g.BLUE)
    ax.text(3.4, 3.5, "체크포인트에서 불러온다\n(머리 키 7.weight·7.bias는 뺀다)", fontsize=8.8, color=g.BLUE, va="center")
    ax.text(x_end + 0.4 + 0.62, 3.5, "새로 만든다", fontsize=8.8, color=g.GREEN, ha="center", va="center")
    # method table on the right
    tx = 9.0
    ax.text(tx, 5.55, "방식별로 특징 추출기를 다루는 법", fontsize=10.5, fontweight="bold", color=g.INK)
    rows = [("처음부터", "무작위 시작, 학습", "2,818"),
            ("무작위 고정", "무작위 시작, 고정(동결)", "1,570"),
            ("사전학습 고정(특징 추출)", "불러옴, 고정(동결)", "1,570"),
            ("일부 해제", "불러옴, 0번 고정, 3번 학습", "2,738"),
            ("전체 미세조정", "불러옴, 학습", "2,818")]
    ax.text(tx, 5.15, "방식", fontsize=8.8, color=g.MUTED)
    ax.text(tx + 2.35, 5.15, "특징 추출기", fontsize=8.8, color=g.MUTED)
    ax.text(tx + 4.85, 5.15, "학습 수", fontsize=8.8, color=g.MUTED)
    for i, (a, b, c) in enumerate(rows):
        y = 4.75 - i * 0.48
        frozen = "고정" in b and "3번" not in b
        if frozen:
            ax.add_patch(g.plt.Rectangle((tx - 0.08, y - 0.2), 5.6, 0.4, fc=g.FILL["yellow"], ec="none"))
        ax.text(tx, y, a, fontsize=8.6, color=g.INK, va="center")
        ax.text(tx + 2.35, y, b, fontsize=8.6, color=g.INK, va="center")
        ax.text(tx + 4.85, y, c, fontsize=8.6, color=g.INK, va="center")
    ax.text(tx, 2.2, "색칠한 줄: 특징 추출기 동결\n(requires_grad_(False), 옵티마이저에\n학습 대상만 넘긴다)", fontsize=8.8, color=g.MUTED)
    ax.set_ylim(1.0, 6.0)
    g.save(fig, "ch15_특징추출기_머리_동결")


def accuracy_by_method(g):
    """15-6: test accuracy per method and n; bar = mean of 5 seeds, dots = each seed."""
    import numpy as np
    fig, axes = g.plt.subplots(1, 3, figsize=(13, 4.4), dpi=200, sharey=False)
    colors = [g.MUTED, g.MUTED, g.BLUE, g.GREEN, g.RED, g.RED]
    for ax, n in zip(axes, [20, 100, 500]):
        for i, m in enumerate(METHODS):
            vals = np.array(ACC[m, n])
            ax.bar(i, vals.mean(), color=colors[i], alpha=0.35 if i != 5 else 0.18, width=0.7,
                   edgecolor=colors[i], lw=1.2, hatch="//" if i == 1 else None)
            ax.scatter(np.full(5, i) + np.linspace(-0.2, 0.2, 5), vals, s=14, color=colors[i], zorder=3)
            ax.text(i, vals.max() + 0.003, f"{vals.mean():.3f}", ha="center", va="bottom", fontsize=7.5, color=g.INK, fontweight="bold")
        lo = min(min(ACC[m, n]) for m in METHODS)
        hi = max(max(ACC[m, n]) for m in METHODS)
        ax.set_ylim(lo - 0.02, hi + 0.025)
        ax.set_xticks(range(len(METHODS)))
        ax.set_xticklabels(METHODS, rotation=40, ha="right", fontsize=8.5)
        ax.set_title(f"클래스마다 n = {n}장", fontsize=10)
        ax.grid(True, axis="y", lw=0.6)
    axes[0].set_ylabel("테스트 정확도 (2,000장)")
    fig.suptitle("방식별 테스트 정확도: 막대 = 시드 5개 평균, 점 = 시드별 (세로축 범위가 그림마다 다르다, 실행 PC 실측)",
                 fontsize=10, color=g.INK)
    fig.tight_layout()
    g.save(fig, "ch15_방식별_정확도")


def cost(g):
    """15-7: trainable parameters and median training time per method (seed 0, n = 500)."""
    fig, (a1, a2) = g.plt.subplots(1, 2, figsize=(12, 4.0), dpi=200)
    labels = [c[0] for c in COST]
    params = [c[1] for c in COST]
    secs = [c[2] for c in COST]
    accs = [c[3] for c in COST]
    y = list(range(len(COST)))[::-1]
    a1.barh(y, params, color=g.BLUE, alpha=0.5, edgecolor=g.BLUE)
    for yi, v in zip(y, params):
        a1.text(v + 30, yi, f"{v:,}", va="center", fontsize=8.5, color=g.INK)
    a1.set_yticks(y); a1.set_yticklabels(labels, fontsize=8.8)
    a1.set_xlabel("학습 가능 매개변수 수"); a1.set_xlim(0, max(params) * 1.25)
    a1.grid(True, axis="x", lw=0.6)
    base = secs[2]
    a2.barh(y, secs, color=g.RED, alpha=0.5, edgecolor=g.RED)
    for yi, v, acc in zip(y, secs, accs):
        a2.text(v + max(secs) * 0.02, yi, f"{v:.2f}초 (x{base / v:.1f} 빠름), 정확도 {acc:.3f}" if v < base * 0.95
                else f"{v:.2f}초, 정확도 {acc:.3f}", va="center", fontsize=8.3, color=g.INK)
    a2.set_yticks(y); a2.set_yticklabels([])
    a2.set_xlabel("학습 시간(초, 3번 중앙값, 실행 PC sample)"); a2.set_xlim(0, max(secs) * 1.9)
    a2.grid(True, axis="x", lw=0.6)
    fig.suptitle("비용 비교 (시드 0, 클래스마다 500장, 60에폭). 배율은 사전학습 고정(매 스텝 통과) 대비, 시간은 PC·부하에 따라 달라진다",
                 fontsize=10, color=g.INK)
    fig.tight_layout()
    g.save(fig, "ch15_비용")


def lr_steps(g):
    """15-8: full fine-tuning, n = 20, mean validation accuracy of 5 seeds vs optimizer steps."""
    fig, ax = g.plt.subplots(figsize=(8, 4.3), dpi=200)
    for (lr, vals), color, mk in zip(CURVE.items(), [g.RED, g.BLUE], ["o", "s"]):
        ax.plot(CURVE_STEPS, vals, color=color, lw=2.0, marker=mk, ms=4, label=f"학습률 {lr}")
    ax.axvline(60, color=g.MUTED, lw=1.2, ls="--")
    ax.text(90, 0.755, "점선: 60스텝 = 15-6절 표의 조건\n(n = 20, 60에폭)", fontsize=8.8, color=g.MUTED, va="bottom")
    ax.set_xlabel("옵티마이저 스텝 수 (n = 20이면 1에폭 = 1스텝)")
    ax.set_ylabel("검증 정확도 (2,000장, 시드 5개 평균)")
    ax.set_xlim(0, 1230)
    ax.grid(True, lw=0.6)
    ax.legend(fontsize=9, loc="lower right")
    ax.set_title("전체 미세조정: 같은 스텝 수에서 학습률 비교 (실행 PC 실측)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch15_학습률_스텝")


FIGURES = {
    "ch15_데이터_분할": data_split,
    "ch15_특징추출기_머리_동결": structure,
    "ch15_방식별_정확도": accuracy_by_method,
    "ch15_비용": cost,
    "ch15_학습률_스텝": lr_steps,
}
