"""Frozen dense encoder + lexical retrieval + extractive QA on the repository benchmark."""

from pathlib import Path
from collections import Counter
from statistics import mean
import sys, re, os, json
import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer, AutoModelForQuestionAnswering

base = Path("agentic-rag-eval-pipeline-main")
sys.path.insert(0, str(base.resolve()))
from src.retriever import BM25Index, rank_indices, rrf_fuse
from src.evaluator import retrieval_metrics

torch.set_num_threads(int(os.getenv("THREADS", 2)))
torch.set_grad_enabled(False)


def read(name):
    return [json.loads(x) for x in (base / name).read_text().splitlines()]


queries = read("data/ragbench_eval.jsonl")
chunks = read(".cache/offline-real/chunks.jsonl")
corpus = read("data/ragbench_corpus.jsonl")
texts = [c["text"] for c in chunks]
ids = [c["chunk_id"] for c in chunks]
loc = {k: i for i, k in enumerate(ids)}
encoder = AutoModel.from_pretrained("embed", local_files_only=True).eval()
tokenizer = AutoTokenizer.from_pretrained("embed", local_files_only=True)


def embed(sentences):
    embeddings = []
    for start in range(0, len(sentences), 24):
        batch = tokenizer(
            sentences[start : start + 24],
            padding=True,
            truncation=True,
            max_length=192,
            return_tensors="pt",
        )
        mask = batch["attention_mask"].unsqueeze(-1)
        v = (encoder(**batch).last_hidden_state * mask).sum(1) / mask.sum(1)
        embeddings.append(torch.nn.functional.normalize(v))
        if start % 120 == 0:
            print("embed", start, flush=True)
    return torch.cat(embeddings)


dense = (embed([q["question"] for q in queries]) @ embed(texts).T).numpy()
reader = AutoModelForQuestionAnswering.from_pretrained(
    "reader", local_files_only=True
).eval()
tokenizer = AutoTokenizer.from_pretrained("reader", local_files_only=True)
bm = BM25Index(texts)
doc = BM25Index([c["text"] for c in corpus])


def span(question, passages):
    batch = tokenizer(
        [question] * len(passages),
        passages,
        return_offsets_mapping=True,
        truncation="only_second",
        max_length=352,
        padding=True,
        return_tensors="pt",
    )
    offsets = batch.pop("offset_mapping").tolist()
    out = reader(**batch)
    best = (-float("inf"), None, None)
    for j, passage in enumerate(passages):
        idx = [i for i, s in enumerate(batch.sequence_ids(j)) if s == 1]
        if not idx:
            continue
        starts = out.start_logits[j, idx].log_softmax(-1).numpy()
        ends = out.end_logits[j, idx].log_softmax(-1).numpy()
        scores = starts[:, None] + ends[None, :]
        d = np.arange(len(idx))
        dist = d[None, :] - d[:, None]
        scores[(dist < 0) | (dist >= 25)] = -np.inf
        s, e = np.unravel_index(scores.argmax(), scores.shape)
        if scores[s, e] > best[0]:
            a = offsets[j][idx[s]][0]
            b = offsets[j][idx[e]][1]
            best = (float(scores[s, e]), j, (a, b))
    _, j, (a, b) = best
    return j, passages[j][a:b], a, b


def token_f1(a, b):
    def terms(t):
        return re.findall("[a-z0-9]+", t.lower())

    x, y = terms(a), terms(b)
    return 2 * sum((Counter(x) & Counter(y)).values()) / max(1, len(x) + len(y))


cases = []
for n, q in enumerate(queries):
    query = q["question"]
    gold = set(q["gold_doc_ids"])
    baseline = [
        corpus[i]["doc_id"]
        for i in rank_indices(doc.scores(query), len(corpus), positive_only=True)
    ]
    first = [ids[i] for i in rank_indices(bm.scores(query), 30, positive_only=True)]
    second = [ids[i] for i in rank_indices(dense[n], 30)]
    ranked = [loc[key] for key, _ in rrf_fuse([first, second])]
    chosen = []
    docs = []
    for i in ranked:
        key = chunks[i]["doc_id"]
        if key not in docs:
            docs.append(key)
            chosen.append(i)
    j, pred, a, b = span(query, [texts[i] for i in chosen[:3]])
    cited = chunks[chosen[j]]
    assert pred.strip() and pred in cited["text"]
    cases.append(
        dict(
            id=q["query_id"],
            gold=sorted(gold),
            doc_rank=baseline[:5],
            hybrid_rank=docs[:5],
            citation=cited["chunk_id"],
            offsets=[a, b],
            citation_in_gold=cited["doc_id"] in gold,
            token_f1=token_f1(pred, q["reference_answer"]),
            bm25_recall5=retrieval_metrics(baseline, gold, [5])["recall@5"],
            recall5=retrieval_metrics(docs, gold, [5])["recall@5"],
        )
    )
    print(q["query_id"], cases[-1]["token_f1"], flush=True)
summary = {
    k: mean(c[k] for c in cases)
    for k in ("bm25_recall5", "recall5", "citation_in_gold", "token_f1")
}
offline = {}
for f in sorted((base / "results").glob("*/report.json")):
    r = json.loads(f.read_text())
    if r["provider"] == "offline" and r["n_queries"] == 30:
        offline[r["mode"]] = {
            k: r["metrics"][k] for k in ("recall@5", "ndcg@5", "abstention_rate")
        }
        offline[r["mode"]]["errors"] = r["n_errors"]
print(summary)
Path("rag.json").write_text(
    json.dumps(dict(metrics=summary, cases=cases, offline=offline), indent=2)
)
