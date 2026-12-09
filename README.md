# MedSupply: AI-powered medicine supply intelligence

Predicts medicine stockouts, flags expiry risk, recommends stock redistribution between
healthcare facilities, plans procurement, and explains every recommendation. Uses simulated data.

## Run
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
python -m pytest
```

## How it works
| Module | Purpose |
|---|---|
| `forecast.py` | Exponentially weighted daily use, days of stock left, risk status |
| `expiry.py` | First-expiry-first-out check: units likely to expire unused |
| `redistribution.py` | Matches donors (spare stock beyond a 14-day buffer, expiry risk first, then nearest) to shortages; checks transit time vs stockout |
| `procurement.py` | Reorder point = daily use x (lead time + safety days), after planned transfers |
| `explain.py` | Auditable text explanation for each alert |
| `data.py` | Simulated data and strict CSV validation |

## Extras
What-if demand slider, CSV upload (validated: size, types, ranges, formula-injection), transfer CSV
download, text status labels (not colour-only) and help text for accessibility, Dockerfile for Cloud Run.

## Security and limits
No secrets or network calls. Uploads are size-limited and validated. Transfers are proposals for
authorised personnel. Forecasting is a simple demand model suitable for a prototype.
