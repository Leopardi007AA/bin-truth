from pathlib import Path
import pytest
from PIL import Image
from backend.app.classifier import ModelUnavailable, OnnxClassifier


def test_classifier_is_unavailable_without_real_artifacts(tmp_path: Path):
    classifier = OnnxClassifier(tmp_path, ["paper", "cardboard"])
    assert classifier.available is False
    assert "Missing artifacts" in classifier.load_error
    with pytest.raises(ModelUnavailable):
        classifier.predict(Image.new("RGB", (10, 10)))
