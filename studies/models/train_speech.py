"""Speaker-disjoint WavLM pilot using two Speech Accent Archive filename labels."""

from pathlib import Path
import io, json, random, hashlib, re, sys
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from sklearn import metrics
import torch
import pyarrow.parquet as pq

sys.path.insert(0, str(Path("accent-detection-gop-main").resolve()))
from src.model import build_model
from src.config import Config

seed = 42
torch.set_num_threads(1)
torch.manual_seed(seed)
labels = ["Hindi", "Bengali"]


def prepare():
    rnd = random.Random(seed)
    groups = [[], []]
    unique = set()
    for file in sorted(Path(".").glob("archive?.parquet")):
        f = pq.ParquetFile(file)
        paths = (
            f.read(columns=["audio.path"])["audio"]
            .combine_chunks()
            .field("path")
            .to_pylist()
        )
        wanted = {
            i
            for i, name in enumerate(paths)
            if re.fullmatch(r"(hindi|bengali)\d+\.mp3", name)
        }
        data = f.read(columns=["audio"])["audio"]
        for i in sorted(wanted):
            row = data[i].as_py()
            name = paths[i]
            x, rate = sf.read(io.BytesIO(row["bytes"]), dtype="float32", always_2d=True)
            x = resample_poly(x.mean(1), 16000, rate)
            assert len(x) > 3 * 16000
            key = hashlib.sha256(x.tobytes()).digest()
            assert name not in unique and key not in unique
            unique.update([name, key])
            crops = []
            for start in np.linspace(0, len(x) - 3 * 16000, 5).astype(int)[1:-1]:
                s = x[start : start + 48000]
                assert s.std() > 1e-4
                crops.append((s - s.mean()) / s.std())
            groups[int(name.startswith("bengali"))].append(
                (name, torch.tensor(np.stack(crops)))
            )
        del data
    splits = [[], [], []]
    for k, group in enumerate(groups):
        group.sort()
        rnd.shuffle(group)
        print(labels[k], len(group), flush=True)
        for dest, subset in zip(splits, [group[7:], group[4:7], group[:4]]):
            dest.extend((x, k) for name, x in subset)
    return [
        (torch.stack([x for x, _ in rows]), torch.tensor([y for _, y in rows]))
        for rows in splits
    ]


cfg = Config()
cfg.data.accents = labels
cfg.model.hf_name = "wavlm"
cfg.model.freeze_backbone = True
cfg.model.attention_dim = 32
cfg.model.hidden_dim = 64
cfg.augment.enabled = False
model = build_model(cfg, len(labels)).eval()
print("WavLM ready", flush=True)


def encode(wave):
    with torch.no_grad():
        hidden = []
        for w in wave.flatten(0, 1).split(6):
            h, _ = model.backbone(w, torch.full((len(w),), w.shape[1]))
            hidden.append(h)
            print("windows", len(hidden) * 6, flush=True)
        return torch.cat(hidden).reshape(len(wave), 3, h.shape[1], -1)


def predict(features):
    t = features.flatten(0, 1)
    x, attn = model.pooling(t, torch.ones(t.shape[:2], dtype=torch.bool))
    logits = model.head(x)
    return logits.view(len(features), 3, -1)


cache = Path("speech-cache.pt")
if not cache.exists():
    data = prepare()
    torch.save([(encode(x), y) for x, y in data], cache)
(train, y), (val, v), (test, z) = torch.load(cache, weights_only=True)
params = [*model.pooling.parameters(), *model.head.parameters()]
opt = torch.optim.AdamW(params, lr=0.0006)
best = float("inf")
history = []
for epoch in range(1, 31):
    model.pooling.train()
    model.head.train()
    opt.zero_grad()
    loss = torch.nn.functional.cross_entropy(
        predict(train).flatten(0, 1), y.repeat_interleave(3)
    )
    loss.backward()
    opt.step()
    model.eval()
    with torch.no_grad():
        val_loss = torch.nn.functional.cross_entropy(predict(val).mean(1), v).item()
        history.append([epoch, loss.item(), val_loss])
        if val_loss < best:
            best = val_loss
            torch.save(
                dict(
                    epoch=epoch,
                    pooling=model.pooling.state_dict(),
                    head=model.head.state_dict(),
                    config=cfg.to_dict(),
                    labels=labels,
                ),
                "speech.pt",
            )
saved = torch.load("speech.pt", weights_only=True)
model.pooling.load_state_dict(saved["pooling"])
model.head.load_state_dict(saved["head"])
with torch.no_grad():
    logits = predict(test)
    scores = logits.mean(1).softmax(-1)
    p = scores.argmax(-1)
report = dict(
    task="speech",
    train=len(y),
    validation=len(v),
    test=len(z),
    labels=labels,
    seed=seed,
    history=history,
    epoch=saved["epoch"],
    checkpoint=hashlib.sha256(Path("speech.pt").read_bytes()).hexdigest(),
    cases=[
        dict(label=int(label), scores=probs.tolist(), windows=w.tolist())
        for label, probs, w in zip(z, scores, logits.softmax(-1))
    ],
    metrics=dict(
        accuracy=metrics.accuracy_score(z, p),
        macro_f1=metrics.f1_score(z, p, average="macro", zero_division=0),
        uar=metrics.balanced_accuracy_score(z, p),
        matrix=metrics.confusion_matrix(z, p).tolist(),
    ),
)
print(report["metrics"])
Path("speech.json").write_text(json.dumps(report, indent=2))
