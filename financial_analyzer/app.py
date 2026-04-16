"""
app.py
------
Streamlit entry point. Run with:
    streamlit run app.py

Streamlit auto-discovers the `pages/` folder for multi-page navigation.
This file is the landing page; ticker input lives in the sidebar
and is shared across all pages via st.session_state.
"""

import streamlit as st
from analysis_service import load_all

st.set_page_config(
    page_title="Financial Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------- SIDEBAR (shared across all pages) --------------------

with st.sidebar:
    st.title("📊 Financial Analyzer")
    st.caption("Yahoo Finance · DCF · CAPM · Monte Carlo")

    st.subheader("Ticker")
    ticker = st.text_input("Primary ticker", value=st.session_state.get("ticker", "MA"))
    peer = st.text_input("Peer ticker (optional)", value=st.session_state.get("peer", "V"))
    period = st.selectbox("Price history period", ["2y", "5y", "10y", "max"],
                          index=["2y", "5y", "10y", "max"].index(st.session_state.get("period", "5y")))

    load_btn = st.button("🔄 Load / Refresh data", type="primary", use_container_width=True)

    if load_btn:
        # Clear caches so next fetch is fresh
        st.cache_data.clear()
        st.session_state["ticker"] = ticker.strip().upper()
        st.session_state["peer"] = peer.strip().upper() if peer.strip() else None
        st.session_state["period"] = period
        st.session_state["loaded"] = False

    # Persist inputs even without button press
    st.session_state.setdefault("ticker", ticker.strip().upper() or "MA")
    st.session_state.setdefault("peer", peer.strip().upper() if peer.strip() else None)
    st.session_state.setdefault("period", period)

    st.divider()
    st.caption("Pages →")
    st.caption("Use the navigation above to switch between analyses.")


# -------------------- LAZY LOAD DATA --------------------

def ensure_loaded():
    """Fetch + cache all bundles; store in session_state."""
    if st.session_state.get("loaded"):
        return True
    tk = st.session_state["ticker"]
    pr = st.session_state["peer"]
    pd_ = st.session_state["period"]
    try:
        with st.spinner(f"Fetching {tk}" + (f" + {pr}" if pr else "") + " from Yahoo Finance..."):
            primary, peer_b, market = load_all(tk, pr, pd_)
        st.session_state["primary"] = primary
        st.session_state["peer_bundle"] = peer_b
        st.session_state["market"] = market
        st.session_state["loaded"] = True
        st.session_state["results"] = {}   # reset cached analysis results
        return True
    except Exception as e:
        st.error(f"Data fetch failed: {e}")
        return False


# -------------------- LANDING PAGE --------------------

st.title("Welcome to Financial Analyzer 📊")
st.markdown(
    """
    This app runs a full equity analysis on any ticker using live data from **Yahoo Finance**.
    Enter a primary ticker (and optional peer) in the sidebar, click **Load / Refresh data**,
    then use the page navigation to explore.
    """
)

if ensure_loaded():
    c1, c2, c3 = st.columns(3)
    primary = st.session_state["primary"]
    info = primary.info or {}
    with c1:
        st.metric("Ticker", primary.ticker)
        st.metric("Sector", info.get("sector", "N/A"))
    with c2:
        price = info.get("currentPrice") or info.get("regularMarketPrice")
        st.metric("Price", f"${price:,.2f}" if price else "N/A")
        mc = info.get("marketCap")
        st.metric("Market Cap", f"${mc/1e9:,.1f}B" if mc else "N/A")
    with c3:
        st.metric("P/E (TTM)", f"{info.get('trailingPE'):.2f}" if info.get('trailingPE') else "N/A")
        st.metric("Beta", f"{info.get('beta'):.2f}" if info.get('beta') else "N/A")

    st.success(f"Data loaded for {primary.ticker}"
               + (f" (peer: {st.session_state['peer']})" if st.session_state.get("peer") else "")
               + ". Pick a page from the sidebar to dive in.")

    st.markdown("### Available Analyses")
    st.markdown(
        """
        | Page | What you'll see |
        |---|---|
        | 🏠 Overview | KPIs, revenue trends, margin comparison vs peer |
        | 📊 Financial Ratios | 12 ratios: profitability, liquidity, leverage, efficiency |
        | 📈 Stock Price & CAPM | Price + SMAs, beta regression, Security Market Line |
        | 💵 Free Cash Flow | FCF trend, waterfall, capital allocation |
        | ⚙️ WACC | Full build-up + sensitivity heatmap |
        | 🔮 DCF Valuation | Interactive DCF with adjustable growth & WACC |
        | 🎯 Monte Carlo | 100-simulation price forecast + distribution |
        | 📋 Recommendation | BUY/HOLD/SELL with evidence & risks |
        """
    )
