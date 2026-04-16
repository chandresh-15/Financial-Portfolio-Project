"""
main.py
-------
Orchestrator - connects all modules into a full equity analysis pipeline.

Usage:
    python main.py                    # default: MA vs V
    python main.py AAPL               # single ticker
    python main.py AAPL MSFT          # ticker + peer
"""

import sys
import json
import pickle
from pathlib import Path

from modules import (
    DataFetcher,
    OverviewAnalyzer, RatiosAnalyzer, CAPMAnalyzer,
    FCFAnalyzer, WACCAnalyzer, DCFAnalyzer,
    MonteCarloAnalyzer, RecommendationAnalyzer,
)


class FinancialAnalyzer:
    """Main orchestrator. Connects data fetch → modules → recommendation."""

    def __init__(self, ticker: str, peer: str = None,
                 benchmark: str = "^GSPC", risk_free: str = "^TNX",
                 period: str = "5y"):
        self.ticker = ticker
        self.peer = peer
        self.benchmark = benchmark
        self.risk_free = risk_free
        self.period = period

        self.fetcher = DataFetcher(period=period)
        self.bundles = {}
        self.market = {}
        self.results = {}

    def fetch_all(self):
        print("\n▶ FETCHING DATA")
        print("-" * 70)
        tickers = [self.ticker] + ([self.peer] if self.peer else [])
        self.bundles = self.fetcher.fetch_multiple(tickers)
        self.market = self.fetcher.fetch_market(self.benchmark, self.risk_free)

    def run_all(self):
        b = self.bundles[self.ticker]
        peer_b = self.bundles.get(self.peer) if self.peer else None

        print("\n▶ RUNNING ANALYSIS MODULES")
        print("-" * 70)

        # 1. Overview
        overview = OverviewAnalyzer(b, peer_b)
        self.results["overview"] = overview.run()
        overview.print_report(self.results["overview"])

        # 2. Ratios
        ratios = RatiosAnalyzer(b)
        self.results["ratios"] = ratios.run()
        ratios.print_report(self.results["ratios"])

        # 3. CAPM
        capm = CAPMAnalyzer(b, self.market.get("benchmark"),
                            self.market.get("risk_free"))
        self.results["capm"] = capm.run()
        capm.print_report(self.results["capm"])

        # 4. FCF
        fcf = FCFAnalyzer(b)
        self.results["fcf"] = fcf.run()
        fcf.print_report(self.results["fcf"])

        # 5. WACC (depends on CAPM result)
        wacc = WACCAnalyzer(b, self.results["capm"]["regression"])
        self.results["wacc"] = wacc.run()
        wacc.print_report(self.results["wacc"])

        # 6. DCF (depends on FCF + WACC)
        dcf = DCFAnalyzer(b, self.results["fcf"], self.results["wacc"])
        self.results["dcf"] = dcf.run()
        dcf.print_report(self.results["dcf"])

        # 7. Monte Carlo
        mc = MonteCarloAnalyzer(b, n_sims=100, horizon_days=252)
        self.results["monte_carlo"] = mc.run()
        mc.print_report(self.results["monte_carlo"])

        # 8. Recommendation (synthesizes all)
        rec = RecommendationAnalyzer(
            ticker=self.ticker,
            overview=self.results["overview"],
            ratios=self.results["ratios"],
            capm=self.results["capm"],
            fcf=self.results["fcf"],
            wacc=self.results["wacc"],
            dcf=self.results["dcf"],
            mc=self.results["monte_carlo"],
        )
        self.results["recommendation"] = rec.run()
        rec.print_report(self.results["recommendation"])

    def save(self, outdir: str = "output"):
        out = Path(outdir)
        out.mkdir(exist_ok=True)

        # Pickle full results (includes DataFrames)
        with open(out / f"{self.ticker}_results.pkl", "wb") as f:
            pickle.dump(self.results, f)

        # JSON summary (scalars only)
        summary = {
            "ticker": self.ticker,
            "recommendation": self.results["recommendation"],
            "kpis": self.results["overview"]["kpis"],
            "ratios": {
                k: {kk: vv for kk, vv in v.items() if vv is not None}
                for k, v in self.results["ratios"].items()
            },
            "capm": {k: v for k, v in self.results["capm"]["regression"].items()},
            "wacc": self.results["wacc"]["wacc"],
            "dcf_implied_price": self.results["dcf"].get("implied_price"),
            "dcf_upside": self.results["dcf"].get("upside"),
            "mc_stats": self.results["monte_carlo"]["stats"],
        }
        with open(out / f"{self.ticker}_summary.json", "w") as f:
            json.dump(summary, f, indent=2, default=str)

        print(f"\n✓ Results saved to {out}/")

    def run(self):
        self.fetch_all()
        self.run_all()
        self.save()
        return self.results


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 0:
        ticker, peer = "MA", "V"   # default: Mastercard vs Visa
    elif len(args) == 1:
        ticker, peer = args[0], None
    else:
        ticker, peer = args[0], args[1]

    print("="*70)
    print(f"  FINANCIAL ANALYZER — {ticker}" + (f" vs {peer}" if peer else ""))
    print("="*70)

    analyzer = FinancialAnalyzer(ticker=ticker, peer=peer)
    analyzer.run()
