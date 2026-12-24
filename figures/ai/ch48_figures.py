"""48장 그림(content/ai/ch48_신뢰성_공정성과_자동_평가의_한계.md). 판정은 원고 코드 블록을 실행해 얻는다."""


def twelve_answers(g):
    """48-5: 재판정 × 자동 판정 네 칸에 답안 열두 개를 놓는다."""
    n = g.chapter_code("ch48", 3)                            # 답안, 자동 판정, 재판정까지
    auto, final, first = n["auto"], n["final"], n["first"]
    fig, ax = g.canvas(9, 5.0)
    ax.set_xlim(0, 9)
    ax.set_ylim(0, 5)
    names = {(1, 1): ("맞은 답을 통과시킴", None), (1, 0): ("틀린 답을 통과시킴", "red"),
             (0, 1): ("맞은 답을 떨어뜨림", "red"), (0, 0): ("틀린 답을 떨어뜨림", None)}
    from matplotlib.patches import FancyBboxPatch, Rectangle
    for (a, f), (title, fill) in names.items():
        x, y = (1.35 if f else 5.15), (2.65 if a else 0.75)
        ax.add_patch(Rectangle((x, y), 3.7, 1.8, facecolor=g.FILL[fill] if fill else "none", edgecolor=g.MUTED, lw=1.2))
        ids = [i for i in auto if auto[i] == a and final[i] == f]
        ax.text(x + 0.15, y + 1.5, f"{title} · {len(ids)}개", fontsize=11, color=g.INK, va="center")
        for k, i in enumerate(ids):
            changed = first[i] != final[i]
            ax.add_patch(FancyBboxPatch((x + 0.2 + 0.86 * k, y + 0.4), 0.62, 0.56, boxstyle="round,pad=0.02,rounding_size=0.12",
                                        facecolor=g.FILL["blue" if i[0] == "a" else "yellow"], edgecolor=g.INK,
                                        lw=1.8 if changed else 1.0, ls="--" if changed else "-"))
            ax.text(x + 0.51 + 0.86 * k, y + 0.67, i, fontsize=12, color=g.INK, ha="center", va="center")
    for x, t in [(3.2, "재판정: 맞은 답"), (7.0, "재판정: 틀린 답")]:
        ax.text(x, 4.7, t, fontsize=12, color=g.INK, ha="center", va="center")
    for y, t in [(3.55, "자동:\n통과"), (1.65, "자동:\n실패")]:
        ax.text(0.7, y, t, fontsize=12, color=g.INK, ha="center", va="center")
    for x, fill, ls, t in [(1.4, "blue", "-", "용어반(a)"), (3.4, "yellow", "-", "풀이반(b)"), (5.4, None, "--", "사람의 첫 채점이 바뀐 답")]:
        ax.add_patch(Rectangle((x, 0.22), 0.3, 0.24, facecolor=g.FILL[fill] if fill else "none", edgecolor=g.INK, ls=ls, lw=1.2))
        ax.text(x + 0.42, 0.34, t, fontsize=10.5, color=g.INK, va="center")
    g.save(fig, "ch48_열두_답안의_자리")


FIGURES = {"ch48_열두_답안의_자리": twelve_answers}
