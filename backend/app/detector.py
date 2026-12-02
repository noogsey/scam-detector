"""Loads the trained model and turns its output into something explainable."""

import json
from dataclasses import dataclass
from functools import lru_cache

import joblib
import numpy as np

from app.config import settings

SAFE_BELOW = 0.30
SCAM_ABOVE = 0.70


@dataclass
class Prediction:
    probability: float
    verdict: str
    suspicious_terms: list[str]


class ModelNotTrained(RuntimeError):
    pass


class Detector:
    def __init__(self) -> None:
        if not settings.model_path.exists():
            raise ModelNotTrained(
                f"No model at {settings.model_path}. Run: python ml/download_data.py && python ml/train.py"
            )
        self.pipeline = joblib.load(settings.model_path)
        self.features = self.pipeline.named_steps["features"]
        self.coef = self.pipeline.named_steps["clf"].coef_[0]
        self.feature_names = self.features.get_feature_names_out()
        self.version = self._version()

    def _version(self) -> str:
        try:
            return json.loads(settings.metrics_path.read_text())["trained_at"]
        except (OSError, KeyError, ValueError):
            return "unknown"

    def predict(self, text: str) -> Prediction:
        p = float(self.pipeline.predict_proba([text])[0, 1])
        if p >= SCAM_ABOVE:
            verdict = "likely_scam"
        elif p >= SAFE_BELOW:
            verdict = "suspicious"
        else:
            verdict = "likely_safe"
        return Prediction(round(p, 4), verdict, self._top_terms(text))

    def _top_terms(self, text: str, k: int = 5) -> list[str]:
        """Words in this message that pushed the score most toward 'scam'.

        For a linear model, each feature's contribution is simply value * weight.
        """
        row = self.features.transform([text]).tocoo()
        contrib = row.data * self.coef[row.col]
        order = np.argsort(-contrib)
        terms: list[str] = []
        for i in order:
            if contrib[i] <= 0:
                break
            name = self.feature_names[row.col[i]]
            if name.startswith("word__"):
                terms.append(name.removeprefix("word__"))
            if len(terms) == k:
                break
        return terms


@lru_cache(maxsize=1)
def get_detector() -> Detector:
    return Detector()
