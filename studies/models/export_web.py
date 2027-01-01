"""Only derived scores, token weights and generated text enter the browser."""

import json, sys
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
for key in ("vision", "caption", "speech", "rag"):
    data = json.loads(Path(key + ".json").read_text())
    if key == "speech" and Path("pronunciation.json").exists():
        data["pronunciation"] = json.loads(Path("pronunciation.json").read_text())
    if key == "caption":
        data["attention"] = json.loads(Path("attention.json").read_text())
        data["attention_scale"] = 10000
        assert all(
            len(case["tokens"]) == len(weights)
            for case, weights in zip(data["cases"], data["attention"], strict=True)
        )
    text = json.dumps(data, separators=(",", ":"), allow_nan=False)
    (out / (key + "-data.js")).write_text("const data=" + text + ";\n")
    (out / (key + "-results.json")).write_text(text + "\n")
