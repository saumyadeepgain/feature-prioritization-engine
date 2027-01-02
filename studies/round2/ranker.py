"""Fit and calibrate on SQuAD training articles only. Exports a browser-sized network."""

import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

torch.manual_seed(198)
torch.set_num_threads(1)
d = json.loads(Path("shape.json").read_text())
width = d["width"]
a = torch.from_numpy(np.fromfile("train-v2.bin", "<f4").reshape(d["seen"], -1))
art, negative, n, idx = a[:, :4].T.long()
mask = torch.arange(12)[None, :] >= n[:, None]
target = idx.masked_fill(idx < 0, 12)
x = a[:, 4:].reshape(-1, 12, width)
train = torch.where((art % 10 != 0) & ((idx >= 0) | (negative == 1)))[0]
val = torch.where((art % 10 == 0) & ((idx >= 0) | (negative == 1)))[0]
net = nn.Sequential(
    nn.Linear(width, 48), nn.ReLU(), nn.Linear(48, 20), nn.ReLU(), nn.Linear(20, 1)
)
opt = torch.optim.AdamW(net.parameters(), lr=0.006)
loss = nn.CrossEntropyLoss()


def logits(b):
    z = net(x[b]).squeeze(-1).masked_fill(mask[b], -1e4)
    return nn.functional.pad(z, (0, 1))


best = 1e9
for epoch in range(9):
    for b in train[torch.randperm(len(train))].split(768):
        out = logits(b)
        err = loss(out, target[b])
        opt.zero_grad()
        err.backward()
        opt.step()
    with torch.inference_mode():
        v = torch.cat([logits(b) for b in val.split(512)])
        ce = float(loss(v, target[val]))
        print(epoch, ce, flush=True)
        if ce < best:
            best = ce
            layers = [
                {"weight": l.weight.tolist(), "bias": l.bias.tolist()}
                for l in net
                if isinstance(l, nn.Linear)
            ]
            z = v[:, :12]
            score, winner = z.max(1)
            v[torch.arange(len(v)), winner] = -1e4
            gap = score - v.logsumexp(1)
            neg = negative[val].bool()
            hit = winner == idx[val]
            grid = torch.linspace(-5, 4, 181)
            objective = torch.stack(
                [
                    ((gap >= t) & hit & (~neg)).float().sum() / (~neg).sum()
                    + ((gap < t) & neg).float().sum() / neg.sum()
                    for t in grid
                ]
            )
            thresholds = {
                "balanced": float(grid[objective.argmax()]),
                "strict": float(torch.quantile(gap[neg], 0.90)),
                "recall": float(torch.quantile(gap[~neg], 0.035)),
            }
            model = {
                "layers": layers,
                "thresholds": thresholds,
                "train": len(train),
                "val": len(val),
                "epoch": epoch + 1,
            }
            Path(sys.argv[1]).write_text(
                "const evidenceNet=" + json.dumps(model, separators=(",", ":")) + ";\n"
            )
print(model["thresholds"])
