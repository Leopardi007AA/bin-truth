"""Fit temperature and abstention threshold on held-out calibration logits only.

Usage: python ml/src/calibrate.py --model-version VERSION
Requires model.onnx, labels.json, eval/calib_{logits,y,groups}.npy,
eval/calib_meta.csv and matching calib_provenance.json from make_logits.py.
No benchmark/model artifacts are manufactured. No test inputs are read.
calibration.json cannot be created or changed after freeze.json exists.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
from datetime import datetime, timezone

import numpy as np

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ml.src.calibration import (
    choose_tau, ece, fit_temperature, nll, selective_stats, softmax,
    validate_groups, validate_labels, validate_logits,
)
from ml.src.evaluate import REPO_ROOT, validate_metadata, write_json


def calibrate_arrays(logits, labels, target_acc=0.95, min_answered=30,
                     temperature_bounds=(0.05, 10.0), n_bins=10):
    """Pure calibration function; callers must enforce held-out provenance.

    The empirical threshold target is not a population confidence guarantee.
    Always-abstain (tau=1.01) is an honest valid outcome, not a reason to tune on
    test data or silently lower the accuracy/count requirements.
    """
    x = validate_logits(logits)
    y = validate_labels(labels, len(x), x.shape[1])
    temperature = fit_temperature(x, y, temperature_bounds)
    before, after = softmax(x), softmax(x, temperature)
    tau = choose_tau(after, y, target_acc, min_answered)
    return {
        "schema_version": 1, "calibrated": True,
        "source": "held-out human-labelled calibration split",
        "temperature": temperature, "tau": tau,
        "target_selective_acc": float(target_acc), "min_answered": int(min_answered),
        "threshold_definition": "Lowest observed confidence attaining the empirical target with complete confidence ties.",
        "threshold_target_met": tau <= 1,
        "threshold_warning": None if tau <= 1 else "No qualifying calibration threshold: always abstain. Do not lower the target using test results.",
        "temperature_bounds": [float(v) for v in temperature_bounds],
        "objective": "Held-out calibration NLL minimization over positive bounded temperature.",
        "n_calibration_photos": len(y), "nll_before": nll(x, y),
        "nll_after": nll(x, y, temperature),
        "ece_before": ece(before, y, n_bins), "ece_after": ece(after, y, n_bins),
        "calibration_selective_stats": selective_stats(after, y, tau),
    }


def run_calibration(artifacts_dir, taxonomy_path, photos_dir, model_version,
                    overwrite=False, target_acc=0.95, min_answered=30,
                    temperature_bounds=(0.05, 10.0)):
    from ml.src.artifacts import read_labels, sha256_file, validate_benchmark, verify_logits_provenance

    art = Path(artifacts_dir)
    if (art / "freeze.json").exists():
        raise RuntimeError("Artifacts are frozen. Calibration cannot change after freeze.")
    if (art / "eval/evaluation_run.json").exists() or (art / "eval/test_run.json").exists():
        raise RuntimeError("Test inference/evaluation has already started. Calibration cannot be tuned after test inspection.")
    destination = art / "calibration.json"
    if destination.exists() and not overwrite:
        raise RuntimeError("calibration.json already exists; deliberate pre-freeze replacement requires --overwrite")
    if not isinstance(model_version, str) or not model_version.strip() or model_version != model_version.strip():
        raise ValueError("model_version must be a non-empty version string without surrounding whitespace")
    provenance = verify_logits_provenance(art, "calib")
    labels = read_labels(art, taxonomy_path)
    ev = art / "eval"
    inputs = [ev / f"calib_{name}.npy" for name in ("logits", "y", "groups")] + [ev / "calib_meta.csv"]
    if any(not path.is_file() for path in inputs):
        raise ValueError("Genuine calibration logits, integer labels, object groups and checked metadata are required")
    x, y, groups = [np.load(path, allow_pickle=False) for path in inputs[:3]]
    x = validate_logits(x)
    y = validate_labels(y, len(x), x.shape[1])
    groups = validate_groups(groups, len(x))
    rows = validate_benchmark(inputs[3], photos_dir, taxonomy_path, verify_files=True)
    validate_metadata(rows, y, groups, labels, split="calib")
    result = calibrate_arrays(x, y, target_acc, min_answered, temperature_bounds)
    result.update({
        "model_version": model_version, "model_sha256": sha256_file(art / "model.onnx"),
        "labels_sha256": sha256_file(art / "labels.json"),
        "taxonomy_sha256": sha256_file(taxonomy_path),
        "calibrated_at": datetime.now(timezone.utc).isoformat(),
        "n_calibration_objects": len(np.unique(groups)),
        "provenance": provenance, "input_sha256": {p.name: sha256_file(p) for p in inputs},
    })
    if (art / "freeze.json").exists():
        raise RuntimeError("Freeze appeared during calibration; no parameters were written")
    if verify_logits_provenance(art, "calib") != provenance:
        raise RuntimeError("Calibration inputs changed while fitting; no parameters were written")
    write_json(destination, result)
    return result


def main(argv=None):
    import json
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--artifacts-dir", type=Path, default=REPO_ROOT / "ml/artifacts")
    parser.add_argument("--taxonomy", type=Path, default=REPO_ROOT / "rules/taxonomy.yaml")
    parser.add_argument("--photos-dir", type=Path, default=REPO_ROOT / "benchmark/photos")
    parser.add_argument("--model-version", required=True)
    parser.add_argument("--overwrite", action="store_true", help="Replace existing calibration only before freeze and test access")
    parser.add_argument("--target-acc", type=float, default=0.95,
                        help="Explicit pre-freeze empirical target (default 0.95); never lower after test inspection")
    parser.add_argument("--min-answered", type=int, default=30,
                        help="Declared minimum calibration answers (default 30); never change after test inspection")
    args = parser.parse_args(argv)
    try:
        result = run_calibration(args.artifacts_dir, args.taxonomy, args.photos_dir,
                                 args.model_version, args.overwrite, args.target_acc, args.min_answered)
    except (ValueError, RuntimeError, FileNotFoundError, KeyError) as exc:
        parser.exit(2, f"Calibration blocked: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
