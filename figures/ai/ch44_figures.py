"""44장 그림(content/ai/ch44_이상_탐지.md). figures.py가 FIGURES를 읽는다. 수치는 원고 코드 블록을 실행해 얻는다."""


def two_faults(g):
    """44-6: 고장 두 건(열) × 이상 점수 두 가지(행)."""
    n = g.chapter_code("ch44", 4)                            # 기록, 센서별 기준, 관계 기준까지
    score = [n["gap_test"], n["relation_gap"](n["test"], n["A"])]
    limit = [n["limit_own"], n["limit_rel"]]
    rows = ["평소와의 차이 (도)", "이웃과의 차이 (도)"]
    cols = [(0, "고장 1: A1 혼자 +0.8도", 176, 236, 200, 212), (3, "고장 2: B실 전체 +1.0도 (B1의 점수)", 380, 444, 400, 424)]
    fig, axes = g.plt.subplots(2, 2, figsize=(10, 5.6), dpi=200, sharey=True)
    for c, (s, title, lo, hi, a, b) in enumerate(cols):
        for r in range(2):
            ax = axes[r][c]
            ax.axvspan(a - 0.5, b - 0.5, color=g.FILL["yellow"], lw=0)
            ax.plot(range(lo, hi), score[r][lo:hi, s], color=g.BLUE, lw=1.6, marker="o", ms=3)
            ax.axhline(limit[r][s], color=g.RED, ls="--", lw=1.5)
            ax.text(hi - 1, limit[r][s] + 0.05, f"기준 {limit[r][s]:.2f}", color=g.RED, ha="right", fontsize=9.5)
            ax.set_ylim(0, 2.2)
            ax.set_xlim(lo, hi - 1)
            ax.grid(True, axis="y", lw=0.6)
            ax.set_axisbelow(True)
            if r == 0:
                ax.set_title(title, fontsize=11)
            else:
                ax.set_xlabel("시험 기록의 시각 (시간)")
        axes[c][0].set_ylabel(rows[c])
    fig.tight_layout()
    g.save(fig, "ch44_두_고장_두_점수")


FIGURES = {"ch44_두_고장_두_점수": two_faults}
