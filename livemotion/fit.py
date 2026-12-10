"""Reproduce the approved 2018 fit. Run via python -m livemotion.fit."""
import argparse
import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .data import FINAL, NAMES, REVISION, events, features, hashes, open_play
from .model import MODEL_PATH


def fit(cache):
    vectors, labels, matches = [], [], []
    historical_ids = sorted(int(key) for key in hashes() if int(key) != FINAL)
    for match_id in historical_ids:
        for event in events(match_id, cache):
            if open_play(event):
                vector = features(event)
                if vector is not None:
                    vectors.append(vector)
                    labels.append(int(event["shot"]["outcome"]["name"] == "Goal"))
                    matches.append(match_id)
    x, y, groups = np.asarray(vectors), np.asarray(labels), np.asarray(matches)
    split = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train, test = next(split.split(x, y, groups))
    metrics = {}
    fitted = {}
    for name, data in (("contextual", x), ("geometric", x[:, :3])):
        pipeline = make_pipeline(StandardScaler(), LogisticRegression(solver="lbfgs", max_iter=1000))
        pipeline.fit(data[train], y[train])
        probabilities = pipeline.predict_proba(data[test])[:, 1]
        metrics[name] = {
            "brier": brier_score_loss(y[test], probabilities),
            "log_loss": log_loss(y[test], probabilities),
            "roc_auc": roc_auc_score(y[test], probabilities),
        }
        if name == "contextual":
            scaler, regression = pipeline.steps[0][1], pipeline.steps[1][1]
            fitted.update(features=list(NAMES), mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(),
                          coefficients=regression.coef_[0].tolist(), intercept=regression.intercept_[0])
    fitted.update(revision=REVISION, source="StatsBomb Open Data, FIFA World Cup 2018 (43/3)",
                  numpy=np.__version__, sklearn=sklearn.__version__, metrics=metrics,
                  split_seed=42, test_fraction=0.25, regularization="L2, C=1")
    for name, indices in (("train", train), ("test", test)):
        fitted[name] = dict(matches=np.unique(groups[indices]).tolist(), shots=len(indices),
                            goals=int(y[indices].sum()))
    return fitted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("data/cache"))
    parser.add_argument("--out", type=Path, default=MODEL_PATH)
    args = parser.parse_args()
    model = fit(args.cache)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(model, indent=2, allow_nan=False) + "\n")
    print(json.dumps(model["metrics"], indent=2))


if __name__ == "__main__":
    main()
