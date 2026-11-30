"""ch19 design probe v2 (after design review PLAN-19-01/02/06/10/14).

Contract:
- Label budget n per class. Every method sees exactly these n*10 labels.
  Methods that early-stop (MLP, CNN, HGB) carve 20% of the budget (stratified)
  as their own early-stopping set; logistic trains on all n*10 (no early stop).
- Selection validation: 2,000 stratified images from the official train set,
  outside the label budget (card states "evaluation labels are separate").
  Used only for comparing/choosing. Official test is not used here.
- Seeds 0,1,2 (sample + init). Paired differences on the same validation set.
- Latency: 1 thread, warmup 20, 300 reps, median; single image and per-image
  in a batch of 256; logistic also via NumPy argmax(x@W.T+b).
- Peak memory: process peak working set (Windows) at the end.
Run: PYTHONUTF8=1 <venv python> -I review/ai/design/ch19_probe/probe_budget_v2.py
"""
import io
import json
import os
import pickle
import time
import warnings
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torchvision.datasets import FashionMNIST
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import recall_score

torch.set_num_threads(4)
DATA = os.environ.get("EDU_DATA_DIR", str(Path.home() / ".cache" / "edu-app" / "data"))
tr = FashionMNIST(DATA, train=True, download=False)
X01 = tr.data.float() / 255
Y = tr.targets
labels = Y.numpy()

idx_pool, idx_va = train_test_split(np.arange(len(labels)), test_size=2_000, stratify=labels, random_state=0)
MEAN, STD = X01[idx_pool].mean().item(), X01[idx_pool].std().item()
XS = ((X01 - MEAN) / STD).unsqueeze(1)
del X01

Xva_t, yva_t = XS[idx_va], Y[idx_va]
Xva_np = Xva_t.reshape(len(idx_va), -1).numpy()
yva_np = yva_t.numpy()
SHIRT = 6


def sample(n, seed):
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.permutation(idx_pool[labels[idx_pool] == k])[:n] for k in range(10)])


def make_cnn():
    return nn.Sequential(
        nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Conv2d(8, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Flatten(), nn.Linear(784, 10))


def make_mlp():
    return nn.Sequential(nn.Flatten(), nn.Linear(784, 128), nn.ReLU(), nn.Linear(128, 10))


loss_fn = nn.CrossEntropyLoss()


def train_torch(model, X, y, Xes, yes, seed, epochs=200, patience=5):
    gen = torch.Generator().manual_seed(seed)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    best, best_loss, bad, best_ep = None, float("inf"), 0, 0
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
            vl = loss_fn(model(Xes), yes).item()
        if vl < best_loss - 1e-4:
            best_loss, bad, best_ep = vl, 0, ep + 1
            best = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                break
    model.load_state_dict(best)
    return model, best_ep


def ser_torch(m):
    buf = io.BytesIO()
    torch.save(m.state_dict(), buf)
    return buf.getbuffer().nbytes


def timeit(fn, reps=300):
    for _ in range(20):
        fn()
    ts = []
    for _ in range(reps):
        t = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t)
    return float(np.median(ts) * 1e3)


def lat_torch(m):
    torch.set_num_threads(1)
    m.eval()
    x1, xb = Xva_t[:1], Xva_t[:256]
    with torch.no_grad():
        one = timeit(lambda: m(x1))
        per = timeit(lambda: m(xb), reps=50) / 256
    torch.set_num_threads(4)
    return one, per


def lat_sk(clf):
    x1, xb = Xva_np[:1], Xva_np[:256]
    return timeit(lambda: clf.predict(x1)), timeit(lambda: clf.predict(xb), reps=50) / 256


rows = []


def rec(name, n, seed, pred, extra):
    r = dict(method=name, n=n, seed=seed, val_acc=round(float((pred == yva_np).mean()), 4),
             shirt_recall=round(float(recall_score(yva_np, pred, labels=[SHIRT], average="macro")), 4))
    r.update(extra)
    rows.append(r)
    print(json.dumps(r, ensure_ascii=False), flush=True)


for n in [100, 1000]:
    for seed in [0, 1, 2]:
        idx = sample(n, seed)
        # 20% of the budget for early stopping (stratified, fixed per seed)
        idx_fit, idx_es = train_test_split(idx, test_size=0.2, stratify=labels[idx], random_state=seed)
        X_all = XS[idx].reshape(len(idx), -1).numpy()
        y_all = labels[idx]

        for it in [100, 300]:
            t = time.perf_counter()
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always", ConvergenceWarning)
                lr_ = LogisticRegression(C=0.1, max_iter=it).fit(X_all, y_all)
            tt = time.perf_counter() - t
            W, b = lr_.coef_.astype(np.float32), lr_.intercept_.astype(np.float32)
            x1 = Xva_np[:1]
            np_one = timeit(lambda: np.argmax(x1 @ W.T + b, axis=1))
            one, per = lat_sk(lr_)
            rec(f"logistic_it{it}", n, seed, lr_.predict(Xva_np),
                dict(params=int(W.size + b.size), serialized=len(pickle.dumps(lr_)), lat1_ms=round(one, 4),
                     lat_batch_ms=round(per, 5), lat1_numpy_ms=round(np_one, 4), train_s=round(tt, 1),
                     n_iter=int(lr_.n_iter_.max()), conv_warn=any(issubclass(x.category, ConvergenceWarning) for x in w)))

        # HGB: give it the same 20% early-stopping set by passing fit/es through validation_fraction
        t = time.perf_counter()
        hgb = HistGradientBoostingClassifier(random_state=seed, early_stopping=True, validation_fraction=0.2).fit(X_all, y_all)
        tt = time.perf_counter() - t
        one, per = lat_sk(hgb)
        nodes = sum(p.nodes.shape[0] for preds in hgb._predictors for p in preds)
        rec("hgb", n, seed, hgb.predict(Xva_np),
            dict(params=None, nodes=int(nodes), serialized=len(pickle.dumps(hgb)), lat1_ms=round(one, 4),
                 lat_batch_ms=round(per, 5), train_s=round(tt, 1), n_iter=int(hgb.n_iter_)))

        for name, maker in [("mlp", make_mlp), ("cnn", make_cnn)]:
            torch.manual_seed(1000 + seed)
            m = maker()
            t = time.perf_counter()
            m, bep = train_torch(m, XS[idx_fit], Y[idx_fit], XS[idx_es], Y[idx_es], seed=1000 + seed)
            tt = time.perf_counter() - t
            m.eval()
            with torch.no_grad():
                pred = m(Xva_t).argmax(1).numpy()
            one, per = lat_torch(m)
            rec(name, n, seed, pred,
                dict(params=sum(q.numel() for q in m.parameters()), serialized=ser_torch(m), lat1_ms=round(one, 4),
                     lat_batch_ms=round(per, 5), train_s=round(tt, 1), best_epoch=bep))

try:
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("a", ctypes.c_size_t), ("b", ctypes.c_size_t), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    peak = pmc.PeakWorkingSetSize / 1e9
except Exception as e:  # noqa: BLE001
    peak = None
import sklearn
meta = dict(peak_working_set_gb=peak, torch=torch.__version__, sklearn=sklearn.__version__, numpy=np.__version__)
print(json.dumps(meta))
out = Path(__file__).with_name("probe_budget_v2_result.json")
out.write_text(json.dumps({"meta": meta, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
print("saved", out)
