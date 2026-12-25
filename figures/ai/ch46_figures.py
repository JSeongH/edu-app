"""46장 그림(content/ai/ch46_데이터_수명주기와_합성_데이터.md). 점수는 원고 코드 블록을 실행해 얻는다."""


def lifecycle(g):
    """46-3: 수집에서 평가까지의 흐름, 훈련 쪽에서만 나오는 합성, 삭제 요청."""
    fig, ax = g.canvas(11, 4.6)
    steps = [("수집", "출처\n사용 조건"), ("점검", "중복\n라벨 충돌"), ("분할", "묶는 기준\n시드"),
             ("학습", "데이터 버전"), ("평가", "평가 묶음\n버전")]
    xs = [0.2, 2.45, 4.7, 6.95, 9.2]
    for x, (name, note) in zip(xs, steps):
        g.box(ax, x, 3.3, 1.55, 0.8, name, fc=g.FILL["blue"], ec=g.BLUE, size=13, bold=True)
        ax.text(x + 0.78, 3.08, note, ha="center", va="top", fontsize=10, color=g.INK)
    for a, b in zip(xs, xs[1:]):
        g.arrow(ax, (a + 1.6, 3.7), (b - 0.05, 3.7))
    g.box(ax, 5.75, 1.35, 2.3, 0.8, "합성 (훈련 쪽만)", fc=g.FILL["green"], ec=g.GREEN, size=11.5, bold=True)
    ax.text(6.9, 1.12, "원본 번호·만든 방법", ha="center", va="top", fontsize=10, color=g.INK)
    g.arrow(ax, (6.1, 3.28), (6.45, 2.2), color=g.GREEN)
    g.arrow(ax, (7.45, 2.2), (7.45, 2.72), color=g.GREEN, style="-")
    g.arrow(ax, (8.3, 2.72), (8.3, 3.28), color=g.GREEN)
    g.arrow(ax, (7.45, 2.72), (8.3, 2.72), color=g.GREEN, style="-")
    g.box(ax, 0.2, 0.2, 1.9, 0.7, "삭제 요청", fc=g.FILL["red"], ec=g.RED, size=11.5, bold=True)
    g.arrow(ax, (0.45, 0.95), (0.45, 3.28), color=g.RED, ls="--")
    g.arrow(ax, (2.15, 0.65), (5.7, 1.6), color=g.RED, ls="--")
    g.arrow(ax, (2.15, 0.4), (8.72, 0.4), color=g.RED, style="-", ls="--")
    g.arrow(ax, (8.72, 0.4), (8.4, 3.28), color=g.RED, ls="--")
    ax.text(5.4, 0.18, "원본 → 합성 → 이 버전을 쓴 모델까지 되짚는다", ha="center", va="center", fontsize=10, color=g.RED)
    g.save(fig, "ch46_데이터_한살이")


def split_order(g):
    """46-7: 시드 20개의 점수 네 가지."""
    n = g.chapter_code("ch46", 5)
    result = n["result"]
    labels = ["불린 뒤 나눔\n(평가 200장)", "나눈 뒤 불림\n(평가 40장)", "불린 모델\n(숨긴 1,597장)", "원본만 쓴 모델\n(숨긴 1,597장)"]
    colors = [g.RED, g.BLUE, g.GREEN, g.MUTED]
    fig, ax = g.plt.subplots(figsize=(9.4, 4.0), dpi=200)
    for i, (v, c) in enumerate(zip(result.T, colors)):
        spread = [i + 0.022 * (k - 9.5) for k in range(len(v))]
        ax.scatter(v, spread, s=20, color=c, alpha=0.75, lw=0)
        ax.plot([v.mean()] * 2, [i - 0.33, i + 0.33], color=c, lw=3)
        ax.text(1.008, i, f"평균 {v.mean():.3f}", va="center", fontsize=10, color=c)
    ax.set_yticks(range(4), labels)
    ax.set_ylim(3.6, -0.6)
    ax.set_xlim(0.89, 1.03)
    ax.set_xticks([0.90, 0.92, 0.94, 0.96, 0.98, 1.00])
    ax.set_xlabel("정확도 (점 하나 = 시드 하나)")
    ax.grid(True, axis="x", lw=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    g.save(fig, "ch46_나누는_순서")


FIGURES = {"ch46_데이터_한살이": lifecycle, "ch46_나누는_순서": split_order}
