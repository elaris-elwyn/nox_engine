"""
Historical Data Fetcher - Multi-Provider Support

Supports:
    - polygon    : Polygon.io (recommended for CME futures)
    - databento  : Professional CME data
    - ibkr       : Interactive Brokers TWS API
    - csv        : Local CSV files
    - yahoo      : Yahoo Finance (fallback, limited)

Set provider via environment variable or parameter:
    export NOX_DATA_PROVIDER=polygon
    export NOX_API_KEY=your_api_key
"""

import os
import pandas as pd
from typing import Optional
from .providers import get_provider, YahooProvider


def fetch_historical_data(
    symbol: str,
    interval: str = "15m",
    start_date: str = "2026-01-01",
    end_date: str = "2026-01-25",
    provider: Optional[str] = None,
    api_key: Optional[str] = None
) -> pd.DataFrame:
    """
    Fetch historical OHLC data for replay.
    
    Args:
        symbol: Ticker symbol
            - Futures: NQ, ES, CL, GC, YM, RTY
            - Indices: ^NDX, ^GSPC (Yahoo only)
        interval: Candle interval (1m, 5m, 15m, 30m, 1h, 1d)
        start_date: Start date "YYYY-MM-DD"
        end_date: End date "YYYY-MM-DD"
        provider: Data provider (polygon, databento, ibkr, csv, yahoo)
        api_key: API key (or set NOX_API_KEY env var)
    
    Returns:
        DataFrame with columns: timestamp, open, high, low, close, volume
    
    Environment Variables:
        NOX_DATA_PROVIDER: Default provider (default: yahoo)
        NOX_API_KEY: API key for provider
        NOX_DATA_DIR: Directory for CSV files (default: ./data)
    """
    # Get provider from env or parameter
    provider = provider or os.getenv("NOX_DATA_PROVIDER", "yahoo")
    api_key = api_key or os.getenv("NOX_API_KEY")
    data_dir = os.getenv("NOX_DATA_DIR", "./data")
    
    print(f"Fetching historical data...")
    print(f"  Provider: {provider.upper()}")
    print(f"  Symbol: {symbol}")
    print(f"  Interval: {interval}")
    print(f"  Range: {start_date} to {end_date}")
    
    # Get provider instance
    try:
        if provider == "csv":
            p = get_provider(provider, data_dir=data_dir)
        elif provider in ["polygon", "databento"]:
            if not api_key:
                print(f"  ⚠️  No API key for {provider}, falling back to Yahoo")
                p = get_provider("yahoo")
            else:
                p = get_provider(provider, api_key=api_key)
        else:
            p = get_provider(provider, api_key=api_key)
        
        df = p.fetch(symbol, interval, start_date, end_date)
        
    except Exception as e:
        print(f"  ⚠️  {provider} failed: {e}")
        print(f"  ⚠️  Falling back to Yahoo Finance...")
        p = YahooProvider()
        df = p.fetch(symbol, interval, start_date, end_date)
    
    if df is None or df.empty:
        raise ValueError(f"No data returned for symbol: {symbol}")
    
    print(f"  ✓ Loaded {len(df)} candles")
    
    return df
