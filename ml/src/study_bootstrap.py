"""Paired-volunteer bootstrap of observed wrong-bin outcomes.

Usage: python ml/src/study_bootstrap.py PRIVATE/study.csv \
    --baseline-condition baseline --app-condition app --output PRIVATE/study_results.json

Required CSV columns: volunteer_id, condition, correct (0/1 or true/false).
Use genuine, human-observed outcomes only. No volunteers, trials or results are
manufactured. Every included volunteer must have observations in BOTH conditions.
The same volunteer sample is used for both arms of every bootstrap replicate.
Negative delta means a lower wrong-bin rate with the app; an interval must lie
strictly below zero before reporting evidence of a reduction in this small pilot.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ml.src.calibration import _positive_integer
from ml.src.evaluate import write_json


def _correct(value):
    if isinstance(value, (bool, np.bool_)):
        return int(value)
    if isinstance(value, (int, np.integer)) and value in (0, 1):
        return int(value)
    if isinstance(value, str):
        value = value.strip().lower()
        if value in {"0", "1", "true", "false"}:
            return int(value in {"1", "true"})
    raise ValueError("correct must be a nonmissing binary outcome: 0/1 or true/false")


def analyze_study(rows, baseline_condition="baseline", app_condition="app", n_boot=2000, seed=0):
    """Estimate app minus baseline wrong-bin rate, paired at volunteer level.

    The primary estimand is the pooled trial error-rate difference; each arm keeps
    its observed trial denominator. Also report equal-volunteer-weighted change.
    This descriptive pilot is not a causal trial unless its study design supports
    that interpretation. A one-volunteer study has no between-person CI.
    """
    if not isinstance(rows, (list, tuple)) or not rows:
        raise ValueError("Study must contain genuine observed rows; an empty file has no measurable effect")
    conditions = [baseline_condition, app_condition]
    if any(not isinstance(v, str) or not v.strip() or v != v.strip() for v in conditions) or conditions[0] == conditions[1]:
        raise ValueError("baseline and app conditions must be distinct non-empty strings")
    n_boot = _positive_integer(n_boot, "n_boot")
    volunteers = {}
    seen_trials = set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or not {"volunteer_id", "condition", "correct"}.issubset(row):
            raise ValueError(f"row {i} must include volunteer_id, condition and correct")
        volunteer = row["volunteer_id"]
        if not isinstance(volunteer, str) or not volunteer.strip() or volunteer.strip().lower() in {"nan", "none", "null"}:
            raise ValueError(f"row {i} must have a nonmissing pseudonymous volunteer_id")
        volunteer = volunteer.strip()
        condition = row["condition"]
        if condition not in conditions:
            raise ValueError(f"row {i} has an unexpected condition; expected {conditions}")
        correct = _correct(row["correct"])
        # Optional trial IDs identify duplicated recorded observations. Object IDs
        # alone are not trial IDs: repeated real trials need explicit trial IDs.
        trial = row.get("trial_id")
        if trial is not None and trial != "":
            key = (volunteer, condition, str(trial).strip())
            if key in seen_trials:
                raise ValueError("duplicate volunteer/condition/trial_id observation")
            seen_trials.add(key)
        totals = volunteers.setdefault(volunteer, np.zeros((2, 2), dtype=np.int64))
        arm = conditions.index(condition)
        totals[arm, 0] += 1 - correct
        totals[arm, 1] += 1
    ids = sorted(volunteers)
    data = np.stack([volunteers[v] for v in ids])
    if np.any(data[:, :, 1] == 0):
        raise ValueError("Paired analysis requires BOTH conditions for every volunteer; do not silently impute or drop missing arms")
    wrong = data[:, :, 0].sum(axis=0)
    trials = data[:, :, 1].sum(axis=0)
    rates = wrong / trials
    delta = float(rates[1] - rates[0])
    volunteer_changes = data[:, 1, 0] / data[:, 1, 1] - data[:, 0, 0] / data[:, 0, 1]
    ci = [None, None]
    equal_weight_ci = [None, None]
    if len(ids) >= 2:
        rng = np.random.default_rng(seed)
        deltas = np.empty(n_boot)
        volunteer_deltas = np.empty(n_boot)
        for i in range(n_boot):
            # Crucially, ONE shared resampling index selects both conditions.
            index = rng.integers(0, len(ids), len(ids))
            sampled = data[index]
            replicate_rates = sampled[:, :, 0].sum(axis=0) / sampled[:, :, 1].sum(axis=0)
            deltas[i] = replicate_rates[1] - replicate_rates[0]
            volunteer_deltas[i] = volunteer_changes[index].mean()
        ci = [float(v) for v in np.percentile(deltas, [2.5, 97.5])]
        equal_weight_ci = [float(v) for v in np.percentile(volunteer_deltas, [2.5, 97.5])]
    excludes_zero = None if ci[0] is None else bool(ci[1] < 0 or ci[0] > 0)
    evidence_reduction = None if ci[0] is None else bool(ci[1] < 0)
    interpretation = (
        "Undefined between-volunteer interval: at least two paired volunteers are required." if ci[0] is None else
        "Interval is strictly below zero: this pilot provides evidence of a reduction, not proof of general effectiveness." if ci[1] < 0 else
        "Interval is strictly above zero: this pilot suggests higher wrong-bin error with the app." if ci[0] > 0 else
        "Interval includes zero: do not claim a demonstrated reduction in wrong-bin error."
    )
    result = {
        "schema_version": 1, "n_volunteers": len(ids), "n_observed_trials": len(rows),
        "baseline_condition": baseline_condition, "app_condition": app_condition,
        "baseline_wrong": int(wrong[0]), "baseline_trials": int(trials[0]),
        "app_wrong": int(wrong[1]), "app_trials": int(trials[1]),
        "baseline_wrong_bin_rate": float(rates[0]), "app_wrong_bin_rate": float(rates[1]),
        "wrong_bin_rate_delta": delta, "wrong_bin_rate_delta_ci95": ci,
        "delta_definition": "App minus baseline pooled observed trial wrong-bin rate; negative favors app.",
        "absolute_reduction_percentage_points": -100 * delta,
        "relative_error_reduction": float((rates[0] - rates[1]) / rates[0]) if rates[0] > 0 else None,
        "ci_excludes_zero": excludes_zero, "evidence_of_reduction": evidence_reduction,
        "interpretation": interpretation,
        "equal_volunteer_weighted_delta": float(volunteer_changes.mean()),
        "equal_volunteer_weighted_delta_ci95": equal_weight_ci,
        "bootstrap": {"method": "Paired whole-volunteer percentile bootstrap", "level": 0.95,
                      "n_boot": n_boot, "seed": int(seed),
                      "resampling": "Sample volunteers with replacement; retain every observed trial in both conditions."},
        "warnings": ["Small descriptive pilot; uncertainty does not address order, learning, sampling or observer bias.",
                     "CSV authenticity, consent and independently checked disposal outcomes require team review."],
    }
    if np.any(data[:, 0, 1] != data[:, 1, 1]):
        result["warnings"].append("Some volunteers have unequal arm trial counts; pooled and equal-volunteer estimands may differ.")
    json.dumps(result, allow_nan=False)
    return result


def run_study(csv_path, baseline_condition="baseline", app_condition="app", n_boot=2000, seed=0):
    path = Path(csv_path)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"volunteer_id", "condition", "correct"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("study CSV must contain volunteer_id, condition, correct")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("study CSV header contains duplicate fields")
        rows = list(reader)
        if any(None in row for row in rows):
            raise ValueError("study CSV has rows with more values than header fields")
    result = analyze_study(rows, baseline_condition, app_condition, n_boot, seed)
    result["input_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    result["source"] = "User-supplied observed study CSV; authenticity requires team review."
    # Deliberately do not publish volunteer IDs, raw rows or private file paths.
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--baseline-condition", default="baseline")
    parser.add_argument("--app-condition", default="app")
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--output", type=Path, help="Optional private JSON output; contains no volunteer IDs")
    args = parser.parse_args(argv)
    try:
        result = run_study(args.csv_path, args.baseline_condition, args.app_condition, args.n_boot, args.seed)
        if args.output:
            if args.output.resolve() == args.csv_path.resolve():
                raise ValueError("Output must not overwrite the raw observed study CSV")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            write_json(args.output, result)
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        parser.exit(2, f"Study analysis blocked: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
