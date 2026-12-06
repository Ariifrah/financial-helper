"""Asset-class assumptions used by the simulator.

IMPORTANT: these are illustrative long-run planning numbers, NOT predictions and NOT sourced yet.
Before the final demo, replace them with cited values (e.g. Damodaran's historical returns dataset,
Vanguard / Morningstar capital-market assumptions) and fill in `source` for each row.
"""
from __future__ import annotations

import numpy as np

ASSET_ORDER = ["stocks", "bonds", "cash", "real_estate", "gold", "crypto"]

# expected_return = arithmetic annual nominal return; volatility = annual standard deviation
ASSETS: dict[str, dict] = {
    "stocks": {"label": "Stocks (broad index funds)", "expected_return": 0.09, "volatility": 0.16},
    "bonds": {"label": "Bonds", "expected_return": 0.04, "volatility": 0.06},
    "cash": {"label": "Cash / savings", "expected_return": 0.03, "volatility": 0.01},
    "real_estate": {"label": "Real estate (REITs)", "expected_return": 0.075, "volatility": 0.17},
    "gold": {"label": "Gold", "expected_return": 0.05, "volatility": 0.15},
    "crypto": {"label": "Crypto (highly speculative)", "expected_return": 0.12, "volatility": 0.70},
}
for _a in ASSETS.values():
    _a["source"] = "TODO: cite (illustrative placeholder)"

# Correlation matrix in ASSET_ORDER order.
CORR = np.array(
    [
        # stocks bonds cash  re    gold  crypto
        [1.00, 0.20, 0.00, 0.70, 0.05, 0.30],  # stocks
        [0.20, 1.00, 0.10, 0.30, 0.20, 0.05],  # bonds
        [0.00, 0.10, 1.00, 0.00, 0.00, 0.00],  # cash
        [0.70, 0.30, 0.00, 1.00, 0.10, 0.25],  # real estate
        [0.05, 0.20, 0.00, 0.10, 1.00, 0.10],  # gold
        [0.30, 0.05, 0.00, 0.25, 0.10, 1.00],  # crypto
    ]
)

DEFAULT_INFLATION = 0.025
DISCLAIMER = (
    "Educational simulation only, not financial advice or a prediction. Results depend on the stated "
    "assumptions; real markets can do much better or much worse."
)
