"""Page 5: ⚙️ WACC"""

import streamlit as st
import pandas as pd
from analysis_service import run_capm, run_wacc

st.set_page_config(page_title="WACC", page_icon="⚙️", layout="wide")

st.title("⚙️ WACC — Weighted Average Cost of Capital")

if not st.session_state.get("loaded"):
    st.warning("Please load a ticker from the home page first.")
    st.stop()

primary = st.session_state["primary"]
market = st.session_state["market"]

# Tax rate slider (recomputes WACC instantly — no re-fetch)
tax_rate = st.sidebar.slider("Tax rate", 0.0, 0.40, 0.21, 0.01,
                              help="Used in after-tax cost of debt")

capm_results = run_capm(primary, market)
results = run_wacc(primary, capm_results, tax_rate=tax_rate)
st.session_state.setdefault("results", {})["wacc"] = results
# Keep capm in session too (recommendation page needs it)
st.session_state["results"]["capm"] = capm_results

# -------------------- Build-up --------------------
st.subheader("Capital Structure & Costs")

cs = results["capital_structure"]
cd = results["cost_of_debt"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Market Cap (E)", f"${(cs['market_cap'] or 0)/1e9:,.1f}B")
c2.metric("Total Debt (D)", f"${(cs['total_debt'] or 0)/1e9:,.1f}B")
if cs["weight_equity"] is not None:
    c3.metric("Weight Equity", f"{cs['weight_equity']*100:.1f}%")
    c4.metric("Weight Debt", f"{cs['weight_debt']*100:.1f}%")

st.divider()

c1, c2, c3 = st.columns(3)
if results["cost_of_equity"] is not None:
    c1.metric("Cost of Equity (CAPM)", f"{results['cost_of_equity']*100:.2f}%")
if cd["kd_pretax"] is not None:
    c2.metric("Kd pre-tax", f"{cd['kd_pretax']*100:.2f}%")
if cd["kd_after_tax"] is not None:
    c3.metric("Kd after-tax", f"{cd['kd_after_tax']*100:.2f}%")

if results["wacc"] is not None:
    st.success(f"### 🎯 WACC: **{results['wacc']*100:.2f}%**")
else:
    st.warning("WACC could not be computed — check underlying data.")

st.divider()

# -------------------- Sensitivity --------------------
st.subheader("Sensitivity Analysis")

sens = results.get("sensitivity")
if sens is not None and not sens.empty:
    sens_pct = (sens * 100).round(2)

    # Streamlit's styler supports background gradients
    try:
        styled = sens_pct.style.background_gradient(cmap="RdYlGn_r", axis=None) \
                                .format("{:.2f}%")
        st.dataframe(styled, use_container_width=True)
    except Exception:
        st.dataframe(sens_pct.astype(str) + "%", use_container_width=True)
    st.caption("Rows vary cost of equity; columns vary after-tax cost of debt.")
else:
    st.info("Not enough data for sensitivity analysis.")
