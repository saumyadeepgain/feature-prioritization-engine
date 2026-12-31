#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
scripts="$(cd "$(dirname "$0")" && pwd)"
(
 cd agentic-rag-eval-pipeline-main
 python -m scripts.prepare_ragbench --corpus-out data/ragbench_corpus.jsonl --eval-out data/ragbench_eval.jsonl
 python -m scripts.retrieval_baseline
 FLAGS=(--provider offline --set tokens.encoding=approx --set ingestion.index_dir=.cache/offline-real --set cache.path=.cache/real.sqlite)
 python -m src.ingestion --corpus data/ragbench_corpus.jsonl "${FLAGS[@]}"
 for mode in naive hybrid hybrid_rerank agentic; do
   python -m src.run_eval --mode "$mode" --dataset data/ragbench_eval.jsonl "${FLAGS[@]}"
 done
 python -m pytest -q
)
python "$scripts/eval_rag.py"
