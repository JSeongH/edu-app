"""12장 그림(원고 content/ai/ch12_CNN과_이미지.md). figures.py가 읽어 FIGURES에 합친다.

규약: 이 파일은 import 없이 FIGURES만 둔다. 함수는 인수 g(실행 중인 figures.py 모듈)를 받아
g.INK·g.canvas·g.save처럼 늘 g.로 읽는다. 필요한 라이브러리는 함수 안에서 import한다.
"""

# 원고 12-3절의 5×5 입력 두 채널과 3×3 커널 두 개
X0 = [[1, 2, 0, 1, 3],
      [0, 1, 2, 3, 1],
      [1, 0, 1, 2, 2],
      [2, 1, 0, 1, 0],
      [0, 2, 1, 0, 1]]
X1 = [[0, 1, 1, 0, 2],
      [1, 0, 0, 1, 1],
      [2, 1, 0, 0, 1],
      [0, 0, 1, 2, 1],
      [1, 1, 0, 1, 0]]
K0 = [[1, 0, -1], [1, 0, -1], [1, 0, -1]]
K1 = [[0, 1, 0], [1, -4, 1], [0, 1, 0]]
KO = ["티셔츠/상의", "바지", "풀오버", "드레스", "코트", "샌들", "셔츠", "운동화", "가방", "앵클부츠"]


def _num(v):
    """정수를 글자로. 빼기는 ASCII '-'(Malgun Gothic에 U+2212 글리프가 없다)."""
    return str(int(v))


def _conv(x, k, stride=1, padding=0):
    """원고 12-3절 conv2d_np와 같은 계산(편향 없음, 상호상관)."""
    import numpy as np
    x = np.pad(np.asarray(x), padding)
    k = np.asarray(k)
    kh, kw = k.shape
    H = (x.shape[0] - kh) // stride + 1
    W = (x.shape[1] - kw) // stride + 1
    out = np.zeros((H, W), dtype=int)
    for i in range(H):
        for j in range(W):
            r, c = i * stride, j * stride
            out[i, j] = (x[r:r + kh, c:c + kw] * k).sum()
    return out


def _grid(g, ax, x, y, values, fill, cw=0.42, ch=0.42, size=10, hi=None, hi_fill="blue", bold=None):
    """values를 (x, y) 왼쪽 위 기준 격자로. hi: 강조할 (r, c) 집합. bold: 글자를 굵게 할 칸."""
    hi = hi or set()
    bold = bold or set()
    for r, row in enumerate(values):
        for c, v in enumerate(row):
            fc = g.FILL[hi_fill] if (r, c) in hi else g.FILL[fill]
            ax.add_patch(g.plt.Rectangle((x + c * cw, y - (r + 1) * ch), cw, ch, fc=fc, ec=g.FILL["edge"], lw=1.2))
            ax.text(x + (c + 0.5) * cw, y - (r + 0.5) * ch, v if isinstance(v, str) else _num(v),
                    ha="center", va="center", fontsize=size, color=g.INK,
                    fontweight="bold" if (r, c) in bold else "normal")


def _outline(g, ax, x, y, rows, cols, color, cw=0.42, ch=0.42, lw=2.2, ls="-"):
    ax.add_patch(g.plt.Rectangle((x, y - rows * ch), cols * cw, rows * ch, fill=False, ec=color, lw=lw, ls=ls))


def conv_one_cell(g):
    """원고 12-3절 ①: 5×5 입력의 왼쪽 위 3×3 구역 × 커널 → 출력 한 칸 −1."""
    import numpy as np
    x, k = np.array(X0), np.array(K0)
    out = _conv(x, k)
    patch = x[0:3, 0:3]
    fig, ax = g.canvas(11, 3.9)
    top = 3.2
    ax.text(0.2, 3.6, "입력 x (5×5)", fontsize=10.5, fontweight="bold", color=g.INK)
    _grid(g, ax, 0.2, top, x.tolist(), "faint", hi={(r, c) for r in range(3) for c in range(3)})
    _outline(g, ax, 0.2, top, 3, 3, g.BLUE)
    ax.text(2.6, 2.15, "×", fontsize=16, ha="center", va="center", color=g.INK)
    ax.text(2.95, 3.6, "커널 (3×3)", fontsize=10.5, fontweight="bold", color=g.INK)
    _grid(g, ax, 2.95, top - 0.42, k.tolist(), "yellow")
    g.arrow(ax, (4.35, 2.15), (4.85, 2.15), color=g.BLUE)
    ax.text(4.95, 3.6, "겹친 칸끼리 곱한다", fontsize=10.5, fontweight="bold", color=g.INK)
    prods = patch * k
    _grid(g, ax, 4.95, top - 0.42, [[f"{_num(patch[r, c])}×{'(' + _num(k[r, c]) + ')' if k[r, c] < 0 else _num(k[r, c])}"
                                     for c in range(3)] for r in range(3)], "blue", cw=0.72, size=9)
    terms = " + ".join(f"({_num(v)})" if v < 0 else _num(v) for v in prods.ravel())
    total = int(prods.sum())
    g.arrow(ax, (7.2, 2.15), (8.25, 2.15), color=g.BLUE)
    ax.text(7.72, 2.35, "9칸 합", fontsize=9, ha="center", color=g.BLUE)
    ax.text(8.35, 3.6, "출력 (3×3)", fontsize=10.5, fontweight="bold", color=g.INK)
    _grid(g, ax, 8.35, top - 0.42, [[_num(out[r, c]) if (r, c) == (0, 0) else "" for c in range(3)] for r in range(3)],
          "faint", hi={(0, 0)}, hi_fill="green", bold={(0, 0)}, size=11)
    _outline(g, ax, 8.35, top - 0.42, 1, 1, g.GREEN)
    ax.text(0.2, 0.75, f"곱의 합: {terms} = {_num(total)}", fontsize=10, color=g.INK)
    ax.text(0.2, 0.3, "커널이 덮은 9칸의 곱의 합이 출력 한 칸이다. 커널을 한 칸씩 밀면 나머지 칸이 같은 커널로 채워진다.",
            fontsize=9.5, color=g.MUTED)
    g.save(fig, "ch12_합성곱_한칸")
    return total


def two_channel_sum(g):
    """원고 12-3절 ⑤: 채널 0(−1)과 채널 1(3)의 곱의 합을 더해 출력 한 칸 2."""
    import numpy as np
    rows = [("채널 0", np.array(X0)[0:3, 0:3], np.array(K0), "blue"),
            ("채널 1", np.array(X1)[0:3, 0:3], np.array(K1), "red")]
    fig, ax = g.canvas(10, 4.4)
    sums = []
    for i, (name, patch, k, fill) in enumerate(rows):
        top = 4.0 - i * 2.05
        s = int((patch * k).sum())
        sums.append(s)
        ax.text(0.2, top - 0.63, name, fontsize=11, fontweight="bold", color=g.INK, va="center")
        ax.text(1.2, top + 0.12, "입력 왼쪽 위 3×3", fontsize=9, color=g.MUTED)
        _grid(g, ax, 1.2, top, patch.tolist(), fill)
        ax.text(2.75, top - 0.63, "×", fontsize=16, ha="center", va="center", color=g.INK)
        ax.text(3.1, top + 0.12, f"{name} 커널", fontsize=9, color=g.MUTED)
        _grid(g, ax, 3.1, top, k.tolist(), "yellow")
        g.arrow(ax, (4.5, top - 0.63), (5.2, top - 0.63), color=g.BLUE)
        ax.text(4.85, top - 0.45, "곱의 합", fontsize=8.5, ha="center", color=g.BLUE)
        g.box(ax, 5.3, top - 1.0, 0.9, 0.75, _num(s), fc=g.FILL[fill], size=13, bold=True)
    ax.text(5.75, 2.35, "+", fontsize=20, ha="center", va="center", color=g.INK)
    g.arrow(ax, (6.25, 3.0), (7.35, 2.2), color=g.INK)
    g.arrow(ax, (6.25, 0.95), (7.35, 1.75), color=g.INK)
    total = sum(sums)
    g.box(ax, 7.4, 1.55, 1.0, 0.85, _num(total), fc=g.FILL["green"], size=15, bold=True)
    ax.text(7.9, 2.6, "출력 한 칸", fontsize=10, ha="center", color=g.INK)
    ax.text(7.9, 1.25, f"{_num(sums[0])} + {sums[1]} = {_num(total)}", fontsize=10, ha="center", color=g.INK)
    ax.text(0.2, -0.05, "채널마다 곱의 합을 구해 더한다. 입력 채널이 둘이어도 커널 한 묶음은 출력 한 장을 만든다.",
            fontsize=9.5, color=g.MUTED)
    ax.set_ylim(-0.25, 4.4)
    g.save(fig, "ch12_두채널_합산")
    return sums, total


def output_size(g):
    """원고 12-3절 ③: 5×5 입력, 3×3 커널. (패딩, 스트라이드) 네 경우의 출력 크기."""
    import numpy as np
    x, k = np.array(X0), np.array(K0)
    cases = [(0, 1), (1, 1), (0, 2), (1, 2)]
    fig, ax = g.canvas(12.4, 5.2)
    cw = 0.32
    results = []
    for n, (p, s) in enumerate(cases):
        x0 = 0.2 + n * 3.1
        out = _conv(x, k, stride=s, padding=p)
        results.append(out.shape)
        size = 5 + 2 * p
        ax.text(x0, 4.95, f"패딩 {p}, 스트라이드 {s}", fontsize=10.5, fontweight="bold", color=g.INK)
        top = 4.6
        vals = np.pad(x, p)
        for r in range(size):
            for c in range(size):
                pad = (r < p or c < p or r >= size - p or c >= size - p)
                xx, yy = x0 + c * cw, top - (r + 1) * cw
                if pad:
                    ax.add_patch(g.plt.Rectangle((xx + 0.02, yy + 0.02), cw - 0.04, cw - 0.04, fill=False,
                                                 ec=g.MUTED, lw=1.0, ls=(0, (2, 2))))
                    ax.text(xx + cw / 2, yy + cw / 2, "0", ha="center", va="center", fontsize=7.5, color=g.MUTED)
                else:
                    ax.add_patch(g.plt.Rectangle((xx, yy), cw, cw, fc=g.FILL["faint"], ec=g.FILL["edge"], lw=1.0))
                    ax.text(xx + cw / 2, yy + cw / 2, _num(vals[r, c]), ha="center", va="center", fontsize=8, color=g.INK)
        # 첫 창(파랑)과 스트라이드만큼 옮긴 두 번째 창(빨강 점선)
        ax.add_patch(g.plt.Rectangle((x0, top - 3 * cw), 3 * cw, 3 * cw, fill=False, ec=g.BLUE, lw=2.2))
        ax.add_patch(g.plt.Rectangle((x0 + s * cw, top - 3 * cw), 3 * cw, 3 * cw, fill=False, ec=g.RED, lw=1.6,
                                     ls="--"))
        ax.text(x0, top - size * cw - 0.25, f"입력 {size}×{size}" + (" (0을 둘러 붙임)" if p else ""),
                fontsize=8.5, color=g.MUTED)
        g.arrow(ax, (x0 + 0.9, top - size * cw - 0.4), (x0 + 0.9, top - size * cw - 0.75), color=g.BLUE)
        otop = top - size * cw - 0.8
        _grid(g, ax, x0, otop, out.tolist(), "green", cw=cw, ch=cw, size=8)
        ax.text(x0 + out.shape[1] * cw + 0.15, otop - out.shape[0] * cw / 2, f"출력 {out.shape[0]}×{out.shape[1]}",
                fontsize=10.5, fontweight="bold", color=g.GREEN, va="center")
    ax.text(0.2, -0.5, "파란 실선: 첫 창, 빨간 점선: 스트라이드만큼 옮긴 다음 창. 점선 칸은 패딩으로 붙인 0.  "
                        "출력 크기 = floor((n + 2p - k) / s) + 1", fontsize=9.5, color=g.INK)
    ax.set_ylim(-0.7, 5.2)
    g.save(fig, "ch12_출력크기")
    return results


def pooling_shift(g):
    """원고 12-4절: 4×4 입력의 밝은 점(9)을 0·1·2열에 두고 MaxPool2d(2)."""
    import numpy as np
    fig, ax = g.canvas(7.6, 6.6)
    cw = 0.42
    outs = []
    for n, col in enumerate([0, 1, 2]):
        top = 6.2 - n * 2.1
        img = np.zeros((4, 4), dtype=int)
        img[0, col] = 9
        out = img.reshape(2, 2, 2, 2).max(axis=(1, 3))
        outs.append(out.tolist())
        ax.text(0.2, top + 0.15, f"점이 {col}열", fontsize=10.5, fontweight="bold", color=g.INK)
        _grid(g, ax, 0.2, top, img.tolist(), "faint", cw=cw, ch=cw, hi={(0, col)}, hi_fill="yellow", bold={(0, col)})
        for t in range(3):                                     # 2×2 풀링 창 경계(굵은 선)
            ax.plot([0.2 + 2 * t * cw] * 2, [top, top - 4 * cw], color=g.INK, lw=2.4)
            ax.plot([0.2, 0.2 + 4 * cw], [top - 2 * t * cw] * 2, color=g.INK, lw=2.4)
        g.arrow(ax, (2.15, top - 2 * cw), (3.0, top - 2 * cw), color=g.BLUE)
        ax.text(2.57, top - 2 * cw + 0.15, "최대 풀링 2×2", fontsize=8.5, ha="center", color=g.BLUE)
        hi = {(r, c) for r in range(2) for c in range(2) if out[r, c]}
        _grid(g, ax, 3.15, top - cw, out.tolist(), "faint", cw=cw, ch=cw, hi=hi, hi_fill="green", bold=hi)
        ax.plot([3.15 + cw] * 2, [top - cw, top - 3 * cw], color=g.INK, lw=1.2)
        note = {0: "기준", 1: "같은 창 안의 이동 → 출력 그대로", 2: "창 경계를 넘은 1픽셀 이동 → 9가 옆 칸으로"}[col]
        ax.text(4.2, top - 2 * cw, note, fontsize=9.5, va="center",
                color=g.RED if col == 2 else g.INK)
    ax.text(0.2, -0.1, "굵은 선: 2×2 풀링 창 경계. 작은 이동이 출력을 크게 바꾸는 경우가 있다.", fontsize=9.5, color=g.MUTED)
    ax.set_ylim(-0.3, 6.6)
    g.save(fig, "ch12_풀링_이동")
    return outs


def shape_trace(g):
    """원고 12-4절 shape 추적 표: 층마다 (C, H, W)를 상자로(두께 = 채널 수, 앞면 = 높이·너비)."""
    from matplotlib.patches import Polygon
    stages = [("입력", 1, 28), ("Conv2d(1, 8, 3, p=1)\n+ ReLU", 8, 28), ("MaxPool2d(2)", 8, 14),
              ("Conv2d(8, 16, 3, p=1)\n+ ReLU", 16, 14), ("MaxPool2d(2)", 16, 7)]
    fig, ax = g.canvas(13, 4.3)
    unit, dunit, base = 0.075, 0.045, 1.25
    x = 0.3
    fills = ["faint", "blue", "blue", "green", "green"]
    for (name, c, hw), fk in zip(stages, fills):
        s, d = hw * unit, c * dunit
        ox, oy = d * 0.6, d * 0.45                             # 두께를 비스듬히
        fc = g.FILL[fk]
        ax.add_patch(Polygon([(x, base + s), (x + ox, base + s + oy), (x + s + ox, base + s + oy), (x + s, base + s)],
                             closed=True, fc=fc, ec=g.INK, lw=1.0))
        ax.add_patch(Polygon([(x + s, base), (x + s + ox, base + oy), (x + s + ox, base + s + oy), (x + s, base + s)],
                             closed=True, fc=fc, ec=g.INK, lw=1.0))
        ax.add_patch(g.plt.Rectangle((x, base), s, s, fc=fc, ec=g.INK, lw=1.2))
        cx = x + (s + ox) / 2
        ax.text(cx, base - 0.3, f"({c}, {hw}, {hw})", ha="center", fontsize=10, fontweight="bold", color=g.INK)
        ax.text(cx, base - 0.62, name, ha="center", va="top", fontsize=8.5, color=g.INK)
        nx = x + s + ox + 0.45
        g.arrow(ax, (x + s + ox + 0.08, base + s / 2), (nx - 0.08, base + s / 2), color=g.MUTED)
        x = nx
    # Flatten: 길이 784 막대, Linear: 길이 10 막대
    bar_h = 784 * 0.0032
    ax.add_patch(g.plt.Rectangle((x, base), 0.22, bar_h, fc=g.FILL["yellow"], ec=g.INK, lw=1.2))
    ax.text(x + 0.11, base - 0.3, "(784,)", ha="center", fontsize=10, fontweight="bold", color=g.INK)
    ax.text(x + 0.11, base - 0.62, "Flatten\n16×7×7 = 784", ha="center", va="top", fontsize=8.5, color=g.INK)
    g.arrow(ax, (x + 0.3, base + 0.4), (x + 1.05, base + 0.4), color=g.MUTED)
    x += 1.2
    ax.add_patch(g.plt.Rectangle((x, base), 0.22, 10 * 0.0032 * 3, fc=g.FILL["red"], ec=g.INK, lw=1.2))
    ax.text(x + 0.11, base - 0.3, "(10,)", ha="center", fontsize=10, fontweight="bold", color=g.INK)
    ax.text(x + 0.11, base - 0.62, "Linear(784, 10)\n범주 10개 점수", ha="center", va="top", fontsize=8.5, color=g.INK)
    ax.text(0.3, 4.05, "배치 축 B는 모든 층에서 그대로라 생략했다: (B, C, H, W)의 C·H·W만 그림",
            fontsize=9.5, color=g.MUTED)
    ax.text(0.3, 3.7, "상자 두께 = 채널 수, 앞면 = 높이×너비. 막대 길이 = 값 개수(Linear 막대는 3배로 늘려 그림)",
            fontsize=9.5, color=g.MUTED)
    ax.set_xlim(0, max(13, x + 1.0))
    g.save(fig, "ch12_shape추적")


def _fashion(g):
    """원고 12-6절과 같은 데이터·분할·표준화. (train_full, X_tr, y_tr, X_va, y_va, MEAN, STD)."""
    import os
    from pathlib import Path
    import numpy as np
    from sklearn.model_selection import train_test_split
    from torchvision.datasets import FashionMNIST
    data = os.environ.get("EDU_DATA_DIR") or str(Path.home() / ".cache" / "edu-app" / "data")
    train_full = FashionMNIST(data, train=True, download=False)
    labels = train_full.targets.numpy()
    idx_10k, _ = train_test_split(np.arange(len(labels)), train_size=10_000, stratify=labels, random_state=0)
    idx_tr, idx_va = train_test_split(idx_10k, test_size=2_000, stratify=labels[idx_10k], random_state=0)
    X_tr, y_tr = train_full.data[idx_tr], train_full.targets[idx_tr]
    X_va, y_va = train_full.data[idx_va], train_full.targets[idx_va]
    x01 = X_tr.float() / 255
    return train_full, X_tr, y_tr, X_va, y_va, x01.mean().item(), x01.std().item()


def _train_cnn(g):
    """원고 12-6절 fit(make_cnn, ds_tr, seed=0)과 같은 학습(배치 64, Adam 0.001, 최대 15에폭, 인내 3)."""
    import copy
    import math
    import torch
    from torch import nn
    from torch.utils.data import Dataset, DataLoader
    from torchvision.transforms import v2
    _, X_tr, y_tr, X_va, y_va, MEAN, STD = _fashion(g)
    eval_tf = v2.Compose([v2.ToImage(), v2.ToDtype(torch.float32, scale=True), v2.Normalize([MEAN], [STD])])

    class ImageDataset(Dataset):
        def __init__(self, images, labels, transform):
            self.images, self.labels, self.transform = images, labels, transform

        def __len__(self):
            return len(self.images)

        def __getitem__(self, i):
            return self.transform(self.images[i].reshape(1, 28, 28)), int(self.labels[i])

    ds_tr, ds_va = ImageDataset(X_tr, y_tr, eval_tf), ImageDataset(X_va, y_va, eval_tf)
    va_loader = DataLoader(ds_va, batch_size=256)
    loss_fn = nn.CrossEntropyLoss()

    def evaluate(model):
        model.eval()
        total, correct, n = 0.0, 0, 0
        with torch.no_grad():
            for xb, yb in va_loader:
                z = model(xb)
                total += loss_fn(z, yb).item() * len(xb)
                correct += (z.argmax(dim=1) == yb).sum().item()
                n += len(xb)
        return total / n, correct / n

    torch.manual_seed(0)
    model = nn.Sequential(nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                          nn.Conv2d(8, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                          nn.Flatten(), nn.Linear(784, 10))
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
    loader = DataLoader(ds_tr, batch_size=64, shuffle=True, num_workers=0, generator=torch.Generator().manual_seed(0))
    best, wait, history = {"loss": math.inf}, 0, []
    for epoch in range(1, 16):
        model.train()
        for xb, yb in loader:
            optimizer.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            optimizer.step()
        va_loss, va_acc = evaluate(model)
        history.append((va_loss, va_acc))
        if va_loss < best["loss"]:
            best, wait = {"loss": va_loss, "epoch": epoch, "state": copy.deepcopy(model.state_dict())}, 0
        else:
            wait += 1
            if wait >= 3:
                break
    model.load_state_dict(best["state"])
    return model, ds_va, y_va, best["epoch"], history


def feature_maps(g):
    """원고 12-4절: 12-6절에서 학습한 CNN(시드 0)에 검증 이미지 한 장(검증 0번)을 넣은 첫 층 특성 맵.

    커널은 사람이 정한 것이 아니라 학습한 값이다. 학습은 테마마다 다시 하지 않도록 한 번만 하고 함수 속성에 둔다.
    """
    import numpy as np
    import torch
    if not hasattr(feature_maps, "cache"):
        feature_maps.cache = _train_cnn(g)
    model, ds_va, y_va, best_epoch, history = feature_maps.cache
    x, label = ds_va[0]
    with torch.no_grad():
        relu = model[0:2](x[None])[0].numpy()                  # (8, 28, 28)
        pooled = model[0:3](x[None])[0].numpy()                # (8, 14, 14)
    fig = g.plt.figure(figsize=(12, 3.5), dpi=200)
    gs = fig.add_gridspec(2, 11, width_ratios=[2.2, 0.35, 1, 1, 1, 1, 0.35, 1, 1, 1, 1], wspace=0.12, hspace=0.3, top=0.86, bottom=0.08)
    ax = fig.add_subplot(gs[:, 0])
    ax.imshow(x[0].numpy(), cmap="gray")
    ax.set_title(f"입력 28×28\n(검증 이미지, 정답 {KO[label]})", fontsize=10)
    ax.axis("off")
    for k in range(8):
        a = fig.add_subplot(gs[k // 4, 2 + k % 4])
        a.imshow(relu[k], cmap="gray", vmin=0)
        a.set_title(f"맵 {k}", fontsize=8.5)
        a.axis("off")
        b = fig.add_subplot(gs[k // 4, 7 + k % 4])
        b.imshow(pooled[k], cmap="gray", vmin=0)
        b.set_title(f"맵 {k}", fontsize=8.5)
        b.axis("off")
    fig.text(0.42, 0.95, "Conv2d(1, 8, 3) + ReLU 뒤: 8장 × 28×28", ha="center", fontsize=10.5, fontweight="bold",
             color=g.INK)
    fig.text(0.77, 0.95, "MaxPool2d(2) 뒤: 8장 × 14×14", ha="center", fontsize=10.5, fontweight="bold", color=g.INK)
    fig.text(0.13, -0.02, "학습한 커널 8개(12-6절 CNN, 시드 0). 밝을수록 큰 값(맵마다 0~최댓값으로 맞춤). "
                         "한 모델·한 이미지의 예일 뿐이다.", fontsize=9, color=g.MUTED)
    g.save(fig, "ch12_특성맵")
    return best_epoch, history[best_epoch - 1], label


def learning_curves(g):
    """원고 12-7절 MLP·CNN 학습 곡선(시드 0).

    값: content/ai/ch12_CNN과_이미지.md의 sample 출력(작성 PC, 2026-11-17) 중 "훈련 손실"·"검증 손실" 목록
    (소수 둘째 자리로 반올림된 값). MLP는 가장 좋은 에폭 8, 11에폭에서 조기 종료. CNN은 15에폭.
    """
    curves = {
        "MLP": ([0.7, 0.48, 0.43, 0.39, 0.35, 0.33, 0.3, 0.28, 0.27, 0.25, 0.24],
                [0.54, 0.51, 0.46, 0.46, 0.45, 0.45, 0.44, 0.43, 0.46, 0.45, 0.44]),
        "CNN": ([0.98, 0.55, 0.48, 0.45, 0.41, 0.4, 0.37, 0.35, 0.34, 0.33, 0.32, 0.3, 0.3, 0.28, 0.27],
                [0.64, 0.55, 0.5, 0.46, 0.44, 0.43, 0.42, 0.41, 0.42, 0.41, 0.4, 0.39, 0.4, 0.39, 0.39]),
    }
    fig, ax = g.plt.subplots(figsize=(8.5, 4.2), dpi=200)
    for name, color in [("MLP", g.BLUE), ("CNN", g.RED)]:
        tr, va = curves[name]
        ep = list(range(1, len(tr) + 1))
        ax.plot(ep, tr, color=color, lw=1.8, ls="--", marker="o", ms=3, label=f"{name} 훈련")
        ax.plot(ep, va, color=color, lw=2.2, marker="o", ms=3.5, label=f"{name} 검증")
    ax.annotate("MLP 검증 최저: 에폭 8 (0.43)", (8, 0.43), (8.6, 0.6), fontsize=9, color=g.BLUE,
                arrowprops=dict(arrowstyle="->", color=g.BLUE))
    ax.annotate("MLP 조기 종료: 11에폭", (11, 0.24), (11.3, 0.15), fontsize=9, color=g.BLUE,
                arrowprops=dict(arrowstyle="->", color=g.BLUE))
    ax.annotate("CNN 15에폭: 훈련 0.27, 검증 0.39", (15, 0.39), (10.6, 0.78), fontsize=9, color=g.RED,
                arrowprops=dict(arrowstyle="->", color=g.RED))
    ax.set_xlabel("에폭"); ax.set_ylabel("교차 엔트로피 손실")
    ax.set_xticks(range(1, 16)); ax.set_xlim(0.5, 15.5); ax.set_ylim(0.1, 1.05)
    ax.grid(True, lw=0.6)
    ax.legend(fontsize=8.5, ncol=2, loc="upper center")
    ax.set_title("MLP와 CNN의 학습 곡선 (시드 0, 점선 훈련·실선 검증, 작성 PC 실측)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch12_학습곡선비교")


def shift_sensitivity(g):
    """원고 12-8절: 이동 픽셀 수별 검증 정확도(시드 0, 같은 픽셀 수의 위·아래·왼·오른 네 방향 평균).

    값: content/ai/ch12_CNN과_이미지.md의 sample 출력(작성 PC, 2026-11-17) 중 시드 0의 조건별 정확도 표
    (원본, 위 1, 위 2, 아래 1, 아래 2, 왼 1, 왼 2, 오른 1, 오른 2).
    """
    import numpy as np
    rows = {"MLP": [0.860, 0.768, 0.669, 0.801, 0.726, 0.793, 0.597, 0.772, 0.532],
            "CNN": [0.871, 0.843, 0.776, 0.842, 0.774, 0.831, 0.730, 0.839, 0.710],
            "CNN+증강": [0.841, 0.835, 0.815, 0.835, 0.824, 0.842, 0.829, 0.834, 0.820]}
    fig, ax = g.plt.subplots(figsize=(7, 4.2), dpi=200)
    means = {}
    for (name, acc), color, mk in zip(rows.items(), [g.BLUE, g.RED, g.GREEN], ["o", "s", "^"]):
        a = np.array(acc)
        y = [a[0], a[[1, 3, 5, 7]].mean(), a[[2, 4, 6, 8]].mean()]
        means[name] = [round(float(v), 3) for v in y]
        ax.plot([0, 1, 2], y, color=color, lw=2.2, marker=mk, ms=7,
                label=f"{name}: " + " → ".join(f"{v:.2f}" for v in y))
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["0 (원본)", "1픽셀", "2픽셀"])
    ax.set_xlim(-0.2, 2.2); ax.set_ylim(0.55, 0.92)
    ax.set_xlabel("이동 픽셀 수 (위·아래·왼·오른 네 방향 평균)"); ax.set_ylabel("검증 정확도")
    ax.grid(True, lw=0.6)
    ax.legend(fontsize=9, loc="lower left")
    ax.set_title("이동에 얼마나 버티나 (검증 2,000장, 시드 0, 작성 PC 실측)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch12_이동민감도")
    return means


def augmentation_views(g):
    """원고 12-8절: 훈련 0번 이미지(티셔츠/상의)를 train_tf_aug에 여러 번 통과시킨 결과(torch.manual_seed(0))."""
    import torch
    from torchvision.transforms import v2
    _, X_tr, y_tr, _, _, MEAN, STD = _fashion(g)
    tf = v2.Compose([v2.ToImage(), v2.RandomCrop(28, padding=2), v2.RandomHorizontalFlip(p=0.5),
                     v2.ToDtype(torch.float32, scale=True), v2.Normalize([MEAN], [STD])])
    eval_tf = v2.Compose([v2.ToImage(), v2.ToDtype(torch.float32, scale=True), v2.Normalize([MEAN], [STD])])
    img, label = X_tr[0].reshape(1, 28, 28), int(y_tr[0])
    base = eval_tf(img)[0]
    torch.manual_seed(0)
    views = [tf(img)[0] for _ in range(8)]

    def how(v):
        """증강본이 원본을 어떻게 옮기고 뒤집었는지 찾는다(이동 −2~2, 반전 여부를 모두 대어 본다)."""
        padded = torch.nn.functional.pad(base, (2, 2, 2, 2), value=(0 - MEAN) / STD)
        for flip in (False, True):
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    cand = padded[2 - dy:30 - dy, 2 - dx:30 - dx]
                    if flip:
                        cand = cand.flip(-1)
                    if torch.allclose(cand, v):
                        return dy, dx, flip
        return None

    lo, hi = (0 - MEAN) / STD, (1 - MEAN) / STD
    fig, axes = g.plt.subplots(1, 9, figsize=(13, 2.6), dpi=200, gridspec_kw={"width_ratios": [1.15] + [1] * 8})
    axes[0].imshow(base.numpy(), cmap="gray", vmin=lo, vmax=hi)
    axes[0].set_title("원본", fontsize=10, fontweight="bold")
    axes[0].set_xlabel(f"라벨 {label} {KO[label]}", fontsize=8.5)
    found = []
    for a, v in zip(axes[1:], views):
        a.imshow(v.numpy(), cmap="gray", vmin=lo, vmax=hi)
        h = how(v)
        found.append(h)
        dy, dx, flip = h
        a.set_title(f"↓{dy:+d} →{dx:+d}" + (" 반전" if flip else ""), fontsize=8.5)
        a.set_xlabel(f"라벨 {label} {KO[label]}", fontsize=8.5)
    for a in axes:
        a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_color(g.MUTED)
    axes[0].spines[:].set_color(g.BLUE)
    for sp in axes[0].spines.values():
        sp.set_linewidth(2)
    fig.suptitle("증강 8번: 위 숫자는 아래(↓)·오른쪽(→) 이동 픽셀 수와 좌우 반전. 빈 가장자리는 배경과 같은 값(검정)",
                 fontsize=9.5, color=g.INK, y=1.02)
    g.save(fig, "ch12_증강_전후")
    return found


def confusion(g):
    """원고 12-9절 10×10 혼동행렬(최종 모델 CNN 시드 0, 검증 2,000장, 행 정답·열 예측).

    값: content/ai/ch12_CNN과_이미지.md의 sample 출력(작성 PC, 2026-11-17)의 confusion_matrix 그대로.
    """
    import numpy as np
    cm = np.array([[160, 0, 2, 19, 0, 0, 16, 0, 3, 0],
                   [0, 192, 1, 3, 3, 0, 1, 0, 0, 0],
                   [7, 0, 155, 3, 22, 0, 12, 0, 1, 0],
                   [7, 2, 1, 182, 3, 0, 5, 0, 0, 0],
                   [0, 0, 13, 7, 166, 0, 14, 0, 0, 0],
                   [0, 0, 0, 1, 0, 191, 0, 6, 0, 2],
                   [28, 0, 13, 8, 25, 0, 124, 0, 2, 0],
                   [0, 0, 0, 0, 0, 5, 0, 190, 0, 5],
                   [0, 1, 0, 2, 3, 4, 1, 2, 187, 0],
                   [0, 0, 0, 0, 0, 1, 0, 5, 0, 194]])
    assert (cm.sum(axis=1) == 200).all()
    off = cm + cm.T
    np.fill_diagonal(off, 0)
    i, j = np.unravel_index(off.argmax(), off.shape)
    fig, ax = g.plt.subplots(figsize=(7.6, 6.6), dpi=200)
    ax.imshow(np.log1p(cm), cmap="Blues", vmin=0, vmax=np.log1p(200))
    for r in range(10):
        for c in range(10):
            v = cm[r, c]
            dark_cell = np.log1p(v) > 0.6 * np.log1p(200)
            ax.text(c, r, str(v), ha="center", va="center", fontsize=8.5,
                    color="white" if dark_cell else g.THEMES["light"]["INK"],
                    fontweight="bold" if r != c and v >= 16 else "normal")
    for r, c in [(i, j), (j, i)]:
        ax.add_patch(g.plt.Rectangle((c - 0.5, r - 0.5), 1, 1, fill=False, ec=g.RED, lw=2.6))
    names = [f"{k} {KO[k]}" for k in range(10)]
    ax.set_xticks(range(10)); ax.set_xticklabels(names, rotation=45, ha="right", fontsize=8.5)
    ax.set_yticks(range(10)); ax.set_yticklabels(names, fontsize=8.5)
    ax.set_xlabel("예측 범주"); ax.set_ylabel("정답 범주")
    ax.set_title(f"검증 혼동행렬 (범주마다 200장, CNN 시드 0, 작성 PC 실측)\n"
                 f"빨간 테두리: 가장 헷갈리는 쌍 {KO[i]}·{KO[j]} ({cm[i, j]} + {cm[j, i]}장)", fontsize=10)
    fig.tight_layout()
    g.save(fig, "ch12_혼동행렬")
    return (int(i), int(j)), int(np.diag(cm).min()), int(np.diag(cm).max())


FIGURES = {
    "ch12_합성곱_한칸": conv_one_cell,
    "ch12_두채널_합산": two_channel_sum,
    "ch12_출력크기": output_size,
    "ch12_풀링_이동": pooling_shift,
    "ch12_특성맵": feature_maps,
    "ch12_shape추적": shape_trace,
    "ch12_학습곡선비교": learning_curves,
    "ch12_이동민감도": shift_sensitivity,
    "ch12_증강_전후": augmentation_views,
    "ch12_혼동행렬": confusion,
}
