"""47장 그림(content/ai/ch47_모델_제공과_운영.md). 수치는 원고 코드 블록을 실행해 얻는다."""


def four_weeks(g):
    """47-5: 거리 PSI × (실제 지연 비율 - 예측 평균)."""
    n = g.chapter_code("ch47", 3)                            # p95, 네 주, PSI 함수까지
    fig, ax = g.plt.subplots(figsize=(9, 5.0), dpi=200)
    cut_x, cut_y, right, top = 0.1, 0.05, 0.72, 0.30
    ax.axhspan(cut_y, top, xmax=(cut_x + 0.04) / (right + 0.04), color=g.FILL["red"], lw=0, zorder=0)
    ax.axvline(cut_x, color=g.MUTED, ls="--", lw=1.2)
    ax.axhline(cut_y, color=g.MUTED, ls="--", lw=1.2)
    notes = [(0.12, 0.275, "입력 변화 + 확률 어긋남", "left"), (0.12, -0.022, "입력만 변함: 라벨부터 확보", "left"),
             (-0.032, 0.284, "입력 경보 없음,", "left"), (-0.032, 0.267, "확률은 어긋남", "left")]
    for x, y, text, ha in notes:
        ax.text(x, y, text, fontsize=10, color=g.INK, ha=ha, va="center")
    colors = [g.MUTED, g.BLUE, g.RED, g.GREEN]
    for (name, (X, y)), c in zip(n["weeks"].items(), colors):
        a = n["psi"](n["X_tr"][:, 0], X[:, 0])
        b = float(y.mean() - n["model"].predict_proba(X)[:, 1].mean())
        ax.scatter([a], [b], s=90, color=c, zorder=3)
        ax.annotate(f"{name}\n({a:.3f}, {b:.3f})", (a, b), xytext=(9, 7), textcoords="offset points", fontsize=10, color=c)
    ax.set_xlim(-0.04, right)
    ax.set_ylim(-0.04, top)
    ax.set_xlabel("거리의 PSI (라벨 없이 바로 잼)")
    ax.set_ylabel("실제 지연 비율 - 예측 평균 (라벨 필요)")
    fig.tight_layout()
    g.save(fig, "ch47_네_가지_주")


FIGURES = {"ch47_네_가지_주": four_weeks}
