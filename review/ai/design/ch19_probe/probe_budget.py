"""ch19 design probe: Fashion-MNIST budget task.

Measures, for each candidate method and label budget (n per class):
validation accuracy (seeds), parameter count, fp32 bytes, serialized size,
single-image CPU latency (1 thread, median), train time.
Run: PYTHONUTF8=1 <venv python> -I review/ai/design/ch19_probe/probe_budget.py
"""
import io
import json
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torchvision.datasets import FashionMNIST
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import recall_score

torch.set_num_threads(4)
DATA = os.environ.get("EDU_DATA_DIR", str(Path.home() / ".cache" / "edu-app" / "data"))
tr = FashionMNIST(DATA, train=True, download=False)
X01 = tr.data.float() / 255
Y = tr.targets
labels = Y.numpy()

# fixed validation 2,000 (stratified) from the official train set; pool = rest
idx_all = np.arange(len(labels))
idx_pool, idx_va = train_test_split(idx_all, test_size=2_000, stratify=labels, random_state=0)
MEAN, STD = X01[idx_pool].mean().item(), X01[idx_pool].std().item()
XS = ((X01 - MEAN) / STD).unsqueeze(1)


def sample(n, seed):
    rng = np.random.default_rng(seed)
    out = []
    for k in range(10):
        p = idx_pool[labels[idx_pool] == k]
        out.append(rng.permutation(p)[:n])
    return np.concatenate(out)


def make_cnn():
    return nn.Sequential(
        nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Conv2d(8, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Flatten(), nn.Linear(784, 10))


def make_mlp():
    return nn.Sequential(nn.Flatten(), nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))


loss_fn = nn.CrossEntropyLoss()


def train_torch(model, X, y, epochs, seed, lr=1e-3, val=None, patience=5):
    """Adam, batch 64, early stopping on val loss (patience), returns best state."""
    gen = torch.Generator().manual_seed(seed)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    best, best_loss, bad = None, float("inf"), 0
    for ep in range(epochs):
        model.train()
        perm = torch.randperm(len(X), generator=gen)
        for i in range(0, len(X), 64):
            b = perm[i:i + 64]
            opt.zero_grad()
            loss_fn(model(X[b]), y[b]).backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            vl = loss_fn(model(val[0]), val[1]).item()
        if vl < best_loss - 1e-4:
            best_loss, bad = vl, 0
            best = {k: v.clone() for k, v in model.state_dict().items()}
            best_ep = ep + 1
        else:
            bad += 1
            if bad >= patience:
                break
    model.load_state_dict(best)
    return model, best_ep


def torch_size(model):
    buf = io.BytesIO()
    torch.save(model.state_dict(), buf)
    return buf.getbuffer().nbytes


def latency_torch(model, x1, reps=300):
    torch.set_num_threads(1)
    model.eval()
    with torch.no_grad():
        for _ in range(20):
            model(x1)
        ts = []
        for _ in range(reps):
            t = time.perf_counter()
            model(x1)
            ts.append(time.perf_counter() - t)
    torch.set_num_threads(4)
    return float(np.median(ts) * 1e3)


def latency_sk(clf, x1, reps=300):
    for _ in range(20):
        clf.predict(x1)
    ts = []
    for _ in range(reps):
        t = time.perf_counter()
        clf.predict(x1)
        ts.append(time.perf_counter() - t)
    return float(np.median(ts) * 1e3)


Xva_t, yva_t = XS[idx_va], Y[idx_va]
Xva_np = Xva_t.reshape(len(idx_va), -1).numpy()
yva_np = yva_t.numpy()
SHIRT = 6
rows = []


def record(name, n, seed, acc, shirt_rec, params, nbytes, ser, lat, ttrain, extra=None):
    r = dict(method=name, n=n, seed=seed, val_acc=round(acc, 4), shirt_recall=round(shirt_rec, 4),
             params=params, fp32_bytes=nbytes, serialized=ser, latency_ms=round(lat, 3),
             train_s=round(ttrain, 1))
    if extra:
        r.update(extra)
    rows.append(r)
    print(json.dumps(r, ensure_ascii=False), flush=True)


for n in [100, 1000]:
    # majority baseline
    record("majority", n, 0, float(np.mean(yva_np == 0)), 0.0, 0, 0, 0, 0.0, 0.0)
    for seed in [0, 1, 2]:
        idx = sample(n, seed)
        Xtr_t, ytr_t = XS[idx], Y[idx]
        Xtr_np = Xtr_t.reshape(len(idx), -1).numpy()
        ytr_np = ytr_t.numpy()
        x1_np = Xva_np[:1]
        x1_t = Xva_t[:1]

        t = time.perf_counter()
        lr_ = LogisticRegression(C=0.1, max_iter=2000).fit(Xtr_np, ytr_np)
        tt = time.perf_counter() - t
        p = lr_.predict(Xva_np)
        npar = lr_.coef_.size + lr_.intercept_.size
        record("logistic", n, seed, float((p == yva_np).mean()), recall_score(yva_np, p, labels=[SHIRT], average="macro"),
               npar, npar * 4, len(pickle.dumps(lr_)), latency_sk(lr_, x1_np), tt)

        t = time.perf_counter()
        hgb = HistGradientBoostingClassifier(random_state=seed, early_stopping=True).fit(Xtr_np, ytr_np)
        tt = time.perf_counter() - t
        p = hgb.predict(Xva_np)
        record("hgb", n, seed, float((p == yva_np).mean()), recall_score(yva_np, p, labels=[SHIRT], average="macro"),
               0, 0, len(pickle.dumps(hgb)), latency_sk(hgb, x1_np), tt, {"n_iter": int(hgb.n_iter_)})

        for name, maker in [("mlp", make_mlp), ("cnn", make_cnn)]:
            torch.manual_seed(1000 + seed)
            m = maker()
            t = time.perf_counter()
            m, bep = train_torch(m, Xtr_t, ytr_t, epochs=100, seed=1000 + seed, val=(Xva_t, yva_t))
            tt = time.perf_counter() - t
            m.eval()
            with torch.no_grad():
                p = m(Xva_t).argmax(1).numpy()
            npar = sum(q.numel() for q in m.parameters())
            record(name, n, seed, float((p == yva_np).mean()), recall_score(yva_np, p, labels=[SHIRT], average="macro"),
                   npar, npar * 4, torch_size(m), latency_torch(m, x1_t), tt, {"best_epoch": bep})

out = Path(__file__).with_name("probe_budget_result.json")
out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print("saved", out)
