# Three model evaluations and a drawing review

Run the [reader](https://saumyadeep-gain.onrender.com/models/rag.html), inspect [speech errors](https://saumyadeep-gain.onrender.com/models/speech.html), or compare [image transformations](https://saumyadeep-gain.onrender.com/models/vision.html). The separate [Sitefold exercise](https://saumyadeep-gain.onrender.com/sitefold-review.html) uses a fictional project and keeps the review result in the browser. Its timer and click count are product instrumentation. No professional user study is claimed.

## Evidence retrieval

The browser reranks up to 12 sentences with a 65 → 48 → 20 → 1 network. It compares the winning score with all alternatives and a zero-logit abstention option. Training used the official SQuAD 2.0 train partition. Articles with index divisible by ten were reserved for checkpoint selection and calibration. The loss excludes answerable examples without a correct candidate. There were 111,692 fit and 12,556 calibration questions after filtering. The full official development evaluation includes failures to retrieve any evidence.

A supported hit must cover a reference text span in its original paragraph. Overall accuracy counts supported hits and correct refusals together. Precision counts correct hits among all returned answers, including answers to impossible questions in its denominator.

| Mode | Evidence hits / 5,928 | Rejected / 5,945 | Accepted precision | Overall |
| --- | ---: | ---: | ---: | ---: |
| Original default | 4,566 | 441 | 40.80% | 42.17% |
| Previous tree gate | 3,092 | 3,633 | See prior study | 56.64% |
| New balanced | 2,941 | 4,219 | 61.54% | 60.30% |
| New strict | 1,539 | 5,274 | 68.52% | 57.38% |
| New high recall | 4,732 | 857 | 43.77% | 47.07% |

Balanced maximises support recall plus unsupported rejection on calibration articles. Strict uses the 90th percentile of negative calibration scores. High recall uses the 3.5th percentile of answerable calibration scores. The optional wider-coverage point was added after inspecting the first results. Its threshold was calculated on train-only calibration articles with candidates and targets 56% supported hits there.

The comparison uses a repeatedly evaluated development set. It measures sentence selection, not free-form factual accuracy. On the separate 30-question RAGBench sample, ungated lookup returned 22 paired documents and 0.267 token F1. Balanced mode answered only two and scored 0.022 including abstentions. Long domain questions need separate calibration. See [previous gate](../models/rag_upgrade/SELECTIVE_READER.md) and [full results](../../web/models/rag-v2.json).

## Speech archive

The [Speech Accent Archive](https://accent.gmu.edu/about/) groups recordings of a common English passage. The six archive categories are English, Spanish, Arabic, Mandarin, French and Korean. Use the archive for noncommercial academic work under its applicable terms. No human assessment or demographic inference is intended.

The 72 test and 48 validation filenames match the acoustic study exactly. We retained its 192 training recordings and added 180 others. Training counts were 85, 85, 82, 45, 43 and 32. Audio was converted to mono at 16 kHz. Exact waveform duplicates were checked before fitting. Numbered filenames approximate independent speakers. Recording equipment, location and speaker identity are not independently verified.

Thirty candidate combinations were compared on validation macro F1. The winner used standardisation, unit normalisation and class-balanced logistic regression on mean and standard deviation pooled from frozen [WavLM Base Plus](https://huggingface.co/microsoft/wavlm-base-plus) layers 3, 6 and 9 for a four-second crop starting near speech onset. It scored **57/72 (79.17%)**, macro F1 0.770. The 95% Wilson interval is 68.43–86.95%. French-labelled recall was 3/12. The earlier acoustic and [WavLM](../../web/models/speech-continuation.html) runs scored 20/72 and 52/72. The latter's separate stress cohort is not reserved here. There is no new external-corpus claim. [Confusion matrix](../../web/models/speech-v2.json).

## Generated-face detection

A fixed, equally weighted ensemble combines 120 extremely randomised trees on residual features with a regularised logistic model on residual and frequency features. The comparison uses a 0.50 cutoff throughout. Fit data comprise 6,144 images from the 140K real/StyleGAN and DeepFakeFace wiki/text-to-image sources. Every fourth training image also has a resized and JPEG-compressed variant. All inpainting examples were withheld from fitting. This tests another synthesis workflow within DeepFakeFace. It does not establish transfer across every generator family.

| Evaluation | Previous mixed | New model | Previous after resize + JPEG | New after resize + JPEG |
| --- | ---: | ---: | ---: | ---: |
| Real / StyleGAN | 65.53% | 75.88% | 63.09% | 64.65% |
| Wiki / text-to-image | 71.68% | 91.89% | 51.76% | 84.08% |
| Wiki / inpainting | 61.91% | 75.49% | 49.90% | 59.77% |

Each row contains 512 real and 512 generated images. The last two use the same real images, giving 2,560 distinct images overall. Exact normalised RGB duplicates are removed. DeepFakeFace splitting uses the filename prefix as a source identifier. Identity and near-duplicate separation across unrelated archives cannot be guaranteed. Resolution, acquisition and codec artefacts may explain some separation. The test reduces 256 px images to 192 px, restores to 256 px and applies JPEG quality 85.

A follow-up checked 256 additional source IDs using corresponding wiki, text-to-image and inpainted files. One duplicate group was excluded from 320 candidates before selecting the first 256 eligible groups in deterministic hash order. Inpainting accuracy improved from 59.57% to 75.78% on these matched examples. Compressed accuracy reached 58.40%. Do not use model scores for authentication or decisions about people. [Full metrics](../../web/models/vision-v2.json) · [Matched checks](../../web/models/vision-paired.json).

## Reproduce locally

Use Python 3.12, Node 22+ and the packages in [requirements.txt](requirements.txt). Run from an empty private working directory outside version control. Set ROOT to the absolute path of this repository. Obtain datasets only when authorised. Model files, source media, features and per-record outputs should stay outside the public repository. Start with empty caches for every new dataset or preprocessing change.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
SRC="$ROOT/studies/round2"
OUT="$ROOT/web/models"
python -m pip install -r "$SRC/requirements.txt"

# SQuAD files and the three RAGBench samples described in studies/validation.md.
node "$SRC/features.js" train-v2.0.json
python "$SRC/ranker.py" "$OUT/evidence-net.js"
python "$SRC/calibrate.py" "$OUT/evidence-net.js"
node "$SRC/evaluate-v2.js" dev-v2.0.json RAW

# Use archive0.parquet to archive2.parquet as pinned in studies/models/prepare.py.
# Place the WavLM Base Plus config.json and pytorch_model.bin in wavlm/.
python "$SRC/audio.py"
python "$SRC/wav.py"
python "$SRC/speech.py" "$OUT/speech-v2.json"

# Prepare faceA.parquet to faceD.parquet using the same pinned shard map.
V="$ROOT/studies/models/vision_upgrade"
python "$V/spectrum.py"
python "$V/fit_spectrum.py"
python "$V/mixed.py" mixed-results.json
python "$SRC/face.py"
python "$SRC/face_fit.py" . "$OUT/vision-v2.json"
python "$SRC/paired.py" . "$OUT/vision-paired.json"
```

Use [wiki](https://huggingface.co/datasets/34data/v15-human-img-deepfakeface-wiki), [text-to-image](https://huggingface.co/datasets/34data/v15-human-img-deepfakeface-text2img) and [inpainting](https://huggingface.co/datasets/34data/v15-human-img-deepfakeface-inpainting) data.parquet mirrors named wiki.parquet, text2img.parquet and inpaint.parquet in that directory. See [dataset versions](../models/prepare.py) and [prior evaluation](../validation.md). RAGBench inputs are finance_10.json, legal_10.json and biomedical_10.json. Check the licence of each source independently.

For local inference, run `python "$SRC/predict.py" image sample.jpg` or `python "$SRC/predict.py" speech reading.wav` from the directory containing your own checkpoints. Only load trusted joblib files. Use the same reading passage for the speech exercise. The public speech and image pages display aggregate results, while the RAG page runs the model in the browser.
