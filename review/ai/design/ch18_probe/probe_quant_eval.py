"""Evaluate the real row-wise int8 model on the ch18 format eval sets (HF_HUB_OFFLINE=1 python probe_quant_eval.py out.jsonl)."""
import sys, torch
sys.argv = [sys.argv[0], sys.argv[1]]
import probe_lora as P


class QLinear(torch.nn.Module):
    def __init__(self, lin):
        super().__init__()
        W = lin.weight.data
        s = W.abs().amax(dim=1, keepdim=True) / 127
        self.register_buffer("q", (W / s).round().clamp(-127, 127).to(torch.int8))
        self.register_buffer("s", s)
        self.bias = lin.bias

    def forward(self, x):
        return torch.nn.functional.linear(x, self.q.float() * self.s, self.bias)


m = P.load().eval()
for layer in m.model.layers:
    for parent in (layer.self_attn, layer.mlp):
        for n, c in list(parent.named_children()):
            if isinstance(c, torch.nn.Linear):
                setattr(parent, n, QLinear(c))
open(P.OUT, "w").close()
P.evaluate(m, P.SYSTEM, "int8 row-scale (24 layers) SYSTEM")
