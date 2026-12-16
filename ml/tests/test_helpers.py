"""Synthetic inputs here test functions only; they are not project metrics or data."""
import numpy as np
from PIL import Image
from backend.app.preprocess import preprocess
from ml.src.calibration import ece, fit_temperature, softmax, wilson_interval, cluster_bootstrap_ci


def test_preprocess_shape_and_type():
    image = Image.new("RGB", (320, 200), color=(120, 80, 30))
    out = preprocess(image)
    assert out.shape == (1, 3, 224, 224)
    assert out.dtype == np.float32
    assert np.isfinite(out).all()


def test_softmax_and_temperature_are_well_formed():
    logits = np.array([[3.0, 0.0], [0.0, 2.0], [1.0, 0.0], [0.0, 1.0]])
    labels = np.array([0, 1, 1, 1])
    assert np.allclose(softmax(logits, 1.0).sum(axis=1), 1.0)
    temperature = fit_temperature(logits, labels)
    assert temperature > 0
    assert ece(softmax(logits, temperature), labels) >= 0


def test_intervals_are_finite_and_object_cluster_bootstrap_runs():
    low, high = wilson_interval(8, 10)
    assert 0 <= low <= high <= 1
    low, high = cluster_bootstrap_ci([1, 0, 1, 1], ["obj-a", "obj-a", "obj-b", "obj-c"], n_boot=50, seed=7)
    assert 0 <= low <= high <= 1
