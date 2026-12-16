"""Temperature scaling and selective-classification metrics from role B's plan.

These functions need held-out, human-labelled calibration logits. Nothing is run
against the current repository because the photo benchmark and model do not exist.
"""
from __future__ import annotations
import numpy as np
from scipy.optimize import minimize_scalar


def softmax(logits, temperature=1.0):
    z = np.asarray(logits, dtype=np.float64) / float(temperature)
    if z.ndim != 2 or z.shape[0] == 0 or temperature <= 0:
        raise ValueError("logits must be a non-empty 2-D array and temperature > 0")
    z -= z.max(axis=1, keepdims=True)
    exp = np.exp(z)
    return exp / exp.sum(axis=1, keepdims=True)


def nll(logits, labels, temperature):
    labels = np.asarray(labels, dtype=int)
    probs = softmax(logits, temperature)
    if len(labels) != len(probs) or np.any(labels < 0) or np.any(labels >= probs.shape[1]):
        raise ValueError("labels must match rows of logits and be valid class indices")
    return float(-np.mean(np.log(probs[np.arange(len(labels)), labels] + 1e-12)))


def fit_temperature(logits, labels):
    """Fit one scalar T>0 by minimising NLL on calibration data only."""
    logits = np.asarray(logits)
    labels = np.asarray(labels, dtype=int)
    if logits.ndim != 2 or len(logits) != len(labels) or not len(labels):
        raise ValueError("provide non-empty 2-D logits and a label for every row")
    result = minimize_scalar(
        lambda log_t: nll(logits, labels, float(np.exp(log_t))),
        bounds=(np.log(0.05), np.log(10.0)), method="bounded",
    )
    if not result.success:
        raise RuntimeError(f"temperature fit failed: {result.message}")
    return float(np.exp(result.x))


def ece(probs, labels, n_bins=10):
    probs = np.asarray(probs, dtype=float)
    labels = np.asarray(labels, dtype=int)
    if probs.ndim != 2 or len(probs) != len(labels) or not len(labels) or n_bins < 1:
        raise ValueError("invalid probability matrix, labels or n_bins")
    conf = probs.max(axis=1)
    correct = (probs.argmax(axis=1) == labels).astype(float)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (conf > lo) & (conf <= hi)
        if mask.any():
            total += mask.mean() * abs(correct[mask].mean() - conf[mask].mean())
    return float(total)


def choose_tau(probs, labels, target_acc=0.95, min_answered=30):
    """Lowest confidence cutoff reaching target selective accuracy; 1.01 means none."""
    probs = np.asarray(probs, dtype=float)
    labels = np.asarray(labels, dtype=int)
    if probs.ndim != 2 or len(probs) != len(labels) or not len(labels):
        raise ValueError("invalid probability matrix or labels")
    conf, pred = probs.max(axis=1), probs.argmax(axis=1)
    order = np.argsort(-conf)
    correct = (pred[order] == labels[order]).astype(float)
    cumulative_accuracy = np.cumsum(correct) / np.arange(1, len(correct) + 1)
    valid = np.flatnonzero((cumulative_accuracy >= target_acc) & (np.arange(1, len(correct) + 1) >= min_answered))
    return float(conf[order[valid[-1]]]) if len(valid) else 1.01


def selective_stats(probs, labels, tau):
    probs = np.asarray(probs, dtype=float)
    labels = np.asarray(labels, dtype=int)
    conf, pred = probs.max(axis=1), probs.argmax(axis=1)
    answered = conf >= tau
    wrong = answered & (pred != labels)
    return {
        "coverage": float(answered.mean()),
        "selective_accuracy": float((pred[answered] == labels[answered]).mean()) if answered.any() else float("nan"),
        "confident_wrong_rate": float(wrong.mean()),
        "answered": int(answered.sum()),
        "total": int(len(labels)),
    }


def risk_coverage(probs, labels):
    probs = np.asarray(probs, dtype=float)
    labels = np.asarray(labels, dtype=int)
    conf, pred = probs.max(axis=1), probs.argmax(axis=1)
    order = np.argsort(-conf)
    correct = (pred[order] == labels[order]).astype(float)
    k = np.arange(1, len(correct) + 1)
    return k / len(correct), 1.0 - np.cumsum(correct) / k


def wilson_interval(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return float(centre - half), float(centre + half)


def cluster_bootstrap_ci(values, groups, n_boot=2000, seed=0):
    """95% CI resampling whole physical objects, not correlated photo views."""
    values, groups = np.asarray(values, dtype=float), np.asarray(groups)
    if len(values) == 0 or len(values) != len(groups) or n_boot < 1:
        raise ValueError("values and groups must be non-empty and equal length")
    ids = np.unique(groups)
    sums = np.array([values[groups == group].sum() for group in ids])
    counts = np.array([(groups == group).sum() for group in ids])
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot, dtype=float)
    for i in range(n_boot):
        idx = rng.integers(0, len(ids), len(ids))
        means[i] = sums[idx].sum() / counts[idx].sum()
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))
