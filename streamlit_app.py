import math
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf


APP_TITLE = "NSE Data Dashboard (Streamlit)"
SUBTITLE = "Interactive Close chart with KPIs: cumulative return, volatility, max drawdown"

NSE_TICKERS = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "TATASTEEL.NS",
]

PERIOD_MAP = {
    "3m": "3mo",
    "6m": "6mo",
    "1y": "1y",
}


@st.cache_data(ttl=300)
def fetch_price_data(ticker: str, yf_period: str) -> pd.DataFrame:
    df = yf.download(ticker, period=yf_period, auto_adjust=True, progress=False)
    if df is None or df.empty:
        return pd.DataFrame()

    # Normalize columns in case of unexpected MultiIndex or naming
    if isinstance(df.columns, pd.MultiIndex):
        # Prefer a flat structure and ensure Close exists
        try:
            df = df.swaplevel(axis=1).sort_index(axis=1)
            if ("Close" in df.columns) and (ticker in df["Close"].columns):
                close_series = df["Close"][ticker]
                df = pd.DataFrame({"Close": close_series})
            elif (ticker, "Close") in df.columns:
                df = pd.DataFrame({"Close": df[(ticker, "Close")]})
            else:
                # Fallback: take first level Close if present anywhere
                for col in df.columns:
                    if isinstance(col, tuple) and col[1] == "Close":
                        df = pd.DataFrame({"Close": df[col]})
                        break
        except Exception:
            pass

    # Ensure Close column exists
    if "Close" not in df.columns:
        # Try common variants
        for candidate in ["Adj Close", "Adj_Close", "adjclose", "close"]:
            if candidate in df.columns:
                df = df.rename(columns={candidate: "Close"})
                break

    if "Close" not in df.columns:
        return pd.DataFrame()

    # Clean small gaps
    df = df.sort_index()
    df = df.ffill().bfill()

    # Keep only Close for simplicity
    return df[["Close"]]


def compute_kpis(close: pd.Series) -> tuple[float, float, float]:
    # Daily returns
    daily_returns = close.pct_change().dropna()
    if daily_returns.empty:
        return 0.0, 0.0, 0.0

    cumulative_return = (close.iloc[-1] / close.iloc[0]) - 1.0
    volatility = float(daily_returns.std() * math.sqrt(252)) if len(daily_returns) > 1 else 0.0

    normalized = close / close.iloc[0]
    running_max = normalized.cummax()
    drawdown = (normalized / running_max) - 1.0
    max_drawdown = float(drawdown.min()) if not drawdown.empty else 0.0

    return float(cumulative_return), float(volatility), float(max_drawdown)


def plot_close_chart(close: pd.Series, show_sma: bool) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=close.index,
            y=close.values,
            mode="lines",
            name="Close",
            line=dict(color="#1f77b4", width=2),
        )
    )

    if show_sma:
        sma20 = close.rolling(window=20, min_periods=1).mean()
        sma50 = close.rolling(window=50, min_periods=1).mean()
        fig.add_trace(
            go.Scatter(
                x=sma20.index,
                y=sma20.values,
                mode="lines",
                name="SMA 20",
                line=dict(color="#ff7f0e", width=1.5, dash="dot"),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=sma50.index,
                y=sma50.values,
                mode="lines",
                name="SMA 50",
                line=dict(color="#2ca02c", width=1.5, dash="dash"),
            )
        )

    fig.update_layout(
        margin=dict(l=40, r=20, t=40, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
        template="plotly_white",
        xaxis_title="Date",
        yaxis_title="Price (INR)",
    )
    return fig


def main() -> None:
    st.set_page_config(page_title=APP_TITLE, layout="wide")
    st.title(APP_TITLE)
    st.caption(SUBTITLE)

    with st.sidebar:
        st.header("Controls")
        ticker = st.selectbox("Ticker", options=NSE_TICKERS, index=0)
        period_label = st.selectbox("Period", options=list(PERIOD_MAP.keys()), index=0)
        yf_period = PERIOD_MAP[period_label]
        show_sma = st.checkbox("Show SMA (20/50)", value=False)

    # Data fetch with graceful handling
    try:
        df = fetch_price_data(ticker, yf_period)
    except Exception as exc:
        st.error(f"Data fetch failed: {exc}")
        return

    if df.empty or "Close" not in df.columns:
        st.warning("No data available for the selected configuration.")
        return

    if len(df) < 60:
        st.warning("Insufficient data (need at least 60 rows) for reliable metrics.")
        return

    close = df["Close"].copy()

    # KPIs
    cumret, vol, mdd = compute_kpis(close)
    kpi1, kpi2, kpi3 = st.columns(3)
    kpi1.metric("Cumulative Return", f"{cumret:.2%}")
    kpi2.metric("Volatility (Annualized)", f"{vol:.2%}")
    kpi3.metric("Max Drawdown", f"{mdd:.2%}")

    # Chart
    fig = plot_close_chart(close, show_sma)
    st.plotly_chart(fig, use_container_width=True)

    # Notes
    ist_now = datetime.now(ZoneInfo("Asia/Kolkata"))
    st.caption(
        f"Data source: yfinance · Last updated (IST): {ist_now.strftime('%Y-%m-%d %H:%M:%S')}"
    )


if __name__ == "__main__":
    main()


