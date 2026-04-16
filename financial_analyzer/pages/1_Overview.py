"""Page 1: 🏠 Overview"""

import streamlit as st
import pandas as pd
from analysis_service import run_overview

st.set_page_config(page_title="Overview", page_icon="🏠", layout="wide")

st.title("🏠 Overview")

if not st.session_state.get("loaded"):
    st.warning("Please load a ticker from the home page first.")
    st.stop()

primary = st.session_state["primary"]
peer_bundle = st.session_state.get("peer_bundle")

results = run_overview(primary, peer_bundle)
st.session_state.setdefault("results", {})["overview"] = results

k = results["kpis"]

# KPI header
st.subheader(f"{k['company']} ({k['ticker']})")
st.caption(f"{k['sector']} · {k['industry']}")

row1 = st.columns(4)
row1[0].metric("Price", f"${k['price']:,.2f}" if k['price'] else "N/A")
row1[1].metric("Market Cap", f"${k['market_cap']/1e9:,.1f}B" if k['market_cap'] else "N/A")
row1[2].metric("P/E (TTM)", f"{k['pe']:.2f}" if k['pe'] else "N/A")
row1[3].metric("Forward P/E", f"{k['forward_pe']:.2f}" if k['forward_pe'] else "N/A")

row2 = st.columns(4)
row2[0].metric("Beta", f"{k['beta']:.2f}" if k['beta'] else "N/A")
row2[1].metric("Profit Margin", f"{k['profit_margin']*100:.2f}%" if k['profit_margin'] else "N/A")
row2[2].metric("52W High", f"${k['52w_high']:,.2f}" if k['52w_high'] else "N/A")
row2[3].metric("52W Low", f"${k['52w_low']:,.2f}" if k['52w_low'] else "N/A")

st.divider()

# Revenue & margins
st.subheader("Revenue & Margins")

pf = results.get("primary_financials", pd.DataFrame())
if pf.empty:
    st.info("No financial statements available.")
else:
    # Display in $B for readability
    display_df = pf.copy()
    for col in ["Revenue", "Gross Profit", "Operating Income", "Net Income"]:
        if col in display_df.columns:
            display_df[col] = display_df[col] / 1e9

    tab1, tab2 = st.tabs(["📈 Chart", "📋 Table"])
    with tab1:
        chart_cols = [c for c in ["Revenue", "Gross Profit", "Operating Income", "Net Income"]
                      if c in display_df.columns]
        if chart_cols:
            st.caption("Values in $B")
            st.bar_chart(display_df[chart_cols])

        margin_cols = [c for c in display_df.columns if "Margin %" in c]
        if margin_cols:
            st.caption("Margins (%)")
            st.line_chart(display_df[margin_cols])
    with tab2:
        st.dataframe(display_df.round(2), use_container_width=True)

# Peer comparison
if "peer_financials" in results and not results["peer_financials"].empty:
    st.divider()
    st.subheader(f"Peer Comparison — {primary.ticker} vs {results['peer_ticker']}")

    pf_primary = results["primary_financials"]
    pf_peer = results["peer_financials"]

    c1, c2 = st.columns(2)
    margin_cols_p = [c for c in pf_primary.columns if "Margin %" in c]
    margin_cols_q = [c for c in pf_peer.columns if "Margin %" in c]
    with c1:
        st.caption(f"{primary.ticker} margins (%)")
        if margin_cols_p:
            st.line_chart(pf_primary[margin_cols_p])
    with c2:
        st.caption(f"{results['peer_ticker']} margins (%)")
        if margin_cols_q:
            st.line_chart(pf_peer[margin_cols_q])
