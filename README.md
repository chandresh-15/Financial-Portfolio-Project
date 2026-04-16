# Financial Analyzer

Modular Python project with two entry points — a **CLI** and a **Streamlit web UI** — that fetches
live data from Yahoo Finance and runs a full equity analysis pipeline (DCF, CAPM, WACC, Monte Carlo).

## Architecture

```
financial_analyzer/
│
├── main.py                   ← CLI entry point
├── app.py                    ← Streamlit entry point  ⭐ NEW
├── analysis_service.py       ← Cached wrapper for Streamlit
├── requirements.txt
│
├── modules/                  ← Core analysis (UI-agnostic)
│   ├── data_fetcher.py       ← Yahoo Finance → DataBundle
│   ├── overview.py           ← Page 1
│   ├── ratios.py             ← Page 2
│   ├── capm.py               ← Page 3
│   ├── fcf.py                ← Page 4
│   ├── wacc.py               ← Page 5
│   ├── dcf.py                ← Page 6
│   ├── monte_carlo.py        ← Page 7
│   └── recommendation.py     ← Page 8
│
└── pages/                    ← Streamlit pages (auto-discovered)
    ├── 1_🏠_Overview.py
    ├── 2_📊_Financial_Ratios.py
    ├── 3_📈_Stock_Price_and_CAPM.py
    ├── 4_💵_Free_Cash_Flow.py
    ├── 5_⚙️_WACC.py
    ├── 6_🔮_DCF_Valuation.py
    ├── 7_🎯_Monte_Carlo.py
    └── 8_📋_Recommendation.py
```

## Install

```bash
pip install -r requirements.txt
```

## Run the Streamlit UI (recommended)

```bash
streamlit run app.py
```

Then open the URL Streamlit prints (usually `http://localhost:8501`).

**Workflow in the UI:**
1. Enter a ticker (e.g. `AAPL`) and optional peer (e.g. `MSFT`) in the sidebar
2. Click **🔄 Load / Refresh data** — fetches once, caches for 1 hour
3. Navigate pages from the sidebar; sliders on DCF/WACC/Monte Carlo pages recompute instantly without re-fetching

## Run the CLI

```bash
python main.py MA V          # Mastercard vs Visa
python main.py AAPL          # single ticker
```

## Data flow

```
User enters ticker
        ↓
DataFetcher.fetch()  ──► cached 1h in Streamlit, single call in CLI
        ↓
DataBundle (prices, statements, info)
        ↓
┌──────┬──────┬──────┬──────┬──────┐
│ Over │Ratios│ CAPM │ FCF  │ MC   │   ← run in parallel on the bundle
└──────┴──────┴───┬──┴──┬───┴──────┘
                  ↓     ↓
                WACC ←──┤
                  ↓     │
                 DCF ───┘
                  ↓
           Recommendation   (scores all signals → BUY/HOLD/SELL)
```

## Interactive features in the UI

- **DCF page**: adjust growth rate, terminal growth, projection years, tax rate — all recompute instantly
- **WACC page**: adjust tax rate with live heatmap
- **Monte Carlo page**: adjust number of sims, horizon, random seed
- **Recommendation page**: download a JSON summary with a single click

## Use modules programmatically

```python
from modules import DataFetcher, DCFAnalyzer, FCFAnalyzer, WACCAnalyzer, CAPMAnalyzer

fetcher = DataFetcher(period="5y")
bundle = fetcher.fetch("AAPL")
market = fetcher.fetch_market()

capm = CAPMAnalyzer(bundle, market["benchmark"], market["risk_free"]).run()
fcf  = FCFAnalyzer(bundle).run()
wacc = WACCAnalyzer(bundle, capm["regression"]).run()
dcf  = DCFAnalyzer(bundle, fcf, wacc, growth_rate=0.10).run()
print(f"Implied price: ${dcf['implied_price']:.2f}")
```
