"""Residual cues on 256px native-normalized RGB. Does not infer identity."""

import io
import sys
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "models/vision_upgrade"))
from spectrum import decode, features


def robust(im):
    rgb = np.asarray(im, dtype="float32")
    gray = rgb.mean(2)
    a = gray[1:, 1:] - gray[1:, :-1]
    b = gray[1:, 1:] - gray[:-1, 1:]
    cross = a[1:] - a[:-1]
    g = gray[1:-1, 1:-1]
    lap = 4 * g - gray[:-2, 1:-1] - gray[2:, 1:-1] - gray[1:-1, :-2] - gray[1:-1, 2:]
    out = []
    for arr in (
        a,
        b,
        cross,
        lap,
        rgb[:, :, 0] - rgb[:, :, 1],
        rgb[:, :, 2] - rgb[:, :, 1],
    ):
        d = arr[:240, :240]
        z = np.abs(d)
        out.extend([z.mean(), z.std(), *(np.percentile(z, [10, 25, 50, 75, 90, 98]))])
        tile = z.reshape(30, 8, 30, 8).mean((1, 3))
        out.extend(np.percentile(tile, [5, 25, 50, 75, 95]))
        out.extend(
            np.histogram(z, bins=[0, 0.25, 0.5, 1, 2, 3, 5, 9, 17, 32, 64, 1e6])[0]
            / d.size
        )
        amp = np.log(np.mean(d * d) + 1e-5)
        for i in [1, 2, 3, 4, 8]:
            for j in (0, 1):
                out.append((d * np.roll(d, i, j)).mean() / np.exp(amp))
        out.extend(np.mean(z.reshape(-1, 8), 0) / max(0.01, z.mean()))
    # Relative periodic energy, local second difference transitions, and channel dependence.
    for scale in (1, 2):
        y = gray.reshape(256 // scale, scale, 256 // scale, scale).mean((1, 3))
        dd = np.diff(y, 2, axis=1)
        for bin_size in [1, 4]:
            c = np.clip(np.rint(dd / bin_size), -3, 3).astype("int32") + 3
            for axis in [0, 1]:
                out.extend(
                    np.bincount((c * 7 + np.roll(c, 1, axis)).ravel(), minlength=49)
                    / c.size
                )
    return np.array(out, dtype="f")


def quality(im):
    by = io.BytesIO()
    im.resize((192, 192), Image.Resampling.LANCZOS).resize(
        (256, 256), Image.Resampling.BILINEAR
    ).save(by, "JPEG", quality=85)
    return Image.open(io.BytesIO(by.getvalue())).convert("RGB")


def vector(im):
    return np.concatenate([robust(im), features(im)]).astype("f")


def build():
    # Exclude all prior source model rows from test; permit reuse of earlier training samples.
    old = np.load("spectrum-learn.npz")
    oldtest = np.load("spectrum-test.npz")
    excluded = set(old["keys"]) | set(oldtest["keys"])
    # Identify the first 2,048 external identities consumed by previous trials in each mirror.
    people = set()
    for nm in ["wiki", "text2img"]:
        people.update(
            v.split("_")[0]
            for v in pq.ParquetFile(nm + ".parquet")
            .read(columns=["filename"])
            .column(0)
            .to_pylist()[:2100]
        )
    seen = set()
    uids = set()
    for src in ["faceC", "faceD", "wiki", "text2img", "faceA", "faceB", "inpaint"]:
        cache = Path("raw-" + src + ".npz")
        if cache.exists():
            with np.load(cache) as previous:
                seen.update(previous["keys"])
                if "uids" in previous:
                    uids.update(previous["uids"])
            continue
        out = []
        counts = {}
        for b in pq.ParquetFile(src + ".parquet").iter_batches(32, use_threads=False):
            for row in b.to_pylist():
                code = row.get("filename", "").split("_")[0]
                label = row.get("label", int(src != "wiki"))
                if src in ("faceC", "faceD"):
                    split = "learn"
                    limit = 768
                elif src in ("faceA", "faceB"):
                    split = "test"
                    limit = 256
                elif src == "inpaint":
                    if code in people or code in uids:
                        continue
                    split = "novel"
                    limit = 512
                elif code in people:
                    split = "learn"
                    limit = 1536
                else:
                    if code in uids:
                        continue
                    split = "test"
                    limit = 512
                key = split + str(label)
                if counts.get(key, 0) >= limit:
                    continue
                raw = row["image"]
                im, h = decode(raw if isinstance(raw, bytes) else raw["bytes"])
                if h in seen or (split != "learn" and h in excluded):
                    continue
                seen.add(h)
                if code and split != "learn":
                    uids.add(code)
                task = pool.submit(
                    both, im, split != "learn" or counts.get(key, 0) % 4 == 0
                )
                out.append((task, int(label), split, h))
                if len(out) % 128 == 0:
                    out[-1][0].result()
                    print(src, len(out), time.monotonic(), flush=True)
                counts[key] = counts.get(key, 0) + 1
            if (
                len(out)
                >= {
                    "faceC": 1536,
                    "faceD": 1536,
                    "wiki": 2048,
                    "text2img": 2048,
                    "faceA": 512,
                    "faceB": 512,
                    "inpaint": 512,
                }[src]
            ):
                break
        out = [(*future.result(), label, split, h) for future, label, split, h in out]
        print(src, counts, round(time.monotonic()), flush=True)
        x, aug, y, split, keys = map(np.stack, zip(*out))
        np.savez(
            "raw-" + src + ".npz",
            x=x,
            aug=aug,
            y=y,
            split=split,
            keys=keys,
            uids=np.array(sorted(uids)),
        )


def both(im, augment):
    x = vector(im)
    return x, vector(quality(im)) if augment else np.zeros_like(x)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=2) as pool:
        build()
