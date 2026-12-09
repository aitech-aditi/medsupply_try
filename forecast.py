"""End-to-end analysis pipeline."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd

from .expiry import expiry_risk
from .explain import explain_alerts
from .forecast import stockout_forecast
from .procurement import procurement_plan
from .redistribution import recommend_transfers


@dataclass(frozen=True)
class Results:
    forecast: pd.DataFrame
    expiry: pd.DataFrame
    transfers: pd.DataFrame
    procurement: pd.DataFrame
    alerts: list[dict[str, str]]


def run_pipeline(
    inventory: pd.DataFrame,
    history: pd.DataFrame,
    today: date,
    demand_factor: float = 1.0,
    risk_days: int = 7,
) -> Results:
    """Run forecast, expiry, redistribution, procurement and explanations."""
    fc = stockout_forecast(inventory, history, demand_factor, risk_days)
    ex = expiry_risk(inventory, fc, today)
    tr = recommend_transfers(fc, ex, risk_days=risk_days)
    pr = procurement_plan(fc, inventory, tr)
    return Results(fc, ex, tr, pr, explain_alerts(fc, ex, tr, pr))
