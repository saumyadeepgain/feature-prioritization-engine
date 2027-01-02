"""Frozen WavLM, using the first active four seconds of the common passage."""

import time
from pathlib import Path

import numpy as np
import torch
from transformers import WavLMModel


def encoder():
    torch.set_num_threads(1)
    m = WavLMModel.from_pretrained("wavlm", local_files_only=True).eval()
    m.encoder.layers = m.encoder.layers[:9]
    return m


@torch.inference_mode()
def encode(m, w):
    x = m(torch.tensor(w), output_hidden_states=True).hidden_states
    return torch.stack(
        [torch.cat((x[i].mean(1), x[i].std(1)), 1) for i in (3, 6, 9)], 1
    ).numpy()


if __name__ == "__main__":
    m = encoder()
    print("ready", flush=True)
    w = np.load("waves.npy", mmap_mode="r")
    # Deterministic, resumable batches with identical weights for all groups.
    paths = []
    for start in range(0, len(w), 8):
        f = Path("chunks") / f"part-{start}.npy"
        f.parent.mkdir(exist_ok=True)
        if not f.exists():
            x = encode(m, w[start : start + 8])
            np.save(f, x)
        paths.append(f)
        print(start, time.monotonic(), flush=True)
    np.save("wav.npy", np.concatenate([np.load(f) for f in paths]))
