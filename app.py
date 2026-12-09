"""MedSupply Streamlit dashboard."""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from medsupply.data import generate_history, generate_inventory, validate_history, validate_inventory
from medsupply.forecast import projection
from medsupply.pipeline import run_pipeline

MAX_UPLOAD_BYTES = 5_000_000

st.set_page_config(page_title="MedSupply", page_icon="💊", layout="wide")
st.title("MedSupply: predict, plan, prevent")
st.caption("AI-assisted medicine supply intelligence. All default data is simulated.")


def read_upload(file, validator):
    if file.size > MAX_UPLOAD_BYTES:
        raise ValueError("File is larger than 5 MB")
    return validator(pd.read_csv(file))


today = date.today()
with st.sidebar:
    st.header("Controls")
    risk_days = st.slider("Stockout alert window (days)", 3, 14, 7, help="Alert when stock lasts fewer days than this.")
    surge = st.slider("What-if demand change (%)", -30, 100, 0, help="Simulate a demand drop or surge.")
    st.divider()
    inv_file = st.file_uploader("Inventory CSV (optional)", type="csv",
                                help="Columns: facility, medicine, units, expiry_date, lead_time_days")
    his_file = st.file_uploader("Consumption CSV (optional)", type="csv",
                                help="Columns: date, facility, medicine, units")

try:
    if inv_file and his_file:
        inventory, history = read_upload(inv_file, validate_inventory), read_upload(his_file, validate_history)
    else:
        if inv_file or his_file:
            st.warning("Upload both files to use your own data. Showing simulated data.")
        inventory, history = generate_inventory(today), generate_history(today)
except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as exc:
    st.error(f"Could not use the uploaded data: {exc}")
    st.stop()

res = run_pipeline(inventory, history, today, demand_factor=1 + surge / 100, risk_days=risk_days)
fc = res.forecast

c1, c2, c3, c4 = st.columns(4)
c1.metric("Medicines tracked", fc["medicine"].nunique())
c2.metric("At risk of stockout", int((fc["status"] != "OK").sum()))
c3.metric("Batches expiring soon (30d)", int(res.expiry["flagged"].sum()))
c4.metric("Suggested transfers", len(res.transfers))

left, right = st.columns(2)
with left:
    st.subheader("Predictive stockout forecast")
    med = st.selectbox("Medicine", sorted(fc["medicine"].unique()))
    st.line_chart(projection(fc, med), y_label="units in stock")
    st.caption(f"Projected stock for {med} over the next 14 days, one line per facility.")
with right:
    st.subheader("Facility inventory overview")
    view = fc.assign(days_left=fc["days_left"].round(1))[["facility", "medicine", "stock", "daily_use", "days_left", "status"]]
    st.dataframe(view.round({"daily_use": 2}), hide_index=True, use_container_width=True)

st.subheader("AI recommendations")
if not res.alerts:
    st.success("No stockout or expiry risks detected.")
for a in res.alerts:
    with st.expander(f"[{a['severity']}] {a['title']}", expanded=a["severity"] == "CRITICAL"):
        st.write(a["explanation"])

t1, t2 = st.tabs(["Transfer proposals", "Procurement plan"])
with t1:
    if res.transfers.empty:
        st.info("No transfers needed.")
    else:
        st.dataframe(res.transfers, hide_index=True, use_container_width=True)
        st.download_button("Download transfer proposal (CSV)", res.transfers.to_csv(index=False), "transfers.csv", "text/csv")
        st.caption("Proposals require approval by authorised personnel before any stock moves.")
with t2:
    if res.procurement.empty:
        st.info("No purchases needed.")
    else:
        st.dataframe(res.procurement, hide_index=True, use_container_width=True)
