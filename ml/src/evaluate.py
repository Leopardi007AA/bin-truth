"""One-shot final evaluation of genuine test predictions after artifact freeze.

Usage from the repository root: python ml/src/evaluate.py
The CLI verifies the shared freeze manifest BEFORE reading test data, then claims
an exclusive, irreversible evaluation_run.json ledger. A failed evaluation is
still a test inspection: no automatic retry or threshold/model tuning is allowed.
The pure evaluate_arrays function is available for explicitly synthetic software
tests; such tests never constitute model-performance evidence.

Independent bin truth columns in test_meta.csv are gt_bin_<city>,
gt_stream_<city>, gt_checked_by_<city>. A material class is NOT bin ground truth.
Missing human bin/stream labels are excluded and explicitly reported, never
filled from the same rule engine that is being evaluated.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import sys
import tempfile
from datetime import datetime, timezone
import uuid

import numpy as np

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ml.src.calibration import (
    _positive_integer, cluster_bootstrap_ci, cluster_ratio_ci, ece, nll,
    reliability_bins, risk_coverage, selective_stats, softmax, validate_groups,
    validate_labels, validate_logits, validate_tau,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ATTRIBUTES = ("soiled", "has_cap_or_lid", "glass_color", "is_black_plastic", "has_metallic_layer")
BOOLEAN_ATTRIBUTES = set(ATTRIBUTES) - {"glass_color"}


def read_strict_json(path):
    def reject_constant(value):
        raise ValueError(f"non-standard JSON constant: {value}")
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=reject_constant)


def write_json(path, value):
    """Atomically write standard JSON; never emit NaN or Infinity."""
    path = Path(path)
    text = json.dumps(value, indent=2, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=f".{path.name}.", delete=False) as handle:
        tmp = Path(handle.name)
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _labels(labels, n_classes):
    if not isinstance(labels, (list, tuple)) or len(labels) != n_classes:
        raise ValueError("labels.json must contain one ordered class name per logit column")
    if any(not isinstance(v, str) or not v.strip() or v != v.strip() for v in labels):
        raise ValueError("class names must be non-empty strings without surrounding whitespace")
    if len(set(labels)) != len(labels):
        raise ValueError("class names must be unique")
    return list(labels)


def _rows(metadata):
    if metadata is None:
        return None
    if hasattr(metadata, "to_dict"):
        metadata = metadata.to_dict(orient="records")
    if not isinstance(metadata, (list, tuple)) or any(not isinstance(r, dict) for r in metadata):
        raise ValueError("metadata must be a list of row dictionaries")
    return list(metadata)


def validate_metadata(metadata, y, groups, labels, split="test"):
    """Prevent silent row reordering or stale metadata against exported logits."""
    rows = _rows(metadata)
    if rows is None or len(rows) != len(y):
        raise ValueError("metadata must contain exactly one row per prediction")
    required = {"photo_id", "object_id", "item", "split"}
    photo_ids = []
    object_items = {}
    for i, row in enumerate(rows):
        if not required.issubset(row):
            raise ValueError(f"metadata row {i} is missing {sorted(required - set(row))}")
        photo = str(row["photo_id"]).strip()
        if not photo or photo.lower() in {"nan", "none", "null"}:
            raise ValueError(f"metadata row {i} has no photo_id")
        photo_ids.append(photo)
        if str(row["object_id"]).strip() != groups[i]:
            raise ValueError(f"metadata object_id does not match groups at row {i}")
        if row["item"] != labels[int(y[i])] or row["split"] != split:
            raise ValueError(f"metadata label or split does not match predictions at row {i}")
        previous = object_items.setdefault(groups[i], row["item"])
        if previous != row["item"]:
            raise ValueError("all views of an object must have the same human item label")
    if len(set(photo_ids)) != len(photo_ids):
        raise ValueError("metadata photo_id values must be unique")
    return rows


def _attribute_value(name, value):
    if value is None or value == "":
        return None
    if isinstance(value, (float, np.floating)) and not np.isfinite(value):
        raise ValueError(f"{name} must not be NaN or infinite; use an empty field for unknown")
    if name in BOOLEAN_ATTRIBUTES:
        if isinstance(value, (bool, np.bool_)):
            return bool(value)
        if isinstance(value, (int, np.integer)) and value in (0, 1):
            return bool(value)
        if isinstance(value, str) and value.lower().strip() in {"true", "false", "1", "0"}:
            return value.lower().strip() in {"true", "1"}
        raise ValueError(f"{name} must be true, false, 1, 0, or empty")
    if value not in {"clear", "green", "brown", "unknown"}:
        raise ValueError("glass_color must be clear, green, brown, unknown, or empty")
    return value


def _human_truth(row, slug, kind):
    field = f"gt_{kind}_{slug}"
    value = row.get(field)
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must contain a human-assigned string label")
    checker = row.get(f"gt_checked_by_{slug}")
    if not isinstance(checker, str) or not checker.strip():
        raise ValueError(f"{field} requires an independent gt_checked_by_{slug}")
    if checker.strip() == str(row.get("person", "")).strip():
        raise ValueError(f"{field} must be independently checked by another person")
    value = value.strip()
    return None if value in {"unknown_rule", "need_info", "unscorable"} else value


def _majority(votes):
    votes = [v for v in votes if v is not None]
    if not votes:
        return None
    names, counts = np.unique(votes, return_counts=True)
    winners = names[counts == counts.max()]
    # A tied city-agnostic baseline abstains; file order must not break ties.
    return str(winners[0]) if len(winners) == 1 else None


def evaluate_bins(pred, answered, groups, rows, labels, all_rules, n_boot=2000, seed=0):
    """Evaluate rule predictions ONLY against independently checked human bins.

    Attribute answers are human ground truth, so this isolates recognition plus
    rules and does not measure whether real users answer follow-up questions well.
    Both unresolved rules and low vision confidence abstain in deployed metrics.
    """
    from backend.app.rules_engine import decide
    from backend.app.rules_engine import STREAMS

    if not all_rules:
        return {}
    if rows is None:
        return {slug: {"status": "unavailable", "reason": "No independent human bin metadata."}
                for slug in sorted(all_rules)}
    decisions = {}
    for slug, rules in sorted(all_rules.items()):
        decisions[slug] = []
        for i, row in enumerate(rows):
            attrs = {a: _attribute_value(a, row.get(a)) for a in ATTRIBUTES}
            decisions[slug].append(decide(rules, labels[int(pred[i])], attrs))
    out = {}
    for slug, rules in sorted(all_rules.items()):
        truth = [_human_truth(row, slug, "bin") for row in rows]
        streams = [_human_truth(row, slug, "stream") for row in rows]
        for value in truth:
            if value is not None and value not in rules.bins:
                raise ValueError(f"gt_bin_{slug} contains a bin absent from the city's bin registry")
        for value in streams:
            if value is not None and value not in STREAMS:
                raise ValueError(f"gt_stream_{slug} contains an unknown stream")
        eligible = np.asarray([t is not None for t in truth])
        stream_eligible = np.asarray([t is not None for t in streams])
        mine = [d["bin"]["id"] if d["status"] == "ok" else None for d in decisions[slug]]
        produced = answered & np.asarray([m is not None for m in mine])
        correct = np.asarray([m is not None and t is not None and m == t for m, t in zip(mine, truth)])
        city = {
            "status": "available" if eligible.any() else "unavailable",
            "reason": None if eligible.any() else f"No independently checked gt_bin_{slug} labels.",
            "n_human_bin_labels": int(eligible.sum()),
            "n_missing_or_unscorable_bin_labels": int((~eligible).sum()),
            "attribute_assumption": "Human ground-truth attributes; user answer errors are not measured.",
            "right_bin_all": None, "right_bin_all_ci95": [None, None],
            "right_bin_all_definition": "Forced material predictions on all independently bin-labelled trials; unresolved rules fail. This ignores vision abstention.",
            "deployed_right_bin_all": None, "deployed_right_bin_all_ci95": [None, None],
            "deployed_definition": "Correct confident resolved bin answers divided by all independently bin-labelled trials; all abstentions fail.",
            "right_bin_answered": None, "right_bin_answered_ci95": [None, None],
            "bin_coverage": None, "bin_coverage_ci95": [None, None],
            "confident_wrong_bin_rate": None,
            "confident_wrong_bin_rate_ci95": [None, None],
            "n_bin_answers": 0,
        }
        if eligible.any():
            g = groups[eligible]
            a = produced[eligible].astype(int)
            c = correct[eligible].astype(int)
            city.update({
                "right_bin_all": float(c.mean()),
                "right_bin_all_ci95": list(cluster_bootstrap_ci(c, g, n_boot, seed)),
                "deployed_right_bin_all": float((a * c).mean()),
                "deployed_right_bin_all_ci95": list(cluster_bootstrap_ci(a * c, g, n_boot, seed)),
                "right_bin_answered": float((a * c).sum() / a.sum()) if a.any() else None,
                "right_bin_answered_ci95": list(cluster_ratio_ci(a * c, a, g, n_boot, seed)),
                "bin_coverage": float(a.mean()),
                "bin_coverage_ci95": list(cluster_bootstrap_ci(a, g, n_boot, seed)),
                "confident_wrong_bin_rate": float((a * (1 - c)).mean()),
                "confident_wrong_bin_rate_ci95": list(cluster_bootstrap_ci(a * (1 - c), g, n_boot, seed)),
                "n_bin_answers": int(a.sum()),
            })
        base = []
        for i in range(len(pred)):
            votes = [ds[i]["bin"]["stream"] for other, ds in decisions.items()
                     if other != slug and ds[i]["status"] == "ok"]
            base.append(_majority(votes))
        city.update({
            "n_human_stream_labels": int(stream_eligible.sum()),
            "baseline_right_bin": None, "baseline_right_bin_ci95": [None, None],
            "baseline_coverage": None,
            "baseline_definition": "Unique most-common predicted stream in OTHER cities; tied votes abstain.",
        })
        if stream_eligible.any():
            # This baseline is unconditional, as in the PDF; unproduced bins count
            # as failures. Its denominator is independently labelled streams.
            bc = np.asarray([b is not None and t is not None and b == t
                             for b, t in zip(base, streams)])[stream_eligible].astype(int)
            city.update({
                "baseline_right_bin": float(bc.mean()),
                "baseline_right_bin_ci95": list(cluster_bootstrap_ci(bc, groups[stream_eligible], n_boot, seed)),
                "baseline_coverage": float(np.asarray([b is not None for b in base])[stream_eligible].mean()),
            })
        # A fair stream-level comparison uses the same eligible rows and vision
        # predictions; do not subtract unlike bin-ID and stream denominators.
        city["local_right_stream_all"] = None
        city["local_minus_baseline_stream_delta"] = None
        city["local_minus_baseline_stream_delta_ci95"] = [None, None]
        if stream_eligible.any():
            local = [d["bin"]["stream"] if d["status"] == "ok" else None for d in decisions[slug]]
            lc = np.asarray([m is not None and t is not None and m == t
                             for m, t in zip(local, streams)])[stream_eligible].astype(int)
            delta = lc - bc
            city["local_right_stream_all"] = float(lc.mean())
            city["local_minus_baseline_stream_delta"] = float(delta.mean())
            city["local_minus_baseline_stream_delta_ci95"] = list(cluster_bootstrap_ci(
                delta, groups[stream_eligible], n_boot, seed))
        out[slug] = city
    return out


def metric_bootstrap_cis(logits, y, groups, temperature, n_bins=10, n_boot=2000, seed=0):
    """Bootstrap non-linear macro F1/ECE and mean NLL using whole objects.

    Cluster sufficient statistics avoid expanding repeated photo indices. ECE
    recomputes each replicate's bin gap; macro F1 recomputes its confusion matrix,
    always retaining every frozen class. This is NOT a bootstrap of per-photo F1.
    """
    from scipy.special import logsumexp

    x = validate_logits(logits)
    y = validate_labels(y, len(x), x.shape[1])
    groups = validate_groups(groups, len(x))
    n_bins = _positive_integer(n_bins, "n_bins")
    n_boot = _positive_integer(n_boot, "n_boot")
    names = ("macro_f1_ci95", "ece_before_ci95", "ece_after_ci95", "nll_before_ci95", "nll_after_ci95")
    ids, inverse = np.unique(groups, return_inverse=True)
    if len(ids) < 2:
        return {name: [None, None] for name in names}
    raw, scaled = softmax(x), softmax(x, temperature)
    pred = scaled.argmax(axis=1)
    counts = np.bincount(inverse)
    classes = x.shape[1]
    cm = np.zeros((len(ids), classes, classes), dtype=int)
    np.add.at(cm, (inverse, y, pred), 1)
    centered = x - x.max(axis=1, keepdims=True)
    per_nll = []
    for t in (1.0, temperature):
        z = centered / t
        losses = logsumexp(z, axis=1) - z[np.arange(len(y)), y]
        per_nll.append(np.bincount(inverse, weights=losses))
    gaps = []
    for p in (raw, scaled):
        confidence = p.max(axis=1)
        correct = (p.argmax(axis=1) == y).astype(int)
        b = np.minimum((confidence * n_bins).astype(int), n_bins - 1)
        gaps.append(np.bincount(inverse * n_bins + b, weights=correct - confidence,
                                minlength=len(ids) * n_bins).reshape(len(ids), n_bins))
    samples = np.empty((n_boot, len(names)))
    rng = np.random.default_rng(seed)
    for i in range(n_boot):
        idx = rng.integers(0, len(ids), len(ids))
        total = counts[idx].sum()
        c = cm[idx].sum(axis=0)
        denominator = c.sum(axis=0) + c.sum(axis=1)
        f1 = np.divide(2 * np.diag(c), denominator, out=np.zeros(classes), where=denominator > 0)
        samples[i] = [f1.mean(), np.abs(gaps[0][idx].sum(axis=0)).sum() / total,
                      np.abs(gaps[1][idx].sum(axis=0)).sum() / total,
                      per_nll[0][idx].sum() / total, per_nll[1][idx].sum() / total]
    bounds = np.percentile(samples, [2.5, 97.5], axis=0)
    return {name: [float(bounds[0, i]), float(bounds[1, i])] for i, name in enumerate(names)}


def evaluate_arrays(logits, y, groups, labels, temperature, tau, metadata=None,
                    all_rules=None, n_boot=2000, seed=0, n_bins=10):
    """Pure metric computation. It deliberately has no freeze or filesystem gate.

    Macro F1 includes ALL frozen taxonomy classes (zero for unsupported classes),
    and the confusion matrix includes all classes in labels.json order.
    """
    x = validate_logits(logits)
    y = validate_labels(y, len(x), x.shape[1])
    groups = validate_groups(groups, len(y))
    labels = _labels(labels, x.shape[1])
    tau = validate_tau(tau)
    n_boot = _positive_integer(n_boot, "n_boot")
    n_bins = _positive_integer(n_bins, "n_bins")
    p_raw, p = softmax(x), softmax(x, temperature)
    pred = p.argmax(axis=1)
    correct = (pred == y).astype(int)
    answered = p.max(axis=1) >= tau
    rows = validate_metadata(metadata, y, groups, labels) if metadata is not None else None
    cm = np.zeros((len(labels), len(labels)), dtype=int)
    np.add.at(cm, (y, pred), 1)
    tp = np.diag(cm).astype(float)
    denominator = cm.sum(axis=0) + cm.sum(axis=1)
    per_f1 = np.divide(2 * tp, denominator, out=np.zeros_like(tp), where=denominator > 0)
    support = cm.sum(axis=1)
    normalized = [[float(v / count) for v in row] if count else [None] * len(labels)
                  for row, count in zip(cm, support)]
    stats = selective_stats(p, y, tau)
    result = {
        "schema_version": 1, "n_photos": len(y), "n_objects": len(np.unique(groups)),
        "labels": labels, "top1_acc": float(correct.mean()),
        "top1_ci95": list(cluster_bootstrap_ci(correct, groups, n_boot, seed)),
        "macro_f1": float(per_f1.mean()),
        "macro_f1_definition": "Unweighted mean over every frozen taxonomy class; zero division gives zero.",
        "per_class": [{"label": label, "support": int(s), "f1": float(f)}
                      for label, s, f in zip(labels, support, per_f1)],
        "nll_before": nll(x, y), "nll_after": nll(x, y, temperature),
        "ece_before": ece(p_raw, y, n_bins), "ece_after": ece(p, y, n_bins),
        "temperature": float(temperature), "tau": tau, **stats,
        "coverage_ci95": list(cluster_bootstrap_ci(answered.astype(int), groups, n_boot, seed)),
        "selective_accuracy_ci95": list(cluster_ratio_ci(correct * answered, answered.astype(int), groups, n_boot, seed)),
        "confident_wrong_rate_ci95": list(cluster_bootstrap_ci((1 - correct) * answered, groups, n_boot, seed)),
        "ci_method": {"method": "Whole-object percentile bootstrap (photo-weighted estimands)",
                      "n_boot": n_boot, "seed": int(seed), "level": 0.95,
                      "selective": "Ratio of correct answers to all answers; resample all original objects.",
                      "undefined": "Null for fewer than two objects, no answers, or less than 95% defined ratio replicates."},
        "confusion_matrix": cm.tolist(), "confusion_matrix_row_normalized": normalized,
        "reliability_before": reliability_bins(p_raw, y, n_bins),
        "reliability_after": reliability_bins(p, y, n_bins),
    }
    result.update(metric_bootstrap_cis(x, y, groups, temperature, n_bins, n_boot, seed))
    cov, risk = risk_coverage(p, y)
    result["risk_coverage"] = {"coverage": cov.tolist(), "risk": risk.tolist(),
                               "definition": "Only complete confidence-tie blocks are attainable."}
    result["end_to_end"] = evaluate_bins(pred, answered, groups, rows, labels, all_rules, n_boot, seed)
    # Assert serialization here as well as in the CLI, guarding the pure API.
    json.dumps(result, allow_nan=False)
    return result


def write_figures(result, output_dir):
    """Write plots from already computed results, without reopening test data."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output_dir = Path(output_dir)
    fig, ax = plt.subplots(figsize=(6, 4))
    rc = result["risk_coverage"]
    ax.plot(rc["coverage"], rc["risk"], color="#236b8e", linewidth=2, marker=".")
    ax.axvline(result["coverage"], color="#555555", linestyle="--", label="Frozen threshold")
    ax.set(xlabel="Coverage (share of photos answered)", ylabel="Error rate among answered",
           title="Test risk–coverage", xlim=(0, 1), ylim=(0, 1))
    ax.legend(); fig.tight_layout(); fig.savefig(output_dir / "risk_coverage.png", dpi=180); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(9, 4), sharex=True, sharey=True)
    for ax, key, title in zip(axes, ("reliability_before", "reliability_after"), ("Before scaling", "After scaling")):
        bins = [b for b in result[key] if b["count"]]
        ax.plot([0, 1], [0, 1], linestyle="--", color="#777777")
        ax.scatter([b["mean_confidence"] for b in bins], [b["accuracy"] for b in bins],
                   s=[20 + 4 * np.sqrt(b["count"]) for b in bins], color="#236b8e")
        for b in bins:
            ax.annotate(str(b["count"]), (b["mean_confidence"], b["accuracy"]),
                        xytext=(3, 5), textcoords="offset points", fontsize=7)
        ax.set(xlabel="Mean predicted confidence", title=title, xlim=(0, 1), ylim=(0, 1))
    axes[0].set_ylabel("Empirical accuracy")
    fig.suptitle("Test reliability (annotations: photos per non-empty bin)")
    fig.tight_layout(); fig.savefig(output_dir / "reliability.png", dpi=180); plt.close(fig)

    values = np.asarray([[np.nan if v is None else v for v in row]
                         for row in result["confusion_matrix_row_normalized"]])
    count = len(result["labels"])
    fig, ax = plt.subplots(figsize=(max(6, count * .6), max(5, count * .5)))
    image = ax.imshow(np.ma.masked_invalid(values), vmin=0, vmax=1, cmap="Blues")
    ax.set_xticks(range(count), result["labels"], rotation=90, fontsize=8)
    ax.set_yticks(range(count), result["labels"], fontsize=8)
    ax.set(xlabel="Predicted class", ylabel="Human true class", title="Test confusion matrix (row-normalized)")
    fig.colorbar(image, ax=ax, label="Share within true class")
    fig.tight_layout(); fig.savefig(output_dir / "confusion.png", dpi=180); plt.close(fig)


def write_failures(logits, y, groups, labels, temperature, tau, rows, path):
    """Export actual wrong predictions and abstentions; no invented error causes.

    Personal IDs/checker names and free-text notes are intentionally omitted.
    Generated categorical error tags describe outcomes, not guessed causes.
    """
    p = softmax(logits, temperature)
    pred, conf = p.argmax(axis=1), p.max(axis=1)
    fields = ["photo_id", "object_id", "true_item", "predicted_item", "confidence", "answered",
              "material_wrong", "failure_type", "background", "lighting"]
    with Path(path).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for i, row in enumerate(rows):
            answered = bool(conf[i] >= tau)
            wrong = bool(pred[i] != y[i])
            if not wrong and answered:
                continue
            writer.writerow({
                "photo_id": row["photo_id"], "object_id": groups[i],
                "true_item": labels[int(y[i])], "predicted_item": labels[int(pred[i])],
                "confidence": format(float(conf[i]), ".17g"), "answered": int(answered),
                "material_wrong": int(wrong),
                "failure_type": "confident_wrong" if answered else "abstained_wrong" if wrong else "abstained_correct",
                "background": row.get("background", ""), "lighting": row.get("lighting", ""),
            })


def write_report(result, path, eval_dir):
    """Generate EVAL.md only from real computed results, with explicit unknowns.

    This function does not reopen test data and can also regenerate prose from an
    existing results.json after a report-only I/O failure. Never rerun inference
    or evaluation simply to regenerate a report.
    """
    path, eval_dir = Path(path), Path(eval_dir)
    if path.suffix.lower() != ".md":
        raise ValueError("Evaluation report must be a Markdown (.md) path")

    def number(value):
        return "Not estimable" if value is None else f"{value:.6f}"

    def interval(value):
        if value is None or any(v is None for v in value):
            return "Not estimable"
        return f"[{value[0]:.6f}, {value[1]:.6f}]"

    def link(name):
        relative = os.path.relpath(eval_dir / name, path.parent).replace(os.sep, "/")
        return f"[{name}]({relative.replace(' ', '%20')})"

    protocol = result.get("protocol", {})
    target = result.get("calibration_protocol", {}).get("target_selective_acc")
    lines = ["# Final test evaluation", "", "## Protocol", "",
             f"This report is generated from {link('results.json')}, not from invented or example results. "
             f"The frozen final test contains {result['n_photos']} observed photos of {result['n_objects']} physical objects. "
             "Every object remains in a single split. The test was evaluated once after model, calibration and rules freeze.", "",
             f"Evaluation run: `{protocol.get('run_id', 'Not recorded')}`. Temperature and threshold were chosen on the "
             "separate held-out calibration split, never fitted on this test.", "",
             "## Recognition, calibration and abstention", "",
             "| Metric | Estimate | Object-clustered 95% CI |",
             "| --- | ---: | --- |"]
    metrics = [("Top-1 accuracy", "top1_acc", "top1_ci95"),
               ("Macro F1 (all frozen classes)", "macro_f1", "macro_f1_ci95"),
               ("ECE before scaling", "ece_before", "ece_before_ci95"),
               ("ECE after scaling", "ece_after", "ece_after_ci95"),
               ("NLL before scaling", "nll_before", "nll_before_ci95"),
               ("NLL after scaling", "nll_after", "nll_after_ci95"),
               ("Coverage", "coverage", "coverage_ci95"),
               ("Selective accuracy", "selective_accuracy", "selective_accuracy_ci95"),
               ("Confident-wrong rate (all photos)", "confident_wrong_rate", "confident_wrong_rate_ci95")]
    lines.extend(f"| {name} | {number(result[key])} | {interval(result.get(ci))} |" for name, key, ci in metrics)
    lines += ["", f"Temperature: **{number(result['temperature'])}**; frozen threshold: **{number(result['tau'])}**. "
              f"Answered photos: **{result['answered']} / {result['total']}**; confidently wrong photos: **{result['confident_wrong']}**.", "",
              "Intervals resample whole physical objects, retaining all correlated views. Selective accuracy uses a ratio "
              "bootstrap over all original objects, with a resampled answer denominator. Undefined values are null in JSON "
              "and shown as 'Not estimable'; empty confusion-matrix rows are not assigned a fabricated accuracy.", "",
              "## Local bin decisions", "",
              "The engine is used for predictions only. Ground truth is independently human-checked per-city bin/stream "
              "metadata. Material labels and the engine's own decisions never serve as bin truth. All attributes are "
              "human ground truth; errors in actual users' follow-up answers are not measured.", "",
              "| City | Human bin labels | Forced right-bin rate | Deployed right-bin rate | Answered right-bin rate | Other-city baseline stream rate |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for slug, city in result.get("end_to_end", {}).items():
        lines.append(f"| {slug} | {city.get('n_human_bin_labels', 0)} | {number(city.get('right_bin_all'))} | "
                     f"{number(city.get('deployed_right_bin_all'))} | {number(city.get('right_bin_answered'))} | "
                     f"{number(city.get('baseline_right_bin'))} |")
    if not result.get("end_to_end"):
        lines.append("| No city rules evaluated | 0 | Not estimable | Not estimable | Not estimable | Not estimable |")
    lines += ["", "Forced right-bin predictions ignore vision abstention; deployed right-bin rate counts confident, "
              "resolved correct answers over all independently bin-labelled photos. The baseline uses a unique majority "
              "stream from other cities and abstains on ties. It requires separate human stream labels: unlike denominators "
              "must not be subtracted. Matched-denominator local-stream deltas and per-city intervals are in results.json.", "",
              "## Figures and observed failures", "", f"- {link('reliability.png')}",
              f"- {link('risk_coverage.png')}", f"- {link('confusion.png')}", f"- {link('failures.csv')}", "",
              "The failure CSV contains wrong material predictions and abstentions. Its tags describe observed outcomes, "
              "not guessed causes. A human must review the actual private photos before attributing errors to lighting, "
              "background, ambiguity or domain shift.", "", "## Limitations", "",
              "This is a small object-clustered benchmark, not a certification of population accuracy. "
              f"The declared calibration threshold target ({number(target)}; default 0.95) is empirical, not a 95% lower confidence bound. "
              "Results may shift with new objects, unseen packaging, backgrounds or cities. Municipal bin evaluation "
              "is unavailable when independent city-specific human truth is missing. Recognition/bin metrics do not "
              "establish a volunteer-study benefit; run the paired-study tool only on genuine observed pilot outcomes.", ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=f".{path.name}.", delete=False) as handle:
        tmp = Path(handle.name)
        handle.write(text)
        handle.flush(); os.fsync(handle.fileno())
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def run_evaluation(artifacts_dir, rules_dir, taxonomy_path, photos_dir,
                   n_boot=2000, seed=0, n_bins=10, report_path=None):
    """Gated filesystem entry point. No CLI flag bypasses freeze or one-shot use."""
    # Validate options before consuming final-test access on an avoidable typo.
    n_boot = _positive_integer(n_boot, "n_boot")
    n_bins = _positive_integer(n_bins, "n_bins")
    np.random.default_rng(seed)
    if report_path is not None and Path(report_path).suffix.lower() != ".md":
        raise ValueError("Evaluation report must be a Markdown (.md) path")
    from ml.src.artifacts import (
        verify_freeze, verify_logits_provenance, sha256_file, read_labels,
        validate_benchmark,
    )
    from backend.app.rules_engine import load_rules

    art, rules_dir = Path(artifacts_dir), Path(rules_dir)
    # This must precede metadata, calibration settings and all test-array reads.
    frozen = verify_freeze(art, rules_dir)
    ev = art / "eval"
    provenance = verify_logits_provenance(art, "test")
    test_run = read_strict_json(ev / "test_run.json")
    freeze_sha256 = sha256_file(art / "freeze.json")
    if test_run.get("status") != "complete" or test_run.get("freeze_sha256") != freeze_sha256:
        raise ValueError("Test inference must be complete and bound to the current freeze.json")
    if provenance.get("freeze_sha256") != freeze_sha256:
        raise ValueError("Test provenance is not bound to the current freeze.json")
    ev.mkdir(parents=True, exist_ok=True)
    ledger_path = ev / "evaluation_run.json"
    if (ev / "results.json").exists():
        raise RuntimeError("Final results already exist. Final test is one-shot; do not rerun or tune on it.")
    ledger = {"schema_version": 1, "run_id": uuid.uuid4().hex, "status": "running",
              "started_at": datetime.now(timezone.utc).isoformat(),
              "freeze": frozen, "protocol": "Final test inspected once after freeze."}
    try:
        with ledger_path.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(ledger, indent=2, allow_nan=False) + "\n")
            handle.flush(); os.fsync(handle.fileno())
    except FileExistsError as exc:
        raise RuntimeError("Test evaluation was already started (including a failed inspection). No automatic rerun allowed.") from exc
    try:
        labels = read_labels(art, taxonomy_path)
        cal = read_strict_json(art / "calibration.json")
        required = [ev / f"test_{n}.npy" for n in ("logits", "y", "groups")] + [ev / "test_meta.csv"]
        if any(not path.is_file() for path in required):
            raise ValueError("Missing genuine test logits, integer labels, object groups or metadata. No metrics can be reported.")
        # Pickled object arrays execute code when read: never allow_pickle=True.
        x, y, groups = [np.load(path, allow_pickle=False) for path in required[:3]]
        rows = validate_benchmark(required[3], photos_dir, taxonomy_path, verify_files=True)
        groups = validate_groups(groups, len(x))
        y = validate_labels(y, len(x), validate_logits(x).shape[1])
        rows = validate_metadata(rows, y, groups, labels)
        current_frozen = verify_freeze(art, rules_dir)
        if current_frozen != frozen:
            raise ValueError("Freeze manifest changed while loading test inputs")
        if verify_logits_provenance(art, "test") != provenance:
            raise ValueError("Test inputs changed while loading; no metrics may be published")
        result = evaluate_arrays(x, y, groups, labels, cal["temperature"], cal["tau"],
                                 rows, load_rules(rules_dir / "municipalities"), n_boot, seed, n_bins)
        result["calibration_protocol"] = {"target_selective_acc": cal.get("target_selective_acc"),
                                          "min_answered": cal.get("min_answered"),
                                          "model_version": cal.get("model_version"),
                                          "source": cal.get("source")}
        result["protocol"] = {"split": "test", "one_shot": True, "run_id": ledger["run_id"],
                              "freeze": frozen, "provenance": provenance,
                              "input_sha256": {p.name: sha256_file(p) for p in required},
                              "calibration_sha256": sha256_file(art / "calibration.json")}
        with tempfile.TemporaryDirectory(prefix=".evaluation-", dir=ev) as temp_dir:
            output = Path(temp_dir)
            write_json(output / "results.json", result)
            write_figures(result, output)
            write_failures(x, y, groups, labels, cal["temperature"], cal["tau"], rows, output / "failures.csv")
            # Re-verify before publishing to catch mid-evaluation artifact edits.
            if verify_freeze(art, rules_dir) != frozen:
                raise ValueError("Frozen inputs changed during evaluation")
            if verify_logits_provenance(art, "test") != provenance:
                raise ValueError("Test inputs changed during evaluation")
            for name in ("risk_coverage.png", "reliability.png", "confusion.png", "failures.csv", "results.json"):
                os.replace(output / name, ev / name)
        if report_path is not None:
            write_report(result, report_path, ev)
        ledger.update(status="completed", completed_at=datetime.now(timezone.utc).isoformat(),
                      results_sha256=sha256_file(ev / "results.json"))
        write_json(ledger_path, ledger)
        return result
    except Exception as exc:
        ledger.update(status="failed", failed_at=datetime.now(timezone.utc).isoformat(),
                      error=f"{type(exc).__name__}: {exc}",
                      warning="Test inspection consumed. Do not delete this ledger to retune or rerun.")
        write_json(ledger_path, ledger)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--artifacts-dir", type=Path, default=REPO_ROOT / "ml/artifacts")
    parser.add_argument("--rules-dir", type=Path, default=REPO_ROOT / "rules", help="Root containing taxonomy.yaml and municipalities/")
    parser.add_argument("--taxonomy", type=Path, default=REPO_ROOT / "rules/taxonomy.yaml")
    parser.add_argument("--photos-dir", type=Path, default=REPO_ROOT / "benchmark/photos")
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--n-bins", type=int, default=10)
    parser.add_argument("--report", type=Path, help="Optional EVAL.md generated from actual results; never writes a placeholder report")
    args = parser.parse_args(argv)
    try:
        result = run_evaluation(args.artifacts_dir, args.rules_dir, args.taxonomy,
                                args.photos_dir, args.n_boot, args.seed, args.n_bins, args.report)
    except (ValueError, RuntimeError, FileNotFoundError, KeyError) as exc:
        parser.exit(2, f"Evaluation blocked: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
