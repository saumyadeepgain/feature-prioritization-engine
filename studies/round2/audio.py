"""Deterministic front end for the expanded six-category archive study."""

import hashlib
import io
import random
import re
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf
from scipy.fft import dct, rfft
from scipy.signal import resample_poly

LABELS = ["english", "spanish", "arabic", "mandarin", "french", "korean"]


def assignment(paths):
    names = [
        s
        for p in paths
        for s in pq.ParquetFile(p)
        .read(columns=["audio.path"])["audio"]
        .combine_chunks()
        .field("path")
        .to_pylist()
    ]
    rng = random.Random(42)
    records = {}
    for label, lang in enumerate(LABELS):
        files = sorted(x for x in names if re.fullmatch(lang + r"\d+\.mp3", x))
        rng.shuffle(files)
        for pos, name in enumerate(files[:105]):
            records[name] = (label, pos)
    return records


def descriptor(x):
    # 25 ms frames, 12.5 ms steps, 40 perceptual bands, amplitude and cepstral dynamics.
    frames = np.lib.stride_tricks.sliding_window_view(x, 400)[::200]
    freq = np.arange(257) * 16000 / 512
    breaks = 700 * (np.geomspace(1, 1 + 7600 / 700, 42) - 1)[:, None]
    fbank = np.maximum(
        0,
        np.minimum(
            (freq - breaks[:-2]) / (breaks[1:-1] - breaks[:-2]),
            (breaks[2:] - freq) / (breaks[2:] - breaks[1:-1]),
        ),
    )
    spec = np.abs(rfft(np.diff(frames, axis=1) * np.hanning(399), n=512, axis=1)) ** 2
    mel = np.log(spec @ fbank.T + 1e-7)
    cep = dct(mel, norm="ortho")[:, :20]
    voiced = cep[:, 0] > np.percentile(cep[:, 0], 90) - 25
    if voiced.sum() < 100:
        raise ValueError("Insufficient speech")
    v = cep[voiced]
    z = (v - v.mean(0)) / (v.std(0) + 1e-6)
    corr = [(z[t:] * z[:-t]).mean(0) for t in (1, 2, 4, 8, 16, 32)]
    shapes = [
        np.std(v, 0),
        v.mean(0),
        np.percentile(z, [5, 25, 50, 75, 95], axis=0),
        np.corrcoef(z.T)[np.tril_indices(20, -1)],
    ]
    for frames in (v, np.diff(v, axis=0)):
        shapes.extend([np.std(frames, 0), np.mean(abs(frames), 0)])
    # Temporal summaries of the common reading passage after silence filtering.
    chunks = np.stack([a.mean(0) for a in np.array_split(z, 24)])
    parts = [a.flatten() for a in shapes + corr]
    return np.concatenate(parts + [chunks.flatten()]).astype("f")


def load(path):
    a, sr = sf.read(path, dtype="float32", always_2d=True)
    w = resample_poly(a.mean(1), 16000, sr)
    return w


def crop(w):
    b = np.lib.stride_tricks.sliding_window_view(w, 400)[::160]
    rms = b.std(1)
    i = np.flatnonzero(rms > np.percentile(rms, 90) * 0.12)
    if not len(i) or len(w) < 64000:
        raise ValueError("At least four seconds of speech required")
    start = min(len(w) - 64000, int(i[0]) * 160)
    y = w[start : start + 64000]
    return (y - y.mean()) / max(float(y.std()), 1e-6)


def build():
    paths = [Path(f"archive{i}.parquet") for i in range(3)]
    records = assignment(paths)
    seen = set()
    rows = []
    for p in paths:
        for b in pq.ParquetFile(p).iter_batches(
            16, columns=["audio"], use_threads=False
        ):
            for a in b.column(0):
                k = a["path"].as_py()
                if k not in records:
                    continue
                w = load(io.BytesIO(a["bytes"].as_py()))
                h = hashlib.sha256(w.tobytes()).digest()
                assert h not in seen
                seen.add(h)
                key = records.pop(k)
                rows.append((*key, crop(w), descriptor(w)))
                if len(rows) % 50 == 0:
                    print(len(rows), time.monotonic(), flush=True)
    assert not records and len(rows) == 492
    y, pos, w, x = map(np.stack, zip(*sorted(rows)))
    assert np.isfinite(x).all()
    np.savez("audio.npz", y=y, pos=pos, x=x)
    np.save("waves.npy", w)


if __name__ == "__main__":
    build()
