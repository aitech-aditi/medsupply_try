"""Medicine expiry intelligence (first-expiry-first-out consumption)."""
from __future__ import annotations

from datetime import date

import pandas as pd

from .forecast import KEYS


def expiry_risk(
    inventory: pd.DataFrame, forecast: pd.DataFrame, today: date, window_days: int = 30
) -> pd.DataFrame:
    """Estimate units per batch likely to expire unused at the current demand."""
    merged = inventory.merge(forecast[KEYS + ["daily_use"]], on=KEYS, how="left")
    rows = []
    for (fac, med), grp in merged.sort_values("expiry_date").groupby(KEYS):
        used_before = 0.0
        for r in grp.itertuples():
            days = max((r.expiry_date - today).days, 0)
            usable = max(r.daily_use * days - used_before, 0.0)
            at_risk = max(r.units - usable, 0.0)
            used_before += min(r.units, usable)
            rows.append(
                {
                    "facility": fac,
                    "medicine": med,
                    "units": r.units,
                    "days_to_expiry": days,
                    "units_at_risk": round(at_risk, 1),
                    "flagged": days <= window_days and at_risk > 0,
                }
            )
    cols = KEYS + ["units", "days_to_expiry", "units_at_risk", "flagged"]
    return pd.DataFrame(rows, columns=cols)
