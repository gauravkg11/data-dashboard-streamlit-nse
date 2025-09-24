# Data Dashboard (Streamlit App)

Minimal Streamlit dashboard for Indian stocks (NSE) showing an interactive Close price chart and three KPIs: cumulative return, volatility (annualized), and max drawdown. Optional SMA(20/50) overlay.

## Requirements
- Python 3.11
- Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
streamlit run streamlit_app.py
```

## Features
- NSE-only tickers: `RELIANCE.NS`, `TCS.NS`, `INFY.NS`, `HDFCBANK.NS`, `TATASTEEL.NS`
- Periods: 3m, 6m, 1y (mapped to yfinance periods)
- KPIs: Cumulative return, volatility, max drawdown
- Plotly chart of Close with optional SMA(20/50)
- Caching and robust validation with clear warnings

## Screenshot
A full-page screenshot should be saved to `results/Main application.png` after verifying the app locally.
