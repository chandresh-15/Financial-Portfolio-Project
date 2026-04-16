"""
ratios.py
---------
Page 2: Financial Ratios - 12 ratios across profitability, liquidity, leverage, efficiency.
"""

import pandas as pd
from .data_fetcher import DataBundle, latest, row


class RatiosAnalyzer:

    def __init__(self, bundle: DataBundle):
        self.b = bundle

    def _safe_div(self, a, b):
        if a is None or b is None or b == 0:
            return None
        return a / b

    def profitability(self) -> dict:
        inc = self.b.income_stmt
        bs = self.b.balance_sheet

        revenue   = latest(inc, "Total Revenue", "Revenue")
        gross     = latest(inc, "Gross Profit")
        op_inc    = latest(inc, "Operating Income")
        net_inc   = latest(inc, "Net Income", "Net Income Common Stockholders")
        tot_asset = latest(bs, "Total Assets")
        tot_eq    = latest(bs, "Stockholders Equity", "Total Stockholder Equity", "Common Stock Equity")

        return {
            "Gross Margin":     self._safe_div(gross, revenue),
            "Operating Margin": self._safe_div(op_inc, revenue),
            "Net Margin":       self._safe_div(net_inc, revenue),
            "ROA":              self._safe_div(net_inc, tot_asset),
            "ROE":              self._safe_div(net_inc, tot_eq),
        }

    def liquidity(self) -> dict:
        bs = self.b.balance_sheet
        cur_assets = latest(bs, "Current Assets", "Total Current Assets")
        cur_liab   = latest(bs, "Current Liabilities", "Total Current Liabilities")
        inventory  = latest(bs, "Inventory") or 0
        cash       = latest(bs, "Cash And Cash Equivalents", "Cash")

        return {
            "Current Ratio": self._safe_div(cur_assets, cur_liab),
            "Quick Ratio":   self._safe_div((cur_assets - inventory) if cur_assets else None, cur_liab),
            "Cash Ratio":    self._safe_div(cash, cur_liab),
        }

    def leverage(self) -> dict:
        bs = self.b.balance_sheet
        inc = self.b.income_stmt
        tot_debt  = latest(bs, "Total Debt")
        tot_eq    = latest(bs, "Stockholders Equity", "Total Stockholder Equity", "Common Stock Equity")
        tot_asset = latest(bs, "Total Assets")
        ebit      = latest(inc, "EBIT", "Operating Income")
        int_exp   = latest(inc, "Interest Expense")

        return {
            "Debt-to-Equity":      self._safe_div(tot_debt, tot_eq),
            "Debt-to-Assets":      self._safe_div(tot_debt, tot_asset),
            "Interest Coverage":   self._safe_div(ebit, abs(int_exp) if int_exp else None),
        }

    def efficiency(self) -> dict:
        inc = self.b.income_stmt
        bs = self.b.balance_sheet
        revenue = latest(inc, "Total Revenue", "Revenue")
        assets  = latest(bs, "Total Assets")

        return {
            "Asset Turnover": self._safe_div(revenue, assets),
        }

    def run(self) -> dict:
        return {
            "profitability": self.profitability(),
            "liquidity":     self.liquidity(),
            "leverage":      self.leverage(),
            "efficiency":    self.efficiency(),
        }

    def print_report(self, results: dict):
        print("\n" + "="*70)
        print(f"📊 FINANCIAL RATIOS — {self.b.ticker}")
        print("="*70)
        for group, ratios in results.items():
            print(f"\n{group.upper()}")
            print("-"*40)
            for name, val in ratios.items():
                if val is None:
                    print(f"  {name:25s} N/A")
                elif "Margin" in name or "RO" in name or "Debt-to" in name:
                    print(f"  {name:25s} {val*100:8.2f}%")
                else:
                    print(f"  {name:25s} {val:8.2f}")
