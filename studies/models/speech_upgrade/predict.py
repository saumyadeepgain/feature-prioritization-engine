"""Restore a private ridge classifier and score a permitted local recording offline."""

import argparse
from pathlib import Path

import numpy as np
from extract import WINDOWS, decode, digest, encoder, features
from train import classify


def predict(source, checkpoint, audio):
    with np.load(checkpoint, allow_pickle=False) as ckpt:
        if (
            str(ckpt["encoder"]) != digest(source / "wavlm/pytorch_model.bin")
            or int(ckpt["windows"]) != WINDOWS
        ):
            raise ValueError("The checkpoint uses a different encoder or window count.")
        scores = classify(ckpt, features(encoder(source), decode(audio)))
        return {
            str(tag): float(score)
            for tag, score in zip(ckpt["labels"], scores, strict=True)
        }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("audio", type=Path)
    args = cli.parse_args()
    print(
        "Archive grouping scores remain uncalibrated. They cannot establish identity, origin or proficiency."
    )
    for tag, score in predict(args.source, args.checkpoint, args.audio).items():
        print(f"{tag}  {score:.5f}")
