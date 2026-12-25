"""45장 그림(content/ai/ch45_모방학습과_오프라인_강화학습.md). 수치는 원고 코드 블록을 실행해 얻는다."""


def known_cells(g):
    """45-6: 마른 날 시범의 표와 복구 시범을 더한 표."""
    n = g.chapter_code("ch45", 4)                            # 환경, 복제, 보고, 복구 시범까지
    rows, cols, start, goal = n["ROWS"], n["COLS"], n["START"], n["GOAL"]
    fig, axes = g.plt.subplots(1, 2, figsize=(11, 4.0), dpi=200)
    for ax, table, title in [(axes[0], n["table"], "마른 날 시범 70쌍"), (axes[1], n["table_dagger"], "복구 시범 42쌍을 더한 뒤")]:
        for r in range(rows):
            for c in range(cols):
                a = table.get((r, c))
                fc = g.FILL["green"] if (r, c) == goal else g.FILL["blue"] if a else g.FILL["faint"]
                ax.add_patch(g.plt.Rectangle((c, r), 1, 1, fc=fc, ec=g.MUTED, lw=1.0))
                text = "G" if (r, c) == goal else a or "?"
                ax.text(c + 0.5, r + 0.5, text, ha="center", va="center", fontsize=17 if a else 12,
                        color=g.INK if a or (r, c) == goal else g.MUTED)
                if (r, c) == start:
                    ax.text(c + 0.1, r + 0.14, "S", ha="left", va="center", fontsize=9, color=g.INK, fontweight="bold")
        ax.set_xlim(0, cols)
        ax.set_ylim(rows, 0)
        ax.set_aspect("equal")
        ax.set_xticks([c + 0.5 for c in range(cols)], range(cols))
        ax.set_yticks([r + 0.5 for r in range(rows)], range(rows))
        ax.tick_params(length=0)
        ax.set_xlabel("열")
        ax.set_ylabel("행")
        ax.set_title(f"{title}: 아는 칸 {len(table)}개", fontsize=11)
    fig.tight_layout()
    g.save(fig, "ch45_아는_칸_지도")


FIGURES = {"ch45_아는_칸_지도": known_cells}
