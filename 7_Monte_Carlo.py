"""Page 7: 🎯 Monte Carlo — GBM price simulation"""

import streamlit as st
import pandas as pd
import numpy as np
from analysis_service import run_monte_carlo

st.set_page_config(page_title="Monte Carlo", page_icon="🎯", layout="wide")

st.title("🎯 Monte Carlo Simulation")

if not st.session_state.get("loaded"):
    st.warning("Please load a ticker from the home page first.")
    st.stop()

primary = st.session_state["primary"]

# -------------------- Controls --------------------
st.sidebar.subheader("Simulation settings")
n_sims = st.sidebar.slider("Number of simulations", 50, 1000, 100, 50)
horizon = st.sidebar.slider("Horizon (trading days)", 21, 504, 252, 21,
                             help="252 ≈ 1 year, 126 ≈ 6 months")
seed = st.sidebar.number_input("Random seed", 0, 9999, 42)

results = run_monte_carlo(primary, n_sims=n_sims, horizon_days=horizon, seed=seed)
st.session_state.setdefault("results", {})["monte_carlo"] = results

p = results["parameters"]
if not p:
    st.info("Not enough price history to simulate.")
    st.stop()

# -------------------- Parameters --------------------
st.subheader("Estimated Parameters")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Start Price", f"${p['s0']:,.2f}")
c2.metric("Drift (annual)", f"{p['mu_annual']*100:+.2f}%")
c3.metric("Volatility (annual)", f"{p['sigma_annual']*100:.2f}%")
c4.metric("Sims × Days", f"{n_sims} × {horizon}")

st.divider()

# -------------------- Paths chart --------------------
st.subheader("Simulated Price Paths")
paths = results["paths"]
# Downsample display if too many lines (Streamlit chart perf)
sample = paths.sample(n=min(50, paths.shape[1]), axis=1, random_state=seed)
st.line_chart(sample)
st.caption(f"Showing a random sample of {sample.shape[1]} paths (all {n_sims} are used in the stats).")

st.divider()

# -------------------- Distribution --------------------
st.subheader("Final-Price Distribution")

s = results["stats"]
c1, c2, c3 = st.columns(3)
c1.metric("Mean", f"${s['mean_final']:,.2f}")
c2.metric("Median", f"${s['median_final']:,.2f}")
c3.metric("P(profit)", f"{s['prob_profit']*100:.1f}%")

c1, c2, c3, c4 = st.columns(4)
c1.metric("P5 (5th pct)", f"${s['p5']:,.2f}")
c2.metric("P25", f"${s['p25']:,.2f}")
c3.metric("P75", f"${s['p75']:,.2f}")
c4.metric("P95 (95th pct)", f"${s['p95']:,.2f}")

# Histogram via bucketed counts
final = paths.iloc[-1]
bins = np.linspace(final.min(), final.max(), 40)
counts, edges = np.histogram(final, bins=bins)
hist_df = pd.DataFrame({
    "Price": [(edges[i] + edges[i+1]) / 2 for i in range(len(counts))],
    "Frequency": counts,
}).set_index("Price")
st.bar_chart(hist_df)
st.caption("Histogram of final prices across all simulations.")
