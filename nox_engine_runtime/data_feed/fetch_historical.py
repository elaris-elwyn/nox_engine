import yfinance as yf
import pandas as pd


def fetch_historical_data(
    symbol: str,
    interval: str = "15m",
    start_date: str = "2026-01-01",
    end_date: str = "2026-01-25"
):
    """
    Fetch historical OHLC data for replay (NO look-ahead)
    
    Args:
        symbol: Ticker symbol (^NDX, ^GSPC, BTC-USD, etc.)
        interval: Candle interval (1m, 5m, 15m, 30m, 1h, 1d)
        start_date: Start date "YYYY-MM-DD"
        end_date: End date "YYYY-MM-DD"
    """
    
    df = yf.download(
        tickers=symbol,
        interval=interval,
        start=start_date,
        end=end_date,
        auto_adjust=False,
        progress=False
    )

    if df is None or df.empty:
        raise ValueError(f"No data returned for symbol: {symbol}")

    df = df.reset_index()
    
    # Handle column name variations
    column_map = {
        "Datetime": "timestamp",
        "Date": "timestamp",
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume"
    }
    
    df = df.rename(columns=column_map)
    
    # Ensure timestamp is proper datetime
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

    # Flatten multi-level columns if present
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [col[0] if isinstance(col, tuple) else col for col in df.columns]

    return df
