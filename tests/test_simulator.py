import numpy as np
import pytest

from app.assumptions import ASSET_ORDER, CORR
from app.simulator import future_value, simulate, total_contributed, validate_allocation

BALANCED = {"stocks": 60, "bonds": 30, "cash": 10}


def test_future_value_known_value():
    assert future_value(1000, 0, 0.05, 10) == pytest.approx(1000 * 1.05**10)


def test_future_value_zero_rate_is_sum_of_contributions():
    assert future_value(1000, 100, 0.0, 5) == pytest.approx(1000 + 100 * 60)


def test_dca_example_from_corpus_is_in_the_right_ballpark():
    # Wikipedia's DCA chart: $500/month for 40y at 10% -> about $2.8M
    assert 2.6e6 < future_value(0, 500, 0.10, 40) < 3.0e6


def test_total_contributed():
    assert total_contributed(1000, 200, 20) == 49_000


def test_correlation_matrix_is_valid():
    assert np.allclose(CORR, CORR.T)
    np.linalg.cholesky(CORR)  # raises if not positive definite
    assert CORR.shape == (len(ASSET_ORDER),) * 2


def test_allocation_validation():
    assert validate_allocation(BALANCED).sum() == pytest.approx(1.0)
    with pytest.raises(ValueError):
        validate_allocation({"stocks": 50})  # != 100
    with pytest.raises(ValueError):
        validate_allocation({"stocks": 100, "dogecoin": 0})
    with pytest.raises(ValueError):
        validate_allocation({"stocks": 120, "bonds": -20})


def test_monte_carlo_is_reproducible_with_seed():
    a = simulate(1000, 200, 10, BALANCED, n_paths=500, seed=7)
    b = simulate(1000, 200, 10, BALANCED, n_paths=500, seed=7)
    assert a["final"] == b["final"]


def test_percentiles_are_ordered_and_series_length_matches():
    r = simulate(1000, 200, 15, BALANCED, n_paths=500, seed=1)
    n = r["final"]["nominal"]
    assert n["p10"] <= n["p50"] <= n["p90"]
    assert len(r["series"]["years"]) == 16 == len(r["series"]["p50"])
    assert r["series"]["p50"][0] == 1000
    assert r["final"]["real"]["p50"] < n["p50"]  # inflation shrinks real value


def test_all_cash_is_nearly_deterministic():
    r = simulate(10_000, 0, 10, {"cash": 100}, n_paths=500, seed=3)
    assert r["final"]["nominal"]["p90"] / r["final"]["nominal"]["p10"] < 1.1
    assert r["final"]["nominal"]["p50"] == pytest.approx(future_value(10_000, 0, 0.03, 10), rel=0.03)


def test_riskier_mix_has_wider_range_than_safer_mix():
    safe = simulate(1000, 200, 20, {"bonds": 80, "cash": 20}, n_paths=1000, seed=5)["final"]["nominal"]
    risky = simulate(1000, 200, 20, {"stocks": 70, "crypto": 30}, n_paths=1000, seed=5)["final"]["nominal"]
    assert (risky["p90"] - risky["p10"]) / risky["p50"] > (safe["p90"] - safe["p10"]) / safe["p50"]
