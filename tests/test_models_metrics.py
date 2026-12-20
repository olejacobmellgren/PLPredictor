import numpy as np
import pytest

from src import config as C
from src.evaluation import (load_modelling_data, paired_diff_ci, per_match_brier, per_match_log_loss, per_match_rps)
from src.models import dc_tau, outcome_probs, score_matrices


def test_log_loss_known_value():
    p = np.array([[0.5, 0.3, 0.2]]); assert np.isclose(per_match_log_loss(p, np.array([0]))[0], -np.log(0.5))


def test_brier_known_value_and_perfect():
    assert np.isclose(per_match_brier(np.array([[1.0, 0, 0]]), np.array([0]))[0], 0)
    assert np.isclose(per_match_brier(np.array([[0.5, 0.3, 0.2]]), np.array([0]))[0], 0.25 + 0.09 + 0.04)


def test_rps_is_ordinal():
    # predicting home when away happened is worse than predicting draw when away happened
    far = per_match_rps(np.array([[1.0, 0, 0]]), np.array([2]))[0]
    near = per_match_rps(np.array([[0, 1.0, 0]]), np.array([2]))[0]
    assert far > near and np.isclose(far, 1.0) and np.isclose(near, 0.5)


def test_score_matrix_normalised_and_outcomes_sum_to_one():
    lh, la = np.array([1.5, 0.8]), np.array([1.1, 1.9])
    P = score_matrices(lh, la, rho=-0.05)
    assert np.allclose(P.sum(axis=(1, 2)), 1) and (P >= 0).all()
    o = outcome_probs(P)
    assert np.allclose(o.sum(1), 1)
    assert o[0, 0] > o[0, 2] and o[1, 2] > o[1, 0]          # stronger side is favoured


def test_dixon_coles_only_changes_low_scores():
    lh, la = np.array([1.4]), np.array([1.2])
    P0, P1 = score_matrices(lh, la, 0.0), score_matrices(lh, la, -0.1)
    assert not np.allclose(P0[0, :2, :2], P1[0, :2, :2])
    # tau is exactly 1 outside {0,1}x{0,1}
    i, j = np.array([2, 0, 3]), np.array([2, 2, 0])
    assert np.allclose(dc_tau(i, j, np.ones(3), np.ones(3), -0.1), 1)


def test_paired_bootstrap_detects_clear_difference():
    rng = np.random.default_rng(1); a = rng.random(500); b = a + 0.1
    d, lo, hi = paired_diff_ci(a, b, n=500)
    assert hi < 0 and np.isclose(d, -0.1)


@pytest.mark.skipif(not (C.DATA_PROCESSED / "features.csv").exists(), reason="build features first")
def test_final_test_season_is_hidden_by_default():
    assert load_modelling_data().season.max() < C.FINAL_TEST_SEASON
    assert load_modelling_data(include_final=True).season.max() == C.FINAL_TEST_SEASON
