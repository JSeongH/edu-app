"""49장 그림(content/ai/ch49_선택_프로젝트.md). 장수는 원고 코드 블록을 실행해 얻는다."""


def shifted_scanner(g):
    """49-6: 밀린 칸 수마다 397장이 어디로 갔는지 쌓은 막대로 보인다."""
    n = g.chapter_code("ch49", 4)                            # 모델, 보류, 테스트, 밀림까지
    fig, ax = g.plt.subplots(figsize=(9, 3.9), dpi=200)
    from matplotlib.colors import to_rgb
    on_bar = "white" if sum(to_rgb(g.INK)) < 1.5 else "#17191c"      # 어두운 화면의 막대는 밝으므로 글자를 어둡게
    names = ["밀리지 않음", "한 칸 밀림", "두 칸 밀림"]
    for px, name in enumerate(names):
        r = n["handle"](n["model"], n["shifted"](n["X_te"], px), n["y_te"], n["CUT"])
        parts = [(r["자동"] - r["자동 오류"], g.GREEN, "맞음"), (r["자동 오류"], g.RED, "틀림"), (r["보류"], g.MUTED, "넘김")]
        left = 0
        for count, color, label in parts:
            ax.barh(px, count, left=left, color=color, height=0.5, edgecolor="none", label=label if px == 0 else None)
            wide = count >= 20
            x = left + count / 2
            ax.text(x, px if wide else px - 0.36, f"{count}", ha="center", va="center", fontsize=12,
                    color=on_bar if wide else color, weight="bold")
            left += count
    ax.set_yticks(range(3), names, fontsize=12)
    ax.invert_yaxis()
    ax.set_xlim(0, 400)
    ax.set_ylim(2.5, -0.6)
    ax.set_xlabel("테스트 그림 397장")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
    handles, _ = ax.get_legend_handles_labels()
    ax.legend(handles, ["바르게 자동 처리", "틀리게 자동 처리", "사람에게 넘김"], loc="upper center", bbox_to_anchor=(0.5, 1.18), ncol=3, frameon=False, fontsize=11)
    fig.tight_layout()
    g.save(fig, "ch49_밀린_스캐너")


FIGURES = {"ch49_밀린_스캐너": shifted_scanner}
