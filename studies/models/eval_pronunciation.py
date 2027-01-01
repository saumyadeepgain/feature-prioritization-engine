"""Goodness of Pronunciation on one recording per adult SpeechOcean762 speaker."""

import io, sys, json, hashlib
from pathlib import Path
import torch, soundfile as sf
import pyarrow.parquet as pq
from scipy.stats import pearsonr, spearmanr

sys.path.insert(0, str(Path("accent-detection-gop-main").resolve()))
from src.aligner import PhonemeRecognizer, LexiconG2P
from src.gop import assess_pronunciation
from src.config import GOPConfig

torch.set_num_threads(1)
with open("gop/pytorch_model.bin", "rb") as f:
    assert (
        hashlib.file_digest(f, "sha256").hexdigest()
        == "04366b6c8d24099ef313cf02f0e58d26f5dddfda16edbfc8eb2c713d94a9f551"
    )
model = PhonemeRecognizer("gop", "cpu")
seen = set()
scores = []
ratings = []
skipped = 0
coverage = 0
phones = 0
f = pq.ParquetFile("gop.parquet")
for batch in f.iter_batches(batch_size=50):
    for row in batch.to_pylist():
        if row["speaker"] in seen or int(row["age"]) < 18:
            continue
        seen.add(row["speaker"])
        audio, sr = sf.read(io.BytesIO(row["audio"]["bytes"]), dtype="float32")
        assert sr == 16000
        lex = LexiconG2P({word["text"]: word["phones"] for word in row["words"]})
        report = assess_pronunciation(audio, row["text"], model, lex, GOPConfig())
        if report.get("error"):
            skipped += 1
            continue
        coverage += int(bool(report["unknown_phones"]))
        phones += report["num_phones"]
        scores.append(report["overall_score"])
        ratings.append(row["total"])
        print("Scored", len(scores), flush=True)
    if len(seen) >= 32:
        break
result = dict(
    dataset="SpeechOcean762",
    selection="Test split, first item per adult speaker, stop at the first 50-item batch boundary with >=32 distinct eligible speakers",
    attempted=len(seen),
    scored=len(scores),
    errors=skipped,
    with_unmapped_phones=coverage,
    n_phones=phones,
    pearson=pearsonr(scores, ratings).statistic,
    spearman=spearmanr(scores, ratings).statistic,
)
Path("pronunciation.json").write_text(json.dumps(result, indent=2))
print(result)
