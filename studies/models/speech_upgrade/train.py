"""Train two linear classifiers, benchmark controls and export anonymous results."""

import argparse
import json
from pathlib import Path

import numpy as np
from extract import COHORTS, LAYERS, SEED, WINDOWS, digest

LAMBDA = (0.01, 0.1, 1.0)
NETWORK = [(f"layer{i}",) for i in LAYERS] + [tuple(f"layer{i}" for i in LAYERS)]
PERMUTATIONS = 199


def flatten(rows, keys):
    return np.concatenate([rows[k] for k in keys], axis=-1).astype(np.float64)


def normalize(x, mu, sd):
    z = (x - mu) / sd
    # For a single feature, retain its magnitude.
    if z.shape[-1] > 1:
        z /= np.maximum(1e-12, np.linalg.norm(z, axis=-1, keepdims=True))
    return z


def classify(checkpoint, rows):
    x = flatten(rows, checkpoint["keys"])
    x = normalize(x, checkpoint["mu"], checkpoint["sd"])
    return x @ checkpoint["weights"] + checkpoint["intercept"]


def candidates(train, val, sets):
    """Cache the linear map from arbitrary training labels to validation scores."""
    for keys in sets:
        x = flatten(train, keys)
        mu = x.mean(0)
        sd = x.std(0).clip(min=1e-8)
        z = normalize(x, mu, sd)
        v = normalize(flatten(val, keys), mu, sd)
        center = z.mean(0)
        z -= center
        g = z @ z.T
        for alpha in LAMBDA:
            inv = np.linalg.solve(g + alpha * np.eye(len(z)), np.eye(len(z)))
            projection = ((v - center) @ z.T) @ inv
            yield (keys, alpha, projection, inv, mu, sd, z, center)


def select(grid, y, observed):
    """First maximize validation hits, breaking ties by minimum MSE and grid order."""
    target = y - y.mean(0)
    history = []
    for keys, alpha, proj, *_ in grid:
        scores = proj @ target + y.mean(0)
        history.append(
            {
                "features": keys,
                "alpha": alpha,
                "correct": int((scores.argmax(1) == observed.argmax(1)).sum()),
                "mse": float(((scores - observed) ** 2).mean()),
            }
        )
    best = min(
        range(len(grid)), key=lambda i: (-history[i]["correct"], history[i]["mse"])
    )
    return best, history


def fit(grid, index, y):
    keys, alpha, _, inv, mu, sd, z, center = grid[index]
    coef = z.T @ (inv @ (y - y.mean(0)))
    bias = y.mean(0) - center @ coef
    return {
        "keys": keys,
        "mu": mu,
        "sd": sd,
        "alpha": alpha,
        "weights": coef,
        "intercept": bias,
    }


def metrics(labels, pred, n):
    matrix = np.zeros((n, n), dtype=int)
    np.add.at(matrix, (labels, pred), 1)
    tp = matrix.diagonal()
    hits = int(tp.sum())
    total = len(pred)
    recall = tp / matrix.sum(1)
    f1 = 2 * tp / (matrix.sum(0) + matrix.sum(1))
    z = 1.959963984540054
    p = hits / total
    offset = z**2 / (2 * total)
    radius = z * np.sqrt(p * (1 - p) / total + z**2 / (4 * total**2))
    interval = [(p + offset + s * radius) / (1 + 2 * offset) for s in [-1, 1]]
    return {
        "correct": hits,
        "accuracy": p,
        "wilson95": interval,
        "macro_f1": float(f1.mean()),
        "uar": float(recall.mean()),
        "matrix": matrix.tolist(),
        "recall": recall.tolist(),
    }


def study(cache, name, private):
    tags = COHORTS[name]
    n = len(tags)
    arrays = {}
    counts = {}
    for part in ["train", "validation", "test"]:
        mask = (cache["study"] == name) & (cache["part"] == part)
        rows = {k: cache[k][mask] for k in ("label", "duration", "mel", *NETWORK[-1])}
        arrays[part] = rows
        counts[part] = np.bincount(rows["label"], minlength=n).tolist()
    train, val, test = arrays.values()
    y, v = [np.eye(n)[r["label"]] for r in [train, val]]
    models = {}
    choices = {}
    shuffle = []
    for kind, groups in [
        ("duration", [("duration",)]),
        ("mel", [("mel",)]),
        ("wavlm", NETWORK),
    ]:
        grid = list(candidates(train, val, groups))
        best, history = select(grid, y, v)
        choices[kind] = {"selected": best, "grid": history}
        models[kind] = fit(grid, best, y)
        if kind == "wavlm":
            rng = np.random.default_rng(SEED)
            for _ in range(PERMUTATIONS):
                # Re-run validation selection for each shuffle of training labels.
                shuffled = rng.permutation(y)
                j, _ = select(grid, shuffled, v)
                shuffle.append((j, shuffled))

    path = private / f"speech-{name}.npz"
    np.savez(
        path, **models["wavlm"], labels=tags, encoder=cache["encoder"], windows=WINDOWS
    )
    print(name, choices, flush=True)
    # No fitting or selection uses the test labels.
    output = {kind: classify(model, test) for kind, model in models.items()}
    with np.load(path, allow_pickle=False) as restored:
        assert np.array_equal(classify(restored, test), output["wavlm"])
    truth = test["label"]
    pred = {kind: value.argmax(1) for kind, value in output.items()}
    pred["constant"] = np.full(len(truth), np.argmax(y.sum(0)))
    scores = {kind: metrics(truth, guess, n) for kind, guess in pred.items()}
    test_x = {}
    shuffled_hits = []
    for j, y_rand in shuffle:
        keys, _, _, inv, mu, sd, z, center = grid[j]
        if j not in test_x:
            t = normalize(flatten(test, keys), mu, sd)
            test_x[j] = ((t - center) @ z.T) @ inv
        guess = (test_x[j] @ (y_rand - y_rand.mean(0)) + y_rand.mean(0)).argmax(1)
        shuffled_hits.append(int((guess == truth).sum()))
    cases = [
        dict(
            label=int(label),
            scores=output["wavlm"][i].tolist(),
            **{k: int(p[i]) for k, p in pred.items()},
        )
        for i, label in enumerate(truth)
    ]
    print(name, scores, flush=True)
    return {
        "labels": tags,
        "counts": counts,
        "checkpoint": digest(path),
        "validation": choices,
        "metrics": scores,
        "shuffled_correct": shuffled_hits,
        "cases": cases,
    }


def run(cache_file, private, public):
    private.mkdir(parents=True, exist_ok=True)
    public.mkdir(parents=True, exist_ok=True)
    with np.load(cache_file, allow_pickle=False) as data:
        report = {
            "seed": SEED,
            "windows": WINDOWS,
            "seconds": 4,
            "encoder": str(data["encoder"]),
            "shards": data["shards"].tolist(),
        }
        for name in COHORTS:
            report[name] = study(data, name, private)
    payload = json.dumps(report, separators=(",", ":"), allow_nan=False)
    (public / "speech-upgrade.json").write_text(payload + "\n", encoding="utf-8")
    (public / "speech-upgrade-data.js").write_text(
        "const speechStudy=" + payload + ";\n", encoding="utf-8"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("features", type=Path)
    cli.add_argument("private", type=Path)
    cli.add_argument("public", type=Path)
    args = cli.parse_args()
    run(args.features, args.private, args.public)
