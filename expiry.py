"""Deterministic, auditable explanations for every recommendation."""
from __future__ import annotations

import pandas as pd


def explain_alerts(
    forecast: pd.DataFrame,
    expiry: pd.DataFrame,
    transfers: pd.DataFrame,
    procurement: pd.DataFrame,
) -> list[dict[str, str]]:
    """Explain why each shortage/expiry risk exists and what reduces it."""
    alerts: list[dict[str, str]] = []
    for r in forecast[forecast["status"] != "OK"].sort_values("days_left").itertuples():
        parts = [
            f"{r.medicine} at {r.facility} may run out in {r.days_left:.1f} days: "
            f"{r.stock:.0f} units on hand, using about {r.daily_use:.1f}/day "
            f"({r.trend_pct:+.0%} vs the 60-day average)."
        ]
        tr = transfers[(transfers["to_facility"] == r.facility) & (transfers["medicine"] == r.medicine)]
        for t in tr.itertuples():
            timing = "arrives before stockout" if t.arrives_in_time else "arrives AFTER stockout, expedite"
            parts.append(
                f"Action: transfer {t.units} units from {t.from_facility} "
                f"({t.distance_km:.0f} km, {t.transit_days} day(s); {timing})."
            )
        po = procurement[(procurement["facility"] == r.facility) & (procurement["medicine"] == r.medicine)]
        for p in po.itertuples():
            parts.append(f"Also order {p.order_qty} units (lead time {p.lead_time_days:.0f} days).")
        if tr.empty and po.empty:
            parts.append("No surplus elsewhere and stock is not covered: review manually.")
        alerts.append({"title": f"{r.medicine} - {r.facility}", "severity": r.status, "explanation": " ".join(parts)})

    for e in expiry[expiry["flagged"]].itertuples():
        out = transfers[(transfers["from_facility"] == e.facility) & (transfers["medicine"] == e.medicine)]
        extra = (
            f" Planned transfer of {int(out['units'].sum())} units reduces wastage."
            if not out.empty else " Use oldest stock first or redistribute."
        )
        alerts.append(
            {
                "title": f"{e.medicine} - {e.facility} (expiry)",
                "severity": "EXPIRY",
                "explanation": f"{e.units_at_risk:.0f} of {e.units:.0f} units expire in "
                               f"{e.days_to_expiry} days and are unlikely to be used at current demand.{extra}",
            }
        )
    return alerts
