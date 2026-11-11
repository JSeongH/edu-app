"""ch04 인터랙티브 그림(lr-steps)의 데이터와 기준값.  python -I -X utf8 figures/ai/lr_steps_ref.py

원고 4-3절과 같은 공부 시간 데이터, b를 51.185로 고정한 손실 위의 경사하강 걸음.
웹 컴포넌트는 이 JSON의 hours·score로 직접 계산하고, Vitest가 ref의 걸음과 대조한다(허용오차 1e-6).
"""
import json
from pathlib import Path

import numpy as np

rng = np.random.default_rng(0)
N = 30
hours = rng.uniform(0, 10, N).round(1)
score = (4 * hours + 50 + rng.normal(0, 4, N)).round(1)
b0 = 51.185


def loss(w):
    return float(np.mean((hours * w + b0 - score) ** 2))


def steps(lr, n):
    path = [0.0]
    for _ in range(n):
        w = path[-1]
        path.append(float(w - lr * np.mean(2 * hours * (hours * w + b0 - score))))
    return path


# 1차원 이차함수라 학습률이 1 / mean(h²)를 넘으면 발산하고, 같으면 두 점을 오가며 손실이 그대로다
diverge_at = float(1 / np.mean(hours ** 2))
ref = {str(lr): {"w": steps(lr, 12), "loss": [loss(w) for w in steps(lr, 12)]} for lr in (0.005, 0.02, 0.027)}
out = Path(__file__).resolve().parents[2] / "site" / "src" / "data" / "interactive" / "lr-steps.json"
out.write_text(json.dumps({"hours": hours.tolist(), "score": score.tolist(), "b0": b0,
                           "divergeAt": diverge_at, "ref": ref}, ensure_ascii=False, indent=1), encoding="utf-8")
print(out.name, "발산 경계", round(diverge_at, 5), "최소 w", round(float(np.sum(hours * (score - b0)) / np.sum(hours ** 2)), 4))
