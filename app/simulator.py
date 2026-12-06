"""Paper-investing maths. All numbers come from this module, never from the LLM."""
from __future__ import annotations

import numpy as np

from .assumptions import ASSET_ORDER, ASSETS, CORR, DEFAULT_INFLATION, DISCLAIMER


def validate_allocation(allocation: dict[str, float]) -> np.ndarray:
    """Percent weights per asset -> normalised numpy weights in ASSET_ORDER. Raises ValueError if invalid."""
    unknown = set(allocation) - set(ASSET_ORDER)
    if unknown:
        raise ValueError(f"Unknown asset classes: {sorted(unknown)}")
    if any(v < 0 for v in allocation.values()):
        raise ValueError("Allocation percentages cannot be negative")
    total = sum(allocation.values())
    if abs(total - 100.0) > 0.5:
        raise ValueError(f"Allocation must add up to 100% (got {total:g}%)")
    return np.array([allocation.get(a, 0.0) for a in ASSET_ORDER], dtype=float) / total


def total_contributed(initial: float, monthly: float, years: int) -> float:
    return initial + monthly * 12 * years


def future_value(principal: float, monthly: float, annual_rate: float, years: int) -> float:
    """Deterministic growth: effective annual rate, contributions at the end of each month."""
    n = years * 12
    r = (1 + annual_rate) ** (1 / 12) - 1
    if r == 0:
        return principal + monthly * n
    g = (1 + r) ** n
    return principal * g + monthly * (g - 1) / r


def portfolio_stats(w: np.ndarray) -> tuple[float, float]:
    mu = np.array([ASSETS[a]["expected_return"] for a in ASSET_ORDER])
    sd = np.array([ASSETS[a]["volatility"] for a in ASSET_ORDER])
    cov = CORR * np.outer(sd, sd)
    return float(w @ mu), float(np.sqrt(w @ cov @ w))


def _log_params() -> tuple[np.ndarray, np.ndarray]:
    """Lognormal parameters whose arithmetic mean/stdev match the stated expected return / volatility."""
    m = np.array([ASSETS[a]["expected_return"] for a in ASSET_ORDER])
    s = np.array([ASSETS[a]["volatility"] for a in ASSET_ORDER])
    sig = np.sqrt(np.log1p((s / (1 + m)) ** 2))
    mu = np.log1p(m) - 0.5 * sig**2
    return mu, sig


def simulate(
    initial: float,
    monthly: float,
    years: int,
    allocation: dict[str, float],
    inflation: float = DEFAULT_INFLATION,
    n_paths: int = 2000,
    seed: int | None = 42,
) -> dict:
    w = validate_allocation(allocation)
    months = years * 12
    mu_log, sig_log = _log_params()
    mu_m, sig_m = mu_log / 12, sig_log / np.sqrt(12)
    chol = np.linalg.cholesky(CORR)
    rng = np.random.default_rng(seed)

    bal = np.full(n_paths, float(initial))
    snaps = [bal.copy()]
    for month in range(1, months + 1):
        z = rng.standard_normal((n_paths, len(ASSET_ORDER))) @ chol.T
        gross = np.exp(mu_m + sig_m * z)  # per-asset monthly growth factor
        bal = bal * (gross @ w) + monthly  # rebalanced to target weights every month
        if month % 12 == 0:
            snaps.append(bal.copy())
    snaps_arr = np.array(snaps)  # shape (years+1, n_paths)

    deflator = (1 + inflation) ** np.arange(years + 1)
    pct = lambda arr, q: np.percentile(arr, q, axis=-1)  # noqa: E731
    nominal = {f"p{q}": pct(snaps_arr, q) for q in (10, 50, 90)}
    real_final = snaps_arr[-1] / deflator[-1]
    contributed = total_contributed(initial, monthly, years)
    exp_ret, vol = portfolio_stats(w)
    r2 = lambda x: round(float(x), 2)  # noqa: E731

    return {
        "inputs": {
            "initial": initial, "monthly": monthly, "years": years, "allocation": allocation,
            "inflation": inflation, "n_paths": n_paths, "seed": seed,
        },
        "contributed": r2(contributed),
        "expected_path_final": r2(future_value(initial, monthly, exp_ret, years)),
        "portfolio": {"expected_return": round(exp_ret, 4), "volatility": round(vol, 4)},
        "final": {
            "nominal": {k: r2(v[-1]) for k, v in nominal.items()},
            "real": {f"p{q}": r2(np.percentile(real_final, q)) for q in (10, 50, 90)},
        },
        "prob_below_contributions": round(float(np.mean(snaps_arr[-1] < contributed)), 4),
        "prob_below_contributions_real": round(float(np.mean(real_final < contributed)), 4),
        "series": {
            "years": list(range(years + 1)),
            **{k: [r2(x) for x in v] for k, v in nominal.items()},
            "contributed": [r2(total_contributed(initial, monthly, y)) for y in range(years + 1)],
        },
        "disclaimer": DISCLAIMER,
    }
