"""Synthetic SOFTWARE TESTS ONLY; no fixture is a real model or benchmark result."""
import csv
import json
from pathlib import Path

import numpy as np
import pytest

from backend.app.rules_engine import RuleSet
from ml.src import artifacts
from ml.src.evaluate import (
    evaluate_arrays, read_strict_json, run_evaluation, validate_metadata,
    write_failures, write_figures,
)


def software_rows():
    return [
        {"photo_id": "software-a.jpg", "object_id": "a", "item": "paper", "split": "test",
         "person": "software-labeler", "checked_by": "software-reviewer"},
        {"photo_id": "software-b.jpg", "object_id": "b", "item": "paper", "split": "test",
         "person": "software-labeler", "checked_by": "software-reviewer"},
    ]


def software_rules(slug="city"):
    return RuleSet({
        "municipality": slug, "name": "Software fixture city",
        "bins": {"paper_bin": {"stream": "paper"}, "metal_bin": {"stream": "metal"}},
        "rules": [{"item": "paper", "bin": "paper_bin"},
                  {"item": "metal_can", "bin": "metal_bin"}],
    })


def evaluate_fixture(**kwargs):
    params = {"logits": [[3., 0], [0, 3.]], "y": [0, 0], "groups": ["a", "b"],
              "labels": ["paper", "metal_can"], "temperature": 1., "tau": .9,
              "n_boot": 100}
    params.update(kwargs)
    return evaluate_arrays(**params)


def test_exact_confusion_and_macro_f1_include_absent_frozen_classes():
    result = evaluate_fixture(logits=[[3., 0, -1], [0, 3., -1]], labels=["paper", "metal_can", "glass"])
    assert result["top1_acc"] == .5
    assert result["confusion_matrix"] == [[1, 1, 0], [0, 0, 0], [0, 0, 0]]
    assert result["macro_f1"] == pytest.approx(np.mean([2 / 3, 0, 0]))
    assert result["confusion_matrix_row_normalized"][1] == [None, None, None]
    assert result["n_photos"] == 2
    assert result["n_objects"] == 2
    assert result["nll_before"] == result["nll_after"]
    json.dumps(result, allow_nan=False)


def test_all_abstain_has_null_selective_accuracy_and_ratio_ci():
    result = evaluate_fixture(tau=1.01)
    assert result["coverage"] == 0
    assert result["selective_accuracy"] is None
    assert result["selective_accuracy_ci95"] == [None, None]
    assert result["confident_wrong_rate"] == 0
    assert result["coverage_ci95"] == [0., 0.]
    json.dumps(result, allow_nan=False)


def test_ratio_ci_uses_original_groups_not_only_answered_rows():
    result = evaluate_fixture(logits=[[3., 0], [0, 3.], [0.1, 0]], y=[0, 0, 0],
                              groups=["a", "b", "c"], tau=.9)
    assert result["answered"] == 2
    assert result["selective_accuracy"] == .5
    assert result["coverage"] == pytest.approx(2 / 3)
    # Zero-answer object remains in the resampling population. With two supported
    # objects, more than 95% of these replicates still have a valid denominator.
    assert result["selective_accuracy_ci95"] == [0., 1.]


@pytest.mark.parametrize("change", [
    {"y": [0.0, 0.0]}, {"groups": ["a"]}, {"labels": ["paper", "paper"]},
    {"logits": [[np.nan, 0], [0, 3]]}, {"temperature": np.inf}, {"tau": 1.005},
    {"n_boot": 1.5}, {"n_bins": 0},
])
def test_pure_evaluation_rejects_invalid_inputs(change):
    with pytest.raises(ValueError):
        evaluate_fixture(**change)


def test_metadata_row_order_labels_and_groups_must_match():
    rows = software_rows()
    for field, value in [("object_id", "wrong"), ("item", "metal_can"), ("split", "calib"), ("photo_id", "")]:
        changed = [dict(r) for r in rows]
        changed[0][field] = value
        with pytest.raises(ValueError):
            evaluate_fixture(metadata=changed)
    with pytest.raises(ValueError):
        evaluate_fixture(metadata=[rows[0], rows[0]])


def test_missing_bin_truth_is_unavailable_not_self_evaluated_from_rules():
    result = evaluate_fixture(metadata=software_rows(), all_rules={"city": software_rules()})
    city = result["end_to_end"]["city"]
    assert city["status"] == "unavailable"
    assert city["n_human_bin_labels"] == 0
    assert city["right_bin_all"] is None
    assert city["right_bin_answered"] is None
    assert city["baseline_right_bin"] is None


def test_genuine_truth_contract_scores_only_independently_labelled_rows():
    # These are explicitly synthetic field-contract fixtures, not human outcomes.
    rows = software_rows()
    for row in rows:
        row.update(gt_bin_city="paper_bin", gt_stream_city="paper", gt_checked_by_city="software-bin-reviewer")
    result = evaluate_fixture(metadata=rows, all_rules={"city": software_rules(), "other": software_rules("other")})
    city = result["end_to_end"]["city"]
    assert city["status"] == "available"
    assert city["right_bin_all"] == .5
    assert city["right_bin_answered"] == .5
    assert city["bin_coverage"] == 1
    assert city["confident_wrong_bin_rate"] == .5
    assert city["baseline_right_bin"] == .5
    assert city["local_minus_baseline_stream_delta"] == 0


def test_missing_predictions_and_unknown_truth_never_count_none_equals_none():
    rows = software_rows()
    rows[0].update(gt_bin_city="unknown_rule", gt_checked_by_city="software-bin-reviewer")
    rules = RuleSet({"municipality": "city", "bins": {}, "rules": []})
    result = evaluate_fixture(metadata=rows, all_rules={"city": rules})
    assert result["end_to_end"]["city"]["right_bin_all"] is None
    assert result["end_to_end"]["city"]["n_human_bin_labels"] == 0


def test_bin_truth_requires_independent_checker_and_known_bin():
    for checker, bin_id in [("", "paper_bin"), ("software-labeler", "paper_bin"),
                            ("software-bin-reviewer", "made_up_bin")]:
        rows = software_rows()
        rows[0].update(gt_bin_city=bin_id, gt_checked_by_city=checker)
        with pytest.raises(ValueError):
            evaluate_fixture(metadata=rows, all_rules={"city": software_rules()})


def test_boolean_attributes_are_not_truthy_csv_strings():
    rows = software_rows()
    for row in rows:
        row.update(soiled="false", gt_bin_city="paper_bin", gt_checked_by_city="software-bin-reviewer")
    rules = RuleSet({"municipality": "city", "bins": {"paper_bin": {"stream": "paper"}, "dirty_bin": {"stream": "residual"}},
                     "rules": [{"item": "paper", "bin": "paper_bin", "when": {"soiled": False}},
                               {"item": "paper", "bin": "dirty_bin", "when": {"soiled": True}}]})
    result = evaluate_fixture(logits=[[3, 0], [3, 0]], metadata=rows, all_rules={"city": rules})
    assert result["end_to_end"]["city"]["right_bin_all"] == 1
    rows[0]["soiled"] = "maybe"
    with pytest.raises(ValueError):
        evaluate_fixture(metadata=rows, all_rules={"city": rules})


def test_failure_csv_uses_observed_outcomes_and_omits_personal_fields(tmp_path):
    path = tmp_path / "software-failures.csv"
    write_failures([[3., 0], [0, 3.]], [0, 0], ["a", "b"], ["paper", "metal_can"], 1., .9,
                   software_rows(), path)
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    assert rows[0]["failure_type"] == "confident_wrong"
    assert rows[0]["true_item"] == "paper"
    assert rows[0]["predicted_item"] == "metal_can"
    assert "person" not in rows[0] and "notes" not in rows[0]


def test_strict_json_reader_rejects_nonstandard_values(tmp_path):
    path = tmp_path / "software.json"
    for token in ["NaN", "Infinity", "-Infinity"]:
        path.write_text('{"value":' + token + '}')
        with pytest.raises(ValueError):
            read_strict_json(path)


def gate_fixture(tmp_path, monkeypatch):
    """Temporary mocked file-gate fixtures, never deployed model artifacts."""
    import backend.app.rules_engine as rules_engine
    art = tmp_path / "software-artifacts"
    ev = art / "eval"
    ev.mkdir(parents=True)
    (art / "freeze.json").write_text("{}")
    (art / "calibration.json").write_text('{"temperature":1,"tau":0.9}')
    freeze_hash = artifacts.sha256_file(art / "freeze.json")
    (ev / "test_run.json").write_text(json.dumps({"status": "complete", "freeze_sha256": freeze_hash}))
    np.save(ev / "test_logits.npy", np.array([[3., 0], [0, 3.]]))
    np.save(ev / "test_y.npy", np.array([0, 0], dtype=np.int64))
    np.save(ev / "test_groups.npy", np.array(["a", "b"]))
    (ev / "test_meta.csv").write_text("software-test-only\n")
    monkeypatch.setattr(artifacts, "verify_freeze", lambda *a: {"software_fixture": True})
    monkeypatch.setattr(artifacts, "verify_logits_provenance", lambda *a: {"freeze_sha256": freeze_hash})
    monkeypatch.setattr(artifacts, "read_labels", lambda *a: ["paper", "metal_can"])
    monkeypatch.setattr(artifacts, "validate_benchmark", lambda *a, **k: software_rows())
    monkeypatch.setattr(rules_engine, "load_rules", lambda *a: {})
    return art


def test_freeze_verification_happens_before_reading_any_test_array(tmp_path, monkeypatch):
    calls = []
    def refuse(*args):
        calls.append("freeze")
        raise ValueError("software-test freeze refusal")
    monkeypatch.setattr(artifacts, "verify_freeze", refuse)
    monkeypatch.setattr(np, "load", lambda *a, **k: pytest.fail("test arrays opened before freeze"))
    with pytest.raises(ValueError, match="freeze refusal"):
        run_evaluation(tmp_path, tmp_path, tmp_path / "taxonomy", tmp_path / "photos")
    assert calls == ["freeze"]
    assert not (tmp_path / "eval/evaluation_run.json").exists()


def test_successful_evaluation_writes_strict_json_figures_and_blocks_rerun(tmp_path, monkeypatch):
    art = gate_fixture(tmp_path, monkeypatch)
    report = tmp_path / "software-EVAL.md"
    result = run_evaluation(art, tmp_path, tmp_path / "taxonomy", tmp_path / "photos", n_boot=50,
                            report_path=report)
    ev = art / "eval"
    assert read_strict_json(ev / "results.json")["top1_acc"] == result["top1_acc"]
    assert read_strict_json(ev / "evaluation_run.json")["status"] == "completed"
    assert "# Final test evaluation" in report.read_text()
    assert "| Top-1 accuracy | 0.500000 |" in report.read_text()
    assert "independently human-checked" in report.read_text()
    for name in ["reliability.png", "risk_coverage.png", "confusion.png", "failures.csv"]:
        assert (ev / name).stat().st_size > 0
    with pytest.raises(RuntimeError, match="one-shot"):
        run_evaluation(art, tmp_path, tmp_path / "taxonomy", tmp_path / "photos", n_boot=50)


def test_failed_inspection_consumes_gate_without_results(tmp_path, monkeypatch):
    art = gate_fixture(tmp_path, monkeypatch)
    np.save(art / "eval/test_y.npy", np.array([0.0, 0.0]))
    with pytest.raises(ValueError, match="integer"):
        run_evaluation(art, tmp_path, tmp_path / "taxonomy", tmp_path / "photos", n_boot=50)
    assert read_strict_json(art / "eval/evaluation_run.json")["status"] == "failed"
    assert not (art / "eval/results.json").exists()
    with pytest.raises(RuntimeError, match="already started"):
        run_evaluation(art, tmp_path, tmp_path / "taxonomy", tmp_path / "photos", n_boot=50)


def test_pickled_numpy_groups_cannot_be_loaded_by_evaluation(tmp_path, monkeypatch):
    art = gate_fixture(tmp_path, monkeypatch)
    np.save(art / "eval/test_groups.npy", np.array(["a", "b"], dtype=object))
    with pytest.raises(ValueError, match="allow_pickle=False"):
        run_evaluation(art, tmp_path, tmp_path / "taxonomy", tmp_path / "photos", n_boot=50)
    assert read_strict_json(art / "eval/evaluation_run.json")["status"] == "failed"


def test_incomplete_or_mismatched_test_inference_refused_before_gate(tmp_path, monkeypatch):
    art = gate_fixture(tmp_path, monkeypatch)
    (art / "eval/test_run.json").write_text('{"status":"started","freeze_sha256":"wrong"}')
    with pytest.raises(ValueError, match="complete"):
        run_evaluation(art, tmp_path, tmp_path / "taxonomy", tmp_path / "photos", n_boot=50)
    assert not (art / "eval/evaluation_run.json").exists()
