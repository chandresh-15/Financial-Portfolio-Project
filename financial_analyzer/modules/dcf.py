"""
dcf.py
------
Page 6: DCF Valuation - projects FCF, discounts at WACC, terminal value, sensitivity.
"""

import numpy as np
import pandas as pd
from .data_fetcher import DataBundle, latest


class DCFAnalyzer:

    def __init__(self, bundle: DataBundle, fcf_result: dict, wacc_result: dict,
                 growth_rate: float = 0.08, terminal_growth: float = 0.025,
                 years: int = 5):
        self.b = bundle
        self.fcf = fcf_result
        self.wacc = wacc_result
        self.g = growth_rate
        self.tg = terminal_growth
        self.years = years

    def _base_fcf(self) -> float:
        trend = self.fcf.get("trend")
        if trend is None or trend.empty or "Free Cash Flow" not in trend.columns:
            return None
        # most recent year (last row after sort)
        return float(trend["Free Cash Flow"].iloc[-1])

    def project(self, base_fcf=None, g=None) -> pd.DataFrame:
        base = base_fcf if base_fcf is not None else self._base_fcf()
        growth = g if g is not None else self.g
        if base is None:
            return pd.DataFrame()
        years = list(range(1, self.years + 1))
        fcfs = [base * ((1 + growth) ** y) for y in years]
        return pd.DataFrame({"Year": years, "Projected FCF": fcfs})

    def valuation(self, base_fcf=None, g=None, wacc=None, tg=None) -> dict:
        base = base_fcf if base_fcf is not None else self._base_fcf()
        w = wacc if wacc is not None else self.wacc.get("wacc")
        gr = g if g is not None else self.g
        tgr = tg if tg is not None else self.tg

        if base is None or w is None or w <= tgr:
            return {"error": "missing inputs or WACC <= terminal growth"}

        proj = self.project(base, gr)
        proj["Discount Factor"] = [(1 + w) ** y for y in proj["Year"]]
        proj["PV of FCF"] = proj["Projected FCF"] / proj["Discount Factor"]

        terminal_fcf = float(proj["Projected FCF"].iloc[-1]) * (1 + tgr)
        terminal_value = terminal_fcf / (w - tgr)
        pv_terminal = terminal_value / ((1 + w) ** self.years)

        enterprise_value = proj["PV of FCF"].sum() + pv_terminal

        bs = self.b.balance_sheet
        cash = latest(bs, "Cash And Cash Equivalents", "Cash") or 0
        debt = latest(bs, "Total Debt") or 0
        equity_value = enterprise_value + cash - debt

        shares = self.b.info.get("sharesOutstanding") or self.b.info.get("floatShares")
        implied_price = equity_value / shares if shares else None
        current_price = self.b.info.get("currentPrice") or self.b.info.get("regularMarketPrice")
        upside = (implied_price / current_price - 1) if (implied_price and current_price) else None

        return {
            "assumptions": {
                "base_fcf": base, "growth_rate": gr,
                "terminal_growth": tgr, "wacc": w, "years": self.years,
            },
            "projection": proj,
            "terminal_value": terminal_value,
            "pv_terminal": pv_terminal,
            "enterprise_value": enterprise_value,
            "net_debt": debt - cash,
            "equity_value": equity_value,
            "shares_outstanding": shares,
            "implied_price": implied_price,
            "current_price": current_price,
            "upside": upside,
        }

    def sensitivity(self, growths=(0.04, 0.06, 0.08, 0.10, 0.12),
                    waccs=None) -> pd.DataFrame:
        base_w = self.wacc.get("wacc")
        if base_w is None:
            return pd.DataFrame()
        if waccs is None:
            waccs = [base_w - 0.02, base_w - 0.01, base_w, base_w + 0.01, base_w + 0.02]

        rows = []
        for g in growths:
            vals = []
            for w in waccs:
                v = self.valuation(g=g, wacc=w)
                vals.append(v.get("implied_price") if "implied_price" in v else None)
            rows.append(vals)

        return pd.DataFrame(
            rows,
            index=[f"g={g*100:.1f}%" for g in growths],
            columns=[f"WACC={w*100:.2f}%" for w in waccs],
        )

    def run(self) -> dict:
        base = self.valuation()
        base["sensitivity"] = self.sensitivity()
        return base

    def print_report(self, results: dict):
        print("\n" + "="*70)
        print(f"🔮 DCF VALUATION — {self.b.ticker}")
        print("="*70)
        if "error" in results:
            print(f"Error: {results['error']}")
            return

        a = results["assumptions"]
        print(f"Base FCF:            ${a['base_fcf']/1e9:,.2f}B")
        print(f"Growth rate:         {a['growth_rate']*100:.1f}%")
        print(f"Terminal growth:     {a['terminal_growth']*100:.1f}%")
        print(f"WACC:                {a['wacc']*100:.2f}%")

        print("\nProjection ($B)")
        proj = results["projection"].copy()
        proj["Projected FCF"] = proj["Projected FCF"] / 1e9
        proj["PV of FCF"] = proj["PV of FCF"] / 1e9
        print(proj.round(2).to_string(index=False))

        print(f"\nTerminal Value:       ${results['terminal_value']/1e9:,.2f}B")
        print(f"PV of Terminal:       ${results['pv_terminal']/1e9:,.2f}B")
        print(f"Enterprise Value:     ${results['enterprise_value']/1e9:,.2f}B")
        print(f"Equity Value:         ${results['equity_value']/1e9:,.2f}B")
        if results["implied_price"]:
            print(f"Implied Price:        ${results['implied_price']:,.2f}")
        if results["current_price"]:
            print(f"Current Price:        ${results['current_price']:,.2f}")
        if results["upside"] is not None:
            print(f"Upside:               {results['upside']*100:+.2f}%")

        sens = results.get("sensitivity")
        if sens is not None and not sens.empty:
            print("\nSensitivity — Implied Price ($)")
            print(sens.round(2).to_string())
