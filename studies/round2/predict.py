"""Local educational use only. Supply checkpoints you built or obtained from a trusted source."""

import argparse
import json
from pathlib import Path

import joblib


def run(args):
    if args.task == "image":
        from face import decode, vector
        from face_fit import predict

        im, _ = decode(args.input.read_bytes())
        model = joblib.load("face.joblib")
        score = float(predict(model, vector(im)[None])[0])
        return {
            "generatedScore": score,
            "flagged": score >= 0.5,
            "caveat": "Uncalibrated experimental signal for this dataset. Cannot authenticate an image.",
        }
    if args.task == "speech":
        from audio import crop, descriptor, load
        from speech import scores, views
        from wav import encode, encoder

        record = load(args.input)
        info = joblib.load("speech.joblib")
        w = encode(encoder(), crop(record)[None])
        x = descriptor(record)[None]
        vote = scores(info["models"], views(x, w))[0]
        return {
            "closestArchiveGroup": info["labels"][int(vote.argmax())],
            "relativeScores": dict(zip(info["labels"], map(float, vote))),
            "caveat": "For the shared archive reading exercise only. Scores are not probabilities or measures of fluency, origin or identity.",
        }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("task", choices=["image", "speech"])
    p.add_argument("input", type=Path)
    print(json.dumps(run(p.parse_args()), indent=2))
