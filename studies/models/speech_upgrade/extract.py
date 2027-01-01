"""Extract private speaker-level features from three pinned Speech Accent Archive shards."""

import argparse
import hashlib
import io
import random
import re
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf
import torch
from scipy.signal import resample_poly

SEED = 42
RATE = 16000
WINDOWS = 6
LENGTH = 4 * RATE
COHORTS = {
    "six": ["English", "Spanish", "Arabic", "Mandarin", "French", "Korean"],
    "pilot": ["Hindi", "Bengali"],
}
LAYERS = [6, 9, 11]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def split(files):
    names = []
    for path in files:
        field = pq.ParquetFile(path).read(columns=["audio.path"], use_threads=False)[
            "audio"
        ]
        names += field.combine_chunks().field("path").to_pylist()
    assert len(names) == len(set(names)) == 2138
    records = {}
    for study, labels in COHORTS.items():
        rng = random.Random(SEED)
        for label, tag in enumerate(labels):
            group = sorted(
                n for n in names if re.fullmatch(tag.lower() + r"\d+\.mp3", n)
            )
            rng.shuffle(group)
            if study == "six":
                assert len(group) >= 52
                group = group[:52]
                n_test, n_val = 12, 8
            else:
                assert len(group) == [18, 17][label]
                n_test, n_val = 4, 3
            for pos, name in enumerate(group):
                part = (
                    "test"
                    if pos < n_test
                    else "validation"
                    if pos < n_test + n_val
                    else "train"
                )
                assert name not in records
                records[name] = (study, label, part, pos)
    return records


def decode(stream):
    raw, rate = sf.read(stream, dtype="float32", always_2d=True)
    x = resample_poly(raw.mean(1), RATE, rate)
    if len(x) < LENGTH or not np.isfinite(x).all():
        raise ValueError("Expected a finite waveform of at least four seconds.")
    return x


def windows(x):
    # Spread across the entire reading, allowing overlap for short clips.
    start = np.linspace(0, len(x) - LENGTH, WINDOWS).astype(int)
    crops = np.stack([x[i : i + LENGTH] for i in start])
    if crops.std(1).min() < 1e-5:
        raise ValueError("A sampled window has no usable signal.")
    return torch.from_numpy(
        (crops - crops.mean(1, keepdims=True)) / crops.std(1, keepdims=True)
    )


def encoder(source):
    sys.path.insert(0, str((source / "accent-detection-gop-main").resolve()))
    from src.config import Config
    from src.model import HFBackbone, LogMel

    torch.set_num_threads(2)
    torch.manual_seed(SEED)
    cfg = Config().model
    cfg.hf_name = str((source / "wavlm").resolve())
    cfg.freeze_backbone = True
    cfg.layers = LAYERS
    return HFBackbone(cfg).eval(), LogMel(RATE).eval()


@torch.inference_mode()
def features(models, x):
    model, mel = models
    wave = windows(x)
    states = model.model(wave, output_hidden_states=True).hidden_states
    vectors = {"duration": np.array([len(x) / RATE], dtype=np.float32)}
    for name, frames in [
        ("mel", mel(wave)),
        *[(f"layer{i}", states[i]) for i in LAYERS],
    ]:
        # Pool frames over all six windows, including repeated frames where clips overlap.
        bank = frames.flatten(0, 1)
        vectors[name] = torch.cat([bank.mean(0), bank.std(0, correction=0)]).numpy()
    return vectors


def extract(source, output):
    files = [source / f"archive{i}.parquet" for i in range(3)]
    records = split(files)
    print("Selected", len(records), "unique archive entries", flush=True)
    models = encoder(source)
    seen = set()
    rows = []
    for file in files:
        for batch in pq.ParquetFile(file).iter_batches(
            32, columns=["audio"], use_threads=False
        ):
            for item in batch.column(0):
                name = item["path"].as_py()
                if name not in records:
                    continue
                x = decode(io.BytesIO(item["bytes"].as_py()))
                key = hashlib.sha256(x.tobytes()).digest()
                assert key not in seen, "Duplicate decoded audio"
                seen.add(key)
                study, label, part, pos = records.pop(name)
                rows.append(
                    dict(
                        study=study,
                        label=label,
                        part=part,
                        pos=pos,
                        **features(models, x),
                    )
                )
                if len(rows) % 10 == 0:
                    print("Encoded", len(rows), flush=True)
    assert not records and len(seen) == 347
    rows.sort(key=lambda r: (r["study"], r["label"], r["pos"]))
    arrays = {k: np.stack([r[k] for r in rows]) for k in rows[0] if k != "pos"}
    np.savez(
        output,
        **arrays,
        shards=[digest(p) for p in files],
        encoder=digest(source / "wavlm/pytorch_model.bin"),
    )
    print("Private features saved", len(rows), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    extract(args.source, args.output)
