"""Fetch pinned public code, backbone weights and optional study data into a clean directory."""

import argparse, hashlib, subprocess
from pathlib import Path
import requests

repos = {
    "speech": ("accent-detection-gop", "0b223a648a9a3199eb2e5e23c269d6063ba456e8"),
    "caption": (
        "multimodal-image-captioning",
        "ceaedbb73a98b6a29d8cb811ab00ee193171e9c1",
    ),
    "vision": ("deepfake-detector", "7114594631e3e6682e4cc14cab76c1d414329c41"),
    "rag": ("agentic-rag-eval-pipeline", "4359b2fc9a56beaef943da6d66a10f78b64a670e"),
}
weights = {
    "wavlm": (
        "microsoft/wavlm-base-plus",
        "4c66d4806a428f2e922ccfa1a962776e232d487b",
        ["config.json", "pytorch_model.bin"],
    ),
    "gop": (
        "facebook/wav2vec2-xlsr-53-espeak-cv-ft",
        "2c733782da5604684829819a5eb744c193fe9398",
        ["config.json", "vocab.json", "pytorch_model.bin"],
    ),
    "reader": (
        "distilbert/distilbert-base-cased-distilled-squad",
        "564e9b582944a57a3e586bbb98fd6f0a4118db7f",
        [
            "config.json",
            "model.safetensors",
            "tokenizer.json",
            "tokenizer_config.json",
            "vocab.txt",
        ],
    ),
    "embed": (
        "sentence-transformers/all-MiniLM-L6-v2",
        "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
        [
            "config.json",
            "model.safetensors",
            "tokenizer.json",
            "tokenizer_config.json",
            "vocab.txt",
        ],
    ),
}
datasets = {
    "caption": (
        "jxie/flickr8k",
        "56f58c967835f7c508d684f36bd7897cca9d7634",
        {
            "flickrA": "train-00000-of-00002-2f8f6bfa852eac4b",
            "flickrB": "test-00000-of-00001-42a2661d12c73e48",
        },
    ),
    "vision": (
        "TheKernel01/140k-Real-and-Fake-Faces",
        "2abaf3c034ac29accfb36a6062a54a14823ee893",
        {
            "faceA": "test-00000-of-00002",
            "faceB": "test-00001-of-00002",
            "faceC": "train-00000-of-00006",
            "faceD": "train-00005-of-00006",
        },
    ),
    "speech": (
        "utkarsh-mujumdar/speech_accent_archive_dataset",
        "9e817a43be13d8a78f14880f5927d5b6270b11a4",
        {f"archive{i}": f"train-{i:05d}-of-00003" for i in range(3)},
    ),
    "gop": (
        "mispeech/speechocean762",
        "06385584fad212b26134c656fdd3ccf9f093f33e",
        {"gop": "test-00000-of-00001"},
    ),
}
checksums = {
    "wavlm/pytorch_model.bin": "3bb273a6ace99408b50cfc81afdbb7ef2de02da2eab0234e18db608ce692fe51",
    "gop/pytorch_model.bin": "04366b6c8d24099ef313cf02f0e58d26f5dddfda16edbfc8eb2c713d94a9f551",
    "torch/hub/checkpoints/resnet50-11ad3fa6.pth": "11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca",
    "torch/hub/checkpoints/densenet121-a639ec97.pth": "a639ec97d7c33b07ae66f0b5fb7d0192f95a3b11b7576c66c0126c2a727c4395",
}


def fetch(url, target):
    path = Path(target)

    def verify(p):
        if target in checksums:
            with p.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != checksums[target]:
                    raise RuntimeError("Unexpected digest for " + target)

    if path.exists():
        verify(path)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(path.suffix + ".part")
    print("Downloading", path, flush=True)
    with requests.get(url, stream=True, timeout=180) as r:
        r.raise_for_status()
        with partial.open("wb") as out:
            for chunk in r.iter_content(1024 * 1024):
                out.write(chunk)
    verify(partial)
    partial.rename(path)


def prepare(task, data):
    repo, rev = repos["speech" if task == "gop" else task]
    folder = Path(repo + "-main")
    if not folder.exists():
        subprocess.run(
            [
                "git",
                "clone",
                "--no-checkout",
                "https://github.com/saumyadeepgain/" + repo + ".git",
                str(folder),
            ],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(folder), "checkout", "--detach", rev], check=True
        )
    if (
        subprocess.check_output(
            ["git", "-C", str(folder), "rev-parse", "HEAD"], text=True
        ).strip()
        != rev
    ):
        raise RuntimeError("Wrong revision in " + str(folder))
    if task in ("vision", "caption"):
        filename = (
            "densenet121-a639ec97.pth" if task == "vision" else "resnet50-11ad3fa6.pth"
        )
        fetch(
            "https://download.pytorch.org/models/" + filename,
            "torch/hub/checkpoints/" + filename,
        )
    for model in {"rag": ["embed", "reader"], "gop": ["gop"], "speech": ["wavlm"]}.get(
        task, []
    ):
        source, version, files = weights[model]
        for name in files:
            fetch(
                f"https://huggingface.co/{source}/resolve/{version}/{name}",
                f"{model}/{name}",
            )
    if data and task in datasets:
        source, version, files = datasets[task]
        for target, filename in files.items():
            fetch(
                f"https://huggingface.co/datasets/{source}/resolve/{version}/data/{filename}.parquet?download=true",
                target + ".parquet",
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tasks", choices=[*repos, "gop"], nargs="+")
    p.add_argument(
        "--data",
        action="store_true",
        help="Also download selected public research datasets. Review the original terms before using.",
    )
    args = p.parse_args()
    for item in args.tasks:
        prepare(item, args.data)
