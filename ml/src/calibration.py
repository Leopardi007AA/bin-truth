"""Calibration and selective-classification primitives.

Fit only on held-out, human-labelled calibration data. Synthetic arrays in the
software tests are not benchmark data and provide no model-performance evidence.
All undefined statistics return None, so callers can serialize strict JSON null.
"""
from __future__ import annotations

from numbers import Integral, Real

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import logsumexp

ABSTAIN_TAU = 1.01


def _positive_real(value, name):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite positive number")
    value = float(value)
    if not np.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a finite positive number")
    return value


def _positive_integer(value, name):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return int(value)


def validate_logits(logits):
    """Return a non-empty, finite real N x K matrix without mutating the input."""
    raw = np.asarray(logits)
    if raw.dtype.kind not in "iuf" or raw.ndim != 2 or min(raw.shape, default=0) < 1:
        raise ValueError("logits must be a non-empty 2-D real numeric matrix")
    out = raw.astype(np.float64, copy=False)
    if not np.isfinite(out).all():
        raise ValueError("logits must contain only finite values")
    return out


def validate_labels(labels, n_rows, n_classes):
    """Reject floats, booleans, strings and out-of-range class indices."""
    if isinstance(labels, (list, tuple)) and any(isinstance(v, (bool, np.bool_)) for v in labels):
        raise ValueError("labels must be integer indexes, not booleans")
    out = np.asarray(labels)
    if out.ndim != 1 or out.dtype.kind not in "iu" or len(out) != n_rows:
        raise ValueError("labels must be a 1-D integer array with one index per row")
    if np.any(out < 0) or np.any(out >= n_classes):
        raise ValueError("labels contain an out-of-range class index")
    return out.astype(np.int64, copy=False)


def validate_probabilities(probs, labels=None):
    out = validate_logits(probs)
    if np.any(out < 0) or np.any(out > 1) or not np.allclose(
        out.sum(axis=1), 1.0, atol=1e-8, rtol=1e-7
    ):
        raise ValueError("probability rows must be in [0, 1] and sum to one")
    if labels is None:
        return out
    return out, validate_labels(labels, len(out), out.shape[1])


def validate_groups(groups, n_rows):
    """Object IDs must be nonmissing scalar strings or integers (never pickle)."""
    raw = np.asarray(groups)
    if raw.ndim != 1 or len(raw) != n_rows:
        raise ValueError("groups must be a 1-D array with one object ID per row")
    ids = []
    for value in raw.tolist():
        if isinstance(value, bool) or not isinstance(value, (str, Integral)):
            raise ValueError("object IDs must be nonmissing strings or integers")
        text = str(value).strip()
        if not text or text.lower() in {"nan", "none", "null"}:
            raise ValueError("object IDs must not be blank or missing")
        ids.append(text)
    return np.asarray(ids, dtype=str)


def validate_tau(tau):
    if isinstance(tau, (bool, np.bool_)) or not isinstance(tau, Real):
        raise ValueError("tau must be in [0, 1], or 1.01 for always abstain")
    tau = float(tau)
    if not np.isfinite(tau) or not (0 <= tau <= 1 or tau == ABSTAIN_TAU):
        raise ValueError("tau must be in [0, 1], or 1.01 for always abstain")
    return tau


def _scaled_logits(logits, temperature):
    logits = validate_logits(logits)
    temperature = _positive_real(temperature, "temperature")
    # Row centering avoids overflow from a large common additive offset.
    with np.errstate(over="ignore", invalid="ignore"):
        scaled = (logits - logits.max(axis=1, keepdims=True)) / temperature
    if not np.isfinite(scaled).all():
        raise ValueError("logit dynamic range is not representable at this temperature")
    return scaled


def softmax(logits, temperature=1.0):
    z = _scaled_logits(logits, temperature)
    return np.exp(z - logsumexp(z, axis=1, keepdims=True))


def nll(logits, labels, temperature=1.0):
    """Stable logit NLL, without clipping or adding epsilon to probabilities."""
    z = _scaled_logits(logits, temperature)
    y = validate_labels(labels, len(z), z.shape[1])
    result = float(np.mean(logsumexp(z, axis=1) - z[np.arange(len(y)), y]))
    if not np.isfinite(result):
        raise ValueError("NLL is not finite for this logit dynamic range")
    return result


def fit_temperature(logits, labels, bounds=(0.05, 10.0)):
    """Minimize calibration NLL over positive T within explicit numerical bounds.

    The bounds match the Role B protocol. Endpoints and T=1 (if in bounds) are
    considered, so an optimizer's interior solution cannot discard a better
    endpoint or worsen unscaled calibration NLL.
    """
    x = validate_logits(logits)
    y = validate_labels(labels, len(x), x.shape[1])
    if len(bounds) != 2:
        raise ValueError("temperature bounds require two positive numbers")
    low, high = (_positive_real(v, "temperature bound") for v in bounds)
    if low >= high:
        raise ValueError("temperature bounds must be increasing")
    result = minimize_scalar(
        lambda log_t: nll(x, y, float(np.exp(log_t))),
        bounds=(np.log(low), np.log(high)), method="bounded",
        options={"xatol": 1e-10},
    )
    if not result.success or not np.isfinite(result.fun):
        raise RuntimeError(f"temperature fit failed: {result.message}")
    candidates = [low, high, float(np.exp(result.x))]
    if low <= 1 <= high:
        candidates.append(1.0)
    return float(min(candidates, key=lambda t: (nll(x, y, t), abs(np.log(t)))))


def reliability_bins(probs, labels, n_bins=10):
    """Uniform confidence bins, including zero and one; empty bins use null."""
    p, y = validate_probabilities(probs, labels)
    n_bins = _positive_integer(n_bins, "n_bins")
    conf = p.max(axis=1)
    correct = p.argmax(axis=1) == y
    # Bins are [lo, hi), except the last bin includes confidence 1.
    index = np.minimum((conf * n_bins).astype(int), n_bins - 1)
    out = []
    for i in range(n_bins):
        mask = index == i
        out.append({
            "lower": i / n_bins, "upper": (i + 1) / n_bins,
            "count": int(mask.sum()),
            "accuracy": float(correct[mask].mean()) if mask.any() else None,
            "mean_confidence": float(conf[mask].mean()) if mask.any() else None,
        })
    return out


def ece(probs, labels, n_bins=10):
    bins = reliability_bins(probs, labels, n_bins)
    total = sum(b["count"] for b in bins)
    return float(sum(
        b["count"] / total * abs(b["accuracy"] - b["mean_confidence"])
        for b in bins if b["count"]
    ))


def choose_tau(probs, labels, target_acc=0.95, min_answered=30):
    """Lowest observed cutoff meeting empirical accuracy and answer-count goals.

    Confidence ties are indivisible: evaluate only ends of complete tie blocks.
    This is an empirical calibration criterion, not a 95% confidence guarantee.
    Return 1.01 if no cutoff answers at least min_answered with target accuracy.
    """
    p, y = validate_probabilities(probs, labels)
    target_acc = _positive_real(target_acc, "target_acc")
    if target_acc > 1:
        raise ValueError("target_acc must not exceed one")
    min_answered = _positive_integer(min_answered, "min_answered")
    conf = p.max(axis=1)
    order = np.argsort(-conf, kind="stable")
    ranked_conf = conf[order]
    correct = (p.argmax(axis=1)[order] == y[order]).astype(int)
    ends = np.flatnonzero(np.r_[ranked_conf[:-1] != ranked_conf[1:], True])
    counts = ends + 1
    accuracy = np.cumsum(correct)[ends] / counts
    valid = ends[(counts >= min_answered) & (accuracy >= target_acc)]
    return float(ranked_conf[valid[-1]]) if len(valid) else ABSTAIN_TAU


def selective_stats(probs, labels, tau):
    p, y = validate_probabilities(probs, labels)
    tau = validate_tau(tau)
    answered = p.max(axis=1) >= tau
    wrong = answered & (p.argmax(axis=1) != y)
    count = int(answered.sum())
    return {
        "coverage": float(answered.mean()),
        "selective_accuracy": float(1 - wrong.sum() / count) if count else None,
        "confident_wrong_rate": float(wrong.mean()),
        "answered": count, "confident_wrong": int(wrong.sum()), "total": int(len(y)),
    }


def risk_coverage(probs, labels):
    """Return only realizable operating points; equal confidences stay together."""
    p, y = validate_probabilities(probs, labels)
    conf = p.max(axis=1)
    order = np.argsort(-conf, kind="stable")
    ends = np.flatnonzero(np.r_[conf[order][:-1] != conf[order][1:], True])
    counts = ends + 1
    correct = (p.argmax(axis=1)[order] == y[order]).astype(int)
    return counts / len(y), 1 - np.cumsum(correct)[ends] / counts


def wilson_interval(k, n, z=1.96):
    """Binomial interval; not suitable for correlated benchmark photograph views."""
    if any(isinstance(v, (bool, np.bool_)) or not isinstance(v, Integral) for v in (k, n)):
        raise ValueError("k and n must be integers")
    if n < 0 or k < 0 or k > n:
        raise ValueError("require 0 <= k <= n")
    z = _positive_real(z, "z")
    if n == 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return float(max(0, centre - half)), float(min(1, centre + half))


def _cluster_totals(values, groups):
    raw = np.asarray(values)
    if raw.dtype.kind not in "iuf" or raw.ndim != 1 or len(raw) == 0:
        raise ValueError("values must be a non-empty 1-D real numeric array")
    x = raw.astype(float, copy=False)
    if not np.isfinite(x).all():
        raise ValueError("values must be finite")
    g = validate_groups(groups, len(x))
    ids, inverse = np.unique(g, return_inverse=True)
    return np.bincount(inverse, weights=x), np.bincount(inverse), ids, inverse


def cluster_bootstrap_ci(values, groups, n_boot=2000, seed=0):
    """95% percentile CI for the photo-weighted mean, sampling whole objects.

    Every replicate samples the same number of objects with replacement and
    includes all views of each selected object. One object cannot identify
    between-object variability and gives an undefined interval.
    """
    sums, counts, ids, _ = _cluster_totals(values, groups)
    n_boot = _positive_integer(n_boot, "n_boot")
    if len(ids) < 2:
        return None, None
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot)
    for i in range(n_boot):
        idx = rng.integers(0, len(ids), len(ids))
        means[i] = sums[idx].sum() / counts[idx].sum()
    return tuple(float(x) for x in np.percentile(means, [2.5, 97.5]))


def cluster_ratio_ci(numerator, denominator, groups, n_boot=2000, seed=0):
    """95% object-clustered CI for sum(numerator) / sum(denominator).

    Resample ALL original objects, retaining the random selective denominator;
    do not resample just the answered photographs. Zero-denominator replicates
    are undefined and omitted. If fewer than 95% of replicates are defined, the
    interval is null (too little answered support for a stable percentile CI).
    """
    num_sums, _, ids, inverse = _cluster_totals(numerator, groups)
    den = np.asarray(denominator)
    num = np.asarray(numerator)
    if den.ndim != 1 or len(den) != len(num) or den.dtype.kind not in "iuf":
        raise ValueError("denominator must match numerator and be real numeric")
    den = den.astype(float, copy=False)
    if not np.isfinite(den).all() or np.any(den < 0) or np.any(num < 0) or np.any(num > den):
        raise ValueError("require finite 0 <= numerator <= denominator")
    n_boot = _positive_integer(n_boot, "n_boot")
    if len(ids) < 2 or den.sum() == 0:
        return None, None
    den_sums = np.bincount(inverse, weights=den)
    rng = np.random.default_rng(seed)
    ratios = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(ids), len(ids))
        total = den_sums[idx].sum()
        if total > 0:
            ratios.append(float(num_sums[idx].sum() / total))
    if len(ratios) < 0.95 * n_boot:
        return None, None
    return tuple(float(x) for x in np.percentile(ratios, [2.5, 97.5]))
