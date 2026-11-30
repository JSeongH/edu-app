"""Relative error of rank-r SVD approximation for several Qwen weights (HF_HUB_OFFLINE=1 python probe_svd.py)."""
import torch
from transformers import AutoModelForCausalLM

model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-0.5B-Instruct", dtype=torch.float32)
for li in (0, 12, 23):
    layer = model.model.layers[li]
    for name, W in (("q_proj", layer.self_attn.q_proj.weight), ("v_proj", layer.self_attn.v_proj.weight),
                    ("up_proj", layer.mlp.up_proj.weight)):
        W = W.detach()
        U, S, Vh = torch.linalg.svd(W, full_matrices=False)
        maxr = min(W.shape)
        out = []
        for r in (8, 16, 32, 64, 128, 256):
            if r > maxr:
                continue
            Wr = (U[:, :r] * S[:r]) @ Vh[:r]
            out.append(f"r={r}:{((W - Wr).norm() / W.norm()).item():.3f}")
        print(f"layer {li:2d} {name:8s} shape {tuple(W.shape)} maxrank {maxr}  " + "  ".join(out), flush=True)
