"""Optional ONNX classifier. Fails closed until verified model artifacts exist."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
import numpy as np
from PIL import Image
from .preprocess import preprocess


class ModelUnavailable(RuntimeError):
    pass


def _softmax(logits: np.ndarray, temperature: float) -> np.ndarray:
    z = np.asarray(logits, dtype=np.float64) / temperature
    z -= z.max(axis=1, keepdims=True)
    exp = np.exp(z)
    return exp / exp.sum(axis=1, keepdims=True)


class OnnxClassifier:
    def __init__(self, artifacts_dir: str | Path, expected_labels: list[str]):
        self.artifacts_dir = Path(artifacts_dir)
        self.expected_labels = expected_labels
        self.session: Any = None
        self.labels: list[str] = []
        self.temperature = 1.0
        self.tau = 0.5
        self.model_version = ""
        self.load_error: str | None = None
        self._load()

    @property
    def available(self) -> bool:
        return self.session is not None and self.load_error is None

    def _load(self) -> None:
        model = self.artifacts_dir / "model.onnx"
        labels_path = self.artifacts_dir / "labels.json"
        calibration_path = self.artifacts_dir / "calibration.json"
        missing = [p.name for p in (model, labels_path, calibration_path) if not p.is_file()]
        if missing:
            self.load_error = "Missing artifacts: " + ", ".join(missing)
            return
        try:
            import onnxruntime as ort
            self.labels = json.loads(labels_path.read_text(encoding="utf-8"))
            calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
            if self.labels != self.expected_labels:
                raise ValueError("labels.json must exactly match taxonomy class order")
            self.temperature = float(calibration["temperature"])
            self.tau = float(calibration["tau"])
            self.model_version = str(calibration.get("model_version", ""))
            if not np.isfinite(self.temperature) or self.temperature <= 0:
                raise ValueError("temperature must be finite and greater than zero")
            if not np.isfinite(self.tau) or not (0 <= self.tau <= 1 or self.tau == 1.01):
                raise ValueError("tau must be between 0 and 1, or exactly 1.01 for always-abstain")
            if not self.model_version:
                raise ValueError("calibration.json must name model_version")
            self.session = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])
            if not self.session.get_inputs() or not self.session.get_outputs():
                raise ValueError("ONNX model has no input/output")
        except Exception as exc:  # remain unavailable rather than serving unverified predictions
            self.session = None
            self.load_error = f"Artifact load failed: {type(exc).__name__}: {exc}"

    def predict(self, image: Image.Image) -> dict[str, Any]:
        if not self.available:
            raise ModelUnavailable(self.load_error or "Model artifacts are unavailable")
        tensor = preprocess(image)
        input_name = self.session.get_inputs()[0].name
        output_name = self.session.get_outputs()[0].name
        logits = np.asarray(self.session.run([output_name], {input_name: tensor})[0])
        if logits.shape != (1, len(self.labels)):
            raise ModelUnavailable(f"Expected logits shape (1, {len(self.labels)}), got {logits.shape}")
        if not np.isfinite(logits).all():
            raise ModelUnavailable("Model returned non-finite logits; refusing to issue a prediction")
        probs = _softmax(logits, self.temperature)[0]
        index = int(np.argmax(probs))
        confidence = float(probs[index])
        predictions = [{"item": self.labels[int(i)], "prob": float(probs[i])}
                       for i in np.argsort(-probs, kind="stable")[:3]]
        if confidence < self.tau:
            return {
                "status": "abstain", "item": None, "predicted_item": self.labels[index],
                "confidence": confidence, "threshold": self.tau, "model_version": self.model_version,
                "predictions": predictions, "abstain": True, "tau": self.tau,
                "message": "Confidence is below the calibrated threshold. Retake the photo or choose the item manually.",
            }
        return {
            "status": "ok", "item": self.labels[index], "confidence": confidence,
            "threshold": self.tau, "model_version": self.model_version,
            "predictions": predictions, "abstain": False, "tau": self.tau,
        }
