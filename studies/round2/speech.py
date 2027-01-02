"""Choose one classifier by macro F1 on a separate 48-recording validation set."""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
from audio import LABELS
from sklearn.linear_model import LogisticRegression, RidgeClassifier
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import Normalizer, StandardScaler
from sklearn.svm import SVC


def views(x, w):
    return {
        "acoustic": x[:, :-480],
        "passage": x,
        "wav3": w[:, 0],
        "wav6": w[:, 1],
        "wav9": w[:, 2],
        "wavAll": w.reshape(len(w), -1),
    }


def scores(models, d):
    votes = []
    for key, model in models:
        z = model.decision_function(d[key])
        votes.append(
            (z - z.mean(1, keepdims=True)) / np.maximum(1e-7, z.std(1, keepdims=True))
        )
    return np.mean(votes, axis=0)


def fit(path):
    bank = np.load("audio.npz")
    y, p = bank["y"], bank["pos"]
    d = views(bank["x"], np.load("wav.npy"))
    tr = p >= 20
    val = (p >= 12) & (p < 20)
    test = p < 12
    assert (tr.sum(), val.sum(), test.sum()) == (372, 48, 72)
    for m in [tr, val, test]:
        assert set(y[m]) == set(range(6))
    vd = {k: v[val] for k, v in d.items()}
    names = ["wavAll", "wav3", "wav6", "wav9", "acoustic", "passage"]
    choices = [[n] for n in names] + [
        names[1:4],
        names[1:5],
        ["wavAll", "acoustic"],
        ["wavAll", "passage"],
    ]
    rows = []
    for alg, clf in [
        ("ridge", lambda: RidgeClassifier(alpha=1, class_weight="balanced")),
        (
            "linear",
            lambda: LogisticRegression(C=10, class_weight="balanced", max_iter=1000),
        ),
        ("kernel", lambda: SVC(C=5, class_weight="balanced", kernel="rbf")),
    ]:
        models = {
            key: make_pipeline(StandardScaler(), Normalizer(), clf()).fit(v[tr], y[tr])
            for key, v in d.items()
        }
        for view in choices:
            bundle = [(key, models[key]) for key in view]
            pred = scores(bundle, vd).argmax(1)
            f = float(f1_score(y[val], pred, average="macro"))
            rows.append((f, alg, view, bundle))
    f, alg, view, bundle = max(rows, key=lambda r: r[0])
    print("validation winner", alg, view, f, flush=True)
    joblib.dump({"models": bundle, "labels": LABELS}, "speech.joblib", compress=3)
    pred = scores(bundle, {k: v[test] for k, v in d.items()}).argmax(1)
    a = float((pred == y[test]).mean())
    n = len(pred)
    z = 1.96
    interval = [
        (
            a
            + z * z / (2 * n)
            + side * z * np.sqrt(a * (1 - a) / n + z * z / (4 * n * n))
        )
        / (1 + z * z / n)
        for side in [-1, 1]
    ]
    result = {
        "labels": LABELS,
        "training": np.bincount(y[tr]).tolist(),
        "validation": 48,
        "test": n,
        "algorithm": alg,
        "features": view,
        "validationMacroF1": f,
        "candidates": len(rows),
        "correct": int((pred == y[test]).sum()),
        "accuracy": a,
        "interval": interval,
        "macroF1": float(f1_score(y[test], pred, average="macro")),
        "confusion": confusion_matrix(y[test], pred).tolist(),
        "previousCorrect": 20,
    }
    print(result)
    Path(path).write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    fit(sys.argv[1])
