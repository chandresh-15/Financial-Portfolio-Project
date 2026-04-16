"""
wacc.py
-------
Page 5: WACC - cost of equity (CAPM), cost of debt, capital structure, sensitivity.
"""

import numpy as np
import pandas as pd
from .data_fetcher import DataBundle, latest


class WACCAnalyzer:

    def __init__(self, bundle: DataBundle, capm_result: dict, tax_rate: float = 0.21):
        self.b = bundle
        self.capm = capm_result or {}
        self.tax_rate = tax_rate

    def capital_structure(self) -> dict:
        bs = self.b.balance_sheet
        info = self.b.info

        total_debt = latest(bs, "Total Debt") or 0
        market_cap = info.get("marketCap") or 0
        total_capital = total_debt + market_cap

        return {
            "market_cap":  market_cap,
            "total_debt":  total_debt,
            "total_capital": total_capital,
            "weight_equity": market_cap / total_capital if total_capital else None,
            "weight_debt":   total_debt / total_capital if total_capital else None,
        }

    def cost_of_debt(self) -> dict:
        inc = self.b.income_stmt
        bs = self.b.balance_sheet
        int_exp = latest(inc, "Interest Expense")
        total_debt = latest(bs, "Total Debt")

        kd_pretax = None
        if int_exp and total_debt:
            kd_pretax = abs(int_exp) / total_debt

        kd_after_tax = kd_pretax * (1 - self.tax_rate) if kd_pretax else None
        return {
            "kd_pretax":    kd_pretax,
            "kd_after_tax": kd_after_tax,
            "tax_rate":     self.tax_rate,
        }

    def compute(self) -> dict:
        cs = self.capital_structure()
        cd = self.cost_of_debt()
        ke = self.capm.get("expected_return_capm")

        wacc = None
        if ke is not None and cs["weight_equity"] is not None:
            kd_at = cd["kd_after_tax"] or 0
            wd = cs["weight_debt"] or 0
            we = cs["weight_equity"]
            wacc = we * ke + wd * kd_at

        return {
            "capital_structure": cs,
            "cost_of_debt": cd,
            "cost_of_equity": ke,
            "wacc": wacc,
        }

    def sensitivity(self, base: dict,
                    ke_range=(-0.02, -0.01, 0, 0.01, 0.02),
                    kd_range=(-0.01, -0.005, 0, 0.005, 0.01)) -> pd.DataFrame:
        ke0 = base["cost_of_equity"]
        cs = base["capital_structure"]
        kd0 = base["cost_of_debt"]["kd_after_tax"]
        if ke0 is None or cs["weight_equity"] is None:
            return pd.DataFrame()

        we, wd = cs["weight_equity"], cs["weight_debt"] or 0
        rows = []
        for d_ke in ke_range:
            row_vals = []
            for d_kd in kd_range:
                w = we * (ke0 + d_ke) + wd * ((kd0 or 0) + d_kd)
                row_vals.append(w)
            rows.append(row_vals)

        return pd.DataFrame(
            rows,
            index=[f"Ke {(ke0+d)*100:+.2f}%" for d in ke_range],
            columns=[f"Kd {((kd0 or 0)+d)*100:+.2f}%" for d in kd_range],
        )

    def run(self) -> dict:
        base = self.compute()
        base["sensitivity"] = self.sensitivity(base)
        return base

    def print_report(self, results: dict):
        print("\n" + "="*70)
        print(f"⚙️  WACC — {self.b.ticker}")
        print("="*70)
        cs = results["capital_structure"]
        cd = results["cost_of_debt"]
        print(f"Market Cap (E):   ${(cs['market_cap'] or 0)/1e9:,.2f}B")
        print(f"Total Debt (D):   ${(cs['total_debt'] or 0)/1e9:,.2f}B")
        if cs["weight_equity"] is not None:
            print(f"Weight Equity:    {cs['weight_equity']*100:.2f}%")
            print(f"Weight Debt:      {cs['weight_debt']*100:.2f}%")
        if results["cost_of_equity"] is not None:
            print(f"Cost of Equity:   {results['cost_of_equity']*100:.2f}%")
        if cd["kd_after_tax"] is not None:
            print(f"Kd (pre-tax):     {cd['kd_pretax']*100:.2f}%")
            print(f"Kd (after-tax):   {cd['kd_after_tax']*100:.2f}%")
        if results["wacc"] is not None:
            print(f"WACC:             {results['wacc']*100:.2f}%")
        if not results["sensitivity"].empty:
            print("\nSensitivity (WACC %)")
            print((results["sensitivity"]*100).round(2).to_string())
