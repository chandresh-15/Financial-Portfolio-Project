"""
data_fetcher.py
----------------
Core module that fetches all financial data from Yahoo Finance.
Every other module consumes the DataBundle produced here.
"""

import yfinance as yf
import pandas as pd
from dataclasses import dataclass, field
from typing import Dict, Optional
import warnings
warnings.filterwarnings("ignore")


@dataclass
class DataBundle:
    """Container holding all fetched data for a ticker."""
    ticker: str
    info: Dict = field(default_factory=dict)
    prices: pd.DataFrame = field(default_factory=pd.DataFrame)
    income_stmt: pd.DataFrame = field(default_factory=pd.DataFrame)
    balance_sheet: pd.DataFrame = field(default_factory=pd.DataFrame)
    cashflow: pd.DataFrame = field(default_factory=pd.DataFrame)
    quarterly_income: pd.DataFrame = field(default_factory=pd.DataFrame)


class DataFetcher:
    """Fetches financial data from Yahoo Finance via yfinance."""

    def __init__(self, period: str = "5y"):
        self.period = period

    def fetch(self, ticker: str) -> DataBundle:
        """Fetch full data bundle for one ticker."""
        print(f"  → Fetching {ticker}...")
        t = yf.Ticker(ticker)

        bundle = DataBundle(ticker=ticker)

        # Company info + key stats
        try:
            bundle.info = t.info or {}
        except Exception as e:
            print(f"    ! info failed: {e}")
            bundle.info = {}

        # Historical prices
        try:
            bundle.prices = t.history(period=self.period, auto_adjust=True)
        except Exception as e:
            print(f"    ! prices failed: {e}")

        # Annual statements
        try:
            bundle.income_stmt = t.income_stmt
            bundle.balance_sheet = t.balance_sheet
            bundle.cashflow = t.cashflow
            bundle.quarterly_income = t.quarterly_income_stmt
        except Exception as e:
            print(f"    ! statements failed: {e}")

        return bundle

    def fetch_multiple(self, tickers: list) -> Dict[str, DataBundle]:
        """Fetch bundles for multiple tickers."""
        return {tk: self.fetch(tk) for tk in tickers}

    def fetch_market(self, benchmark: str = "^GSPC",
                     risk_free: str = "^TNX") -> Dict[str, pd.DataFrame]:
        """Fetch market benchmark + risk-free proxy."""
        print(f"  → Fetching market data ({benchmark}, {risk_free})...")
        out = {}
        try:
            out["benchmark"] = yf.Ticker(benchmark).history(period=self.period,
                                                            auto_adjust=True)
        except Exception:
            out["benchmark"] = pd.DataFrame()
        try:
            out["risk_free"] = yf.Ticker(risk_free).history(period=self.period)
        except Exception:
            out["risk_free"] = pd.DataFrame()
        return out


# Helper: safely pull a row from a statement DataFrame
def row(df: pd.DataFrame, *candidates) -> Optional[pd.Series]:
    """Return first matching row from candidate names, or None."""
    if df is None or df.empty:
        return None
    for name in candidates:
        if name in df.index:
            return df.loc[name]
    return None


def latest(df: pd.DataFrame, *candidates) -> Optional[float]:
    """Return the most recent value for a statement row."""
    r = row(df, *candidates)
    if r is None or r.empty:
        return None
    try:
        return float(r.iloc[0])
    except Exception:
        return None
