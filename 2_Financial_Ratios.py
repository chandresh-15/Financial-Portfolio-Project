"""Page 2: 📊 Financial Ratios"""

import streamlit as st
import pandas as pd
from analysis_service import run_ratios

st.set_page_config(page_title="Ratios", page_icon="📊", layout="wide")

st.title("📊 Financial Ratios")

if not st.session_state.get("loaded"):
    st.warning("Please load a ticker from the home page first.")
    st.stop()

primary = st.session_state["primary"]
results = run_ratios(primary)
st.session_state.setdefault("results", {})["ratios"] = results


def fmt(name, val):
    if val is None:
        return "N/A"
    if "Margin" in name or "RO" in name or "Debt-to" in name:
        return f"{val*100:.2f}%"
    return f"{val:.2f}"


def ratio_cols(group_name: str, ratios: dict):
    st.subheader(group_name)
    cols = st.columns(len(ratios))
    for col, (name, val) in zip(cols, ratios.items()):
        col.metric(name, fmt(name, val))


ratio_cols("Profitability", results["profitability"])
st.divider()
ratio_cols("Liquidity", results["liquidity"])
st.divider()
ratio_cols("Leverage", results["leverage"])
st.divider()
ratio_cols("Efficiency", results["efficiency"])

st.divider()

# Flat table for easy copy
with st.expander("📋 All ratios in one table"):
    rows = []
    for group, ratios in results.items():
        for name, val in ratios.items():
            rows.append({"Group": group.title(), "Ratio": name, "Value": fmt(name, val)})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# Interpretation hints
st.divider()
st.subheader("Quick interpretation")
prof = results["profitability"]
lev = results["leverage"]
liq = results["liquidity"]

notes = []
if prof.get("ROE"):
    if prof["ROE"] > 0.20:
        notes.append(f"✅ ROE of {prof['ROE']*100:.1f}% is strong (>20%).")
    elif prof["ROE"] < 0.08:
        notes.append(f"⚠️ ROE of {prof['ROE']*100:.1f}% is weak (<8%).")
if lev.get("Debt-to-Equity"):
    if lev["Debt-to-Equity"] > 2.0:
        notes.append(f"⚠️ D/E of {lev['Debt-to-Equity']:.2f} is elevated.")
    elif lev["Debt-to-Equity"] < 0.5:
        notes.append(f"✅ D/E of {lev['Debt-to-Equity']:.2f} indicates a conservative balance sheet.")
if liq.get("Current Ratio") and liq["Current Ratio"] < 1.0:
    notes.append(f"⚠️ Current ratio of {liq['Current Ratio']:.2f} below 1.0 — short-term liquidity risk.")

if notes:
    for n in notes:
        st.markdown(f"- {n}")
else:
    st.caption("No standout signals to flag.")
