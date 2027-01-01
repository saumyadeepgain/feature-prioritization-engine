"""Run from the prepared data directory. See README for pinned sources."""

import sys, io, os, hashlib, json
from pathlib import Path
import pyarrow.parquet as pq
import torch, torchvision.transforms as T
from PIL import Image
from sklearn import metrics

seed = 42
torch.manual_seed(seed)
torch.set_num_threads(int(os.getenv("THREADS", 3)))
task = sys.argv[1]
caption = task == "caption"
assert task in {"vision", "caption"}
sys.path.insert(
    0,
    str(
        Path(
            "multimodal-image-captioning-main" if caption else "deepfake-detector-main"
        ).resolve()
    ),
)
if caption:
    from src.model import ImageCaptioningModel
    from src.dataset import Vocabulary, tokenize
    from src.evaluate import bleu_scores, coco_scores
    from src.metrics import cider_d, rouge_l
else:
    from model import DeepfakeDetector
transform = T.Compose(
    [
        T.Resize((128, 128)),
        T.ToTensor(),
        T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]
)
seen = set()


def records(name, number):
    d = pq.ParquetFile(name + ".parquet")
    if not caption:
        meta = json.loads(d.schema_arrow.metadata[b"huggingface"])["info"]["features"]
        assert meta["label"]["names"] == ["real", "fake"]
    counts = [0, 0]
    for batch in d.iter_batches(batch_size=32):
        for row in batch.to_pylist():
            label = row.get("label", 0)
            if counts[label] >= number:
                continue
            data = row["image"]["bytes"]
            digest = hashlib.sha256(data).digest()
            if digest in seen:
                continue
            seen.add(digest)
            counts[label] += 1
            with Image.open(io.BytesIO(data)) as im:
                x = transform(im.convert("RGB"))
            yield x, [row[f"caption_{i}"] for i in range(5)] if caption else label
            if sum(counts) == number * (1 if caption else 2):
                return
    raise RuntimeError("Insufficient unique examples")


def learn_features():
    parts = (
        [("flickrA", 384), ("flickrB", 96)]
        if caption
        else [("faceC", 120), ("faceD", 120), ("faceA", 32), ("faceB", 32)]
    )
    if caption:
        encoder = ImageCaptioningModel(128, 10, 2, 4).encoder.eval()
        backbone = encoder.backbone
    else:
        encoder = DeepfakeDetector().eval()

        def backbone(x):
            return encoder.gap(encoder.relu(encoder.features(x))).flatten(1)

    encoder.to(memory_format=torch.channels_last)
    feats = []
    labels = []
    with torch.no_grad():
        for name, n in parts:
            b = []
            for x, y in records(name, n):
                b.append(x)
                labels.append(y)
                if len(b) == 16:
                    feats.append(
                        backbone(
                            torch.stack(b).to(memory_format=torch.channels_last)
                        ).clone()
                    )
                    b.clear()
                    if len(labels) % 32 == 0:
                        print(name, len(labels), flush=True)
            if b:
                feats.append(
                    backbone(
                        torch.stack(b).to(memory_format=torch.channels_last)
                    ).clone()
                )
    return torch.cat(feats), labels


def fit_features(x, y):
    if caption:
        train, val, test = 832, 64, 96
        vocab = Vocabulary(5)
        vocab.build_vocabulary(t for group in y[:train] for t in group)
        model = ImageCaptioningModel(128, len(vocab), 2, 4)
        model.encoder.resnet = torch.nn.Identity()
        targets = torch.nn.utils.rnn.pad_sequence(
            [
                torch.tensor(vocab.encode(t, 25))
                for refs in y[: train + val]
                for t in refs
            ],
            batch_first=True,
        )
        decoder = model

        def loss(ix):
            tgt = targets[ix]
            tgt = tgt[:, : int((tgt != 0).sum(1).max())]
            out = model(captions=tgt, backbone_features=x[ix // 5])
            return torch.nn.functional.cross_entropy(
                out.transpose(1, 2), tgt[:, 1:], ignore_index=0
            )
    else:
        train, val, test = 416, 64, 128
        model = DeepfakeDetector()
        decoder = model.classifier
        targets = torch.tensor(y).float()
        p = torch.cat([torch.randperm(train + val), torch.arange(train + val, len(y))])
        x = x[p]
        targets = targets[p]

        def loss(ix):
            return torch.nn.functional.binary_cross_entropy_with_logits(
                decoder(x[ix]).flatten(), targets[ix]
            )

    assert len(y) == train + val + test
    loss_best = float("inf")
    opt = torch.optim.AdamW(decoder.parameters(), lr=0.001)
    history = []
    k = 5 if caption else 1
    ck = Path(task + ".pt")
    if os.getenv("EVAL_ONLY"): history = [json.loads(line) for line in Path("caption.log").read_text().splitlines() if line.startswith("[")]
    for epoch in range(1, 1 if os.getenv("EVAL_ONLY") else 5):
        decoder.train()
        losses = []
        for ix in torch.randperm(train * k).split(64):
            opt.zero_grad()
            value = loss(ix)
            value.backward()
            torch.nn.utils.clip_grad_norm_(decoder.parameters(), 2)
            opt.step()
            losses.append(value.item())
        decoder.eval()
        with torch.no_grad():
            val_loss = sum(
                loss(ix).item() * len(ix)
                for ix in torch.arange(train * k, (train + val) * k).split(64)
            ) / (val * k)
        history.append([epoch, sum(losses) / len(losses), val_loss])
        print(history[-1], flush=True)
        if val_loss < loss_best:
            loss_best = val_loss
            torch.save(
                dict(
                    state=decoder.state_dict(),
                    seed=seed,
                    epoch=epoch,
                    config=model.config if caption else {},
                    vocab=vocab.to_dict() if caption else {},
                ),
                ck,
            )
    saved = torch.load(ck, weights_only=True)
    decoder.load_state_dict(saved["state"])
    decoder.eval()
    report = dict(
        task=task,
        seed=seed,
        train=train,
        validation=val,
        test=test,
        epoch=saved["epoch"],
        history=history,
        checkpoint=hashlib.sha256(ck.read_bytes()).hexdigest(),
    )
    with torch.no_grad():
        if caption:
            hypotheses = []
            attention = []
            for xx in x[-test:].split(20):
                memory = model.encode(backbone_features=xx)
                ids = torch.full((len(xx), 1), 1)
                for _ in range(18):
                    logits, attn = model.decoder(memory, ids, return_attention=True)
                    ids = torch.cat(
                        [ids, logits[:, -1].argmax(-1, keepdim=True)], dim=1
                    )
                for seq, weights in zip(ids, attn):
                    words = vocab.decode(seq.tolist())
                    hypotheses.append(words)
                    attention.append(
                        (weights[: len(words)] * 10000).round().int().tolist()
                    )
            refs = [[tokenize(s) for s in group] for group in y[-test:]]
            report["metrics"] = {
                **bleu_scores(hypotheses, refs),
                **coco_scores(hypotheses, refs),
            }
            report["vocab"] = len(vocab)
            report["cases"] = [
                dict(tokens=w, cider=c, rouge=r)
                for w, c, r in zip(
                    hypotheses,
                    cider_d(hypotheses, refs)[1],
                    rouge_l(hypotheses, refs)[1],
                )
            ]
            Path("attention.json").write_text(json.dumps(attention))
        else:
            y_true = targets[-test:].int().numpy()
            scores = torch.sigmoid(decoder(x[-test:]).flatten()).numpy()
            pred = scores >= 0.5
            report["metrics"] = dict(
                accuracy=metrics.accuracy_score(y_true, pred),
                roc_auc=metrics.roc_auc_score(y_true, scores),
                f1=metrics.f1_score(y_true, pred),
                recall=metrics.recall_score(y_true, pred),
                precision=metrics.precision_score(y_true, pred),
                matrix=metrics.confusion_matrix(y_true, pred).tolist(),
            )
            report["cases"] = list(zip(y_true.tolist(), scores.tolist()))
    print(report["metrics"], flush=True)
    Path(task + ".json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    cache = Path("flickr-832.pt")
    if not cache.exists():
        torch.save(learn_features(), cache)
    torch.manual_seed(seed)
    fit_features(*torch.load(cache, weights_only=True))
