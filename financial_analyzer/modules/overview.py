"""
overview.py
-----------
Page 1: Overview - KPIs, Revenue, Margins, comparison vs peer.
"""

import pandas as pd
from .data_fetcher import DataBundle, row


class OverviewAnalyzer:
    """Generates KPIs and revenue/margin comparison vs a peer."""

    def __init__(self, primary: DataBundle, peer: DataBundle = None):
        self.primary = primary
        self.peer = peer

    def kpis(self) -> dict:
        info = self.primary.info
        return {
            "ticker": self.primary.ticker,
            "company": info.get("longName", self.primary.ticker),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "market_cap": info.get("marketCap"),
            "price": info.get("currentPrice") or info.get("regularMarketPrice"),
            "pe": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
            "dividend_yield": info.get("dividendYield"),
            "beta": info.get("beta"),
            "52w_high": info.get("fiftyTwoWeekHigh"),
            "52w_low": info.get("fiftyTwoWeekLow"),
            "profit_margin": info.get("profitMargins"),
            "revenue_growth": info.get("revenueGrowth"),
        }

    def revenue_margins(self, bundle: DataBundle) -> pd.DataFrame:
        """Revenue, operating income, net income + margins, all years."""
        inc = bundle.income_stmt
        if inc is None or inc.empty:
            return pd.DataFrame()

        rev = row(inc, "Total Revenue", "Revenue")
        op = row(inc, "Operating Income")
        ni = row(inc, "Net Income", "Net Income Common Stockholders")
        gp = row(inc, "Gross Profit")

        if rev is None:
            return pd.DataFrame()

        df = pd.DataFrame({"Revenue": rev})
        if gp is not None: df["Gross Profit"] = gp
        if op is not None: df["Operating Income"] = op
        if ni is not None: df["Net Income"] = ni

        df = df.sort_index()
        if "Gross Profit" in df: df["Gross Margin %"] = df["Gross Profit"] / df["Revenue"] * 100
        if "Operating Income" in df: df["Operating Margin %"] = df["Operating Income"] / df["Revenue"] * 100
        if "Net Income" in df: df["Net Margin %"] = df["Net Income"] / df["Revenue"] * 100
        return df

    def run(self) -> dict:
        out = {
            "kpis": self.kpis(),
            "primary_financials": self.revenue_margins(self.primary),
        }
        if self.peer:
            out["peer_financials"] = self.revenue_margins(self.peer)
            out["peer_ticker"] = self.peer.ticker
        return out

    def print_report(self, results: dict):
        print("\n" + "="*70)
        print(f"📊 OVERVIEW — {results['kpis']['company']} ({results['kpis']['ticker']})")
        print("="*70)
        k = results["kpis"]
        print(f"Sector:          {k['sector']} / {k['industry']}")
        if k['market_cap']: print(f"Market Cap:      ${k['market_cap']/1e9:,.2f}B")
        if k['price']:      print(f"Price:           ${k['price']:,.2f}")
        if k['pe']:         print(f"P/E (TTM):       {k['pe']:.2f}")
        if k['forward_pe']: print(f"Forward P/E:     {k['forward_pe']:.2f}")
        if k['beta']:       print(f"Beta:            {k['beta']:.2f}")
        if k['profit_margin']: print(f"Profit Margin:   {k['profit_margin']*100:.2f}%")

        if not results["primary_financials"].empty:
            print(f"\nRevenue & Margins — {self.primary.ticker}")
            print(results["primary_financials"].round(2).to_string())
        if "peer_financials" in results and not results["peer_financials"].empty:
            print(f"\nRevenue & Margins — {results['peer_ticker']} (peer)")
            print(results["peer_financials"].round(2).to_string())
