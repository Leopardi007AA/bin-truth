"""Synthetic SOFTWARE TESTS ONLY; no fixture person/trial is pilot-study evidence."""
import json

import numpy as np
import pytest

from ml.src.study_bootstrap import analyze_study, run_study


def software_rows():
    # Artificial paired outcomes validate code only; never publish them as people.
    return [
        {"volunteer_id": "software-a", "condition": "baseline", "correct": 0},
        {"volunteer_id": "software-a", "condition": "app", "correct": 1},
        {"volunteer_id": "software-b", "condition": "baseline", "correct": 1},
        {"volunteer_id": "software-b", "condition": "app", "correct": 1},
        {"volunteer_id": "software-c", "condition": "baseline", "correct": 0},
        {"volunteer_id": "software-c", "condition": "app", "correct": 0},
    ]


def test_primary_difference_and_paired_resampling_match_reference():
    result = analyze_study(software_rows(), n_boot=300, seed=7)
    assert result["n_volunteers"] == 3
    assert result["n_observed_trials"] == 6
    assert result["wrong_bin_rate_delta"] == pytest.approx(-1 / 3)
    rng = np.random.default_rng(7)
    baseline_wrong = np.array([1, 0, 1])
    app_wrong = np.array([0, 0, 1])
    expected = []
    for _ in range(300):
        index = rng.integers(0, 3, 3)
        expected.append(app_wrong[index].mean() - baseline_wrong[index].mean())
    assert result["wrong_bin_rate_delta_ci95"] == pytest.approx(np.percentile(expected, [2.5, 97.5]))
    assert result["ci_excludes_zero"] is False
    assert result["evidence_of_reduction"] is False
    json.dumps(result, allow_nan=False)


def test_one_volunteer_has_no_invented_between_person_interval():
    result = analyze_study(software_rows()[:2], n_boot=50)
    assert result["wrong_bin_rate_delta_ci95"] == [None, None]
    assert result["ci_excludes_zero"] is None
    assert result["evidence_of_reduction"] is None
    json.dumps(result, allow_nan=False)


def test_no_baseline_errors_has_undefined_relative_reduction():
    rows = software_rows()
    for row in rows:
        row["correct"] = 1
    result = analyze_study(rows, n_boot=50)
    assert result["relative_error_reduction"] is None
    assert result["wrong_bin_rate_delta"] == 0
    assert result["evidence_of_reduction"] is False


def test_pairing_preserves_correlation_in_both_conditions():
    rows = software_rows()
    for row in rows:
        row["correct"] = int(row["volunteer_id"] == "software-a")
    result = analyze_study(rows, n_boot=100)
    assert result["wrong_bin_rate_delta_ci95"] == [0., 0.]


def test_unequal_actual_trials_are_retained_not_imputed():
    rows = software_rows()
    rows += [{"volunteer_id": "software-a", "condition": "app", "correct": 1}] * 2
    result = analyze_study(rows, n_boot=50)
    assert result["baseline_trials"] == 3
    assert result["app_trials"] == 5
    assert result["wrong_bin_rate_delta"] == pytest.approx(1 / 5 - 2 / 3)
    assert any("unequal" in warning for warning in result["warnings"])


@pytest.mark.parametrize("bad", [[], [{"volunteer_id": "x", "condition": "baseline", "correct": 0}],
    [{"volunteer_id": "", "condition": "baseline", "correct": 0}],
    [{"volunteer_id": "x", "condition": "other", "correct": 0}],
    [{"volunteer_id": "x", "condition": "baseline", "correct": .5}],
    [{"volunteer_id": "x", "condition": "baseline", "correct": "nan"}],
    [{"volunteer_id": "x", "condition": "baseline", "correct": np.nan}],
    [{"volunteer_id": "x", "condition": "baseline", "correct": 2}],
    [{"condition": "baseline", "correct": 0}],
])
def test_missing_invalid_or_unpaired_observations_are_not_imputed(bad):
    with pytest.raises(ValueError):
        analyze_study(bad)


def test_duplicate_explicit_trial_ids_rejected():
    rows = software_rows()
    rows[0]["trial_id"] = "software-trial"
    rows.append(dict(rows[0]))
    with pytest.raises(ValueError, match="duplicate"):
        analyze_study(rows)


def test_custom_condition_names_and_string_binary_values():
    rows = software_rows()
    for row in rows:
        row["condition"] = "without_app" if row["condition"] == "baseline" else "with_app"
        row["correct"] = "true" if row["correct"] else "false"
    result = analyze_study(rows, "without_app", "with_app", n_boot=50)
    assert result["wrong_bin_rate_delta"] == pytest.approx(-1 / 3)
    with pytest.raises(ValueError):
        analyze_study(rows, "same", "same")
    with pytest.raises(ValueError):
        analyze_study(rows, "without_app", "with_app", n_boot=1.5)


def test_csv_source_hash_no_private_ids_or_raw_path_published(tmp_path):
    path = tmp_path / "software-study.csv"
    path.write_text("volunteer_id,condition,correct\nsoftware-a,baseline,0\nsoftware-a,app,1\nsoftware-b,baseline,1\nsoftware-b,app,1\n")
    result = run_study(path, n_boot=50)
    serialized = json.dumps(result, allow_nan=False)
    assert len(result["input_sha256"]) == 64
    assert "software-a" not in serialized
    assert str(path) not in serialized
    assert "team review" in result["source"]


def test_empty_or_malformed_csv_has_no_results(tmp_path):
    path = tmp_path / "software-study.csv"
    for content in ["", "volunteer_id,condition,correct\n", "volunteer_id,correct\nx,1\n",
                    "volunteer_id,condition,correct,correct\nx,app,1,1\n",
                    "volunteer_id,condition,correct\nx,app,1,EXTRA\n"]:
        path.write_text(content)
        with pytest.raises(ValueError):
            run_study(path)
