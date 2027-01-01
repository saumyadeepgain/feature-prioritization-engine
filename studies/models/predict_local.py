"""Load a trained head and matching frozen backbone, then score a local file."""

import argparse
import json
import sys
from pathlib import Path
import torch


def run(task, path):
    torch.set_num_threads(1)
    state = torch.load(task + ".pt", weights_only=True, map_location="cpu")
    if task == "speech":
        import numpy as np
        from scipy.signal import resample_poly
        import soundfile as sf

        sys.path.insert(0, str(Path("accent-detection-gop-main").resolve()))
        from src.config import Config
        from src.model import build_model

        cfg = Config.from_dict(state["config"])
        model = build_model(cfg, len(state["labels"])).eval()
        model.pooling.load_state_dict(state["pooling"])
        model.head.load_state_dict(state["head"])
        x, sr = sf.read(path, dtype="float32", always_2d=True)
        x = resample_poly(x.mean(1), 16000, sr)
        if len(x) <= 48000:
            raise ValueError("Use a clip longer than three seconds.")
        waves = []
        for start in np.linspace(0, len(x) - 48000, 5).astype(int)[1:-1]:
            v = x[start : start + 48000]
            if v.std() <= 1e-4:
                raise ValueError("A selected window is silent.")
            waves.append((v - v.mean()) / v.std())
        scores = model(torch.tensor(np.stack(waves)))["logits"].mean(0).softmax(0)
        return dict(zip(state["labels"], scores.tolist()))
    import torchvision.transforms as T
    from PIL import Image

    with Image.open(path) as im:
        x = T.Compose(
            [
                T.Resize((128, 128)),
                T.ToTensor(),
                T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ]
        )(im.convert("RGB")).unsqueeze(0)
    if task == "vision":
        sys.path.insert(0, str(Path("deepfake-detector-main").resolve()))
        from model import DeepfakeDetector

        model = DeepfakeDetector().eval()
        model.classifier.load_state_dict(state["state"])
        return {"generated_score": model(x).sigmoid().item()}
    sys.path.insert(0, str(Path("multimodal-image-captioning-main").resolve()))
    from src.model import ImageCaptioningModel
    from src.dataset import Vocabulary

    vocab = Vocabulary.from_dict(state["vocab"])
    model = ImageCaptioningModel(**state["config"]).eval()
    missing, extra = model.load_state_dict(state["state"], strict=False)
    if extra or any(not k.startswith("encoder.resnet.") for k in missing):
        raise ValueError("Unexpected caption checkpoint keys")
    features = model.encode(images=x)
    ids = torch.tensor([[vocab.start_idx]])
    for _ in range(18):
        logits = model.decoder(features, ids)
        token = logits[:, -1].argmax(-1, keepdim=True)
        if token.item() == vocab.end_idx:
            break
        ids = torch.cat((ids, token), dim=1)
    return {"caption": " ".join(vocab.decode(ids[0].tolist()))}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", choices=["speech", "vision", "caption"])
    p.add_argument("path")
    args = p.parse_args()
    with torch.no_grad():
        print(json.dumps(run(args.task, args.path), indent=2))
