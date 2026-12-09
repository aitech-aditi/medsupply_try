"""Intelligent procurement planning."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .forecast import KEYS

COLUMNS = KEYS + ["net_stock", "lead_time_days", "order_qty", "order_within_days"]


def procurement_plan(
    forecast: pd.DataFrame,
    inventory: pd.DataFrame,
    transfers: pd.DataFrame,
    safety_days: int = 7,
    cover_days: int = 14,
) -> pd.DataFrame:
    """Recommend purchases when stock (after transfers) falls below the reorder point."""
    lead = inventory.groupby(KEYS, as_index=False)["lead_time_days"].max()
    df = forecast.merge(lead, on=KEYS)
    incoming = transfers.groupby(["to_facility", "medicine"])["units"].sum().to_dict()
    outgoing = transfers.groupby(["from_facility", "medicine"])["units"].sum().to_dict()
    df["net_stock"] = [
        r.stock + incoming.get((r.facility, r.medicine), 0) - outgoing.get((r.facility, r.medicine), 0)
        for r in df.itertuples()
    ]
    horizon = df["lead_time_days"] + safety_days
    reorder_point = df["daily_use"] * horizon
    qty = np.ceil(np.maximum(df["daily_use"] * (horizon + cover_days) - df["net_stock"], 0))
    df["order_qty"] = np.where(df["net_stock"] <= reorder_point, qty, 0).astype(int)
    runway = (df["net_stock"] / df["daily_use"].replace(0, np.nan)).fillna(np.inf)
    df["order_within_days"] = (runway - df["lead_time_days"]).clip(lower=0).round(1)
    return df.loc[df["order_qty"] > 0, COLUMNS].sort_values("order_within_days")
