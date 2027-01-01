"""Validate exported data, basic metrics, and optional private checkpoint digests."""

from pathlib import Path
from statistics import mean
import hashlib, json, math, sys

web = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[2] / "web" / "models"
)
for task in ("speech", "caption", "vision", "rag"):
    data = json.loads((web / f"{task}-results.json").read_text())
    assert data == json.loads(
        (web / f"{task}-data.js")
        .read_text()
        .removeprefix("const data=")
        .strip()
        .removesuffix(";")
    )
    cases = data["cases"]
    metrics = data["metrics"]
    if task != "rag":
        assert len(cases) == data["test"]
        assert data["epoch"] == min(data["history"], key=lambda r: r[2])[0]
        if len(sys.argv) > 2:
            checkpoint = Path(sys.argv[2]) / (task + ".pt")
            with checkpoint.open("rb") as f:
                assert (
                    hashlib.file_digest(f, "sha256").hexdigest() == data["checkpoint"]
                )
    if task in ["speech", "vision"]:
        matrix = [[0, 0], [0, 0]]
        for c in cases:
            if task == "speech":
                pred = c["scores"].index(max(c["scores"]))
                label = c["label"]
                assert all(
                    math.isclose(sum(v), 1, abs_tol=1e-5)
                    for v in [c["scores"], *c["windows"]]
                )
            else:
                label, score = c
                pred = int(score >= 0.5)
            matrix[label][pred] += 1
        assert matrix == metrics["matrix"]
        assert sum(matrix[i][i] for i in [0, 1]) / len(cases) == metrics["accuracy"]
    elif task == "caption":
        for c, a in zip(cases, data["attention"], strict=True):
            assert len(c["tokens"]) == len(a)
            assert all(
                len(weights) == 16 and abs(sum(weights) - 10000) <= 8 for weights in a
            )
        for key, k in [("CIDEr", "cider"), ("ROUGE-L", "rouge")]:
            assert math.isclose(mean(c[k] for c in cases), metrics[key])
    else:
        assert len(cases) == 30 and len(data["offline"]) == 4
        for c in cases:
            assert c["citation_in_gold"] == (c["citation"].split("::")[0] in c["gold"])
            for ranking, metric in [
                ("doc_rank", "bm25_recall5"),
                ("hybrid_rank", "recall5"),
            ]:
                assert (
                    len(set(c[ranking]) & set(c["gold"])) / len(c["gold"]) == c[metric]
                )
        for k, m in metrics.items():
            assert math.isclose(m, mean(c[k] for c in cases))
    print(f"{task}: {len(cases)} cases verified")
