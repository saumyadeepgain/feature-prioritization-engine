"""Train only on StyleGAN and text-to-image, then score three paired cohorts."""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
from scipy.special import expit
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def dataset(sources, part):
    data = []
    for s in sources.split():
        with np.load("raw-" + s + ".npz") as b:
            ix = b["split"] == part
            data.append(tuple(b[k][ix] for k in ["x", "aug", "y", "keys"]))
    return tuple(map(np.concatenate, zip(*data)))


def fit():
    x, a, y, k = dataset("faceC faceD wiki text2img", "learn")
    assert np.bincount(y).tolist() == [3072, 3072]
    idx = (a != 0).any(1)
    x = np.vstack([x, a[idx]])
    y = np.r_[y, y[idx]]
    assert np.isfinite(x).all()
    # Fixed recipe. No decisions use the new generator or the benchmark partitions.
    trees = ExtraTreesClassifier(
        n_estimators=120, min_samples_leaf=2, n_jobs=2, random_state=198
    )
    trees.fit(x[:, :-2096], y)
    linear = make_pipeline(StandardScaler(), LogisticRegression(C=0.002, max_iter=600))
    linear.fit(x, y)
    model = (trees, linear)
    joblib.dump(model, "face.joblib", compress=3)
    print("fit", len(x), flush=True)
    return model, set(k), int(idx.sum())


def predict(model, x):
    trees, linear = model
    return 0.5 * (
        trees.predict_proba(x[:, :-2096])[:, 1] + linear.predict_proba(x)[:, 1]
    )


def original(folder, name, x):
    with np.load(Path(folder) / (name + ".npz")) as m:
        z = ((x[:, -2096:] - m["mean"]) / m["scale"]) @ m["weight"] + m["bias"]
        return expit(z)


def metrics(y, s):
    pred = s >= 0.5
    _t, fp, fn, _p = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "accuracy": float((pred == y).mean()),
        "auc": float(roc_auc_score(y, s)),
        "f1": float(f1_score(y, pred)),
        "falseAlerts": int(fp),
        "misses": int(fn),
        "total": len(y),
    }


def evaluate(folder, dest):
    model, seen, aug = fit()
    src = dataset("faceA faceB", "test")
    real = dataset("wiki", "test")
    fake = dataset("text2img", "test")
    novel = dataset("inpaint", "novel")
    for data in [src, real, fake, novel]:
        keys = data[-1]
        assert not seen.intersection(keys) and len(set(keys)) == len(keys)
        seen.update(keys)
    report = {
        "training": 6144,
        "augmented": aug,
        "uniqueTest": sum(len(t[2]) for t in [src, real, fake, novel]),
        "groups": {},
    }

    def join(b):
        return tuple(np.concatenate(pair) for pair in zip(real, b))

    for domain, (x, a, y, k) in zip(
        ["styleGAN", "text2img", "inpaint"], [src, join(fake), join(novel)]
    ):
        assert np.bincount(y).tolist() == [512, 512]
        for setting, features in [("original", x), ("resizedJPEG", a)]:
            results = {
                name: metrics(y, original(folder, name, features))
                for name in ["vision-spectrum", "mixed"]
            }
            results["residual"] = metrics(y, predict(model, features))
            print(
                domain,
                setting,
                {k: round(v["accuracy"], 4) for k, v in results.items()},
                flush=True,
            )
            report["groups"].setdefault(domain, {})[setting] = results
    Path(dest).write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    evaluate(*sys.argv[1:])
