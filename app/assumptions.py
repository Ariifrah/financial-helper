"""Asset-class assumptions used by the simulator, computed from historical data at import time.

Stocks, bonds, cash, real estate and gold come from Aswath Damodaran's "Historical Returns on Stocks,
Bonds and Bills" dataset (NYU Stern, annual US returns 1928-2025, updated January 2026), saved in
data/market/damodaran_returns_1928_2025.csv. Expected return = arithmetic mean of annual returns,
volatility = sample standard deviation, correlations = Pearson correlation of the same annual series.

Crypto has no long history, so its row is an explicit illustrative assumption, not data.
Past returns are not predictions; the UI shows these numbers and says so.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "market" / "damodaran_returns_1928_2025.csv"
DAMODARAN = "Damodaran, NYU Stern, US annual returns 1928-2025 (Jan 2026 update)"
DAMODARAN_URL = "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html"

ASSET_ORDER = ["stocks", "bonds", "cash", "real_estate", "gold", "crypto"]
HISTORICAL = ["stocks", "bonds", "cash", "real_estate", "gold"]

# asset key -> (CSV column, label shown in the UI)
_COLUMNS = {
    "stocks": ("sp500", "Stocks (S&P 500, dividends reinvested)"),
    "bonds": ("tbond10y", "Bonds (10-year US Treasury)"),
    "cash": ("tbill3m", "Cash (3-month US T-bills)"),
    "real_estate": ("realestate", "Real estate (US home prices)"),
    "gold": ("gold", "Gold"),
}

# Illustrative only: no reliable long-run history exists for crypto.
CRYPTO = {
    "label": "Crypto (highly speculative)",
    "expected_return": 0.12,
    "volatility": 0.70,
    "corr": {"stocks": 0.30, "bonds": 0.00, "cash": 0.00, "real_estate": 0.10, "gold": 0.10},
    "source": "Illustrative assumption (no long-term data); not from Damodaran",
}


def load_history(path: Path = DATA_FILE) -> tuple[list[int], np.ndarray]:
    """Annual returns as decimals, shape (years, len(HISTORICAL))."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    years = [int(r["year"]) for r in rows]
    data = np.array([[float(r[_COLUMNS[a][0]]) / 100 for a in HISTORICAL] for r in rows])
    return years, data


def _build() -> tuple[dict[str, dict], np.ndarray, tuple[int, int]]:
    years, x = load_history()
    mean, std = x.mean(axis=0), x.std(axis=0, ddof=1)
    period = (years[0], years[-1])
    assets: dict[str, dict] = {}
    for i, a in enumerate(HISTORICAL):
        assets[a] = {
            "label": _COLUMNS[a][1],
            "expected_return": round(float(mean[i]), 4),
            "volatility": round(float(std[i]), 4),
            "source": f"{DAMODARAN}; arithmetic mean and std. dev. of {period[0]}-{period[1]} annual returns",
            "source_url": DAMODARAN_URL,
        }
    assets["crypto"] = {k: v for k, v in CRYPTO.items() if k != "corr"}

    n = len(ASSET_ORDER)
    corr = np.eye(n)
    corr[: len(HISTORICAL), : len(HISTORICAL)] = np.corrcoef(x.T)
    c = ASSET_ORDER.index("crypto")
    for a, rho in CRYPTO["corr"].items():
        i = ASSET_ORDER.index(a)
        corr[i, c] = corr[c, i] = rho
    np.linalg.cholesky(corr)  # fail fast if the combined matrix is not valid
    return assets, corr, period


ASSETS, CORR, DATA_PERIOD = _build()

# Long-run US inflation has averaged about 3% a year since 1928 (CPI; see the Damodaran dataset).
DEFAULT_INFLATION = 0.03
INFLATION_SOURCE = "About 3% a year, long-run US average since 1928"

DISCLAIMER = (
    "Educational simulation only, not financial advice or a prediction. Returns are based on US history "
    f"({DATA_PERIOD[0]}-{DATA_PERIOD[1]}) and a crypto assumption; the future can be much better or much worse."
)
