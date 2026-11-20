"""17장 그림(원고 content/ai/ch17_임베딩_검색과_RAG.md). figures.py가 읽어 FIGURES에 합친다.

규약: 이 파일은 import 없이 FIGURES만 둔다. 함수는 인수 g(실행 중인 figures.py 모듈)를 받아
g.INK·g.canvas·g.save처럼 늘 g.로 읽는다. 필요한 라이브러리는 함수 안에서 import한다.
빼기 기호는 ASCII '-'로 쓴다(Malgun Gothic에 U+2212 글리프가 없다).
수치는 원고의 text 출력(작성 PC에서 받은 위키백과 판, 17-13절 표)을 상수로 옮긴다.
위키백과 본문 글자는 그림에 넣지 않는다(길이·점수·문서 제목만).
"""

# 원고 17-3절 text 출력: 청크 591개, 50자 구간별 청크 수, 분위수, 문서별 청크 수
N_CHUNKS = 591
LEN_HIST = [23, 41, 53, 64, 44, 53, 43, 43, 65, 54, 51, 57]          # 구간 [0,50), [50,100), …, [550,600]
LEN_Q = {"25%": 176, "중앙값": 321, "75%": 464}
TARGET = 600
PER_DOC = [("이순신", 64), ("수원 화성", 58), ("판소리", 52), ("경복궁", 46), ("세종", 44), ("독도", 42), ("석굴암", 32),
           ("백두산", 25), ("태권도", 23), ("제주도", 22), ("거북선", 21), ("김치", 20), ("조선왕조실록", 20),
           ("훈민정음", 15), ("아리랑", 13), ("비빔밥", 12), ("씨름", 12), ("한라산", 11), ("장영실", 10), ("동의보감", 10),
           ("합천 해인사 대장경판", 9), ("첨성대", 9), ("한글날", 8), ("직지심체요절", 7), ("측우기", 6)]
# 원고 17-5절 output: 배치 둘째 문장 "query: 첨성대"는 L = 14 중 실제 토큰 9개, 패딩 5개, d = 384
POOL_L, POOL_REAL, POOL_D = 14, 9, 384
# 원고 17-4·17-6절 text 출력: (정답 문서 적중, 정답 청크 포함), 질문 12개
HITS = {"기준선": {1: (9, 6), 3: (11, 10), 5: (12, 11)},
        "e5": {1: (11, 11), 3: (12, 12), 5: (12, 12)}}
# 원고 17-8절 text 출력: 2×2 오류 표(k = 3)
ERR = {(True, True): [0, 4, 11], (True, False): [1, 2, 3, 5, 6, 7, 8, 9, 10],
       (False, True): [], (False, False): []}


def rag_flow(g):
    """원고 17-2절 핵심 그림: 검색 단계(위)와 생성 단계(아래)."""
    fig, ax = g.canvas(12.6, 6.6)
    # 검색 단계
    ax.text(0.2, 6.25, "검색", fontsize=12, fontweight="bold", color=g.BLUE)
    g.box(ax, 0.2, 4.6, 1.6, 0.9, "질문", fc=g.FILL["faint"], ec=g.INK, size=11)
    g.box(ax, 2.3, 4.6, 2.3, 0.9, "e5 임베딩\n(query: 접두어)", fc=g.FILL["blue"], ec=g.BLUE, size=10)
    g.box(ax, 5.1, 4.6, 1.9, 0.9, "질문 벡터\n(384,)", fc=g.FILL["faint"], ec=g.INK, size=10)
    g.box(ax, 7.5, 4.6, 2.2, 0.9, "유사도 = 내적\n(정규화한 벡터)", fc=g.FILL["yellow"], ec=g.INK, size=10)
    g.box(ax, 10.2, 4.6, 2.2, 0.9, "상위 k개 청크", fc=g.FILL["green"], ec=g.GREEN, size=10.5, bold=True)
    for a, b in [((1.8, 5.05), (2.28, 5.05)), ((4.6, 5.05), (5.08, 5.05)), ((7.0, 5.05), (7.48, 5.05)),
                 ((9.7, 5.05), (10.18, 5.05))]:
        g.arrow(ax, a, b)
    g.box(ax, 7.5, 5.75, 2.2, 0.7, "청크 벡터\n(청크 수, 384)", fc=g.FILL["faint"], ec=g.MUTED, size=9.5)
    g.arrow(ax, (8.6, 5.73), (8.6, 5.52), color=g.MUTED)
    ax.text(4.6, 6.1, "준비(한 번만): 문서 → 청크 → e5 임베딩(passage: 접두어)", fontsize=9.5, color=g.MUTED,
            ha="center")
    g.arrow(ax, (6.9, 6.1), (7.48, 6.1), color=g.MUTED, ls="--")
    # 경계
    ax.plot([0.2, 12.4], [4.1, 4.1], color=g.MUTED, lw=1, ls=":")
    ax.text(12.4, 3.7, "실패는 검색에서도, 생성에서도 날 수 있다", fontsize=9.5, color=g.RED, ha="right")
    # 생성 단계
    ax.text(0.2, 3.65, "생성", fontsize=12, fontweight="bold", color=g.GREEN)
    g.box(ax, 0.2, 1.5, 3.4, 1.8, "[1] 청크\n[2] 청크\n[3] 청크", fc=g.FILL["green"], ec=g.GREEN, size=10)
    g.box(ax, 3.9, 2.45, 3.4, 0.85, "시스템 지시: 자료만 근거,\n근거 번호, 없으면 '자료에 없음'", fc=g.FILL["faint"],
          ec=g.INK, size=9)
    g.box(ax, 3.9, 1.5, 3.4, 0.75, "질문", fc=g.FILL["faint"], ec=g.INK, size=10)
    g.box(ax, 7.8, 1.5, 1.9, 1.8, "프롬프트\n(대화 템플릿)", fc=g.FILL["yellow"], ec=g.INK, size=10)
    g.box(ax, 10.0, 2.45, 2.4, 0.85, "LLM\n(Qwen, 그리디)", fc=g.FILL["blue"], ec=g.BLUE, size=10)
    g.box(ax, 10.0, 1.5, 2.4, 0.75, "답 + 근거 번호", fc=g.FILL["green"], ec=g.GREEN, size=10, bold=True)
    g.arrow(ax, (10.4, 4.58), (3.0, 3.32), color=g.GREEN)
    g.arrow(ax, (3.6, 2.4), (7.78, 2.4))
    g.arrow(ax, (7.3, 2.87), (7.78, 2.87))
    g.arrow(ax, (7.3, 1.87), (7.78, 1.87))
    g.arrow(ax, (9.7, 2.87), (9.98, 2.87))
    g.arrow(ax, (11.2, 2.43), (11.2, 2.27))
    ax.text(0.2, 0.75, "검색 단계가 질문과 가까운 청크 k개를 고르고, 생성 단계가 그 청크를 근거로 답을 쓴다. "
                       "모델의 가중치는 바뀌지 않는다.", fontsize=10.5, color=g.INK)
    ax.set_ylim(0.4, 6.6)
    g.save(fig, "ch17_RAG흐름")


def chunks(g):
    """원고 17-3절 text: 청크 길이 히스토그램과 문서별 청크 수(본문 글자 없음)."""
    fig, (a1, a2) = g.plt.subplots(1, 2, figsize=(11.6, 5.2), dpi=200, gridspec_kw={"width_ratios": [1.15, 1]})
    centers = [25 + 50 * k for k in range(len(LEN_HIST))]
    a1.bar(centers, LEN_HIST, width=46, color=g.FILL["blue"], edgecolor=g.BLUE)
    for x, v in zip(centers, LEN_HIST):
        a1.text(x, v + 1, str(v), ha="center", fontsize=8.5, color=g.INK)
    a1.axvline(LEN_Q["중앙값"], color=g.RED, lw=1.6, ls="--")
    a1.text(LEN_Q["중앙값"] + 6, 74, f"중앙값 {LEN_Q['중앙값']}자", color=g.RED, fontsize=9.5)
    a1.axvline(TARGET, color=g.MUTED, lw=1.6)
    a1.text(TARGET - 6, 74, f"목표 {TARGET}자", color=g.MUTED, fontsize=9.5, ha="right")
    a1.set_xlim(0, 620)
    a1.set_ylim(0, 80)
    a1.set_xlabel("청크 길이(글자)")
    a1.set_ylabel("청크 수")
    a1.grid(True, axis="y", lw=0.6)
    a1.set_axisbelow(True)
    a1.set_title(f"청크 {N_CHUNKS}개의 길이 (50자 구간, 25% {LEN_Q['25%']}자 · 75% {LEN_Q['75%']}자)", fontsize=10)
    names = [t for t, _ in PER_DOC][::-1]
    vals = [n for _, n in PER_DOC][::-1]
    a2.barh(range(len(vals)), vals, color=g.FILL["green"], edgecolor=g.GREEN, height=0.7)
    for k, v in enumerate(vals):
        a2.text(v + 0.8, k, str(v), va="center", fontsize=8, color=g.INK)
    a2.set_yticks(range(len(vals)))
    a2.set_yticklabels(names, fontsize=8.5)
    a2.set_xlim(0, 72)
    a2.set_xlabel("청크 수")
    a2.grid(True, axis="x", lw=0.6)
    a2.set_axisbelow(True)
    a2.set_title("문서별 청크 수 (많은 순)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch17_청크")
    return sum(LEN_HIST), sum(n for _, n in PER_DOC)


def mean_pool(g):
    """원고 17-5절: L = 14(실제 9 + 패딩 5)에서 마스크를 곱하고 실제 길이 9로 나눈다."""
    fig, ax = g.canvas(12.8, 6.4)
    cols, cw, rh, top = 6, 0.42, 0.34, 5.6
    def grid(x0, masked):
        for r in range(POOL_L):
            pad = r >= POOL_REAL
            for c in range(cols):
                fc = g.FILL["faint"] if (pad and masked) else (g.GRAY if pad else g.FILL["blue"])
                ax.add_patch(g.plt.Rectangle((x0 + c * cw, top - (r + 1) * rh), cw, rh, fc=fc, ec=g.FILL["edge"],
                                             lw=0.8))
                if pad and masked:
                    ax.text(x0 + c * cw + cw / 2, top - (r + 0.5) * rh, "0", ha="center", va="center",
                            fontsize=7.5, color=g.MUTED)
        ax.text(x0 + cols * cw / 2, top - POOL_L * rh - 0.3, f"(L = {POOL_L}, d = {POOL_D} 중 일부)", ha="center",
                fontsize=9, color=g.MUTED)
    x_h, x_m, x_p = 0.9, 4.1, 5.6
    ax.text(x_h + cols * cw / 2, top + 0.25, "은닉 상태 h", ha="center", fontsize=11, fontweight="bold", color=g.INK)
    grid(x_h, False)
    for r in range(POOL_L):
        label = f"토큰 {r + 1}" if r < POOL_REAL else "패딩"
        ax.text(x_h - 0.1, top - (r + 0.5) * rh, label, ha="right", va="center", fontsize=8,
                color=g.INK if r < POOL_REAL else g.MUTED)
    # mask column
    ax.text(x_m + cw / 2, top + 0.25, "mask", ha="center", fontsize=11, fontweight="bold", color=g.INK)
    for r in range(POOL_L):
        one = r < POOL_REAL
        ax.add_patch(g.plt.Rectangle((x_m, top - (r + 1) * rh), cw, rh, fc=g.FILL["green"] if one else g.FILL["red"],
                                     ec=g.FILL["edge"], lw=0.8))
        ax.text(x_m + cw / 2, top - (r + 0.5) * rh, "1" if one else "0", ha="center", va="center", fontsize=8.5,
                color=g.INK)
    ax.text(3.95, top - POOL_L * rh / 2, "×", ha="center", va="center", fontsize=18, color=g.INK)
    ax.text(5.2, top - POOL_L * rh / 2, "=", ha="center", va="center", fontsize=18, color=g.INK)
    ax.text(x_p + cols * cw / 2, top + 0.25, "h × mask", ha="center", fontsize=11, fontweight="bold", color=g.INK)
    grid(x_p, True)
    # sum / real length -> vector
    xa = x_p + cols * cw + 0.25
    g.arrow(ax, (xa, top - POOL_L * rh / 2), (xa + 1.3, top - POOL_L * rh / 2), color=g.RED)
    ax.text(xa + 0.65, top - POOL_L * rh / 2 + 0.35, f"위치 방향 합\n÷ 실제 길이 {POOL_REAL}", ha="center",
            fontsize=9.5, color=g.RED)
    xv = xa + 1.45
    for c in range(cols):
        ax.add_patch(g.plt.Rectangle((xv + c * cw, top - POOL_L * rh / 2 - rh / 2), cw, rh, fc=g.FILL["yellow"],
                                     ec=g.INK, lw=0.8))
    ax.text(xv + cols * cw / 2, top - POOL_L * rh / 2 + 0.4, f"문장 벡터 ({POOL_D},)", ha="center", fontsize=10,
            fontweight="bold", color=g.INK)
    ax.text(0.2, -0.15, f"패딩 칸 벡터까지 더해 {POOL_L}로 나누면(단순 평균) 패딩 칸 수에 따라 값이 달라진다. "
                       f"마스크 합({POOL_REAL})으로 나누면 패딩을 몇 칸 붙여도 같다.", fontsize=10, color=g.INK)
    ax.set_ylim(-0.4, 6.1)
    g.save(fig, "ch17_평균풀링")


def search_compare(g):
    """원고 17-6절 text: k = 1, 3, 5에서 기준선과 e5의 정답 문서 적중·정답 청크 포함(질문 12개)."""
    fig, ax = g.plt.subplots(figsize=(8.6, 4.4), dpi=200)
    ks = [1, 3, 5]
    series = [("기준선 정답 문서", "기준선", 0, g.FILL["faint"], g.MUTED, None),
              ("기준선 정답 청크", "기준선", 1, g.FILL["faint"], g.MUTED, "//"),
              ("e5 정답 문서", "e5", 0, g.FILL["blue"], g.BLUE, None),
              ("e5 정답 청크", "e5", 1, g.FILL["blue"], g.BLUE, "//")]
    w = 0.2
    for s, (label, m, j, fc, ec, hatch) in enumerate(series):
        xs = [i + (s - 1.5) * w for i in range(len(ks))]
        vs = [HITS[m][k][j] for k in ks]
        ax.bar(xs, vs, width=w * 0.92, color=fc, edgecolor=ec, hatch=hatch, lw=1.3, label=label)
        for x, v in zip(xs, vs):
            ax.text(x, v + 0.15, str(v), ha="center", fontsize=9, color=g.INK)
    ax.set_xticks(range(len(ks)))
    ax.set_xticklabels([f"k = {k}" for k in ks], fontsize=10.5)
    ax.set_ylim(0, 13.8)
    ax.set_yticks(range(0, 13, 2))
    ax.set_ylabel("맞힌 질문 수 (12개 중)")
    ax.grid(True, axis="y", lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(fontsize=9, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1), frameon=False)
    ax.set_title("상위 k 정답 문서 적중과 정답 청크 포함: 글자 두 개 조각 기준선 대 e5 (이 12문항)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch17_검색비교")


def error_table(g):
    """원고 17-8절 text: 검색 성공·실패 × 생성 성공·실패 2×2 표(k = 3)."""
    fig, ax = g.canvas(10.6, 4.9)
    x0, y0, cw, ch = 2.4, 0.9, 3.6, 1.45
    ax.text(x0 + cw / 2, y0 + 2 * ch + 0.25, "생성 성공", ha="center", fontsize=11, fontweight="bold", color=g.INK)
    ax.text(x0 + 1.5 * cw, y0 + 2 * ch + 0.25, "생성 실패", ha="center", fontsize=11, fontweight="bold", color=g.INK)
    for r, ret in enumerate([True, False]):
        y = y0 + (1 - r) * ch
        ax.text(x0 - 0.15, y + ch / 2, "검색 성공" if ret else "검색 실패", ha="right", va="center", fontsize=11,
                fontweight="bold", color=g.INK)
        for c, gen in enumerate([True, False]):
            items = ERR[(ret, gen)]
            fill = "green" if (ret and gen) else ("red" if items else "faint")
            g.box(ax, x0 + c * cw, y, cw - 0.08, ch - 0.08,
                  f"{len(items)}문항\n" + (", ".join(map(str, items)) if items else "-"),
                  fc=g.FILL[fill], ec=g.MUTED, size=10.5)
    ax.text(x0 + 2 * cw + 0.1, y0 + 1.5 * ch, "고칠 곳:\n프롬프트·모델", fontsize=9.5, color=g.RED, va="center")
    ax.text(x0 + 2 * cw + 0.1, y0 + 0.5 * ch, "고칠 곳:\n청크·k·임베딩", fontsize=9.5, color=g.MUTED, va="center")
    ax.text(0.2, 0.35, "질문 12개, k = 3. 검색 성공 = 상위 3개에 정답 문서의 청크이면서 정답 문자열이 든 청크가 있다.",
            fontsize=9.5, color=g.MUTED)
    ax.set_ylim(0.1, 4.6)
    g.save(fig, "ch17_오류표")
    return {k: len(v) for k, v in ERR.items()}


FIGURES = {
    "ch17_RAG흐름": rag_flow,
    "ch17_청크": chunks,
    "ch17_평균풀링": mean_pool,
    "ch17_검색비교": search_compare,
    "ch17_오류표": error_table,
}
