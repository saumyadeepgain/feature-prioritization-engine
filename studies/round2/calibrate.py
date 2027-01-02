"""Add an operating point with a 56% support floor on the training calibration articles.
No official development queries are read here. This follow-up policy was proposed after the first evaluation.
"""

import json
import sys
from pathlib import Path

import numpy as np
import torch

torch.set_num_threads(1)
f = Path(sys.argv[1])
m = json.loads(f.read_text().split("=", 1)[1].strip()[:-1])
s = json.loads(Path("shape.json").read_text())
a = np.memmap("train-v2.bin", mode="r", dtype="<f4").reshape(s["seen"], -1)
v = torch.tensor(a[(a[:, 0] % 10 == 0) & (a[:, 1] == 0)])
x = v[:, 4:].reshape(-1, 12, s["width"])
for i, l in enumerate(m["layers"]):
    x = torch.nn.functional.linear(
        x, torch.tensor(l["weight"]), torch.tensor(l["bias"])
    )
    if i < 2:
        x = x.relu()
z = x.squeeze(-1).masked_fill(torch.arange(12)[None, :] >= v[:, 2, None], -1e4)
best, idx = z.max(1)
z[torch.arange(len(z)), idx] = -1e4
gap = best - torch.nn.functional.pad(z, (0, 1)).logsumexp(1)
hits = gap[idx == v[:, 3]].sort(descending=True).values
k = int(np.ceil(len(v) * 0.56))
m["thresholds"]["coverage"] = float(hits[k - 1])
print(m["thresholds"], k, len(v))
f.write_text("const evidenceNet=" + json.dumps(m, separators=(",", ":")) + ";\n")
