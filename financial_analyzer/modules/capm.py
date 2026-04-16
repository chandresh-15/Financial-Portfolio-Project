"""
capm.py
-------
Page 3: Stock Price & CAPM - price chart data, SMAs, Beta regression, SML.
"""

import numpy as np
import pandas as pd
from scipy import stats
from .data_fetcher import DataBundle


class CAPMAnalyzer:

    def __init__(self, bundle: DataBundle, market: pd.DataFrame,
                 risk_free: pd.DataFrame = None, rf_fallback: float = 0.042):
        self.b = bundle
        self.market = market
        self.rf_series = risk_free
        self.rf_fallback = rf_fallback

    def moving_averages(self) -> pd.DataFrame:
        if self.b.prices is None or self.b.prices.empty or "Close" not in self.b.prices.columns:
            return pd.DataFrame()
        p = self.b.prices[["Close"]].copy()
        p["SMA_50"] = p["Close"].rolling(50).mean()
        p["SMA_200"] = p["Close"].rolling(200).mean()
        return p

    def _risk_free_rate(self) -> float:
        if self.rf_series is not None and not self.rf_series.empty:
            try:
                # ^TNX is yield * 100 (percent)
                return float(self.rf_series["Close"].iloc[-1]) / 100.0
            except Exception:
                pass
        return self.rf_fallback

    def beta_regression(self) -> dict:
        if (self.b.prices is None or self.b.prices.empty
                or self.market is None or (hasattr(self.market, "empty") and self.market.empty)
                or "Close" not in self.b.prices.columns
                or "Close" not in self.market.columns):
            return {}

        stock_ret = self.b.prices["Close"].pct_change().dropna()
        mkt_ret = self.market["Close"].pct_change().dropna()

        # Align dates (remove tz for clean join)
        stock_ret.index = stock_ret.index.tz_localize(None)
        mkt_ret.index = mkt_ret.index.tz_localize(None)
        df = pd.concat([stock_ret, mkt_ret], axis=1, join="inner").dropna()
        df.columns = ["stock", "market"]
        if len(df) < 30:
            return {}

        slope, intercept, r, p, se = stats.linregress(df["market"], df["stock"])

        rf = self._risk_free_rate()
        mkt_ret_annual = df["market"].mean() * 252
        erp = mkt_ret_annual - rf
        expected_return = rf + slope * erp

        return {
            "beta": slope,
            "alpha_daily": intercept,
            "alpha_annual": intercept * 252,
            "r_squared": r ** 2,
            "p_value": p,
            "std_err": se,
            "risk_free_rate": rf,
            "market_return_annual": mkt_ret_annual,
            "equity_risk_premium": erp,
            "expected_return_capm": expected_return,
            "n_observations": len(df),
        }

    def security_market_line(self, betas=(0, 0.5, 1.0, 1.5, 2.0)) -> pd.DataFrame:
        reg = self.beta_regression()
        if not reg:
            return pd.DataFrame()
        rf = reg["risk_free_rate"]
        erp = reg["equity_risk_premium"]
        return pd.DataFrame({
            "Beta": list(betas),
            "Expected Return": [rf + b * erp for b in betas],
        })

    def run(self) -> dict:
        return {
            "prices_with_sma": self.moving_averages(),
            "regression": self.beta_regression(),
            "sml": self.security_market_line(),
        }

    def print_report(self, results: dict):
        print("\n" + "="*70)
        print(f"📈 STOCK PRICE & CAPM — {self.b.ticker}")
        print("="*70)

        p = results["prices_with_sma"]
        if not p.empty and p.dropna().shape[0] > 0:
            last = p.dropna().iloc[-1]
            print(f"Latest close:     ${last['Close']:.2f}")
            print(f"SMA-50:           ${last['SMA_50']:.2f}")
            print(f"SMA-200:          ${last['SMA_200']:.2f}")
        else:
            print("No price data available.")

        reg = results["regression"]
        if reg:
            print(f"\nBETA REGRESSION ({reg['n_observations']} daily obs)")
            print(f"  Beta:                 {reg['beta']:.4f}")
            print(f"  Alpha (annualized):   {reg['alpha_annual']*100:+.2f}%")
            print(f"  R²:                   {reg['r_squared']:.4f}")
            print(f"  Risk-free rate:       {reg['risk_free_rate']*100:.2f}%")
            print(f"  Market return (ann):  {reg['market_return_annual']*100:.2f}%")
            print(f"  Equity risk premium:  {reg['equity_risk_premium']*100:.2f}%")
            print(f"  CAPM expected return: {reg['expected_return_capm']*100:.2f}%")

        if not results["sml"].empty:
            print("\nSecurity Market Line")
            print(results["sml"].round(4).to_string(index=False))
