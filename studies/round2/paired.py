"""Confirmation on 256 additional matched source IDs after the model is frozen."""

import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import joblib
import numpy as np
import pyarrow.parquet as pq
from face import both, decode
from face_fit import metrics, original, predict


def check(folder, dest, pool):
    model = joblib.load("face.joblib")
    names = {
        n: pq.ParquetFile(n + ".parquet")
        .read(columns=["filename"])
        .column(0)
        .to_pylist()
        for n in ["wiki", "inpaint", "text2img"]
    }
    omit = {
        s.split("_")[0] for n in ["wiki", "text2img"] for s in names[n][:2100]
    } | set(np.load("raw-inpaint.npz")["uids"])
    candidates = set.intersection(
        *[
            {s for s in values if s.split("_")[0] not in omit}
            for values in names.values()
        ]
    )
    records = []
    for s in sorted(
        candidates, key=lambda x: hashlib.sha256(("check-1/" + x).encode()).digest()
    ):
        uid = s.split("_")[0]
        if uid in omit:
            continue
        omit.add(uid)
        records.append(s)
        if len(records) == 320:
            break
    assert len(records) == 320
    hashes = set()
    for f in ["spectrum-learn", "spectrum-test"] + [
        "raw-" + s for s in ["faceA", "faceB", "faceC", "faceD", *names]
    ]:
        hashes.update(np.load(f + ".npz")["keys"])
    bank = {}
    excluded = set()
    for name in names:
        todo = set(records)
        futures = {}
        for batch in pq.ParquetFile(name + ".parquet").iter_batches(
            64, use_threads=False
        ):
            for row in batch.to_pylist():
                k = row["filename"]
                if k not in todo:
                    continue
                im, h = decode(
                    row["image"]
                    if isinstance(row["image"], bytes)
                    else row["image"]["bytes"]
                )
                if h in hashes:
                    excluded.add(k)
                if k in excluded:
                    todo.remove(k)
                    continue
                hashes.add(h)
                futures[k] = pool.submit(both, im, True)
                todo.remove(k)
            if not todo:
                break
        bank[name] = {k: f.result() for k, f in futures.items()}
        print(name, len(bank[name]), flush=True)
    eligible = [k for k in records if k not in excluded][:256]
    assert len(eligible) == 256
    bank = {n: np.stack([b[k] for k in eligible]) for n, b in bank.items()}
    out = {}
    for name in ["text2img", "inpaint"]:
        out[name] = {}
        for i, setting in enumerate(["original", "resizedJPEG"]):
            x = np.concatenate([bank["wiki"][:, i], bank[name][:, i]])
            y = np.repeat([0, 1], 256)
            out[name][setting] = {}
            for k, s in [
                ("mixed", original(folder, "mixed", x)),
                ("residual", predict(model, x)),
            ]:
                out[name][setting][k] = {
                    **metrics(y, s),
                    "higherGeneratedScore": float((s[256:] > s[:256]).mean()),
                }
            print(
                name,
                setting,
                {k: d["accuracy"] for k, d in out[name][setting].items()},
                flush=True,
            )
    Path(dest).write_text(
        json.dumps(
            {
                "screenedGroups": len(records),
                "duplicateGroups": len(excluded),
                "matchedGroups": 256,
                "uniqueImages": 768,
                "groups": out,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        check(*sys.argv[1:], pool)
