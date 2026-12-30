"""Fail closed when an assembled Studio HTML is not the aggregate-only edition."""
import json
import math
import sys
from pathlib import Path


def verify(path):
    html = Path(path).read_text(encoding="utf-8")
    prefix = "const DB="
    if html.count(prefix) != 1:
        raise ValueError("Expected exactly one embedded Studio data payload")
    payload, end = json.JSONDecoder().raw_decode(html.split(prefix, 1)[1])
    if html.split(prefix, 1)[1][end:end+1] != ";":
        raise ValueError("Malformed embedded Studio data")
    expected = {"model", "energy", "delivery", "retention", "retrieval", "queue", "sampleMeter"}
    if not isinstance(payload, dict) or set(payload) != expected:
        raise ValueError("Unexpected data keys: public edition must omit raw holdout rows")
    if not isinstance(payload["model"], dict) or set(payload["model"]) != {"base", "names", "logit"}:
        raise ValueError("Unexpected model payload")
    queue = payload["queue"]
    if not isinstance(queue, list) or len(queue) != 100:
        raise ValueError("Expected 100 cumulative aggregate capacity summaries")
    for percent, row in enumerate(queue, 1):
        if not isinstance(row, dict) or set(row) != {"p", "length", "hits", "score"}:
            raise ValueError("Unexpected queue fields")
        if (type(row["p"]) is not int or row["p"] != percent
                or type(row["length"]) is not int or type(row["hits"]) is not int
                or not (0 <= row["hits"] <= row["length"])
                or type(row["score"]) not in (int, float) or not math.isfinite(row["score"])):
            raise ValueError("Invalid aggregate queue row")
    return True


if __name__ == "__main__":
    verify(sys.argv[1])
    print("Public aggregate payload guard passed")
