"""
fcf.py
------
Page 4: Free Cash Flow - FCF trend, waterfall, capital allocation.
"""

import pandas as pd
from .data_fetcher import DataBundle, row, latest


class FCFAnalyzer:

    def __init__(self, bundle: DataBundle):
        self.b = bundle

    def fcf_trend(self) -> pd.DataFrame:
        cf = self.b.cashflow
        if cf is None or cf.empty:
            return pd.DataFrame()

        ocf = row(cf, "Operating Cash Flow", "Total Cash From Operating Activities")
        capex = row(cf, "Capital Expenditure", "Capital Expenditures")
        if ocf is None:
            return pd.DataFrame()

        df = pd.DataFrame({"Operating Cash Flow": ocf})
        if capex is not None:
            df["CapEx"] = capex
            # CapEx from Yahoo is negative; FCF = OCF + CapEx
            df["Free Cash Flow"] = df["Operating Cash Flow"] + df["CapEx"]
        else:
            df["Free Cash Flow"] = df["Operating Cash Flow"]
        return df.sort_index()

    def capital_allocation(self) -> dict:
        cf = self.b.cashflow
        if cf is None or cf.empty:
            return {}
        return {
            "capex":      latest(cf, "Capital Expenditure", "Capital Expenditures"),
            "dividends":  latest(cf, "Cash Dividends Paid", "Dividends Paid"),
            "buybacks":   latest(cf, "Repurchase Of Capital Stock", "Common Stock Repurchased"),
            "debt_issued": latest(cf, "Issuance Of Debt", "Long Term Debt Issuance"),
            "debt_repaid": latest(cf, "Repayment Of Debt", "Long Term Debt Payments"),
        }

    def fcf_waterfall(self) -> dict:
        """Latest-year FCF waterfall build-up."""
        cf = self.b.cashflow
        if cf is None or cf.empty:
            return {}
        return {
            "Net Income":        latest(cf, "Net Income", "Net Income From Continuing Operations"),
            "D&A":               latest(cf, "Depreciation And Amortization", "Depreciation"),
            "Stock Comp":        latest(cf, "Stock Based Compensation"),
            "Working Capital":   latest(cf, "Change In Working Capital"),
            "Operating CF":      latest(cf, "Operating Cash Flow", "Total Cash From Operating Activities"),
            "CapEx":             latest(cf, "Capital Expenditure", "Capital Expenditures"),
        }

    def run(self) -> dict:
        return {
            "trend": self.fcf_trend(),
            "capital_allocation": self.capital_allocation(),
            "waterfall": self.fcf_waterfall(),
        }

    def print_report(self, results: dict):
        print("\n" + "="*70)
        print(f"💵 FREE CASH FLOW — {self.b.ticker}")
        print("="*70)

        trend = results["trend"]
        if not trend.empty:
            print("\nFCF Trend ($B)")
            print((trend / 1e9).round(2).to_string())

        wf = results["waterfall"]
        if wf:
            print("\nLatest Year Waterfall ($B)")
            for k, v in wf.items():
                if v is not None:
                    print(f"  {k:20s} {v/1e9:+.2f}")

        ca = results["capital_allocation"]
        if ca:
            print("\nCapital Allocation ($B)")
            for k, v in ca.items():
                if v is not None:
                    print(f"  {k:15s} {v/1e9:+.2f}")
