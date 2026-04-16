"""
analysis_service.py
-------------------
Streamlit-aware cached wrapper around the analyzer pipeline.
Separates data fetching (slow, cached) from analysis (fast, re-computable).
"""

import streamlit as st
from modules import (
    DataFetcher,
    OverviewAnalyzer, RatiosAnalyzer, CAPMAnalyzer,
    FCFAnalyzer, WACCAnalyzer, DCFAnalyzer,
    MonteCarloAnalyzer, RecommendationAnalyzer,
)


# -------------------- CACHED FETCHING --------------------
# ttl=3600 = 1 hour cache; hash by ticker so switching tickers re-fetches.

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_bundle(ticker: str, period: str = "5y"):
    fetcher = DataFetcher(period=period)
    return fetcher.fetch(ticker)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_market(benchmark: str = "^GSPC", risk_free: str = "^TNX",
                 period: str = "5y"):
    fetcher = DataFetcher(period=period)
    return fetcher.fetch_market(benchmark, risk_free)


# -------------------- ANALYSIS (fast, not cached) --------------------
# Each of these is cheap; they just run math over already-fetched data.

def run_overview(primary, peer=None):
    return OverviewAnalyzer(primary, peer).run()

def run_ratios(bundle):
    return RatiosAnalyzer(bundle).run()

def run_capm(bundle, market):
    return CAPMAnalyzer(bundle,
                        market.get("benchmark"),
                        market.get("risk_free")).run()

def run_fcf(bundle):
    return FCFAnalyzer(bundle).run()

def run_wacc(bundle, capm_result, tax_rate: float = 0.21):
    return WACCAnalyzer(bundle, capm_result.get("regression", {}),
                        tax_rate=tax_rate).run()

def run_dcf(bundle, fcf_result, wacc_result,
            growth_rate: float = 0.08, terminal_growth: float = 0.025,
            years: int = 5):
    return DCFAnalyzer(bundle, fcf_result, wacc_result,
                       growth_rate=growth_rate,
                       terminal_growth=terminal_growth,
                       years=years).run()

def run_monte_carlo(bundle, n_sims: int = 100, horizon_days: int = 252,
                    seed: int = 42):
    return MonteCarloAnalyzer(bundle, n_sims=n_sims,
                              horizon_days=horizon_days, seed=seed).run()

def run_recommendation(ticker, all_results):
    return RecommendationAnalyzer(
        ticker=ticker,
        overview=all_results.get("overview"),
        ratios=all_results.get("ratios"),
        capm=all_results.get("capm"),
        fcf=all_results.get("fcf"),
        wacc=all_results.get("wacc"),
        dcf=all_results.get("dcf"),
        mc=all_results.get("monte_carlo"),
    ).run()


# -------------------- ORCHESTRATION --------------------

def load_all(ticker: str, peer: str = None, period: str = "5y"):
    """Fetch once, return bundles + market dict ready for the pages."""
    primary = fetch_bundle(ticker, period)
    peer_bundle = fetch_bundle(peer, period) if peer else None
    market = fetch_market(period=period)
    return primary, peer_bundle, market
