"""Page 6: 🔮 DCF Valuation — interactive"""

import streamlit as st
import pandas as pd
from analysis_service import run_capm, run_fcf, run_wacc, run_dcf

st.set_page_config(page_title="DCF Valuation", page_icon="🔮", layout="wide")

st.title("🔮 DCF Valuation")

if not st.session_state.get("loaded"):
    st.warning("Please load a ticker from the home page first.")
    st.stop()

primary = st.session_state["primary"]
market = st.session_state["market"]

# Prereqs (cached internally by Streamlit since module results depend on bundle objects)
capm_results = run_capm(primary, market)
fcf_results = run_fcf(primary)

# -------------------- Interactive assumptions --------------------
st.sidebar.subheader("DCF Assumptions")
growth = st.sidebar.slider("FCF growth rate (years 1-N)", 0.0, 0.25, 0.08, 0.005,
                            format="%.3f")
terminal_g = st.sidebar.slider("Terminal growth rate", 0.0, 0.05, 0.025, 0.005,
                                format="%.3f")
years = st.sidebar.slider("Projection years", 3, 10, 5, 1)
tax_rate = st.sidebar.slider("Tax rate (for WACC)", 0.0, 0.40, 0.21, 0.01)

wacc_results = run_wacc(primary, capm_results, tax_rate=tax_rate)
results = run_dcf(primary, fcf_results, wacc_results,
                  growth_rate=growth, terminal_growth=terminal_g, years=years)

# Store for recommendation page
st.session_state.setdefault("results", {})
st.session_state["results"]["capm"] = capm_results
st.session_state["results"]["fcf"] = fcf_results
st.session_state["results"]["wacc"] = wacc_results
st.session_state["results"]["dcf"] = results

if "error" in results:
    st.error(f"DCF error: {results['error']}")
    st.stop()

# -------------------- Headline --------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Implied Price", f"${results['implied_price']:,.2f}" if results.get("implied_price") else "N/A")
c2.metric("Current Price", f"${results['current_price']:,.2f}" if results.get("current_price") else "N/A")
if results.get("upside") is not None:
    c3.metric("Upside", f"{results['upside']*100:+.1f}%",
              delta=f"{results['upside']*100:+.1f}%")
c4.metric("WACC used", f"{results['assumptions']['wacc']*100:.2f}%")

st.divider()

# -------------------- Projection --------------------
st.subheader("Projected Free Cash Flows")
proj = results["projection"].copy()
proj_display = proj.copy()
proj_display["Projected FCF"] = (proj_display["Projected FCF"] / 1e9).round(2)
proj_display["PV of FCF"] = (proj_display["PV of FCF"] / 1e9).round(2)
proj_display["Discount Factor"] = proj_display["Discount Factor"].round(4)

tab1, tab2 = st.tabs(["📈 Chart", "📋 Table"])
with tab1:
    st.caption("$B")
    st.bar_chart(proj_display.set_index("Year")[["Projected FCF", "PV of FCF"]])
with tab2:
    st.dataframe(proj_display, use_container_width=True, hide_index=True)

st.divider()

# -------------------- Valuation waterfall --------------------
st.subheader("Valuation Build-up")

wf_df = pd.DataFrame({
    "Component": ["Sum of PV(FCF)", "PV of Terminal", "+ Cash - Debt"],
    "Value ($B)": [
        round(results["projection"]["PV of FCF"].sum() / 1e9, 2),
        round(results["pv_terminal"] / 1e9, 2),
        round((results["equity_value"] - results["enterprise_value"]) / 1e9, 2),
    ],
})
c1, c2 = st.columns([2, 1])
with c1:
    st.bar_chart(wf_df.set_index("Component"))
with c2:
    st.dataframe(wf_df, use_container_width=True, hide_index=True)

c1, c2, c3 = st.columns(3)
c1.metric("Enterprise Value", f"${results['enterprise_value']/1e9:,.2f}B")
c2.metric("Net Debt", f"${results['net_debt']/1e9:,.2f}B")
c3.metric("Equity Value", f"${results['equity_value']/1e9:,.2f}B")

st.divider()

# -------------------- Sensitivity --------------------
st.subheader("Sensitivity — Implied Price")
sens = results.get("sensitivity")
if sens is not None and not sens.empty:
    try:
        styled = sens.round(2).style.background_gradient(cmap="RdYlGn", axis=None) \
                                     .format("${:.2f}")
        st.dataframe(styled, use_container_width=True)
    except Exception:
        st.dataframe(sens.round(2), use_container_width=True)
    st.caption("Rows: growth rate. Columns: WACC.")
else:
    st.info("Not enough data for sensitivity.")
