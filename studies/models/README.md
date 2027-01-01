# Model studies

[Updated evaluation](../validation.md) · The initial pilot results below are retained for comparison. The expanded caption viewer, six-label speech study, face transfer test and live neural reader are documented here.

These are small CPU experiments with the original project modules. The static web pages expose audit tools for saved test predictions. They do not accept uploads or call hosted services. The retrieval page also runs BM25 and sentence extraction on 12 project notes in the browser. The RAGBench work below runs separately in Python.

## Measured results

| Study | Train / validation / test | What was measured |
| --- | --- | --- |
| WavLM accent pilot | 21 / 6 / 8 speakers | 2 of 8 correct, 0.200 macro F1, 0.250 unweighted average recall |
| DenseNet-121 face classifier | 416 / 64 / 128 images | 88 of 128 correct, 0.778 ROC AUC, 0.722 F1 at 0.50 |
| ResNet-50 and Transformer captions | 320 / 64 / 96 images | BLEU-1 0.437, BLEU-4 0.089, CIDEr-D 0.184, ROUGE-L 0.334 |
| Extractive question answering | 30 questions, 89 document IDs | 17 paired citations, 0.047 mean token F1 against weak reference answers |

**What went wrong.** The accent model missed every Bengali-labelled test case. A constant label would score 4 of 8. The face model flagged 28 of 64 real photographs. The caption model produced an unknown token for 80 of 96 images. The hybrid reader often extracted short spans where the question required a calculation. These results expose failure modes and do not support decisions about people, authenticity, proficiency or factual accuracy.

## Run the studies

Use Python 3.12, Git and a new working directory. These commands assume a Unix shell starting in this folder. The preparation script retrieves pinned public repository revisions and public model files into that directory. Remove tasks from the commands to run individual studies. Several gigabytes of download and disk space are needed for the full set.

```bash
scripts="$PWD"
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.7.1 torchvision==0.22.1
python -m pip install -r requirements.txt
mkdir run && cd run
export TORCH_HOME="$PWD/torch" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 THREADS=1
python "$scripts/prepare.py" vision caption speech rag gop --data
python "$scripts/train_vision.py" vision
python "$scripts/train_vision.py" caption
python "$scripts/train_speech.py"
python "$scripts/eval_pronunciation.py"
bash "$scripts/run_rag.sh"
python "$scripts/export_web.py" ./derived
```

Before using `--data`, review the terms for the [140K face dataset](https://huggingface.co/datasets/TheKernel01/140k-Real-and-Fake-Faces), [Flickr8k](https://huggingface.co/datasets/jxie/flickr8k), [Speech Accent Archive](https://huggingface.co/datasets/utkarsh-mujumdar/speech_accent_archive_dataset), [SpeechOcean762](https://huggingface.co/datasets/mispeech/speechocean762) and [RAGBench](https://huggingface.co/datasets/rungalileo/ragbench). Public availability does not confer redistribution rights. The repository already bundles RAGBench samples. Keep downloads, features, raw traces and trained weights private. The exported web files have derived scores, model outputs and citation coordinates only. Use a fresh run directory after any change to data, models or preprocessing. The training scripts reuse their local feature caches.

The reported run used archives of the same four repositories, the pinned public dataset shards and frozen weights. The fresh Git checkout path in the helper is for reproduction. The RAG regression suite requires Git metadata. An archive without a commit failed that provenance assertion. A local Git snapshot of the archive passed all 118 tests. No external provider credentials were used. Static deployment consists of the entire web directory, preserving the relative links. No HTTP server is required for local review.

## Restore the trained components

The private checkpoint bundle holds the learned heads and caption vocabulary. Each experiment freezes its backbone. The checkpoints omit that backbone and optimizer state, so the instructions below restore inference rather than resume training. Use `prepare.py` without `--data` to fetch just repository code and pretrained weights. Run these commands from a clean directory with the three supplied checkpoint files, after setting the environment variables shown above. Substitute a non-sensitive input you have permission to process.

```bash
python "$scripts/prepare.py" vision caption speech
python "$scripts/predict_local.py" vision /path/to/image.jpg
python "$scripts/predict_local.py" caption /path/to/image.jpg
python "$scripts/predict_local.py" speech /path/to/audio.wav
```

All three checkpoint files reloaded successfully with local inputs. The first test face scored 0.78656 and the first test caption reproduced its stored sequence. Checksums for the supplied files are in the downloadable JSON reports. Retraining may change low-order floating point values and binary digests.

## Protocol and limitations

- **Speech.** [Accent detection](https://github.com/saumyadeepgain/accent-detection-gop) supplies the WavLM encoder, attentive statistics pooling and classifier. The Speech Accent Archive has one English reading per numbered file. Filename language labels are dataset groupings. They cannot identify a person’s origin or proficiency. Select all 18 Hindi and 17 Bengali files, check decoded waveform uniqueness, then shuffle within each group with seed 42. Hold out the first four in each group for test and the next three for validation. Extract three normalized 3-second windows per speaker after splitting. Freeze WavLM Base Plus and combine layers 6 and 9 equally. Train attention width 32 and head width 64 with AdamW for 30 epochs. Epoch 30 had the lowest speaker-level validation loss. Softmax follows averaging the three logit vectors. This does not validate the original seven-label setting.
- **Faces.** [Deepfake detector](https://github.com/saumyadeepgain/deepfake-detector) supplies DenseNet-121 and the binary head. Take the first 120 unique images per label from each of train shards 0 and 5 and the first 32 per label in each test shard. Deduplicate encoded bytes before splitting. Randomly assign 64 of the 480 training images to validation. Keep the ImageNet backbone in evaluation mode and train only the head with AdamW for 12 epochs. Epoch 9 had the lowest validation loss. The source has StyleGAN as the sole generated class. Subject overlap and near-duplicates were not audited.
- **Captions.** [Multimodal captioning](https://github.com/saumyadeepgain/multimodal-image-captioning) supplies model, vocabulary and metrics. Take the first 384 unique images from train shard 0, reserving its last 64 for validation. Use the first 96 unique test images. Both image pilots use 128 × 128 RGB images with ImageNet normalization. The frozen ResNet-50 outputs 16 spatial tokens. Train projection and a 2-layer, 4-head, 128-dimensional Transformer with a 433-token vocabulary from the training split. Select epoch 6 of 8 by validation loss. Use greedy decoding, at most 18 words, and all five human references per test image. The 16 attention values per token are last-layer head averages multiplied by 10,000 and rounded. Color ranges are rescaled per token.
- **Retrieval.** [Agentic RAG](https://github.com/saumyadeepgain/agentic-rag-eval-pipeline) ran all four modes on the pooled sample with its offline provider, 120 evaluations with no execution errors. Its agent uses deterministic heuristics. A separate local neural path employs 778 repository chunks, mean-pooled MiniLM-L6-v2 vectors truncated to 192 tokens, BM25 and reciprocal rank fusion of the top 30 candidates per retriever. Keep the first chunk per distinct document. DistilBERT SQuAD scores spans up to 25 tokens in the first three, with input truncated to 352 tokens. Every selected span matched its cited chunk at its reported character offsets. Mean recall@5 was 0.691 for this hybrid path and 0.771 for whole-document BM25. Chunking also differs, so the change cannot be attributed solely to the encoder. Paired IDs are approximate relevance labels. Token F1 uses lowercased alphanumeric terms and machine-generated references. No hosted generator, external judge or production service was evaluated.
- **Pronunciation.** The repository’s separate wav2vec2 XLSR-53 eSpeak CTC recognizer and Goodness of Pronunciation alignment scored 33 of 33 recordings, one per adult SpeechOcean762 test speaker. Iterate in file order and stop at the first 50-record batch boundary after reaching 32 unique eligible speakers. Use the supplied canonical ARPAbet phones through the project’s lexicon path. All 744 phones were mapped. Comparing the utterance score to the human total gave Pearson 0.5390 and Spearman 0.5393. The supplied pronunciations remove lexicon prediction errors from this check. There is no calibration or phone-level error-rate claim.

## Check the exported results

Run `python verify.py` from this folder to compare the four JSON downloads with the JavaScript payloads and recompute key metrics. If the bundle was extracted separately, use `python verify.py /path/to/web/models /path/to/checkpoints` to check all three SHA-256 digests as well. Verification passed for 262 exported cases and all three supplied checkpoints.
