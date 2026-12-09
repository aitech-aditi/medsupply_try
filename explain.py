"""Simulated data generation and strict input validation."""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

# Facility coordinates in km on a simple grid (used for distance estimates).
FACILITIES: dict[str, tuple[float, float]] = {
    "Facility A": (0.0, 0.0),
    "Facility B": (30.0, 40.0),
    "Facility C": (60.0, 10.0),
}
LEAD_TIME_DAYS = {"Medicine X": 3, "Medicine Y": 5, "Medicine Z": 7}
STOCK = {  # (facility, medicine): (units, mean daily use, days until expiry)
    ("Facility A", "Medicine X"): (5, 1.25, 120),
    ("Facility B", "Medicine X"): (100, 1.0, 25),
    ("Facility C", "Medicine X"): (20, 1.5, 120),
    ("Facility A", "Medicine Y"): (80, 2.0, 120),
    ("Facility B", "Medicine Y"): (10, 2.0, 120),
    ("Facility C", "Medicine Y"): (15, 1.0, 120),
    ("Facility A", "Medicine Z"): (20, 1.5, 120),
    ("Facility B", "Medicine Z"): (15, 1.0, 120),
    ("Facility C", "Medicine Z"): (120, 2.0, 28),
}
MAX_ROWS = 50_000
MAX_NAME_LEN = 60
INVENTORY_COLS = ["facility", "medicine", "units", "expiry_date", "lead_time_days"]
HISTORY_COLS = ["date", "facility", "medicine", "units"]


def generate_inventory(today: date) -> pd.DataFrame:
    """Return one simulated stock batch per facility/medicine pair."""
    rows = [
        {
            "facility": f,
            "medicine": m,
            "units": units,
            "expiry_date": today + timedelta(days=days),
            "lead_time_days": LEAD_TIME_DAYS[m],
        }
        for (f, m), (units, _, days) in STOCK.items()
    ]
    return pd.DataFrame(rows, columns=INVENTORY_COLS)


def generate_history(today: date, days: int = 60, seed: int = 42) -> pd.DataFrame:
    """Return `days` of daily consumption per pair (mean rate with ~8% noise)."""
    rng = np.random.default_rng(seed)
    dates = [today - timedelta(days=d) for d in range(days, 0, -1)]
    rows = []
    for (f, m), (_, rate, _) in STOCK.items():
        noisy = np.clip(rate * (1 + rng.normal(0, 0.08, size=days)), 0, None)
        for d, units in zip(dates, noisy):
            rows.append({"date": d, "facility": f, "medicine": m, "units": round(float(units), 2)})
    return pd.DataFrame(rows, columns=HISTORY_COLS)


def _clean(df: pd.DataFrame, required: list[str], label: str) -> pd.DataFrame:
    missing = set(required) - set(df.columns)
    if missing:
        raise ValueError(f"{label}: missing columns {sorted(missing)}")
    if df.empty or len(df) > MAX_ROWS:
        raise ValueError(f"{label}: must have between 1 and {MAX_ROWS} rows")
    df = df[required].copy()
    for col in ("facility", "medicine"):
        s = df[col].astype(str).str.strip()
        # Reject empty/oversized names and spreadsheet-formula prefixes (CSV injection).
        if (s == "").any() or (s.str.len() > MAX_NAME_LEN).any() or s.str.match(r"^[=+\-@]").any():
            raise ValueError(f"{label}: invalid values in '{col}'")
        df[col] = s
    return df


def _numeric(df: pd.DataFrame, col: str, label: str) -> None:
    df[col] = pd.to_numeric(df[col], errors="coerce")
    if df[col].isna().any() or (df[col] < 0).any():
        raise ValueError(f"{label}: '{col}' must be non-negative numbers")


def _dates(df: pd.DataFrame, col: str, label: str) -> None:
    try:
        df[col] = pd.to_datetime(df[col], errors="raise").dt.date
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{label}: '{col}' has invalid dates") from exc


def validate_inventory(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalise an inventory table; raise ValueError if unsafe."""
    out = _clean(df, INVENTORY_COLS, "Inventory")
    _numeric(out, "units", "Inventory")
    _numeric(out, "lead_time_days", "Inventory")
    _dates(out, "expiry_date", "Inventory")
    return out


def validate_history(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalise a consumption history table."""
    out = _clean(df, HISTORY_COLS, "History")
    _numeric(out, "units", "History")
    _dates(out, "date", "History")
    return out
