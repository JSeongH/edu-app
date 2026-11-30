"""Chapter 19 figures (manuscript content/ai/ch19_어떤_AI를_쓸까_총정리.md). figures.py loads FIGURES.

Convention: no imports at module level, only FIGURES. Each function takes g (the running figures.py
module) and reads g.INK, g.canvas, g.save through g. Use ASCII '-' for minus (Malgun Gothic has no U+2212).
Measured values are constants copied from the manuscript outputs (source section noted per constant).
"""

METHODS = ["로지스틱", "HGB", "MLP", "CNN"]

# 19-5 output tables: validation accuracy (2,000 images) for seeds 0/1/2.
ACC = {
    '로지스틱': {100: [0.789, 0.8005, 0.789], 1000: [0.8355, 0.8325, 0.845]},
    'HGB': {100: [0.7945, 0.788, 0.791], 1000: [0.8605, 0.858, 0.8625]},
    'MLP': {100: [0.7875, 0.796, 0.7915], 1000: [0.857, 0.8465, 0.862]},
    'CNN': {100: [0.7915, 0.796, 0.805], 1000: [0.8805, 0.88, 0.884]},
}

# 19-6 output: stored size in bytes for seeds 0/1/2 (torch.save state_dict / pickle).
BYTES = {
    '로지스틱': {100: [32165, 32165, 32165], 1000: [32165, 32165, 32165]},
    'HGB': {100: [2312084, 2108179, 2471233], 1000: [2827970, 2788009, 2682790]},
    'MLP': {100: [409309, 409309, 409309], 1000: [409309, 409309, 409309]},
    'CNN': {100: [39189, 39189, 39189], 1000: [39189, 39189, 39189]},
}

# 19-6 sample: one-image latency, median ms per seed 0/1/2 (this PC, 1 thread, run of 2026-11-30).
LAT1 = {
    '로지스틱': {100: [0.14, 0.152, 0.127], 1000: [0.137, 0.181, 0.17]},
    'HGB': {100: [3.524, 2.596, 4.007], 1000: [4.574, 5.031, 4.25]},
    'MLP': {100: [0.064, 0.07, 0.048], 1000: [0.039, 0.051, 0.039]},
    'CNN': {100: [0.288, 0.273, 0.221], 1000: [0.214, 0.176, 0.245]},
}

# 19-7 output: paired differences (%p) per seed and threshold T (%p).
PAIRS = [("CNN", "로지스틱"), ("CNN", "MLP"), ("CNN", "HGB"), ("HGB", "로지스틱"), ("MLP", "로지스틱"), ("HGB", "MLP")]
JUDGE = {
    100: {('CNN', '로지스틱'): ([0.25, -0.45, 1.6], 2.55, '차이 없음'), ('CNN', 'MLP'): ([0.4, 0.0, 1.35], 2.56, '차이 없음'), ('CNN', 'HGB'): ([-0.3, 0.8, 1.4], 2.56, '차이 없음'), ('HGB', '로지스틱'): ([0.55, -1.25, 0.2], 2.57, '차이 없음'), ('MLP', '로지스틱'): ([-0.15, -0.45, 0.25], 2.57, '차이 없음'), ('HGB', 'MLP'): ([0.7, -0.8, -0.05], 2.57, '차이 없음')},
    1000: {('CNN', '로지스틱'): ([4.5, 4.75, 3.9], 2.2, '차이 있음'), ('CNN', 'MLP'): ([2.35, 3.35, 2.2], 2.14, '차이 있음'), ('CNN', 'HGB'): ([2.0, 2.2, 2.15], 2.12, '경계'), ('HGB', '로지스틱'): ([2.5, 2.55, 1.75], 2.26, '경계'), ('MLP', '로지스틱'): ([2.15, 1.4, 1.7], 2.28, '차이 없음'), ('HGB', 'MLP'): ([0.35, 1.15, 0.05], 2.21, '차이 없음')},
}

# Label offsets (points) so the n = 100 labels do not overlap.
OFFSETS = {("로지스틱", 100): (-8, -16), ("CNN", 100): (9, 2)}

KO = ["티셔츠/상의", "바지", "풀오버", "드레스", "코트", "샌들", "셔츠", "운동화", "가방", "앵클부츠"]
COEF_CLASSES = [0, 1, 6, 7, 8]


def decision_flow(g):
    """19-2: data kind -> label / amount / explanation / latency-cost condition -> method with chapters."""
    fig, ax = g.canvas(13.6, 9.4)
    groups = [
        ("표\n(행 = 표본, 열 = 특성)", g.BLUE, g.FILL["blue"], [
            ("라벨 없음", "k-평균·PCA·코사인 검색\n결과는 사람이 해석 (08)"),
            ("라벨 있음 + 근거를 보여야 함", "로지스틱·얕은 결정 트리 (01·06)"),
            ("라벨 있음 + 설명 조건 없음", "기준선 → HGB(조기 종료) (07·09)"),
        ]),
        ("이미지", g.GREEN, g.FILL["green"], [
            ("라벨 적음 + 비슷한 사전학습 가중치", "특징 추출 + 대조군 (15)"),
            ("라벨 적음", "훈련만 증강 + 기준선과 판정 규칙으로\n비교, 차이 없으면 작은 모델 (12·19)"),
            ("라벨 충분", "CNN (12·19)"),
        ]),
        ("글·시퀀스", g.RED, g.FILL["red"], [
            ("순서가 덜 중요", "단어 주머니 + 로지스틱 (02·13)"),
            ("순서·먼 위치 관계", "단어 주머니 기준선과 LSTM·트랜스포머를\n같은 조건으로 비교 (13·14)"),
        ]),
        ("이미 학습한 언어 모델로\n답을 만든다", g.MUTED, g.FILL["yellow"], [
            ("모르는 사실·내부 문서", "RAG, 근거 번호 (17)"),
            ("답 형식·말투가 문제", "프롬프트 → LoRA, 새 질문 종류로 평가 (18)"),
            ("메모리에 안 들어감", "16비트·행별 int8, 전후 평가 (18)"),
        ]),
    ]
    row_h, gap, top = 0.62, 0.3, 8.75
    y = top
    ax.text(0.2, 9.15, "데이터 종류", fontsize=11, fontweight="bold", color=g.INK)
    ax.text(3.0, 9.15, "라벨 유무·양 / 설명 필요성 / 지연·비용", fontsize=11, fontweight="bold", color=g.INK)
    ax.text(8.2, 9.15, "첫 방법 (장)", fontsize=11, fontweight="bold", color=g.INK)
    for kind, ec, fc, leaves in groups:
        h = len(leaves) * row_h
        g.box(ax, 0.2, y - h + 0.06, 2.3, h - 0.12, kind, fc=fc, ec=ec, size=9.5, bold=True)
        for i, (cond, leaf) in enumerate(leaves):
            cy = y - (i + 0.5) * row_h
            g.box(ax, 3.0, cy - 0.24, 4.6, 0.48, cond, fc=g.FILL["faint"], ec=ec, size=9)
            g.box(ax, 8.2, cy - 0.27, 5.2, 0.54, leaf, fc=fc, ec=ec, size=9)
            g.arrow(ax, (2.55, cy), (2.95, cy), color=ec)
            g.arrow(ax, (7.65, cy), (8.15, cy), color=ec)
        y -= h + gap
    g.box(ax, 0.2, 0.15, 13.2, 0.62,
          "모든 갈래 공통: 요구사항을 숫자 합격 기준으로(정확도·중요 클래스·크기·지연·설명) → 기준선부터 같은 계약으로 재기 → 판정 규칙 (19)",
          fc=g.FILL["faint"], ec=g.INK, size=9.5)
    g.save(fig, "ch19_결정_흐름")


def acc_vs_size(g):
    """19-6: mean validation accuracy vs stored size (log), marker area = one-image latency."""
    import numpy as np
    fig, ax = g.plt.subplots(figsize=(9.6, 5.4), dpi=200)
    colors = {"로지스틱": g.BLUE, "HGB": g.RED, "MLP": g.MUTED, "CNN": g.GREEN}
    for m in METHODS:
        for n, filled in [(100, False), (1000, True)]:
            x = np.mean(BYTES[m][n]) / 1e6
            yv = np.mean(ACC[m][n])
            lat = np.mean(LAT1[m][n])
            ax.scatter([x], [yv], s=40 + 70 * lat, color=colors[m] if filled else "none",
                       edgecolors=colors[m], linewidths=1.8, zorder=3)
            dx, dy = OFFSETS.get((m, n), (9, -4))
            ax.annotate(f"{m} {n:,}장\n{lat:.2f}ms", (x, yv), xytext=(dx, dy), ha="right" if dx < 0 else "left",
                        textcoords="offset points", fontsize=8.6, color=colors[m])
    ax.axvline(1.0, color=g.RED, ls="--", lw=1.3)
    ax.text(1.06, 0.835, "카드 A 크기 한도 1MB", color=g.RED, fontsize=9, rotation=90, va="center")
    ax.set_xscale("log")
    ax.set_xlim(0.02, 6)
    ticks = [0.03, 0.1, 0.3, 1, 3]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{v:g}" for v in ticks])      # plain labels: no mathtext minus glyph
    ax.minorticks_off()
    ax.set_xlabel("저장 크기 (MB, 로그 축) - torch.save(state_dict) 또는 pickle")
    ax.set_ylabel("검증 정확도 (2,000장, 시드 3개 평균)")
    ax.grid(True, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_title("속이 빈 점 = 클래스당 100장, 채운 점 = 1,000장. 점의 넓이 = 1장 지연(이 PC, 1스레드 중앙값)", fontsize=9.5)
    fig.tight_layout()
    g.save(fig, "ch19_정확도_크기")


def paired_diffs(g):
    """19-7: per-seed paired differences and the threshold band [0.9T, 1.1T] for each pair."""
    fig, axes = g.plt.subplots(1, 2, figsize=(12.4, 4.8), dpi=200, sharey=True)
    for ax, n in zip(axes, [100, 1000]):
        for i, (a, b) in enumerate(PAIRS):
            d, T, verdict = JUDGE[n][a, b]
            ax.fill_between([i - 0.32, i + 0.32], 0.9 * T, 1.1 * T, color=g.FILL["yellow"], zorder=1)
            ax.plot([i - 0.32, i + 0.32], [T, T], color=g.INK, lw=1.4, zorder=2)
            ax.plot([i - 0.32, i + 0.32], [-T, -T], color=g.MUTED, lw=1.0, ls=":", zorder=2)
            color = g.GREEN if verdict == "차이 있음" else g.RED if verdict == "경계" else g.BLUE
            ax.scatter([i - 0.12, i, i + 0.12], d, color=color, s=22, zorder=3)
            mean = sum(d) / 3
            ax.plot([i - 0.22, i + 0.22], [mean, mean], color=color, lw=2.6, zorder=3)
            ax.text(i, -3.4, verdict, ha="center", fontsize=8.6, color=color)
        ax.axhline(0, color=g.MUTED, lw=0.8)
        ax.set_xticks(range(len(PAIRS)))
        ax.set_xticklabels([f"{a}\n- {b}" for a, b in PAIRS], fontsize=8.6)
        ax.set_title(f"클래스당 {n:,}장", fontsize=10)
        ax.set_ylim(-3.8, 6.2)
        ax.grid(True, axis="y", lw=0.6)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("시드별 정확도 차이 (%p)")
    fig.text(0.01, 0.005, "점 = 시드 0·1·2의 차이, 굵은 가로선 = 평균, 검은 선 = 기준 T(노란 띠 0.9T~1.1T는 경계), 점선 = -T. "
                          "초록 차이 있음, 빨강 경계, 파랑 차이 없음.", fontsize=8.6, color=g.MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    g.save(fig, "ch19_짝지은_차이")


_COEF = {}


def _coef():
    """Same data, split and logistic regression as 19-5 (n = 1,000 per class, seed 0). Trained once, cached."""
    if "W" in _COEF:
        return _COEF["W"]
    import os
    import warnings
    from pathlib import Path
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from torchvision.datasets import FashionMNIST
    data = os.environ.get("EDU_DATA_DIR") or str(Path.home() / ".cache" / "edu-app" / "data")
    tr = FashionMNIST(data, train=True, download=False)
    labels = tr.targets.numpy()
    idx_pool, _ = train_test_split(np.arange(len(labels)), test_size=2_000, stratify=labels, random_state=0)
    x01 = tr.data.float() / 255
    mean, std = x01[idx_pool].mean().item(), x01[idx_pool].std().item()
    rng = np.random.default_rng(0)
    idx = np.concatenate([rng.permutation(idx_pool[labels[idx_pool] == k])[:1000] for k in range(10)])
    X = ((x01[idx] - mean) / std).reshape(len(idx), -1).numpy()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = LogisticRegression(C=0.1, max_iter=100).fit(X, labels[idx])
    _COEF["W"] = model.coef_.reshape(10, 28, 28)
    return _COEF["W"]


def coef_maps(g):
    """19-7 card B: logistic regression weights per pixel (28 x 28) for a few classes."""
    import numpy as np
    W = _coef()
    lim = float(np.abs(W[COEF_CLASSES]).max())
    fig, axes = g.plt.subplots(1, len(COEF_CLASSES), figsize=(12.4, 3.1), dpi=200)
    for ax, k in zip(axes, COEF_CLASSES):
        im = ax.imshow(W[k], cmap="RdBu_r", vmin=-lim, vmax=lim)
        ax.set_title(f"{k} {KO[k]}", fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
    cb = fig.colorbar(im, ax=list(axes), fraction=0.025, pad=0.02)
    cb.set_label("가중치 (빨강 +, 파랑 -)", fontsize=9)
    cb.outline.set_edgecolor(g.MUTED)
    g.save(fig, "ch19_로지스틱_가중치")


FIGURES = {
    "ch19_결정_흐름": decision_flow,
    "ch19_정확도_크기": acc_vs_size,
    "ch19_짝지은_차이": paired_diffs,
    "ch19_로지스틱_가중치": coef_maps,
}
