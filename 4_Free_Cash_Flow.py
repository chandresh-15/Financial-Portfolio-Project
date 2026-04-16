"""Page 4: 💵 Free Cash Flow"""

import streamlit as st
import pandas as pd
from analysis_service import run_fcf

st.set_page_config(page_title="Free Cash Flow", page_icon="💵", layout="wide")

st.title("💵 Free Cash Flow")

if not st.session_state.get("loaded"):
    st.warning("Please load a ticker from the home page first.")
    st.stop()

primary = st.session_state["primary"]
results = run_fcf(primary)
st.session_state.setdefault("results", {})["fcf"] = results

# -------------------- Trend --------------------
st.subheader(f"FCF Trend — {primary.ticker}")
trend = results["trend"]

if trend.empty:
    st.info("No cash flow data available.")
else:
    display = (trend / 1e9).round(2)
    display.index = display.index.strftime("%Y")

    tab1, tab2 = st.tabs(["📈 Chart", "📋 Table"])
    with tab1:
        st.caption("Values in $B")
        st.bar_chart(display)
    with tab2:
        st.dataframe(display, use_container_width=True)

    if "Free Cash Flow" in trend.columns:
        latest_fcf = trend["Free Cash Flow"].dropna().iloc[-1]
        st.metric("Latest FCF", f"${latest_fcf/1e9:,.2f}B")

st.divider()

# -------------------- Waterfall --------------------
st.subheader("Latest Year FCF Waterfall")

wf = results["waterfall"]
wf_clean = {k: v/1e9 for k, v in wf.items() if v is not None}

if wf_clean:
    wf_df = pd.DataFrame({
        "Component": list(wf_clean.keys()),
        "Value ($B)": [round(v, 2) for v in wf_clean.values()],
    })
    c1, c2 = st.columns([2, 1])
    with c1:
        st.bar_chart(wf_df.set_index("Component"))
    with c2:
        st.dataframe(wf_df, use_container_width=True, hide_index=True)
else:
    st.info("No waterfall data available.")

st.divider()

# -------------------- Capital Allocation --------------------
st.subheader("Capital Allocation (latest year)")

ca = results["capital_allocation"]
ca_clean = {k: v/1e9 for k, v in ca.items() if v is not None}

if ca_clean:
    cols = st.columns(len(ca_clean))
    for col, (k, v) in zip(cols, ca_clean.items()):
        col.metric(k.replace("_", " ").title(), f"${v:+,.2f}B")

    ca_df = pd.DataFrame({
        "Category": [k.replace("_", " ").title() for k in ca_clean.keys()],
        "Value ($B)": [round(v, 2) for v in ca_clean.values()],
    })
    st.bar_chart(ca_df.set_index("Category"))
else:
    st.info("No capital allocation data available.")
