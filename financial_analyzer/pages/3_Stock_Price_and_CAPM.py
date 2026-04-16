"""Page 3: 📈 Stock Price & CAPM"""

import streamlit as st
import pandas as pd
import numpy as np
from analysis_service import run_capm

st.set_page_config(page_title="Stock Price & CAPM", page_icon="📈", layout="wide")

st.title("📈 Stock Price & CAPM")

if not st.session_state.get("loaded"):
    st.warning("Please load a ticker from the home page first.")
    st.stop()

primary = st.session_state["primary"]
market = st.session_state["market"]

results = run_capm(primary, market)
st.session_state.setdefault("results", {})["capm"] = results

# -------------------- Price & SMA chart --------------------
st.subheader(f"Price History — {primary.ticker}")

prices = results["prices_with_sma"]
if prices.empty:
    st.info("No price history available.")
else:
    st.line_chart(prices)
    latest = prices.dropna().iloc[-1] if prices.dropna().shape[0] else None
    if latest is not None:
        c1, c2, c3 = st.columns(3)
        c1.metric("Close", f"${latest['Close']:.2f}")
        c2.metric("SMA-50", f"${latest['SMA_50']:.2f}")
        c3.metric("SMA-200", f"${latest['SMA_200']:.2f}")

st.divider()

# -------------------- Beta regression --------------------
st.subheader("CAPM — Beta Regression")

reg = results["regression"]
if not reg:
    st.info("Insufficient data for regression.")
else:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Beta", f"{reg['beta']:.4f}")
    c2.metric("Alpha (ann.)", f"{reg['alpha_annual']*100:+.2f}%")
    c3.metric("R²", f"{reg['r_squared']:.4f}")
    c4.metric("Observations", f"{reg['n_observations']}")

    c5, c6, c7 = st.columns(3)
    c5.metric("Risk-free rate", f"{reg['risk_free_rate']*100:.2f}%")
    c6.metric("Market return (ann.)", f"{reg['market_return_annual']*100:.2f}%")
    c7.metric("Equity risk premium", f"{reg['equity_risk_premium']*100:.2f}%")

    st.success(f"**CAPM Expected Return: {reg['expected_return_capm']*100:.2f}%**")

    # Regression scatter — reconstruct aligned returns for plotting
    st.caption("Stock vs Market daily returns")
    stock_ret = primary.prices["Close"].pct_change().dropna()
    mkt_ret = market["benchmark"]["Close"].pct_change().dropna()
    stock_ret.index = stock_ret.index.tz_localize(None)
    mkt_ret.index = mkt_ret.index.tz_localize(None)
    scatter = pd.concat([mkt_ret, stock_ret], axis=1, join="inner").dropna()
    scatter.columns = ["Market", primary.ticker]
    st.scatter_chart(scatter, x="Market", y=primary.ticker)

st.divider()

# -------------------- Security Market Line --------------------
st.subheader("Security Market Line (SML)")
sml = results["sml"]
if not sml.empty:
    sml_indexed = sml.set_index("Beta")
    st.line_chart(sml_indexed)
    st.dataframe(sml.assign(**{"Expected Return": (sml["Expected Return"]*100).round(2).astype(str) + "%"}),
                 use_container_width=True, hide_index=True)
