"""
recommendation.py
-----------------
Page 8: Recommendation - synthesizes all modules into BUY/HOLD/SELL.
"""


class RecommendationAnalyzer:
    """Aggregates evidence from all analysis modules to produce a verdict."""

    def __init__(self, ticker: str, overview, ratios, capm, fcf, wacc, dcf, mc):
        self.ticker = ticker
        self.overview = overview
        self.ratios = ratios
        self.capm = capm
        self.fcf = fcf
        self.wacc = wacc
        self.dcf = dcf
        self.mc = mc

    def _score(self) -> tuple:
        """Return (score, evidence_list, risks_list). Score in [-5, +5]."""
        score = 0
        evidence, risks = [], []

        # 1. DCF upside
        dcf_up = self.dcf.get("upside") if self.dcf else None
        if dcf_up is not None:
            if dcf_up > 0.20:
                score += 2; evidence.append(f"DCF implies {dcf_up*100:+.1f}% upside (strong)")
            elif dcf_up > 0.05:
                score += 1; evidence.append(f"DCF implies {dcf_up*100:+.1f}% upside (modest)")
            elif dcf_up < -0.15:
                score -= 2; risks.append(f"DCF implies {dcf_up*100:+.1f}% downside")
            elif dcf_up < -0.05:
                score -= 1; risks.append(f"DCF slightly negative ({dcf_up*100:+.1f}%)")

        # 2. Profitability (ROE)
        roe = self.ratios.get("profitability", {}).get("ROE") if self.ratios else None
        if roe is not None:
            if roe > 0.20:
                score += 1; evidence.append(f"ROE of {roe*100:.1f}% (excellent)")
            elif roe < 0.08:
                score -= 1; risks.append(f"ROE of {roe*100:.1f}% (weak)")

        # 3. Leverage
        dte = self.ratios.get("leverage", {}).get("Debt-to-Equity") if self.ratios else None
        if dte is not None:
            if dte > 2.0:
                score -= 1; risks.append(f"High D/E of {dte:.2f}")
            elif dte < 0.5:
                score += 1; evidence.append(f"Low D/E of {dte:.2f} (strong balance sheet)")

        # 4. Liquidity
        cr = self.ratios.get("liquidity", {}).get("Current Ratio") if self.ratios else None
        if cr is not None and cr < 1.0:
            risks.append(f"Current ratio {cr:.2f} below 1 — liquidity risk")

        # 5. FCF trend
        trend = self.fcf.get("trend") if self.fcf else None
        if trend is not None and not trend.empty and "Free Cash Flow" in trend.columns:
            fcfs = trend["Free Cash Flow"].dropna()
            if len(fcfs) >= 2 and fcfs.iloc[-1] > fcfs.iloc[0]:
                score += 1; evidence.append("FCF growing over the period")
            elif len(fcfs) >= 2 and fcfs.iloc[-1] < fcfs.iloc[0]:
                risks.append("FCF declining over the period")

        # 6. CAPM expected return vs market
        er = self.capm.get("regression", {}).get("expected_return_capm") if self.capm else None
        mkt = self.capm.get("regression", {}).get("market_return_annual") if self.capm else None
        if er and mkt and er > mkt:
            score += 1; evidence.append(f"CAPM expected return {er*100:.1f}% > market {mkt*100:.1f}%")

        # 7. Monte Carlo probability of profit
        pp = self.mc.get("stats", {}).get("prob_profit") if self.mc else None
        if pp is not None:
            if pp > 0.65:
                score += 1; evidence.append(f"Monte Carlo: {pp*100:.0f}% probability of profit")
            elif pp < 0.40:
                score -= 1; risks.append(f"Monte Carlo: only {pp*100:.0f}% probability of profit")

        # 8. Beta (volatility risk)
        beta = self.capm.get("regression", {}).get("beta") if self.capm else None
        if beta is not None and beta > 1.5:
            risks.append(f"High beta of {beta:.2f} — elevated market risk")

        return score, evidence, risks

    def run(self) -> dict:
        score, evidence, risks = self._score()
        if score >= 3:
            verdict = "BUY"
        elif score >= 1:
            verdict = "ACCUMULATE"
        elif score <= -3:
            verdict = "SELL"
        elif score <= -1:
            verdict = "REDUCE"
        else:
            verdict = "HOLD"

        return {
            "ticker": self.ticker,
            "verdict": verdict,
            "score": score,
            "evidence": evidence,
            "risks": risks,
        }

    def print_report(self, results: dict):
        print("\n" + "="*70)
        print(f"📋 RECOMMENDATION — {results['ticker']}")
        print("="*70)
        print(f"\n  VERDICT: {results['verdict']}  (score: {results['score']:+d})\n")

        print("Supporting Evidence:")
        if results["evidence"]:
            for e in results["evidence"]: print(f"  ✓ {e}")
        else:
            print("  (no strong positive signals)")

        print("\nRisk Factors:")
        if results["risks"]:
            for r in results["risks"]: print(f"  ⚠ {r}")
        else:
            print("  (no major risks flagged)")
        print()
