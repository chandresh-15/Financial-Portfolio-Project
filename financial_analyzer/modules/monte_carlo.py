"""
monte_carlo.py
--------------
Page 7: Monte Carlo - GBM price forecast, distribution stats.
"""

import numpy as np
import pandas as pd
from .data_fetcher import DataBundle


class MonteCarloAnalyzer:

    def __init__(self, bundle: DataBundle, n_sims: int = 100,
                 horizon_days: int = 252, seed: int = 42):
        self.b = bundle
        self.n_sims = n_sims
        self.horizon = horizon_days
        self.seed = seed

    def parameters(self) -> dict:
        if self.b.prices is None or self.b.prices.empty or "Close" not in self.b.prices.columns:
            return {}
        prices = self.b.prices["Close"]
        if len(prices) < 30:
            return {}
        returns = np.log(prices / prices.shift(1)).dropna()
        mu = returns.mean()
        sigma = returns.std()
        return {
            "s0": float(prices.iloc[-1]),
            "mu_daily": float(mu),
            "sigma_daily": float(sigma),
            "mu_annual": float(mu * 252),
            "sigma_annual": float(sigma * np.sqrt(252)),
        }

    def simulate(self) -> pd.DataFrame:
        p = self.parameters()
        if not p:
            return pd.DataFrame()

        rng = np.random.default_rng(self.seed)
        dt = 1.0  # daily step
        drift = (p["mu_daily"] - 0.5 * p["sigma_daily"] ** 2) * dt
        shocks = rng.standard_normal((self.horizon, self.n_sims)) * p["sigma_daily"] * np.sqrt(dt)
        log_paths = np.cumsum(drift + shocks, axis=0)
        paths = p["s0"] * np.exp(log_paths)

        # Prepend t=0
        paths = np.vstack([np.full((1, self.n_sims), p["s0"]), paths])
        return pd.DataFrame(paths, columns=[f"sim_{i+1}" for i in range(self.n_sims)])

    def distribution_stats(self, paths: pd.DataFrame) -> dict:
        if paths.empty:
            return {}
        final = paths.iloc[-1]
        p0 = paths.iloc[0, 0]
        return {
            "start_price": float(p0),
            "mean_final": float(final.mean()),
            "median_final": float(final.median()),
            "std_final": float(final.std()),
            "p5": float(final.quantile(0.05)),
            "p25": float(final.quantile(0.25)),
            "p75": float(final.quantile(0.75)),
            "p95": float(final.quantile(0.95)),
            "prob_profit": float((final > p0).mean()),
            "max_final": float(final.max()),
            "min_final": float(final.min()),
        }

    def run(self) -> dict:
        params = self.parameters()
        paths = self.simulate()
        stats = self.distribution_stats(paths)
        return {"parameters": params, "paths": paths, "stats": stats}

    def print_report(self, results: dict):
        print("\n" + "="*70)
        print(f"🎯 MONTE CARLO — {self.b.ticker}")
        print("="*70)
        p = results["parameters"]
        if p:
            print(f"Start price:          ${p['s0']:,.2f}")
            print(f"Drift (annual):       {p['mu_annual']*100:+.2f}%")
            print(f"Volatility (annual):  {p['sigma_annual']*100:.2f}%")
            print(f"Simulations:          {self.n_sims}, horizon: {self.horizon} days")

        s = results["stats"]
        if s:
            print(f"\nFinal Price Distribution:")
            print(f"  Mean:        ${s['mean_final']:,.2f}")
            print(f"  Median:      ${s['median_final']:,.2f}")
            print(f"  Std Dev:     ${s['std_final']:,.2f}")
            print(f"  5%-95% CI:   ${s['p5']:,.2f} — ${s['p95']:,.2f}")
            print(f"  25%-75% IQR: ${s['p25']:,.2f} — ${s['p75']:,.2f}")
            print(f"  P(profit):   {s['prob_profit']*100:.1f}%")
