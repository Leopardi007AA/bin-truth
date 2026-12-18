"""Synthetic SOFTWARE TESTS ONLY: these arrays are not model-performance evidence."""
import json

import numpy as np
import pytest

from ml.src.calibration import (
    ABSTAIN_TAU, choose_tau, cluster_bootstrap_ci, cluster_ratio_ci, ece,
    fit_temperature, nll, reliability_bins, risk_coverage, selective_stats,
    softmax, validate_groups, wilson_interval,
)
from ml.src.calibrate import calibrate_arrays, run_calibration


@pytest.mark.parametrize("bad", [[], [[np.nan, 0]], [[np.inf, 0]], [[True, False]],
                                [["1", "0"]], [[1 + 2j, 0]], [1, 2], np.empty((1, 0))])
def test_logits_reject_nonfinite_nonreal_or_invalid_shapes(bad):
    with pytest.raises(ValueError):
        softmax(bad)


@pytest.mark.parametrize("temperature", [0, -1, np.nan, np.inf, True, "1"])
def test_temperature_must_be_finite_positive_real(temperature):
    with pytest.raises(ValueError):
        softmax([[1, 0]], temperature)


@pytest.mark.parametrize("labels", [[0.5], [0.0], [True], ["0"], [[0]], [-1], [2], [0, 1]])
def test_no_silent_label_casting_or_invalid_indexes(labels):
    with pytest.raises(ValueError):
        nll([[1, 0]], labels)
    with pytest.raises(ValueError):
        choose_tau([[0.8, 0.2]], labels, min_answered=1)


def test_stable_nll_has_no_epsilon_clipping_and_softmax_does_not_mutate():
    x = np.array([[1000., -1000.], [-1000., 1000.]])
    original = x.copy()
    assert nll(x, [1, 0]) == pytest.approx(2000.)
    assert np.allclose(softmax(x).sum(axis=1), 1)
    assert np.array_equal(x, original)
    assert np.allclose(softmax(x + 1e8), softmax(x))


@pytest.mark.parametrize("probs", [[], [[0.8, 0.3]], [[-0.1, 1.1]], [[0.5, np.nan]],
                                  [[0.5, np.inf]], [[".8", ".2"]], [[True, False]]])
def test_probability_matrix_validation_is_shared(probs):
    for func in (ece, choose_tau, risk_coverage):
        with pytest.raises(ValueError):
            func(probs, [0])
    with pytest.raises(ValueError):
        selective_stats(probs, [0], 0.8)


def test_tie_block_cannot_be_partially_answered_to_reach_target():
    probs = np.tile([0.8, 0.2], (40, 1))
    labels = np.r_[np.zeros(30, dtype=int), np.ones(10, dtype=int)]
    assert choose_tau(probs, labels) == ABSTAIN_TAU
    assert choose_tau(probs[::-1], labels[::-1]) == ABSTAIN_TAU


def test_lowest_attainable_threshold_matches_exhaustive_search():
    probs = np.vstack([np.tile([0.95, .05], (30, 1)),
                       np.tile([.8, .2], (10, 1)), np.tile([.6, .4], (10, 1))])
    y = np.r_[np.zeros(38, dtype=int), np.ones(12, dtype=int)]
    valid = [float(t) for t in np.unique(probs.max(axis=1))
             if selective_stats(probs, y, t)["answered"] >= 30
             and selective_stats(probs, y, t)["selective_accuracy"] >= .95]
    assert choose_tau(probs, y) == (min(valid) if valid else ABSTAIN_TAU)


def test_target_exactly_met_with_minimum_answers_is_accepted():
    probs = np.tile([.8, .2], (40, 1))
    y = np.r_[np.zeros(38, dtype=int), np.ones(2, dtype=int)]
    assert choose_tau(probs, y) == .8
    assert choose_tau(probs[:29], y[:29]) == ABSTAIN_TAU


@pytest.mark.parametrize("kwargs", [{"target_acc": 0}, {"target_acc": 1.1}, {"target_acc": np.nan},
                                   {"min_answered": 0}, {"min_answered": 1.5}, {"min_answered": True}])
def test_invalid_threshold_goals_rejected(kwargs):
    with pytest.raises(ValueError):
        choose_tau([[.8, .2]], [0], **kwargs)


def test_always_abstain_and_undefined_statistics_are_strict_json_null():
    result = selective_stats([[1., 0.], [0., 1.]], [0, 0], ABSTAIN_TAU)
    assert result["coverage"] == 0
    assert result["answered"] == 0
    assert result["selective_accuracy"] is None
    assert result["confident_wrong_rate"] == 0
    assert "null" in json.dumps(result, allow_nan=False)
    assert wilson_interval(0, 0) == (None, None)


@pytest.mark.parametrize("tau", [np.nan, np.inf, -0.1, 1.001, 1.1, True, "0.8"])
def test_tau_has_explicit_sentinel_only(tau):
    with pytest.raises(ValueError):
        selective_stats([[1., 0.]], [0], tau)


def test_risk_coverage_retains_whole_tie_blocks():
    p = np.array([[.9, .1], [.9, .1], [.6, .4], [.6, .4], [.6, .4]])
    y = np.array([0, 1, 0, 0, 1])
    coverage, risk = risk_coverage(p, y)
    assert np.allclose(coverage, [2 / 5, 1])
    assert np.allclose(risk, [1 / 2, 2 / 5])


def test_reliability_bins_include_one_and_empty_bins_are_null():
    bins = reliability_bins([[1, 0], [.5, .5]], [0, 1], n_bins=2)
    assert sum(b["count"] for b in bins) == 2
    assert bins[0]["accuracy"] is None
    assert ece([[1, 0], [.5, .5]], [0, 1], n_bins=2) == pytest.approx(.25)
    with pytest.raises(ValueError):
        ece([[1, 0]], [0], n_bins=1.5)


def test_fit_minimizes_calibration_nll_and_considers_endpoints():
    x = np.array([[5., 0], [0, 5.], [4., 0], [0, 4.]])
    y = np.array([0, 1, 1, 0])
    t = fit_temperature(x, y)
    assert 0.05 <= t <= 10
    assert nll(x, y, t) <= nll(x, y) + 1e-10
    all_wrong_t = fit_temperature([[10., 0], [0, 10.]], [1, 0])
    assert all_wrong_t == 10


def test_pure_calibration_records_protocol_and_no_answer_outcome():
    result = calibrate_arrays([[2., 0], [0, 2.]], [0, 1])
    assert result["calibrated"] is True
    assert result["tau"] == ABSTAIN_TAU
    assert result["threshold_target_met"] is False
    assert result["calibration_selective_stats"]["selective_accuracy"] is None
    assert result["nll_after"] <= result["nll_before"]
    json.dumps(result, allow_nan=False)


def test_ratio_bootstrap_resamples_all_objects_with_random_denominator():
    groups = np.array(["a", "a", "a", "b", "b", "c"])
    answered = np.array([1, 0, 0, 1, 1, 1])
    correct_answers = np.array([1, 0, 0, 0, 1, 0])
    actual = cluster_ratio_ci(correct_answers, answered, groups, n_boot=300, seed=42)
    rng = np.random.default_rng(42)
    num = np.array([1, 1, 0])
    den = np.array([1, 2, 1])
    samples = []
    for _ in range(300):
        indices = rng.integers(0, 3, 3)
        samples.append(num[indices].sum() / den[indices].sum())
    assert actual == pytest.approx(np.percentile(samples, [2.5, 97.5]))


def test_cluster_mean_matches_whole_object_weighted_resampling():
    values = np.array([1., 1., 0., 0.])
    groups = ["a", "a", "a", "b"]
    actual = cluster_bootstrap_ci(values, groups, n_boot=200, seed=4)
    rng = np.random.default_rng(4)
    sums, counts = np.array([2., 0.]), np.array([3, 1])
    means = []
    for _ in range(200):
        ids = rng.integers(0, 2, 2)
        means.append(sums[ids].sum() / counts[ids].sum())
    assert actual == pytest.approx(np.percentile(means, [2.5, 97.5]))


def test_unsupported_intervals_are_null_not_fake_certainty():
    assert cluster_bootstrap_ci([1, 0], ["only", "only"]) == (None, None)
    assert cluster_ratio_ci([0, 0], [0, 0], ["a", "b"]) == (None, None)
    assert cluster_ratio_ci([1, 0, 0], [1, 0, 0], ["a", "b", "c"], n_boot=1000) == (None, None)


@pytest.mark.parametrize("groups", [[""], [None], [np.nan], [True], [1.5], [["a"]], ["nan"]])
def test_missing_or_non_scalar_object_ids_rejected(groups):
    with pytest.raises(ValueError):
        validate_groups(groups, 1)


def test_invalid_ratio_and_cluster_inputs_rejected():
    for numerator, denominator in [([2, 0], [1, 1]), ([1, 0], [-1, 1]), ([1, 0], [np.nan, 1])]:
        with pytest.raises(ValueError):
            cluster_ratio_ci(numerator, denominator, ["a", "b"])
    with pytest.raises(ValueError):
        cluster_bootstrap_ci([1, np.inf], ["a", "b"])
    with pytest.raises(ValueError):
        cluster_bootstrap_ci([1, 0], ["a", "b"], n_boot=1.5)


def test_calibration_refuses_frozen_artifacts_before_reading_data(tmp_path):
    # The empty JSON is a synthetic gate fixture, not a model freeze artifact.
    (tmp_path / "freeze.json").write_text("{}")
    with pytest.raises(RuntimeError, match="frozen"):
        run_calibration(tmp_path, tmp_path / "taxonomy.yaml", tmp_path / "photos", "software-test")
