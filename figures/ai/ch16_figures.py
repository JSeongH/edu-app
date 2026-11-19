"""16장 그림(원고 content/ai/ch16_LLM과_텍스트_생성.md). figures.py가 읽어 FIGURES에 합친다.

규약: 이 파일은 import 없이 FIGURES만 둔다. 함수는 인수 g(실행 중인 figures.py 모듈)를 받아
g.INK·g.canvas·g.save처럼 늘 g.로 읽는다. 필요한 라이브러리는 함수 안에서 import한다.
빼기 기호는 ASCII '-'로 쓴다(Malgun Gothic에 U+2212 글리프가 없다). 아래첨자는 mathtext로 쓴다.
결정적인 손계산(BPE 병합, 작은 확률표)은 원고와 같은 코드로 다시 계산하고, 모델 값은 원고 출력을 상수로 옮긴다.
"""

# 원고 16-2절 "한 칸 밀기" 예문(01장)
SHIFT_WORDS = ["오늘", "날씨", "가", "맑아서", "산책", "을", "했다"]
# 원고 16-3절 BPE 손계산의 단어 횟수 표와 병합 횟수(4번)
BPE_FREQ = {"학교에": 4, "학교는": 3, "학생은": 3, "학생이": 2, "교실에": 2}
BPE_STEPS = 4
# 원고 16-5절 text 출력: "대한민국의 수도는" 마지막 위치의 다음 토큰 상위 5개(이 원고를 실행한 PC)
NEXT_TOP5 = [("'?' + 줄바꿈", 0.110), ("' 어디'", 0.089), ("' 무엇'", 0.077), ("' __'", 0.057), ("' 서울'", 0.052)]
# 원고 16-6절의 고정 로짓과 토큰 이름
SMALL_NAMES = ["서울", "부산", "대구", "인천", "광주"]
SMALL_LOGITS = [2.0, 1.0, 0.5, 0.0, -1.0]


def _softmax(z, T=1.0):
    import math
    m = max(v / T for v in z)
    e = [math.exp(v / T - m) for v in z]
    s = sum(e)
    return [v / s for v in e]


def shift_one(g):
    """원고 16-2절: 토큰 7개를 한 칸 밀어 입력 6개와 정답 6개를 짝짓는다. 위치 2를 강조한다."""
    w = SHIFT_WORDS
    fig, ax = g.canvas(11.4, 5.6)
    cw, ch, gap, x0 = 1.18, 0.55, 0.2, 1.75
    step = cw + gap
    xs = [x0 + k * step for k in range(len(w))]
    hi = 2                                                        # highlighted input position
    # row 1: the sentence
    ax.text(0.2, 4.85 + ch / 2, "문장 x", va="center", fontsize=11, fontweight="bold", color=g.INK)
    for k, (x, t) in enumerate(zip(xs, w)):
        g.box(ax, x, 4.85, cw, ch, t, fc=g.FILL["faint"], ec=g.MUTED, size=11)
        ax.text(x + cw / 2, 4.85 + ch + 0.12, str(k), ha="center", fontsize=8.5, color=g.MUTED)
    # row 2: model outputs at input positions 0..5
    for k in range(len(w) - 1):
        x = xs[k]
        fc = g.FILL["yellow"] if k == hi else g.FILL["blue"]
        g.box(ax, x + 0.14, 2.75, cw - 0.28, 0.5, f"출력 {k}", fc=fc, ec=g.BLUE, size=9.5)
        g.arrow(ax, (x + cw / 2, 1.83 + ch), (x + cw / 2, 2.73), color=g.MUTED)
        # output at position k -> target k (= token k+1), drawn to the target row cell
        g.arrow(ax, (x + cw - 0.14, 3.0), (xs[k + 1] + 0.25, 3.95 + 0.02), color=g.RED if k == hi else g.MUTED)
    # row 3: targets x[1:], placed under the original token k+1 so the shift is visible
    ax.text(0.2, 3.95 + ch / 2, "정답 x[1:]", va="center", fontsize=11, fontweight="bold", color=g.GREEN)
    for k in range(1, len(w)):
        fc = g.FILL["yellow"] if k == hi + 1 else g.FILL["green"]
        g.box(ax, xs[k], 3.95, cw, ch, w[k], fc=fc, ec=g.GREEN, size=11)
    # row 4: inputs x[:-1]
    ax.text(0.2, 1.83 + ch / 2, "입력 x[:-1]", va="center", fontsize=11, fontweight="bold", color=g.BLUE)
    for k in range(len(w) - 1):
        fc = g.FILL["yellow"] if k <= hi else g.FILL["blue"]
        g.box(ax, xs[k], 1.83, cw, ch, w[k], fc=fc, ec=g.BLUE, size=11)
    ax.text(0.2, 1.05, "위치 2의 출력은 \"오늘 날씨 가\"(노란 칸)를 보고 \"맑아서\"를 맞힌다.", fontsize=10.5, color=g.INK)
    ax.text(0.2, 0.55, f"토큰 L = {len(w)}개 → 입력과 정답이 한 칸 어긋난 예시 L - 1 = {len(w) - 1}개. "
                       "위치 i의 출력은 토큰 i+1을 맞힌다.", fontsize=10.5, color=g.MUTED)
    ax.set_ylim(0.3, 5.7)
    g.save(fig, "ch16_한칸밀기")
    return len(w) - 1


def bpe_steps():
    """원고 16-3절과 같은 BPE: 가장 많은 쌍, 같으면 사전순. 단계마다 (조각 목록들, 병합 쌍, 횟수)."""
    vocab = [(tuple(w), f) for w, f in BPE_FREQ.items()]
    states = [([list(p) for p, _ in vocab], None, None)]
    for _ in range(BPE_STEPS):
        pc = {}
        for pieces, f in vocab:
            for a, b in zip(pieces[:-1], pieces[1:]):
                pc[(a, b)] = pc.get((a, b), 0) + f
        best = min(pc, key=lambda p: (-pc[p], p))
        new = []
        for pieces, f in vocab:
            out, i = [], 0
            while i < len(pieces):
                if i + 1 < len(pieces) and (pieces[i], pieces[i + 1]) == best:
                    out.append(pieces[i] + pieces[i + 1]); i += 2
                else:
                    out.append(pieces[i]); i += 1
            new.append((tuple(out), f))
        vocab = new
        states.append(([list(p) for p, _ in vocab], best, pc[best]))
    return states


def bpe_merge(g):
    """원고 16-3절: 병합 네 번 동안 단어 다섯 개의 조각이 합쳐지는 과정. 새로 생긴 조각을 강조한다."""
    states = bpe_steps()
    words = list(BPE_FREQ)
    fig, ax = g.canvas(12.0, 6.6)
    col_w, x0, row_h, top = 1.95, 2.3, 1.12, 5.6
    unit = 0.42                                                   # width per syllable
    for j, w in enumerate(words):
        ax.text(x0 + j * col_w + 0.65, top + 0.5, f"{w} ({BPE_FREQ[w]}회)", ha="center", fontsize=10,
                fontweight="bold", color=g.INK)
    for r, (pieces_list, pair, cnt) in enumerate(states):
        y = top - r * row_h
        label = "처음(글자)" if pair is None else f"병합 {r}: {pair[0]}+{pair[1]} ({cnt}회)"
        ax.text(0.15, y + 0.2, label, va="center", fontsize=9.5, color=g.INK if pair is None else g.BLUE,
                fontweight="bold")
        for j, pieces in enumerate(pieces_list):
            x = x0 + j * col_w - 0.1
            for p in pieces:
                wdt = unit * len(p)
                new = pair is not None and p == pair[0] + pair[1]
                ax.add_patch(g.plt.Rectangle((x, y), wdt - 0.04, 0.42,
                                             fc=g.FILL["yellow" if new else ("green" if len(p) > 1 else "faint")],
                                             ec=g.RED if new else g.MUTED, lw=1.8 if new else 0.9))
                ax.text(x + (wdt - 0.04) / 2, y + 0.21, p, ha="center", va="center", fontsize=10.5, color=g.INK,
                        fontweight="bold" if new else "normal")
                x += wdt
    ax.text(0.15, -0.15, "노란 칸: 이번 단계에서 새로 합쳐진 조각. 병합 4는 학교+는과 학생+은이 3회로 같아 사전순으로 앞선 쪽을 골랐다.",
            fontsize=10, color=g.MUTED)
    ax.set_ylim(-0.4, 6.4)
    g.save(fig, "ch16_BPE병합")
    return [s[1] for s in states[1:]]


def next_token(g):
    """원고 16-5절 text: "대한민국의 수도는" 다음 토큰 상위 5개의 확률(상수, 이 원고를 실행한 PC)."""
    fig, ax = g.plt.subplots(figsize=(7.2, 3.6), dpi=200)
    labels = [t for t, _ in NEXT_TOP5][::-1]
    vals = [p for _, p in NEXT_TOP5][::-1]
    colors = [g.GREEN if "서울" in t else g.BLUE for t in labels]
    ax.barh(range(len(vals)), vals, color=colors, height=0.6)
    for k, v in enumerate(vals):
        ax.text(v + 0.002, k, f"{v:.3f}", va="center", fontsize=10, color=g.INK)
    ax.set_yticks(range(len(vals)))
    ax.set_yticklabels(labels, fontsize=10.5)
    ax.set_xlim(0, 0.13)
    ax.set_axisbelow(True)
    ax.set_xlabel("다음 토큰 확률")
    ax.grid(True, axis="x", lw=0.6)
    ax.set_title("\"대한민국의 수도는\" 다음 토큰 상위 5개 (Qwen2.5-0.5B-Instruct, 템플릿 없음)\n"
                 f"다섯 개의 합 {sum(vals):.2f}, 나머지는 다른 수많은 토큰에 퍼져 있다", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch16_다음토큰")
    return round(sum(vals), 3)


def temperature(g):
    """원고 16-6절: 같은 로짓 [2, 1, 0.5, 0, -1]에 온도 0.5·1·2를 적용한 확률(결정적 계산)."""
    import math
    Ts = [0.5, 1.0, 2.0]
    fig, axes = g.plt.subplots(1, 3, figsize=(10.5, 3.6), dpi=200, sharey=True)
    table = {}
    for ax, T in zip(axes, Ts):
        p = _softmax(SMALL_LOGITS, T)
        table[T] = [round(v, 3) for v in p]
        H = -sum(v * math.log2(v) for v in p if v > 0)
        ax.bar(range(5), p, color=[g.BLUE] + [g.MUTED] * 4, width=0.65)
        for k, v in enumerate(p):
            ax.text(k, v + 0.015, f"{v:.3f}", ha="center", fontsize=8.5, color=g.INK)
        ax.set_xticks(range(5))
        ax.set_xticklabels(SMALL_NAMES, fontsize=9.5)
        ax.set_ylim(0, 1.0)
        ax.grid(True, axis="y", lw=0.6)
        ax.set_title(f"T = {T:g}  (엔트로피 {H:.2f}비트)", fontsize=10.5)
    axes[0].set_ylabel("확률")
    fig.suptitle("같은 로짓 [2.0, 1.0, 0.5, 0.0, -1.0]: 온도가 낮으면 뾰족하고, 높으면 납작하다", fontsize=10.5)
    fig.tight_layout()
    g.save(fig, "ch16_온도")
    return table


def top_p(g):
    """원고 16-6절: 정렬한 확률과 누적합, top-p = 0.8의 경계(누적합이 처음 0.8 이상이 되는 토큰까지 남긴다)."""
    p = _softmax(SMALL_LOGITS)
    order = sorted(range(5), key=lambda k: -p[k])
    ps = [p[k] for k in order]
    cum, s = [], 0.0
    for v in ps:
        s += v
        cum.append(s)
    keep = [c - v < 0.8 for c, v in zip(cum, ps)]
    fig, ax = g.plt.subplots(figsize=(7.2, 4.2), dpi=200)
    for k, (v, kp) in enumerate(zip(ps, keep)):
        ax.bar(k, v, width=0.6, color=g.FILL["blue"] if kp else g.FILL["faint"], edgecolor=g.BLUE if kp else g.MUTED,
               lw=1.6, hatch=None if kp else "//")
        ax.text(k, v + 0.02, f"{v:.3f}", ha="center", fontsize=9, color=g.INK)
    ax.plot(range(5), cum, color=g.RED, lw=2, marker="o", ms=5, label="누적합")
    for k, c in enumerate(cum):
        ax.text(k + 0.1, c - 0.07 if k == 0 else c + 0.03, f"{c:.3f}", fontsize=8.5, color=g.RED)
    ax.axhline(0.8, color=g.MUTED, lw=1.2, ls="--")
    ax.text(4.35, 0.81, "p = 0.8", fontsize=9, color=g.MUTED, ha="right", va="bottom")
    n_keep = sum(keep)
    ax.axvline(n_keep - 0.5, color=g.GREEN, lw=1.4, ls=":")
    ax.text(n_keep - 0.55, 0.45, f"여기까지 {n_keep}개 남김", ha="right", fontsize=9.5, color=g.GREEN)
    ax.set_xticks(range(5))
    ax.set_xticklabels([SMALL_NAMES[k] for k in order], fontsize=10)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("확률")
    ax.grid(True, axis="y", lw=0.6)
    ax.legend(fontsize=9, loc="center right")
    ax.set_title("top-p = 0.8: 누적합이 처음 0.8 이상이 되는 토큰까지 남긴다 (빗금은 잘림)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch16_top_p")
    return n_keep, [round(c, 3) for c in cum]


def generation_loop(g):
    """원고 16-7절 핵심 그림: 토큰 → 모델 → 마지막 위치 로짓 → 고르기 → 토큰 하나 → 뒤에 붙여 다시 넣는다."""
    from matplotlib.patches import FancyArrowPatch
    fig, ax = g.canvas(12.4, 4.9)
    y, h = 2.35, 1.15
    boxes = [(0.3, 2.2, "지금까지의 토큰\n(1, L)", "faint", g.INK),
             (2.95, 2.0, "모델\n(디코더 블록 24층)", "blue", g.BLUE),
             (5.4, 2.3, "로짓 (1, L, V)\n→ 마지막 위치 (V,)", "faint", g.INK),
             (8.15, 2.1, "고르기\n그리디·샘플링\n온도·top-k·top-p", "yellow", g.INK),
             (10.7, 1.4, "토큰 하나", "green", g.GREEN)]
    for x, w, t, fill, ec in boxes:
        g.box(ax, x, y, w, h, t, fc=g.FILL[fill], ec=ec, size=10.5)
    for (x1, w1, *_), (x2, *_r) in zip(boxes[:-1], boxes[1:]):
        g.arrow(ax, (x1 + w1 + 0.03, y + h / 2), (x2 - 0.03, y + h / 2), color=g.INK)
    # loop back
    ax.add_patch(FancyArrowPatch((11.4, y + h + 0.03), (1.4, y + h + 0.03), connectionstyle="arc3,rad=0.2",
                                 arrowstyle="-|>", mutation_scale=16, color=g.RED, lw=2.2))
    ax.text(6.4, 5.0, "뒤에 붙인다 (torch.cat) → 길이 L + 1로 다시 넣는다", ha="center", fontsize=10.5,
            color=g.RED, fontweight="bold")
    # stop branch
    g.arrow(ax, (9.2, y - 0.03), (9.2, 1.25), color=g.MUTED)
    ax.text(9.35, 1.0, "끝 토큰(<|im_end|> 등)이거나\nmax_new_tokens에 닿으면 멈춘다", fontsize=9.5, color=g.MUTED, va="center")
    ax.text(0.3, 0.55, "한 바퀴에 토큰이 정확히 하나 늘어난다. 위치 i의 로짓은 토큰 i+1의 점수라 마지막 위치만 쓴다.",
            fontsize=10.5, color=g.INK)
    ax.set_ylim(0.3, 5.25)
    g.save(fig, "ch16_생성루프")


FIGURES = {
    "ch16_한칸밀기": shift_one,
    "ch16_BPE병합": bpe_merge,
    "ch16_다음토큰": next_token,
    "ch16_온도": temperature,
    "ch16_top_p": top_p,
    "ch16_생성루프": generation_loop,
}
