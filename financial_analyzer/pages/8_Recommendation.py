"""Page 8: 📋 Recommendation - synthesizes all analyses."""

import streamlit as st
from analysis_service import (
    run_overview, run_ratios, run_capm, run_fcf,
    run_wacc, run_dcf, run_monte_carlo, run_recommendation,
)

st.set_page_config(page_title="Recommendation", page_icon="📋", layout="wide")

st.title("📋 Recommendation")

if not st.session_state.get("loaded"):
    st.warning("Please load a ticker from the home page first.")
    st.stop()

primary = st.session_state["primary"]
peer_bundle = st.session_state.get("peer_bundle")
market = st.session_state["market"]

# Make sure every module has been run, using defaults if user hasn't visited those pages yet
st.session_state.setdefault("results", {})
r = st.session_state["results"]

with st.spinner("Synthesizing all analyses..."):
    r.setdefault("overview", run_overview(primary, peer_bundle))
    r.setdefault("ratios", run_ratios(primary))
    r.setdefault("capm", run_capm(primary, market))
    r.setdefault("fcf", run_fcf(primary))
    r.setdefault("wacc", run_wacc(primary, r["capm"]))
    r.setdefault("dcf", run_dcf(primary, r["fcf"], r["wacc"]))
    r.setdefault("monte_carlo", run_monte_carlo(primary))
    rec = run_recommendation(primary.ticker, r)

r["recommendation"] = rec

# -------------------- Verdict banner --------------------
verdict = rec["verdict"]
score = rec["score"]

color_map = {
    "BUY": "🟢",
    "ACCUMULATE": "🟢",
    "HOLD": "🟡",
    "REDUCE": "🟠",
    "SELL": "🔴",
}
emoji = color_map.get(verdict, "⚪")

st.markdown(
    f"<div style='text-align:center; padding:40px; border-radius:10px; "
    f"background-color:rgba(128,128,128,0.1);'>"
    f"<h1 style='font-size:72px; margin:0;'>{emoji} {verdict}</h1>"
    f"<p style='font-size:20px;'>Score: <b>{score:+d}</b> · Ticker: <b>{primary.ticker}</b></p>"
    f"</div>",
    unsafe_allow_html=True,
)

st.divider()

# -------------------- Evidence & Risks --------------------
c1, c2 = st.columns(2)

with c1:
    st.subheader("✅ Supporting Evidence")
    if rec["evidence"]:
        for e in rec["evidence"]:
            st.markdown(f"- {e}")
    else:
        st.caption("No strong positive signals identified.")

with c2:
    st.subheader("⚠️ Risk Factors")
    if rec["risks"]:
        for risk in rec["risks"]:
            st.markdown(f"- {risk}")
    else:
        st.caption("No major risks flagged.")

st.divider()

# -------------------- Scorecard snapshot --------------------
st.subheader("Signal Scorecard")

dcf_up = r["dcf"].get("upside") if r.get("dcf") and "error" not in r["dcf"] else None
roe = r["ratios"]["profitability"].get("ROE")
dte = r["ratios"]["leverage"].get("Debt-to-Equity")
beta = r["capm"]["regression"].get("beta")
prob = r["monte_carlo"]["stats"].get("prob_profit") if r["monte_carlo"].get("stats") else None

cols = st.columns(5)
cols[0].metric("DCF Upside", f"{dcf_up*100:+.1f}%" if dcf_up is not None else "N/A")
cols[1].metric("ROE", f"{roe*100:.1f}%" if roe is not None else "N/A")
cols[2].metric("D/E", f"{dte:.2f}" if dte is not None else "N/A")
cols[3].metric("Beta", f"{beta:.2f}" if beta is not None else "N/A")
cols[4].metric("P(profit)", f"{prob*100:.0f}%" if prob is not None else "N/A")

st.divider()

# -------------------- Download summary --------------------
import json
summary = {
    "ticker": primary.ticker,
    "verdict": verdict,
    "score": score,
    "evidence": rec["evidence"],
    "risks": rec["risks"],
    "key_metrics": {
        "dcf_upside": dcf_up,
        "roe": roe,
        "debt_to_equity": dte,
        "beta": beta,
        "prob_profit": prob,
    },
}
st.download_button(
    "📥 Download summary (JSON)",
    data=json.dumps(summary, indent=2, default=str),
    file_name=f"{primary.ticker}_recommendation.json",
    mime="application/json",
)
