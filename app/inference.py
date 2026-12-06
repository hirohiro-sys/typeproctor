"""
학습 노트북이 저장한 모델로 추론한다.

TensorFlow 없이 NumPy 만으로 Siamese MLP 의 임베딩을 계산한다.
(노트북에서 Keras 출력과 NumPy 출력이 같다는 것을 확인했다: metrics.json 의 numpy_vs_keras_max_abs_diff)
-> Docker 이미지가 가볍고, M1 Mac 이나 TensorFlow 버전 차이로 모델을 못 읽는 문제가 없다.
"""
from __future__ import annotations

import json
import os
from typing import List, Sequence

import numpy as np

from common.features import Scaler, events_to_features

MODEL_DIR = os.environ.get("MODEL_DIR", os.path.join(os.path.dirname(__file__), "..", "models"))


class Verifier:
    def __init__(self, model_dir: str = MODEL_DIR):
        self.config = json.load(open(os.path.join(model_dir, "config.json"), encoding="utf-8"))
        self.scaler = Scaler.from_json(open(os.path.join(model_dir, "scaler.json"), encoding="utf-8").read())
        w = np.load(os.path.join(model_dir, "embedding_weights.npz"))
        n = self.config["n_layers"]
        self.layers = [(w[f"W{i}"], w[f"b{i}"]) for i in range(n)]
        curve_path = os.path.join(model_dir, "threshold_curve.json")
        self.curve = json.load(open(curve_path, encoding="utf-8")) if os.path.exists(curve_path) else None

    # ---------------------------------------------------------- 임베딩
    def embed(self, feature_rows: Sequence[Sequence[float]]) -> np.ndarray:
        h = self.scaler.transform(feature_rows).astype("float64")
        for i, (W, b) in enumerate(self.layers):
            h = h @ W + b
            if i < len(self.layers) - 1:
                h = np.maximum(h, 0.0)              # ReLU (마지막 층은 선형)
        return h / (np.linalg.norm(h, axis=1, keepdims=True) + 1e-9)   # UnitNormalization

    def make_template(self, feature_rows: Sequence[Sequence[float]]) -> List[float]:
        t = self.embed(feature_rows).mean(axis=0)
        return (t / (np.linalg.norm(t) + 1e-9)).tolist()

    def distance(self, template: Sequence[float], feature_row: Sequence[float]) -> float:
        q = self.embed([feature_row])[0]
        return float(np.linalg.norm(q - np.asarray(template)))

    @staticmethod
    def features(events) -> List[float]:
        return events_to_features(events)

    # ---------------------------------------------------------- 임계값 곡선
    def rates_at(self, threshold: float):
        """노트북에서 저장한 테스트 10명의 점수로, 임계값별 본인 거부율/타인 통과율을 계산."""
        if not self.curve:
            return None
        genuine = np.asarray(self.curve["genuine"])
        impostor = np.asarray(self.curve["impostor"])
        return {"frr": float((genuine > threshold).mean()), "far": float((impostor <= threshold).mean())}
