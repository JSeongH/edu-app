"""원고 그림 생성: python -I -X utf8 figures/ai/figures.py [이름…]  →  site/public/figures/ai/{이름}.{light,dark}.svg

그림마다 라이트·다크 두 벌을 만든다. 색은 아래 THEMES에서만 고르고, 함수 안에 색 값을 직접 쓰지 않는다.
글자는 윤곽선(path)으로 저장해 글꼴이 없는 기기에서도 똑같이 보이게 한다. 대신 원고에 "그림 설명"을 둔다.
웹 변환을 마친 그림만 FIGURES에 올린다(나머지는 ③ 단계에서 옮긴다).
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

import sys

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "path"
OUT = Path(__file__).resolve().parents[2] / "site" / "public" / "figures" / "ai"
OUT.mkdir(parents=True, exist_ok=True)

# 다크 색은 Starlight 다크 배경(#17181c 안팎)에서 본문 대비 4.5:1 이상이 되게 골랐다
THEMES = {
    "light": dict(INK="#1f2d3a", BLUE="#2b6cb0", RED="#c53030", GREEN="#2f855a", MUTED="#718096", GRAY="#e2e8f0"),
    "dark": dict(INK="#e2e8f0", BLUE="#63b3ed", RED="#fc8181", GREEN="#68d391", MUTED="#a0aec0", GRAY="#2d3748"),
}
# 칸 채우기 색: 그 위에 INK 글자를 쓰므로 라이트는 옅게, 다크는 어둡게. edge는 칸 사이 선(배경색)
FILLS = {
    "light": dict(blue="#bee3f8", green="#c6f6d5", yellow="#fefcbf", red="#fed7d7", faint="#f7fafc", edge="#ffffff"),
    "dark": dict(blue="#1e3a5f", green="#1c4532", yellow="#4a4220", red="#5a2626", faint="#232a35", edge="#17181c"),
}
INK = BLUE = RED = GREEN = MUTED = GRAY = None
FILL = {}
THEME = "light"


def use_theme(name):
    global INK, BLUE, RED, GREEN, MUTED, GRAY, THEME, FILL
    THEME = name
    t = THEMES[name]
    INK, BLUE, RED, GREEN, MUTED, GRAY = (t[k] for k in ("INK", "BLUE", "RED", "GREEN", "MUTED", "GRAY"))
    FILL = FILLS[name]
    for k in ("text.color", "axes.edgecolor", "axes.labelcolor", "xtick.color", "ytick.color", "axes.titlecolor"):
        plt.rcParams[k] = INK
    plt.rcParams["legend.facecolor"] = "none"
    plt.rcParams["legend.edgecolor"] = MUTED
    plt.rcParams["grid.color"] = GRAY


def save(fig, name):
    fig.savefig(OUT / f"{name}.{THEME}.svg", bbox_inches="tight", transparent=True)
    plt.close(fig)


use_theme("light")


def chapter_code(chapter, count):
    """원고(chNN)의 python 블록을 앞에서 count개 실행한 이름 공간. 그림의 수치가 본문과 갈라지지 않게 한다."""
    import contextlib
    import io
    import re
    content = Path(__file__).resolve().parents[2] / "content" / "ai"
    text = next(content.glob(f"{chapter}_*.md")).read_text(encoding="utf-8")
    ns = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for code in re.findall(r"^```python\n(.*?)^```", text, re.M | re.S)[:count]:
            exec(code, ns)
    return ns


def box(ax, x, y, w, h, text, fc="none", ec=None, size=11, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec or INK, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size,
            color=INK, fontweight="bold" if bold else "normal")


def arrow(ax, a, b, color=None, style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=14, color=color or INK, lw=1.6,
                                 linestyle=ls))


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    return fig, ax


def time_budget():
    fig, ax = canvas(9, 1.9)
    parts = [("문항 1 데이터", 60, "#bee3f8"), ("문항 2 AI 모델", 70, "#c6f6d5"),
             ("문항 3 LLM 활용", 80, "#fefcbf"), ("점검", 30, GRAY)]
    x, scale = 0.3, 8.4 / 240
    for name, m, c in parts:
        w = m * scale
        box(ax, x, 0.75, w - 0.05, 0.7, f"{name}\n{m}분", fc=c, size=10)
        if name != "점검":
            ax.add_patch(plt.Rectangle((x, 0.75), 20 * scale, 0.12, color=BLUE))
        x += w
    for t, label in [(0, "13:00"), (60, "14:00"), (130, "15:10"), (210, "16:30"), (240, "17:00")]:
        ax.text(0.3 + t * scale, 0.5, label, ha="center", fontsize=9, color=INK)
    ax.text(0.3, 1.65, "파란 막대: 처음 20분 안에 기준 제출 파일", fontsize=9, color=BLUE)
    fig.savefig(OUT / "A_시간배분.png", bbox_inches="tight"); plt.close(fig)


def leakage():
    fig, ax = canvas(9, 3.6)
    box(ax, 0.3, 2.4, 1.8, 0.8, "훈련 데이터", fc="#bee3f8", bold=True)
    box(ax, 0.3, 1.3, 1.8, 0.8, "검증 데이터", fc=GRAY)
    box(ax, 0.3, 0.2, 1.8, 0.8, "테스트 데이터", fc=GRAY)
    box(ax, 3.2, 2.4, 2.4, 0.8, "fit\n중앙값·평균·범주 학습", fc="#c6f6d5")
    box(ax, 6.5, 1.3, 2.2, 0.8, "transform\n같은 값으로 변환", fc="white")
    arrow(ax, (2.1, 2.8), (3.2, 2.8))
    arrow(ax, (5.6, 2.8), (7.6, 2.1))
    for y in (1.7, 0.6):
        arrow(ax, (2.1, y), (6.5, 1.7 if y == 1.7 else 1.45))
    arrow(ax, (2.1, 0.45), (3.2, 2.45), color=RED, ls="--")
    ax.text(3.3, 0.35, "× 검증·테스트로 fit = 누수", color=RED, fontsize=10)
    ax.text(6.5, 2.75, "Pipeline이 이 순서를 지킨다", fontsize=10, color=BLUE)
    fig.savefig(OUT / "B_누수.png", bbox_inches="tight"); plt.close(fig)


def cat_stack():
    fig, ax = canvas(10, 3.2)

    def grid(x, y, rows, cols, color, cw=0.18, ch=0.18):
        for r in range(rows):
            for c in range(cols):
                ax.add_patch(plt.Rectangle((x + c * cw, y + (rows - 1 - r) * ch), cw, ch,
                                           fc=color, ec="white", lw=0.8))

    A, B = "#90cdf4", "#f6ad55"
    ax.text(0.2, 2.9, "a, b: (4, 8)", fontsize=11, color=INK)
    grid(0.2, 1.9, 4, 8, A); grid(0.2, 1.0, 4, 8, B)
    ax.text(2.4, 2.9, "cat(dim=0) → (8, 8)", fontsize=11)
    grid(2.4, 1.0, 4, 8, B); grid(2.4, 1.72, 4, 8, A)
    ax.text(4.5, 2.9, "cat(dim=1) → (4, 16)", fontsize=11)
    grid(4.5, 1.9, 4, 8, A); grid(5.94, 1.9, 4, 8, B)
    ax.text(7.6, 2.9, "stack(dim=1) → (4, 2, 8)", fontsize=11)
    for k in range(4):
        y = 2.3 - k * 0.42
        grid(7.6, y, 1, 8, A); grid(7.6, y - 0.18, 1, 8, B)
    ax.text(0.2, 0.45, "cat: 있는 축을 따라 잇는다 (나머지 축 크기가 같아야 함)    "
                       "stack: 새 축을 만든다 (모양이 완전히 같아야 함)", fontsize=10, color=INK)
    fig.savefig(OUT / "C_cat_stack.png", bbox_inches="tight"); plt.close(fig)


def ch01_flow():
    """원고 1-4절: 다섯 단계의 핵심(파랑)과 다음 단계로 넘어가게 만든 한계(빨강)."""
    fig, ax = canvas(10, 3.4)
    stages = [("규칙 기반\n전문가 시스템", "1950~80년대", "사람이 규칙을 쓴다"),
              ("머신러닝", "1990~2000년대", "데이터에서\n규칙을 찾는다"),
              ("딥러닝", "2012~", "특성까지\n학습한다"),
              ("트랜스포머\n사전학습", "2017~", "라벨 없는 대량의\n글로 먼저 배운다"),
              ("LLM", "2020~", "프롬프트로\n여러 과제를 푼다")]
    blocked = ["지식 획득 병목\n예외마다 규칙 충돌", "특성은 사람이 설계\n원시 이미지·음성에 약함",
               "과제마다 많은 라벨\nRNN은 순서대로 계산", "모델이 크다\n과제별 미세조정이 일반적", "환각·비용·최신 정보\n(16~18장)"]
    w, gap = 1.75, 0.2
    for i, (name, era, idea) in enumerate(stages):
        x = 0.1 + i * (w + gap)
        ax.text(x + w / 2, 3.15, era, ha="center", fontsize=9, color=INK)
        box(ax, x, 2.15, w, 0.85, name, ec=BLUE, size=10.5, bold=True)
        ax.text(x + w / 2, 1.75, idea, ha="center", va="center", fontsize=9, color=BLUE)
        ax.text(x + w / 2, 0.75, blocked[i], ha="center", va="center", fontsize=8.5, color=RED)
        if i < len(stages) - 1:
            arrow(ax, (x + w, 2.575), (x + w + gap, 2.575))
    ax.text(0.1, 1.3, "막힌 것 ↓", fontsize=9, color=RED)
    ax.text(0.1, 0.15, "파란 글씨: 그 단계의 핵심   빨간 글씨: 다음 단계로 넘어가게 만든 한계", fontsize=9, color=INK)
    save(fig, "ch01_흐름")


def ch01_learning_map():
    """원고 1-5절: 정답이 어디서 오는가로 나눈 학습 방식 네 가지."""
    fig, ax = canvas(10, 3.0)
    box(ax, 4.1, 2.3, 1.8, 0.55, "학습 방식", ec=INK, bold=True)
    kinds = [("지도 학습", "정답(라벨)이 있다", "회귀: 숫자 예측\n분류: 범주 예측"),
             ("비지도 학습", "정답이 없다", "군집: 비슷한 것끼리\n차원 축소: 요약"),
             ("자기지도 학습", "데이터에서 정답을 만든다", "다음 단어 맞히기\n가린 부분 맞히기"),
             ("강화 학습", "보상이 커지게 행동을 배운다","게임·로봇 제어\n(심화 C)")]
    for i, (name, cond, ex) in enumerate(kinds):
        x = 0.1 + i * 2.5
        box(ax, x, 1.25, 2.2, 0.6, name, ec=BLUE, bold=True)
        arrow(ax, (5.0, 2.3), (x + 1.1, 1.85))
        ax.text(x + 1.1, 1.05, cond, ha="center", fontsize=9, color=BLUE)
        ax.text(x + 1.1, 0.45, ex, ha="center", va="center", fontsize=9, color=INK)
    save(fig, "ch01_학습방식")


def cells(ax, x, y, values, fc, cw=0.42, ch=0.36, size=9):
    """values(2차원 리스트)를 (x, y) 왼쪽 위 기준 격자로 그린다. fc는 FILL의 키."""
    for r, row in enumerate(values):
        for c, v in enumerate(row):
            ax.add_patch(plt.Rectangle((x + c * cw, y - (r + 1) * ch), cw, ch, fc=FILL[fc], ec=FILL["edge"], lw=1.2))
            ax.text(x + (c + 0.5) * cw, y - (r + 0.5) * ch, str(v), ha="center", va="center",
                    fontsize=size, color=INK)


def ch02_axis_broadcast():
    fig, ax = canvas(10, 3.6)
    ax.text(0.2, 3.35, "X: shape (3, 4)", fontsize=10.5, color=INK, fontweight="bold")
    cells(ax, 0.2, 3.1, [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11]], "blue")
    arrow(ax, (1.04, 1.98), (1.04, 1.55), color=BLUE)
    cells(ax, 0.2, 1.5, [[12, 15, 18, 21]], "green")
    ax.text(0.2, 1.0, "sum(axis=0) → (4,)\n축 0(행)이 사라진다", fontsize=9, color=BLUE, va="top")
    arrow(ax, (1.93, 2.56), (2.33, 2.56), color=BLUE)
    cells(ax, 2.35, 3.1, [[6], [22], [38]], "green")
    ax.text(2.35, 1.85, "sum(axis=1)\n→ (3,)", fontsize=9, color=BLUE, va="top")

    ax.plot([3.4, 3.4], [0.2, 3.5], color=GRAY, lw=1.2)
    ax.text(3.7, 3.35, "브로드캐스팅: (3, 1) + (1, 4) → (3, 4)", fontsize=10.5, color=INK, fontweight="bold")
    cells(ax, 3.7, 3.0, [[0], [10], [20]], "yellow")
    cells(ax, 4.12, 3.0, [[0, 0, 0]] + [[10] * 3] + [[20] * 3], "faint", size=8)     # 늘어난 칸
    ax.text(5.5, 2.46, "+", fontsize=14, ha="center", va="center", color=INK)
    cells(ax, 5.75, 3.0, [[1, 2, 3, 4]], "red")
    cells(ax, 5.75, 2.64, [[1, 2, 3, 4]] * 2, "faint", size=8)                   # 늘어난 칸
    ax.text(7.6, 2.46, "=", fontsize=14, ha="center", va="center", color=INK)
    cells(ax, 7.85, 3.0, [[j + 1 + 10 * i for j in range(4)] for i in range(3)], "green")
    ax.text(3.7, 1.75, "뒤쪽 축부터 맞춘다. 길이가 같거나 한쪽이 1이면 된다.\n"
                      "길이 1인 축은 상대 길이만큼 늘어난 것처럼 계산한다(흐린 칸, 실제 복사는 없음).",
            fontsize=9, color=INK, va="top")
    save(fig, "ch02_축과_브로드캐스팅")


def ch02_data_arrays():
    fig, ax = canvas(10, 3.3)
    titles = [("표", "(표본 N, 특성 d)"), ("이미지", "(H, W, C) → (C, H, W)"), ("텍스트", "문장 → 정수 ID (N, L)")]
    for i, (t, s) in enumerate(titles):
        x = 0.2 + i * 3.35
        ax.text(x, 3.1, t, fontsize=11, fontweight="bold", color=INK)
        ax.text(x + 0.85, 3.1, s, fontsize=9.5, color=BLUE)
    # 표
    cells(ax, 0.2, 2.8, [[5.1, 3.5, 1.4, 0.2], [4.9, 3.0, 1.4, 0.2], [4.7, 3.2, 1.3, 0.2], ["…"] * 4],
          "blue", cw=0.62, ch=0.36, size=8.5)
    ax.text(0.2, 1.1, "행 = 표본(꽃 한 송이)\n열 = 특성(꽃받침·꽃잎 길이·너비)", fontsize=9, color=INK, va="top")
    # 이미지: R·G·B 세 장이 채널 축
    x0 = 3.55
    for k, col in enumerate([FILL["blue"], FILL["green"], FILL["red"]]):
        ax.add_patch(plt.Rectangle((x0 + (2 - k) * 0.2, 1.4 + (2 - k) * 0.2), 1.3, 1.0, fc=col, ec=INK, lw=1))
    ax.text(x0 + 0.65, 1.9, "H × W", fontsize=9, ha="center", va="center", color=INK)
    ax.text(x0 + 1.95, 2.2, "C = 3\n(R, G, B)", fontsize=9, color=INK, va="center")
    ax.text(x0, 1.1, "픽셀마다 [R, G, B] 값 0~255(uint8)\nPyTorch는 채널 축을 앞으로",
            fontsize=9, color=INK, va="top")
    # 텍스트
    x1 = 6.9
    ax.text(x1, 2.65, "\"나는 사과 를 먹었다\"", fontsize=9.5, color=INK)
    ax.text(x1, 2.35, "\"사과 를 샀다\"", fontsize=9.5, color=INK)
    arrow(ax, (x1 + 0.9, 2.25), (x1 + 0.9, 2.0), color=BLUE)
    cells(ax, x1, 1.95, [[1, 5, 2, 3], [5, 2, 6, 0]], "yellow", cw=0.45, ch=0.32)
    ax.text(x1 + 1.95, 1.47, "← 0 = 패딩", fontsize=8.5, color=RED, va="center")
    ax.text(x1, 1.1, "어휘 사전으로 ID를 주고\n원-핫·단어 주머니·임베딩으로 바꾼다", fontsize=9, color=INK, va="top")
    save(fig, "ch02_데이터_배열")


def ch03_three_plots():
    """원고 3-9절 시각화 코드와 같은 그림."""
    import pandas as pd
    from sklearn.datasets import load_diabetes
    dia = load_diabetes(as_frame=True, scaled=False).frame
    dia["bmi_구간"] = pd.cut(dia["bmi"], bins=[0, 25, 30, 100], labels=["25 이하", "25 초과~30 이하", "30 초과"])
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4), dpi=200)
    dia["target"].plot.hist(bins=30, ax=axes[0], title="target 분포 (히스토그램)", color=BLUE, edgecolor=FILL["edge"])
    dia.boxplot(column="target", by="bmi_구간", ax=axes[1],
                color=dict(boxes=INK, whiskers=INK, medians=RED, caps=INK),
                flierprops=dict(markeredgecolor=MUTED))
    axes[1].set_title("bmi 구간별 target (상자 그림)")
    dia.plot.scatter(x="bmi", y="target", s=8, alpha=0.5, ax=axes[2], title="bmi와 target (산점도)", color=BLUE)
    for ax in axes:
        ax.set_facecolor("none")
    fig.suptitle("")
    fig.tight_layout()
    save(fig, "ch03_세가지_그림")


def ch04_three_parts():
    """원고 4-2절 도입부: 모델 → 손실 → 최적화 → (매개변수 갱신) → 모델의 고리."""
    fig, ax = canvas(10, 3.4)
    # 맑은 고딕에 없는 기호(ŷ, −)는 mathtext로 쓴다
    box(ax, 0.3, 1.3, 2.8, 1.3, "① 모델\n예측 $\\hat{y} = Xw + b$", ec=BLUE, size=12)
    box(ax, 3.6, 1.3, 2.8, 1.3, "② 손실\nMSE = 평균$((\\hat{y} - y)^2)$", ec=RED, size=12)
    box(ax, 6.9, 1.3, 2.8, 1.3, "③ 최적화\n$w \\leftarrow w - \\eta\\,\\partial L / \\partial w$", ec=GREEN, size=12)
    arrow(ax, (3.1, 1.95), (3.6, 1.95))
    arrow(ax, (6.4, 1.95), (6.9, 1.95))
    ax.add_patch(FancyArrowPatch((8.3, 1.3), (1.7, 1.3), connectionstyle="arc3,rad=-0.25",
                                 arrowstyle="-|>", mutation_scale=14, color=INK, lw=1.6))
    ax.text(5.0, 0.25, "고친 w, b로 다시 예측 (한 바퀴 = 스텝 하나)", ha="center", fontsize=11, color=INK)
    ax.text(5.0, 3.05, "정답 y", ha="center", fontsize=10, color=MUTED)
    arrow(ax, (5.0, 2.9), (5.0, 2.62), color=MUTED)
    save(fig, "ch04_세요소")


def ch04_line_fit():
    """원고 4-4절: 공부 시간 데이터, 학습한 직선(4-6절 결과), 점마다 직선까지의 잔차."""
    import numpy as np
    rng = np.random.default_rng(0)
    N = 30
    hours = rng.uniform(0, 10, N).round(1)
    score = (4 * hours + 50 + rng.normal(0, 4, N)).round(1)
    w, b = np.polyfit(hours, score, 1)                              # LinearRegression과 같은 최소제곱 직선
    fig, ax = plt.subplots(figsize=(6.4, 4.0), dpi=200)
    pred = w * hours + b
    ax.vlines(hours, np.minimum(score, pred), np.maximum(score, pred), color=MUTED, lw=1, label="잔차의 크기(점과 직선의 세로 거리)")
    ax.scatter(hours, score, s=22, color=BLUE, zorder=3, label="학생 30명")
    xs = np.array([0, 10])
    ax.plot(xs, w * xs + b, color=RED, lw=2, label=f"학습한 직선: 예측 = {w:.2f} × 공부 시간 + {b:.1f}")
    ax.set_xlim(-0.3, 10.3)
    ax.set_xlabel("공부 시간(시간)"); ax.set_ylabel("시험 점수")
    ax.set_title("선형 회귀: 점들에 가장 가까운 직선", fontsize=11)
    ax.legend(fontsize=8.5, loc="upper left")
    fig.tight_layout()
    save(fig, "ch04_직선")


def ch04_learning_rate():
    """원고 4-7절: 왼쪽 학습률별 손실 곡선(공부 시간 데이터, w·b 함께), 오른쪽 b 고정 손실 곡선 위의 걸음."""
    import numpy as np
    rng = np.random.default_rng(0)
    N = 30
    hours = rng.uniform(0, 10, N).round(1)
    score = (4 * hours + 50 + rng.normal(0, 4, N)).round(1)
    X = hours.reshape(-1, 1)

    def history(lr, steps):
        w, b, out = np.zeros(1), 0.0, []
        with np.errstate(over="ignore", invalid="ignore"):
            for _ in range(steps):
                err = X @ w + b - score
                out.append(np.mean(err ** 2))
                w, b = w - lr * 2 / N * (X.T @ err), b - lr * 2 * err.mean()
        return np.array(out)

    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), dpi=200)
    ax = axes[0]
    for lr, c in [(0.001, MUTED), (0.01, BLUE), (0.03, RED)]:
        h = history(lr, 1000)
        h = np.where(np.isfinite(h) & (h < 1e5), h, np.nan)
        ax.plot(h, color=c, lw=1.8, label=f"학습률 {lr}" + (" (발산, 위로 벗어남)" if lr == 0.03 else ""))
    ax.set_yscale("log"); ax.set_ylim(10, 1e4)
    ax.set_xlabel("스텝"); ax.set_ylabel("손실 MSE (로그 눈금)")
    ax.set_title("학습률별 손실 곡선 (w·b 함께 학습)"); ax.legend(fontsize=8.5)

    ax = axes[1]
    b0 = 51.185                                                     # LinearRegression 절편 근처로 고정
    ws = np.linspace(-2.5, 10.5, 200)
    ax.plot(ws, [np.mean((hours * w + b0 - score) ** 2) for w in ws], color=INK, lw=1.4)
    for lr, c, n in [(0.005, BLUE, 12), (0.02, GREEN, 8), (0.027, RED, 4)]:
        path = [0.0]
        for _ in range(n):
            w = path[-1]
            path.append(w - lr * np.mean(2 * hours * (hours * w + b0 - score)))
        ax.plot(path, [np.mean((hours * w + b0 - score) ** 2) for w in path], "o-", color=c, ms=3.5,
                lw=1, label=f"학습률 {lr}")
    ax.set_xlim(-2.5, 10.5); ax.set_ylim(0, 2200)
    ax.set_xlabel("w"); ax.set_ylabel("손실 MSE")
    ax.set_title("b 고정, w 하나만: 손실 곡선 위의 걸음"); ax.legend(fontsize=8.5)
    fig.tight_layout()
    save(fig, "ch04_학습률")


def ch05_overfit():
    """원고 5-7절: 차수 1·3·9 다항식 맞춤과 차수별 훈련·검증 RMSE."""
    import numpy as np
    from sklearn.preprocessing import PolynomialFeatures
    from sklearn.linear_model import LinearRegression
    rng = np.random.default_rng(1)
    x = rng.uniform(-1, 1, 40)
    yc = np.sin(np.pi * x) + rng.normal(0, 0.25, 40)
    idx = rng.permutation(40)
    tr, va = idx[:12], idx[12:]
    grid = np.linspace(-1, 1, 300)

    def fit(deg):
        poly = PolynomialFeatures(deg).fit(x[tr, None])
        m = LinearRegression().fit(poly.transform(x[tr, None]), yc[tr])
        return lambda v: m.predict(poly.transform(np.asarray(v)[:, None]))

    fig, axes = plt.subplots(2, 2, figsize=(9.5, 6.4), dpi=200)
    axes = axes.ravel()
    for ax, deg, title in zip(axes, [1, 3, 9], ["과소적합", "적당", "과적합"]):
        f = fit(deg)
        ax.plot(grid, np.sin(np.pi * grid), color=MUTED, lw=1.2, ls="--", label="참 곡선")
        ax.plot(grid, f(grid), color=RED if deg == 9 else BLUE, lw=1.8, label=f"차수 {deg}")
        ax.scatter(x[tr], yc[tr], s=18, color=INK, zorder=3, label="훈련")
        ax.scatter(x[va], yc[va], s=18, facecolors="none", edgecolors=GREEN, zorder=3, label="검증")
        ax.set_ylim(-2, 2); ax.set_title(f"차수 {deg}: {title}"); ax.legend(fontsize=7, loc="lower right")
    ax = axes[3]
    degs = list(range(1, 10))
    r_tr, r_va = [], []
    for deg in degs:
        f = fit(deg)
        r_tr.append(np.sqrt(np.mean((f(x[tr]) - yc[tr]) ** 2)))
        r_va.append(np.sqrt(np.mean((f(x[va]) - yc[va]) ** 2)))
    ax.plot(degs, r_tr, "o-", color=INK, ms=3.5, label="훈련 RMSE")
    ax.plot(degs, r_va, "o-", color=GREEN, ms=3.5, label="검증 RMSE")
    ax.set_yscale("log"); ax.set_yticks([0.1, 0.3, 1, 3]); ax.set_yticklabels(["0.1", "0.3", "1", "3"])
    ax.minorticks_off(); ax.set_xlabel("차수"); ax.set_title("차수별 오차 (로그 눈금)"); ax.legend(fontsize=7)
    fig.tight_layout()
    save(fig, "ch05_과적합")


def ch05_threshold_roc():
    """원고 5-5절: 유방암 데이터 특성 2개 모델(검증)의 임계값별 정밀도·재현율과 ROC 곡선."""
    import numpy as np
    from sklearn.datasets import load_breast_cancer
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import precision_recall_curve, roc_curve, roc_auc_score
    bc = load_breast_cancer(as_frame=True)
    y = (bc.target == 0).astype(int).to_numpy()
    X = bc.data[["mean texture", "mean smoothness"]].to_numpy()
    X_tmp, _, y_tmp, _ = train_test_split(X, y, test_size=0.2, stratify=y, random_state=0)
    X_tr, X_va, y_tr, y_va = train_test_split(X_tmp, y_tmp, test_size=0.25, stratify=y_tmp, random_state=0)
    sc = StandardScaler().fit(X_tr)
    p = LogisticRegression().fit(sc.transform(X_tr), y_tr).predict_proba(sc.transform(X_va))[:, 1]

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), dpi=200)
    ax = axes[0]
    prec, rec, thr = precision_recall_curve(y_va, p)
    ax.plot(thr, prec[:-1], color=BLUE, lw=1.8, label="정밀도")
    ax.plot(thr, rec[:-1], color=RED, lw=1.8, label="재현율")
    ax.axvline(0.5, color=MUTED, ls="--", lw=1); ax.text(0.51, 0.05, "기본 0.5", fontsize=8, color=INK)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1.03)
    ax.set_xlabel("임계값"); ax.set_title("임계값을 낮추면 재현율↑, 정밀도는 대체로↓"); ax.legend(fontsize=8.5)
    ax = axes[1]
    fpr, tpr, _ = roc_curve(y_va, p)
    ax.plot(fpr, tpr, color=BLUE, lw=1.8, label=f"특성 2개 모델 (AUC {roc_auc_score(y_va, p):.2f})")
    ax.fill_between(fpr, tpr, color=BLUE, alpha=0.08)
    ax.plot([0, 1], [0, 1], color=MUTED, ls="--", lw=1, label="무작위 (AUC 0.5)")
    for t in [0.2, 0.5, 0.7]:
        fx, ty = ((p >= t) & (y_va == 0)).mean() / (y_va == 0).mean(), ((p >= t) & (y_va == 1)).mean() / (y_va == 1).mean()
        ax.plot(fx, ty, "o", color=RED, ms=4); ax.text(fx + 0.02, ty - 0.07, f"임계값 {t}", fontsize=8)
    ax.set_xlabel("거짓양성률 FPR"); ax.set_ylabel("재현율 (TPR)"); ax.set_title("ROC 곡선과 AUC(아래 넓이)")
    ax.legend(fontsize=8.5, loc="lower right")
    fig.tight_layout()
    save(fig, "ch05_임계값_ROC")


def ch06_sigmoid_boundary():
    """원고 6-3·6-4절: 시그모이드, 유방암 특성 2개의 임계값별 결정 경계, 원 데이터의 제곱 특성 경계."""
    import numpy as np
    from sklearn.datasets import load_breast_cancer, make_circles
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler, PolynomialFeatures
    from sklearn.linear_model import LogisticRegression
    bc = load_breast_cancer(as_frame=True)
    y = (bc.target == 0).astype(int).to_numpy()
    X = bc.data[["mean texture", "mean smoothness"]].to_numpy()
    X_tmp, _, y_tmp, _ = train_test_split(X, y, test_size=0.2, stratify=y, random_state=0)
    X_tr, X_va, y_tr, y_va = train_test_split(X_tmp, y_tmp, test_size=0.25, stratify=y_tmp, random_state=0)
    sc = StandardScaler().fit(X_tr)
    A_tr, A_va = sc.transform(X_tr), sc.transform(X_va)
    clf = LogisticRegression().fit(A_tr, y_tr)
    (w1, w2), b = clf.coef_[0], clf.intercept_[0]

    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9), dpi=200)
    ax = axes[0]
    zg = np.linspace(-7, 7, 300)
    ax.plot(zg, 1 / (1 + np.exp(-zg)), color=BLUE, lw=2)
    for t, c in [(0.3, GREEN), (0.5, INK), (0.7, RED)]:
        zt = np.log(t / (1 - t))
        ax.plot([zt, zt], [0, t], color=c, ls="--", lw=1); ax.plot([-7, zt], [t, t], color=c, ls="--", lw=1)
        ax.text(-6.8, t + 0.02, f"t={t} ↔ z={zt:+.2f}", fontsize=8, color=c)
    ax.set_xlim(-7, 7); ax.set_ylim(0, 1.02)
    ax.set_xlabel("선형 점수 z"); ax.set_ylabel("확률 p = σ(z)"); ax.set_title("시그모이드: z = 0이면 p = 0.5")
    ax = axes[1]
    ax.scatter(A_va[y_va == 0, 0], A_va[y_va == 0, 1], s=14, color=MUTED, label="양성 종양(0)")
    ax.scatter(A_va[y_va == 1, 0], A_va[y_va == 1, 1], s=14, color=RED, marker="^", label="악성(1)")
    xg = np.linspace(-2.6, 3.2, 10)
    for t, c in [(0.3, GREEN), (0.5, INK), (0.7, RED)]:
        zt = np.log(t / (1 - t))
        ax.plot(xg, (zt - b - w1 * xg) / w2, color=c, lw=1.6, ls="-" if t == 0.5 else "--", label=f"경계 t={t}")
    ax.set_xlim(-2.6, 3.2); ax.set_ylim(-2.6, 3.2)
    ax.set_xlabel("질감 (표준화)"); ax.set_ylabel("매끄러움 (표준화)")
    ax.set_title("결정 경계는 직선, 임계값을 바꾸면 평행 이동"); ax.legend(fontsize=7, loc="upper right")
    ax = axes[2]
    Xc, yc = make_circles(n_samples=300, factor=0.5, noise=0.1, random_state=0)
    c_tr, _, yc_tr, _ = train_test_split(Xc, yc, test_size=0.3, stratify=yc, random_state=0)
    lin = LogisticRegression().fit(c_tr, yc_tr)
    poly = PolynomialFeatures(2, include_bias=False).fit(c_tr)
    quad = LogisticRegression().fit(poly.transform(c_tr), yc_tr)
    g = np.linspace(-1.5, 1.5, 300)
    G1, G2 = np.meshgrid(g, g)
    grid = np.c_[G1.ravel(), G2.ravel()]
    ax.scatter(c_tr[yc_tr == 0, 0], c_tr[yc_tr == 0, 1], s=10, color=MUTED, label="0 (바깥)")
    ax.scatter(c_tr[yc_tr == 1, 0], c_tr[yc_tr == 1, 1], s=10, color=RED, marker="^", label="1 (안쪽)")
    ax.contour(G1, G2, lin.decision_function(grid).reshape(G1.shape), levels=[0], colors=[INK], linestyles="--")
    ax.contour(G1, G2, quad.decision_function(poly.transform(grid)).reshape(G1.shape), levels=[0], colors=[BLUE])
    ax.plot([], [], color=INK, ls="--", label="특성 2개 경계"); ax.plot([], [], color=BLUE, label="제곱 특성 추가 경계")
    ax.set_aspect("equal"); ax.set_title("직선으로 못 나누면 특성을 더한다"); ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    save(fig, "ch06_시그모이드_결정경계")


def log_c_ticks(ax):
    """로그 눈금 10^-2 표기가 mathtext 빼기 기호(U+2212)로 깨지지 않게 숫자로 적는다."""
    ticks = [0.01, 0.1, 1, 10, 100, 1000, 10000]
    ax.set_xticks(ticks); ax.set_xticklabels([f"{t:g}" for t in ticks], fontsize=7.5); ax.minorticks_off()


def ch06_regularization():
    """원고 6-7절: 유방암 특성 30개에서 C에 따른 L2·L1 계수 경로와 훈련·검증 로그 손실."""
    import numpy as np
    from sklearn.datasets import load_breast_cancer
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import log_loss
    bc = load_breast_cancer()
    y = (bc.target == 0).astype(int)
    X_tmp, _, y_tmp, _ = train_test_split(bc.data, y, test_size=0.2, stratify=y, random_state=0)
    X_tr, X_va, y_tr, y_va = train_test_split(X_tmp, y_tmp, test_size=0.25, stratify=y_tmp, random_state=0)
    sc = StandardScaler().fit(X_tr)
    A_tr, A_va = sc.transform(X_tr), sc.transform(X_va)
    Cs = np.logspace(-2, 4, 25)
    l2 = [LogisticRegression(C=C, max_iter=5000).fit(A_tr, y_tr) for C in Cs]
    l1 = [LogisticRegression(C=C, l1_ratio=1, solver="liblinear", random_state=0).fit(A_tr, y_tr) for C in Cs]

    fig, axes = plt.subplots(1, 3, figsize=(13, 3.7), dpi=200)
    for ax, ms, title in [(axes[0], l2, "L2: 계수 전체를 0 쪽으로 누른다"), (axes[1], l1, "L1: 작은 C에서 계수가 정확히 0")]:
        W = np.array([m.coef_[0] for m in ms])
        ax.set_prop_cycle(color=[BLUE, RED, GREEN, MUTED, INK])
        ax.plot(Cs, W, lw=0.9)
        ax.set_xscale("log"); ax.axhline(0, color=INK, lw=0.6); log_c_ticks(ax)
        ax.set_xlabel("C (작을수록 정규화 강함)"); ax.set_ylabel("계수"); ax.set_title(title)
        ax.set_ylim(-25, 25)
    ax = axes[2]
    tr = [log_loss(y_tr, m.predict_proba(A_tr)[:, 1]) for m in l2]
    va = [log_loss(y_va, m.predict_proba(A_va)[:, 1]) for m in l2]
    ax.plot(Cs, tr, "o-", ms=3, color=INK, label="훈련")
    ax.plot(Cs, va, "o-", ms=3, color=GREEN, label="검증")
    k = int(np.argmin(va)); ax.plot(Cs[k], va[k], "o", ms=8, mfc="none", color=RED)
    ax.text(Cs[k], va[k] + 0.06, f"검증 최소 C 약 {Cs[k]:.2g}", fontsize=8, color=RED, ha="center")
    ax.set_xscale("log"); log_c_ticks(ax); ax.set_xlabel("C"); ax.set_ylabel("로그 손실"); ax.set_title("L2: C가 크면 과적합")
    ax.text(0.012, 0.6, "과소적합", fontsize=8); ax.text(800, 0.6, "과적합", fontsize=8)
    ax.legend(fontsize=8)
    fig.tight_layout()
    save(fig, "ch06_정규화")


def ch07_tree_boundaries():
    """원고 7-5·7-6절: 잡음 섞인 반달 데이터에서 얕은 트리·제한 없는 트리·랜덤 포레스트·HistGB의 결정 영역."""
    import numpy as np
    from matplotlib.colors import ListedColormap
    from sklearn.datasets import make_moons
    from sklearn.model_selection import train_test_split
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
    Xm, ym = make_moons(n_samples=600, noise=0.35, random_state=0)
    m_tr, m_va, ym_tr, ym_va = train_test_split(Xm, ym, test_size=0.5, stratify=ym, random_state=0)
    models = [("트리 max_depth=2", DecisionTreeClassifier(max_depth=2, random_state=0)),
              ("트리 제한 없음: 섬을 만든다", DecisionTreeClassifier(random_state=0)),
              ("랜덤 포레스트 200그루", RandomForestClassifier(n_estimators=200, random_state=0)),
              ("HistGradientBoosting", HistGradientBoostingClassifier(random_state=0))]
    g1, g2 = np.meshgrid(np.linspace(-2.2, 3.2, 300), np.linspace(-1.7, 2.2, 300))
    grid = np.c_[g1.ravel(), g2.ravel()]
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.6), dpi=200)
    for ax, (title, m) in zip(axes, models):
        m.fit(m_tr, ym_tr)
        P = m.predict_proba(grid)[:, 1].reshape(g1.shape)
        ax.contourf(g1, g2, P, levels=[0, 0.5, 1], cmap=ListedColormap([FILL["faint"], FILL["red"]]))
        ax.contour(g1, g2, P, levels=[0.5], colors=[INK], linewidths=0.8)
        ax.scatter(m_tr[ym_tr == 0, 0], m_tr[ym_tr == 0, 1], s=7, color=MUTED, label="0")
        ax.scatter(m_tr[ym_tr == 1, 0], m_tr[ym_tr == 1, 1], s=7, color=RED, marker="^", label="1")
        ax.set_title(f"{title}\n훈련 {m.score(m_tr, ym_tr):.3f} / 검증 {m.score(m_va, ym_va):.3f}", fontsize=9.5)
        ax.set_xticks([]); ax.set_yticks([])
    axes[0].legend(fontsize=7, loc="lower left")
    fig.tight_layout()
    save(fig, "ch07_트리_경계")


def ch07_bias_variance_boosting():
    """원고 7-5·7-7절: 여러 훈련 데이터에서 깊이 1·제한 없는 트리의 예측, 부스팅 트리 수에 따른 훈련·검증 MSE."""
    import numpy as np
    from sklearn.tree import DecisionTreeRegressor
    from sklearn.ensemble import GradientBoostingRegressor
    rng = np.random.default_rng(0)
    x_grid = np.linspace(0, 6, 200).reshape(-1, 1)

    def sample(n=80):
        x = rng.uniform(0, 6, (n, 1))
        return x, np.sin(x[:, 0]) + rng.normal(0, 0.3, n)

    sets = [sample() for _ in range(50)]
    x_v, y_v = sample(200)
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.7), dpi=200)
    for ax, depth, title in [(axes[0], 1, "깊이 1: 편향이 크다"), (axes[1], None, "깊이 제한 없음: 분산이 크다")]:
        P = np.array([DecisionTreeRegressor(max_depth=depth).fit(x, y).predict(x_grid) for x, y in sets])
        for row in P[:10]:
            ax.plot(x_grid[:, 0], row, color=BLUE, lw=0.6, alpha=0.5)
        ax.plot(x_grid[:, 0], P.mean(axis=0), color=RED, lw=2, label="50벌 예측의 평균")
        ax.plot(x_grid[:, 0], np.sin(x_grid[:, 0]), color=INK, lw=1.4, ls="--", label="정답 sin x")
        ax.plot([], [], color=BLUE, lw=0.8, label="훈련 데이터별 예측(10벌)")
        ax.set_ylim(-2, 2); ax.set_xlabel("x"); ax.set_title(title); ax.legend(fontsize=7, loc="lower left")
    ax = axes[2]
    x_b, y_b = sets[0]
    g = GradientBoostingRegressor(n_estimators=2000, learning_rate=0.1, max_depth=2, random_state=0).fit(x_b, y_b)
    tr = [np.mean((p - y_b) ** 2) for p in g.staged_predict(x_b)]
    va = [np.mean((p - y_v) ** 2) for p in g.staged_predict(x_v)]
    k = np.arange(1, 2001)
    ax.plot(k, tr, color=INK, label="훈련 MSE"); ax.plot(k, va, color=GREEN, label="검증 MSE")
    b = int(np.argmin(va)); ax.plot(k[b], va[b], "o", ms=7, mfc="none", color=RED)
    ax.text(k[b], va[b] + 0.09, f"검증 최소: 트리 {k[b]}개", fontsize=8, color=RED, ha="center")
    ax.axhline(0.09, color=MUTED, lw=1, ls=":"); ax.text(1.2, 0.1, "잡음 분산 0.09", fontsize=7.5, color=MUTED)
    ax.set_xscale("log"); ax.set_ylim(0, 0.6)
    ax.set_xticks([1, 10, 100, 1000]); ax.set_xticklabels(["1", "10", "100", "1000"]); ax.minorticks_off()
    ax.set_xlabel("트리 수"); ax.set_title("부스팅: 트리를 늘리면 과적합할 수 있다"); ax.legend(fontsize=8)
    fig.tight_layout()
    save(fig, "ch07_편향분산_부스팅")


def ch08_knn_kmeans():
    """원고 8-4·8-5절: 반달 데이터에서 kNN k=1·k=30의 경계, 덩어리·반달 데이터에서 k-평균의 무리."""
    import numpy as np
    from matplotlib.colors import ListedColormap
    from sklearn.datasets import make_moons, make_blobs
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.cluster import KMeans
    Xm, ym = make_moons(n_samples=600, noise=0.35, random_state=0)
    m_tr, m_va, ym_tr, ym_va = train_test_split(Xm, ym, test_size=0.5, stratify=ym, random_state=0)
    g1, g2 = np.meshgrid(np.linspace(-2.2, 3.2, 300), np.linspace(-1.7, 2.2, 300))
    grid = np.c_[g1.ravel(), g2.ravel()]
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.6), dpi=200)
    for ax, k in zip(axes[:2], [1, 30]):
        m = KNeighborsClassifier(n_neighbors=k).fit(m_tr, ym_tr)
        P = m.predict_proba(grid)[:, 1].reshape(g1.shape)
        ax.contourf(g1, g2, P, levels=[0, 0.5, 1], cmap=ListedColormap([FILL["faint"], FILL["red"]]))
        ax.contour(g1, g2, P, levels=[0.5], colors=[INK], linewidths=0.8)
        ax.scatter(m_tr[ym_tr == 0, 0], m_tr[ym_tr == 0, 1], s=7, color=MUTED, label="0")
        ax.scatter(m_tr[ym_tr == 1, 0], m_tr[ym_tr == 1, 1], s=7, color=RED, marker="^", label="1")
        ax.set_title(f"kNN k={k} (반달 데이터)\n훈련 {m.score(m_tr, ym_tr):.3f} / 검증 {m.score(m_va, ym_va):.3f}", fontsize=9.5)
        ax.set_xticks([]); ax.set_yticks([])
    axes[0].legend(fontsize=7, loc="lower left")
    colors = np.array([BLUE, RED, GREEN, MUTED])
    Xb, _ = make_blobs(n_samples=400, centers=4, cluster_std=0.8, random_state=6)
    km = KMeans(n_clusters=4, n_init=10, random_state=0).fit(Xb)
    ax = axes[2]
    ax.scatter(Xb[:, 0], Xb[:, 1], s=7, c=colors[km.labels_])
    ax.scatter(*km.cluster_centers_.T, s=120, marker="X", color=INK, edgecolor=FILL["edge"], label="중심")
    ax.set_title("k-평균 k=4: 둥근 덩어리는 잘 찾는다", fontsize=9.5); ax.legend(fontsize=7, loc="lower left")
    ax.set_xticks([]); ax.set_yticks([])
    Xn, _ = make_moons(n_samples=400, noise=0.05, random_state=0)
    kn = KMeans(n_clusters=2, n_init=10, random_state=0).fit(Xn)
    ax = axes[3]
    ax.scatter(Xn[:, 0], Xn[:, 1], s=7, c=colors[kn.labels_])
    ax.scatter(*kn.cluster_centers_.T, s=120, marker="X", color=INK, edgecolor=FILL["edge"])
    ax.set_title("k-평균 k=2: 휘어진 무리는 직선으로 자른다", fontsize=9.5)
    ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout()
    save(fig, "ch08_kNN_k평균")


def ch08_pca():
    """원고 8-6절: 손글씨 숫자 64차원을 주성분 2개로 본 그림, 주성분 수에 따른 누적 설명 분산."""
    import numpy as np
    from sklearn.datasets import load_digits
    from sklearn.decomposition import PCA
    digits = load_digits()
    pca = PCA().fit(digits.data)
    Z = pca.transform(digits.data)[:, :2]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), dpi=200, gridspec_kw={"width_ratios": [1.25, 1]})
    ax = axes[0]
    base = plt.get_cmap("tab10")
    cmap = (lambda d: tuple(0.55 * c + 0.45 for c in base(d)[:3])) if THEME == "dark" else base
    for d in range(10):
        sel = digits.target == d
        ax.scatter(Z[sel, 0], Z[sel, 1], s=5, color=cmap(d), alpha=0.6)
        cx, cy = np.median(Z[sel], axis=0)
        ax.text(cx, cy, str(d), fontsize=13, fontweight="bold", color=cmap(d), ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.15", fc=FILL["edge"], ec=cmap(d), alpha=0.85))
    r = pca.explained_variance_ratio_
    ax.set_xlabel(f"주성분 1 ({r[0]:.1%})"); ax.set_ylabel(f"주성분 2 ({r[1]:.1%})")
    ax.set_title("손글씨 숫자 64차원 → 2차원 (색과 숫자는 사람이 덧붙인 라벨)", fontsize=10)
    ax = axes[1]
    cum = np.cumsum(r)
    k = np.arange(1, len(cum) + 1)
    ax.plot(k, cum, color=INK, lw=1.6)
    for level, c in [(0.90, BLUE), (0.95, RED)]:
        n = int(np.searchsorted(cum, level) + 1)
        ax.axhline(level, color=c, lw=0.9, ls=":"); ax.plot(n, cum[n - 1], "o", color=c, ms=6)
        ax.text(n + 1.5, cum[n - 1] - 0.05, f"{level:.0%}: {n}개", color=c, fontsize=9)
    ax.set_xlabel("남기는 주성분 수"); ax.set_ylabel("누적 설명된 분산 비율"); ax.set_ylim(0, 1.02)
    ax.set_title("몇 개를 남길까", fontsize=10)
    fig.tight_layout()
    save(fig, "ch08_PCA")


def ch09_pipeline():
    """원고 9-4절: Pipeline·ColumnTransformer 구조. 점선은 9-5절에서 더하는 단계."""
    fig, ax = canvas(11, 4.6)
    ax.add_patch(FancyBboxPatch((1.55, 0.95), 7.9, 3.35, boxstyle="round,pad=0.02,rounding_size=0.1",
                                fc=FILL["yellow"], ec=MUTED, lw=1.3, ls="--"))
    ax.text(1.7, 4.05, "TransformedTargetRegressor (9-5절): 학습 때 정답을 log(가격)으로, 예측은 exp로 되돌림",
            fontsize=9, color=INK)
    ax.add_patch(FancyBboxPatch((1.75, 1.15), 7.5, 2.65, boxstyle="round,pad=0.02,rounding_size=0.1",
                                fc=FILL["faint"], ec=BLUE, lw=1.5))
    ax.text(1.9, 3.55, "Pipeline", fontsize=10.5, color=BLUE, fontweight="bold")
    box(ax, 0.05, 2.1, 1.3, 0.8, "원본 표\n(DataFrame)", fc=GRAY, size=9.5)
    ax.add_patch(FancyBboxPatch((1.95, 2.0), 1.25, 1.0, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=FILL["edge"], ec=INK, lw=1.2, ls="--"))
    ax.text(2.575, 2.5, "fe (9-5절)\n차령·연간\n주행 만들기", ha="center", va="center", fontsize=8.5)
    ax.add_patch(FancyBboxPatch((3.45, 1.35), 4.0, 2.05, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=FILL["edge"], ec=INK, lw=1.3))
    ax.text(3.55, 3.15, "prep: ColumnTransformer", fontsize=9.5, fontweight="bold", color=INK)
    rows = [("num\n숫자 열", "SimpleImputer\n(중앙값)", "StandardScaler", FILL["blue"], 2.4),
            ("cat\n범주 열", "SimpleImputer\n(최빈값)", "OneHotEncoder\n(ignore)", FILL["green"], 1.75)]
    for name, a, b, c, y in rows:
        ax.text(3.6, y + 0.275, name, fontsize=8.5, va="center")
        box(ax, 4.2, y, 1.45, 0.55, a, fc=c, size=8)
        box(ax, 5.85, y, 1.45, 0.55, b, fc=c, size=8)
        arrow(ax, (5.65, y + 0.275), (5.85, y + 0.275))
    ax.text(3.55, 1.5, "나머지 열(색상·공고일·id) → 버림(remainder='drop')", fontsize=7.5, color=MUTED)
    box(ax, 7.7, 2.1, 1.35, 0.8, "model\nRidge", fc=FILL["red"], size=9.5, bold=True)
    box(ax, 9.75, 2.1, 1.2, 0.8, "예측\n(만원)", fc=GRAY, size=9.5)
    arrow(ax, (1.35, 2.5), (1.95, 2.5)); arrow(ax, (3.2, 2.5), (3.45, 2.5))
    arrow(ax, (7.45, 2.5), (7.7, 2.5)); arrow(ax, (9.05, 2.5), (9.75, 2.5))
    ax.text(0.05, 0.55, "fit(X, y): 앞 단계부터 fit_transform 한 결과를 다음 단계에 넘기고, 마지막 모델을 fit한다. "
                        "교차검증에서는 조각마다 훈련 부분으로만.", fontsize=8.5, color=INK)
    ax.text(0.05, 0.2, "predict(X): 앞 단계는 transform만(훈련에서 배운 중앙값·범주 목록 그대로).  "
                       "joblib.dump: 바깥 상자 전체가 한 파일로 저장된다(9-8절).", fontsize=8.5, color=INK)
    save(fig, "ch09_파이프라인")


def ch09_improve_search():
    """원고 9-5·9-6절 출력값(check_snippets로 대조한 값): 같은 조각 교차검증 RMSE, GridSearchCV 결과 표."""
    import numpy as np
    names = ["평균만\n예측", "Ridge", "Ridge\n+로그", "Ridge\n+로그+특성", "HGB\n+로그+특성", "탐색한\nHGB"]
    mean = [957.2, 492.7, 388.4, 370.7, 276.9, 267.5]
    std = [69.6, 42.7, 52.2, 41.0, 15.9, np.nan]
    grid = np.array([[324.6, 286.3, 282.4], [276.0, 269.3, 276.9], [267.5, 272.3, 280.9]])
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.0), dpi=200, gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    colors = [MUTED, BLUE, BLUE, BLUE, GREEN, RED]
    x = np.arange(len(names))
    ax.bar(x, mean, color=colors, yerr=std, capsize=3, error_kw={"lw": 0.9, "ecolor": INK})
    for xi, m in zip(x, mean):
        ax.text(xi, m + 75, f"{m:.0f}", ha="center", fontsize=8.5)
    ax.set_xticks(x); ax.set_xticklabels(names, fontsize=8.5)
    ax.set_ylabel("교차검증 RMSE (만원, 작을수록 좋음)"); ax.set_ylim(0, 1120)
    ax.set_title("한 번에 하나씩: 기준선 → 선형 → 목표 변환 → 특성 → 모델 교체 → 탐색 (막대 끝 선: 조각 간 표준편차)", fontsize=9.5)
    ax = axes[1]
    im = ax.imshow(grid, cmap="Blues_r", vmin=260, vmax=330)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{grid[i, j]:.1f}", ha="center", va="center", fontsize=9.5,
                    color="white" if grid[i, j] < 285 else THEMES["light"]["INK"], fontweight="bold" if (i, j) == (2, 0) else "normal")
    ax.add_patch(plt.Rectangle((-0.5, 1.5), 1, 1, fill=False, ec=RED, lw=2))
    ax.set_xticks(range(3)); ax.set_xticklabels([7, 15, 31]); ax.set_xlabel("max_leaf_nodes")
    ax.set_yticks(range(3)); ax.set_yticklabels([0.05, 0.1, 0.2]); ax.set_ylabel("learning_rate")
    ax.set_title("GridSearchCV 9개 조합의 교차검증 RMSE\n(빨간 칸: 고른 값, 기본값은 0.1·31)", fontsize=9.5)
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    save(fig, "ch09_개선과_탐색")


def ch10_activations():
    """원고 10-5절: 시그모이드·tanh·ReLU와 그 미분."""
    import numpy as np
    z = np.linspace(-5, 5, 401)
    s = 1 / (1 + np.exp(-z))
    acts = [("시그모이드", s, s * (1 - s), BLUE), ("tanh", np.tanh(z), 1 - np.tanh(z) ** 2, GREEN),
            ("ReLU", np.maximum(z, 0), (z > 0).astype(float), RED)]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), dpi=200)
    for name, f, df, c in acts:
        axes[0].plot(z, f, color=c, lw=2, label=name)
        axes[1].plot(z, df, color=c, lw=2, label=name)
    axes[0].set_ylim(-1.2, 3); axes[0].set_title("활성화 함수 값")
    axes[1].axhline(0.25, color=BLUE, ls=":", lw=1)
    axes[1].text(1.6, 0.28, "시그모이드 미분의 최댓값 0.25", fontsize=8, color=BLUE)
    axes[1].set_ylim(-0.05, 1.15); axes[1].set_title("미분: 층마다 기울기에 곱해지는 값")
    for ax in axes:
        ax.axhline(0, color=GRAY, lw=1); ax.axvline(0, color=GRAY, lw=1)
        ax.set_xlabel("z"); ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    save(fig, "ch10_활성화_함수")


def ch10_boundaries():
    """원고 10-8절: 원 데이터에서 로지스틱 회귀, 은닉 2·8개 MLP(seed 0)의 경계와 학습 곡선."""
    import numpy as np
    from sklearn.datasets import make_circles
    from sklearn.model_selection import train_test_split
    from sklearn.linear_model import LogisticRegression
    Xc, yc = make_circles(n_samples=300, factor=0.5, noise=0.1, random_state=0)
    c_tr, _, yc_tr, _ = train_test_split(Xc, yc, test_size=0.3, stratify=yc, random_state=0)

    def forward(X, P):
        H = np.maximum(X @ P["W1"] + P["b1"], 0)
        return H, 1 / (1 + np.exp(-(H @ P["w2"] + P["b2"])))

    def train(h, seed, lr=0.5, steps=2000):                     # 원고 init_params·train과 같은 계산
        rng = np.random.default_rng(seed)
        P = {"W1": rng.normal(0, 1 / np.sqrt(2), (2, h)), "b1": np.zeros(h),
             "w2": rng.normal(0, 1 / np.sqrt(h), h), "b2": 0.0}
        hist = []
        for _ in range(steps):
            A = c_tr @ P["W1"] + P["b1"]
            H, p = forward(c_tr, P)
            hist.append(-np.mean(yc_tr * np.log(p) + (1 - yc_tr) * np.log(1 - p)))
            dz = (p - yc_tr) / len(yc_tr)
            dA = np.outer(dz, P["w2"]) * (A > 0)
            g = {"w2": H.T @ dz, "b2": dz.sum(), "W1": c_tr.T @ dA, "b1": dA.sum(axis=0)}
            P = {k: P[k] - lr * g[k] for k in P}
        return P, hist

    g = np.linspace(-1.5, 1.5, 300)
    G1, G2 = np.meshgrid(g, g)
    grid = np.c_[G1.ravel(), G2.ravel()]
    lin = LogisticRegression().fit(c_tr, yc_tr)
    P2, h2 = train(2, 0)
    P8, h8 = train(8, 0)
    panels = [("로지스틱 회귀: 직선", lin.predict_proba(grid)[:, 1]),
              ("MLP 은닉 2개: 직선 두 개의 띠", forward(grid, P2)[1]), ("MLP 은닉 8개: 원을 둘러쌈", forward(grid, P8)[1])]
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.8), dpi=200)
    for ax, (title, prob) in zip(axes, panels):
        ax.contourf(G1, G2, prob.reshape(G1.shape), levels=[0, 0.5, 1], colors=[FILL["faint"], FILL["red"]])
        ax.contour(G1, G2, prob.reshape(G1.shape), levels=[0.5], colors=[INK])
        ax.scatter(c_tr[yc_tr == 0, 0], c_tr[yc_tr == 0, 1], s=8, color=MUTED)
        ax.scatter(c_tr[yc_tr == 1, 0], c_tr[yc_tr == 1, 1], s=8, color=RED, marker="^")
        ax.set_aspect("equal"); ax.set_title(title, fontsize=10)
    ax = axes[3]
    ax.plot(h2, color=GREEN, lw=1.8, label="은닉 2개")
    ax.plot(h8, color=BLUE, lw=1.8, label="은닉 8개")
    ax.axhline(np.log(2), color=MUTED, ls=":", lw=1); ax.text(1200, np.log(2) + 0.02, "log 2", fontsize=8)
    ax.set_xlabel("스텝"); ax.set_ylabel("훈련 로그 손실"); ax.set_ylim(0, 0.8)
    ax.set_title("학습 곡선 (seed 0)", fontsize=10); ax.legend(fontsize=8)
    fig.tight_layout()
    save(fig, "ch10_신경망_경계")


def ch11_curves():
    """원고 11-6·11-7절: 옵티마이저별 검증 손실 곡선, 작은 훈련 데이터의 과적합 곡선."""
    import numpy as np
    import torch
    from torch import nn
    from torch.utils.data import TensorDataset, DataLoader
    from sklearn.datasets import make_moons
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    X, y = make_moons(n_samples=1000, noise=0.3, random_state=0)
    X_tr, X_va, y_tr, y_va = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
    sc = StandardScaler().fit(X_tr)
    Xt, Xv = (torch.tensor(sc.transform(a), dtype=torch.float32) for a in (X_tr, X_va))
    yt, yv = (torch.tensor(a, dtype=torch.float32).reshape(-1, 1) for a in (y_tr, y_va))
    loss_fn = nn.BCEWithLogitsLoss()

    def mlp(h, seed=0):                                         # 원고 make_model(h=16)·make_big(h=64)
        torch.manual_seed(seed)
        return nn.Sequential(nn.Linear(2, h), nn.ReLU(), nn.Linear(h, h), nn.ReLU(), nn.Linear(h, 1))

    def loss_of(model, X, Y):
        model.eval()
        with torch.no_grad():
            return loss_fn(model(X), Y).item()

    def run(model, opt, X, Y, bs, epochs):                      # 원고 train_one_epoch 반복 + 매 에폭 평가
        loader = DataLoader(TensorDataset(X, Y), batch_size=bs, shuffle=True,
                            generator=torch.Generator().manual_seed(0))
        tr, va = [], []
        for _ in range(epochs):
            model.train()
            for xb, yb in loader:
                opt.zero_grad(); loss_fn(model(xb), yb).backward(); opt.step()
            tr.append(loss_of(model, X, Y)); va.append(loss_of(model, Xv, yv))
        return tr, va

    settings = [("SGD lr=0.01", lambda p: torch.optim.SGD(p, lr=0.01), MUTED),
                ("SGD lr=0.1", lambda p: torch.optim.SGD(p, lr=0.1), GREEN),
                ("모멘텀 lr=0.1", lambda p: torch.optim.SGD(p, lr=0.1, momentum=0.9), INK),
                ("Adam lr=0.01", lambda p: torch.optim.Adam(p, lr=0.01), BLUE),
                ("Adam lr=0.1", lambda p: torch.optim.Adam(p, lr=0.1), RED)]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), dpi=200)
    ep = np.arange(1, 31)
    for name, make_opt, c in settings:
        model = mlp(16)
        _, va = run(model, make_opt(model.parameters()), Xt, yt, 32, 30)
        axes[0].plot(ep, va, color=c, lw=1.8, label=name)
    axes[0].set_xlabel("에폭"); axes[0].set_ylabel("검증 로그 손실"); axes[0].set_ylim(0.15, 0.72)
    axes[0].set_title("옵티마이저·학습률별 검증 손실 (같은 초깃값·배치 순서)", fontsize=10)
    axes[0].legend(fontsize=8, ncol=2)
    big = mlp(64)
    tr, va = run(big, torch.optim.Adam(big.parameters(), lr=0.01), Xt[:60], yt[:60], 16, 200)
    best = int(np.argmin(va))
    ep = np.arange(1, 201)
    axes[1].plot(ep, tr, color=BLUE, lw=1.8, label="훈련 손실 (60개)")
    axes[1].plot(ep, va, color=RED, lw=1.8, label="검증 손실 (300개)")
    axes[1].axvline(best + 1, color=INK, ls=":", lw=1.2)
    axes[1].annotate(f"검증 손실 최저: 에폭 {best + 1}", (best + 1, va[best]), (40, 1.6), fontsize=9,
                     arrowprops=dict(arrowstyle="->", color=INK))
    axes[1].set_xlabel("에폭"); axes[1].set_ylabel("로그 손실")
    axes[1].set_title("작은 훈련 데이터 + 큰 MLP: 과적합", fontsize=10); axes[1].legend(fontsize=8)
    fig.tight_layout()
    save(fig, "ch11_학습_곡선")
    return best + 1, va[best], va[-1]


FIGURES = {
    "ch05_과적합": ch05_overfit,
    "ch05_임계값_ROC": ch05_threshold_roc,
    "ch03_세가지_그림": ch03_three_plots,
    "ch02_축과_브로드캐스팅": ch02_axis_broadcast,
    "ch02_데이터_배열": ch02_data_arrays,
    "ch01_흐름": ch01_flow,
    "ch01_학습방식": ch01_learning_map,
    "ch04_세요소": ch04_three_parts,
    "ch04_직선": ch04_line_fit,
    "ch04_학습률": ch04_learning_rate,
    "ch06_시그모이드_결정경계": ch06_sigmoid_boundary,
    "ch06_정규화": ch06_regularization,
    "ch07_트리_경계": ch07_tree_boundaries,
    "ch07_편향분산_부스팅": ch07_bias_variance_boosting,
    "ch08_kNN_k평균": ch08_knn_kmeans,
    "ch08_PCA": ch08_pca,
    "ch09_파이프라인": ch09_pipeline,
    "ch09_개선과_탐색": ch09_improve_search,
    "ch10_활성화_함수": ch10_activations,
    "ch10_신경망_경계": ch10_boundaries,
    "ch11_학습_곡선": ch11_curves,
}


def load_chapter_modules():
    """figures/ai/ch??_figures.py를 읽어 FIGURES에 합친다.

    장 모듈은 import 없이 FIGURES = {"chNN_이름": 함수}만 둔다. 함수는 인수 g(이 모듈 자체)를 받아
    g.INK·g.canvas·g.save처럼 늘 g.로 읽는다(값을 복사하면 테마가 바뀌어도 옛 색이 남는다).
    이 파일을 다시 import하지 않으므로 __main__으로 실행해도 테마 상태가 둘로 갈라지지 않는다.
    """
    import functools
    import importlib.util
    import re

    g = sys.modules[__name__]
    here = Path(__file__).resolve().parent
    owner = {}  # 그림 이름 → 정의한 장 모듈 파일 이름(중복 보고용)
    for path in sorted(here.glob("ch??_figures.py")):
        m = re.fullmatch(r"ch(\d\d)_figures\.py", path.name)
        if not m:
            raise RuntimeError(f"{path.name}: 장 모듈 이름은 chNN_figures.py(NN은 두 자리 숫자)여야 한다")
        spec = importlib.util.spec_from_file_location(f"_edu_figures_ch{m.group(1)}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        table = getattr(mod, "FIGURES", None)
        if not isinstance(table, dict):
            raise RuntimeError(f"{path.name}: FIGURES 딕셔너리가 없다")
        prefix = f"ch{m.group(1)}_"
        for name, fn in table.items():
            if not callable(fn):
                raise RuntimeError(f"{path.name}: FIGURES[{name!r}]가 함수가 아니다")
            if not str(name).startswith(prefix):
                raise RuntimeError(f"{path.name}: 그림 이름 {name!r}이 {prefix}로 시작하지 않는다(파일의 장 번호와 다름)")
            if name in FIGURES:
                where = owner.get(name, "figures.py")
                raise RuntimeError(f"{path.name}: 그림 이름 {name!r}이 {where}의 이름과 겹친다")
            FIGURES[name] = functools.partial(fn, g)
            owner[name] = path.name


load_chapter_modules()

if __name__ == "__main__":
    names = sys.argv[1:] or list(FIGURES)
    for theme in THEMES:
        use_theme(theme)
        for n in names:
            FIGURES[n]()
    print(sorted(p.name for p in OUT.glob("*.svg")))
