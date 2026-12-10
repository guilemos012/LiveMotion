"""Contextual xG inference from portable, standardized logistic coefficients."""
import json
from math import exp, isfinite

from .data import NAMES, ROOT

MODEL_PATH = ROOT / "models/contextual.json"


def load_model(path=MODEL_PATH):
    from pathlib import Path

    model = json.loads(Path(path).read_text())
    if tuple(model["features"]) != NAMES:
        raise ValueError("Ordem de atributos incompatível com o modelo.")
    for key in ("mean", "scale", "coefficients"):
        if len(model[key]) != len(NAMES) or not all(map(isfinite, model[key])):
            raise ValueError(f"Parâmetro inválido no modelo: {key}")
    if min(model["scale"]) <= 0 or not isfinite(model["intercept"]):
        raise ValueError("Padronização ou intercepto inválido.")
    return model


def predict(model, vector):
    z = model["intercept"] + sum(
        coef * (x - mean) / scale
        for x, mean, scale, coef in zip(
            vector, model["mean"], model["scale"], model["coefficients"], strict=True
        )
    )
    if z >= 0:
        return 1 / (1 + exp(-z))
    odds = exp(z)
    return odds / (1 + odds)
