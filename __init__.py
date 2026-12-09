"""Smart resource redistribution between facilities."""
from __future__ import annotations

import math

import pandas as pd

from .data import FACILITIES

KM_PER_DAY = 200.0  # assumed road transport speed per day
DEFAULT_DISTANCE_KM = 50.0
TRANSFER_COLUMNS = [
    "medicine", "from_facility", "to_facility", "units",
    "distance_km", "transit_days", "arrives_in_time", "reason",
]


def distance_km(a: str, b: str) -> float:
    """Straight-line distance; falls back to a default for unknown facilities."""
    if a in FACILITIES and b in FACILITIES:
        (x1, y1), (x2, y2) = FACILITIES[a], FACILITIES[b]
        return math.hypot(x1 - x2, y1 - y2)
    return DEFAULT_DISTANCE_KM


def recommend_transfers(
    forecast: pd.DataFrame,
    expiry: pd.DataFrame,
    risk_days: int = 7,
    target_days: int = 14,
    buffer_days: int = 14,
) -> pd.DataFrame:
    """Match shortage facilities with donors holding stock beyond a safety buffer.

    Donors with the most expiry-risk units go first, then the nearest. A donor's
    spare stock is never over-allocated across multiple shortages.
    """
    at_risk = expiry.groupby(["facility", "medicine"])["units_at_risk"].sum().to_dict()
    surplus = {
        (r.facility, r.medicine): math.floor(r.stock - r.daily_use * buffer_days)
        for r in forecast.itertuples()
    }
    rows = []
    shortages = forecast[forecast["days_left"] <= risk_days].sort_values("days_left")
    for s in shortages.itertuples():
        need = math.ceil(s.daily_use * target_days - s.stock)
        donors = [
            f for (f, m), u in surplus.items()
            if m == s.medicine and f != s.facility and u > 0
        ]
        donors.sort(key=lambda f: (-at_risk.get((f, s.medicine), 0), distance_km(f, s.facility)))
        for donor in donors:
            if need <= 0:
                break
            qty = min(need, surplus[(donor, s.medicine)])
            surplus[(donor, s.medicine)] -= qty
            need -= qty
            dist = distance_km(donor, s.facility)
            transit = max(1, math.ceil(dist / KM_PER_DAY))
            risk_units = at_risk.get((donor, s.medicine), 0)
            rows.append(
                {
                    "medicine": s.medicine,
                    "from_facility": donor,
                    "to_facility": s.facility,
                    "units": int(qty),
                    "distance_km": round(dist, 1),
                    "transit_days": transit,
                    "arrives_in_time": transit < s.days_left,
                    "reason": f"Spare stock beyond {buffer_days}-day buffer; "
                              f"{risk_units:.0f} units at expiry risk",
                }
            )
    return pd.DataFrame(rows, columns=TRANSFER_COLUMNS)
