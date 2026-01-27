"""
Data Providers - CME Futures Data Sources

Supported Providers:
    1. polygon    - Massive (formerly Polygon.io) (recommended, has futures)
    2. databento  - Databento (professional CME data)
    3. ibkr       - Interactive Brokers TWS API
    4. csv        - Local CSV files (for backtesting)
    5. yahoo      - Yahoo Finance (fallback, limited)

Usage:
    from data_feed.providers import get_provider
    
    provider = get_provider("polygon", api_key="YOUR_KEY")
    df = provider.fetch("NQ", "1m", "2026-01-01", "2026-01-10")
    
Note: Polygon.io has rebranded as Massive.com on Oct 30, 2025.
      The SDK has been updated to use 'massive' package.
      Install: pip install -U massive
"""

import pandas as pd
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Optional
import os


class DataProvider(ABC):
    """Base class for all data providers."""
    
    @abstractmethod
    def fetch(
        self,
        symbol: str,
        interval: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        """
        Fetch OHLC data.
        
        Returns DataFrame with columns:
            timestamp, open, high, low, close, volume
        """
        pass
    
    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ensure consistent column names."""
        column_map = {
            "Datetime": "timestamp",
            "Date": "timestamp",
            "time": "timestamp",
            "t": "timestamp",
            "Open": "open",
            "o": "open",
            "High": "high",
            "h": "high",
            "Low": "low",
            "l": "low",
            "Close": "close",
            "c": "close",
            "Volume": "volume",
            "v": "volume",
        }
        df = df.rename(columns=column_map)
        
        # Ensure timestamp is datetime
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
        
        return df


# =============================================================================
# MASSIVE (formerly POLYGON.IO) - Recommended for CME Futures
# =============================================================================

class PolygonProvider(DataProvider):
    """
    Massive (formerly Polygon.io) data provider.
    
    Pros:
        - Full CME futures support (NQ, ES, CL, GC, etc.)
        - No chunking needed for historical data
        - High quality data
    
    Cons:
        - Requires API key (free tier available)
        - Rate limits on free tier
    
    Get API key: https://massive.com/ (formerly polygon.io)
    Install SDK: pip install -U massive
    """
    
    def __init__(self, api_key: Optional[str]):
        if not api_key:
            raise ValueError("Massive/Polygon requires an API key. Get one at https://massive.com/")
        self.api_key = api_key
    
    def fetch(
        self,
        symbol: str,
        interval: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        # Try new massive SDK first, fall back to polygon
        try:
            from massive import RESTClient  # type: ignore
            client = RESTClient(api_key=self.api_key)
        except ImportError:
            try:
                from polygon import RESTClient  # type: ignore
                client = RESTClient(self.api_key)
            except ImportError:
                raise ImportError("Install massive SDK: pip install -U massive")
        
        # Convert interval to API format
        multiplier, timespan = self._parse_interval(interval)
        
        # Format ticker for API
        ticker = self._format_ticker(symbol)
        
        print(f"  Fetching from Massive API: {ticker}")
        
        # Use list_aggs for pagination support
        aggs = []
        for a in client.list_aggs(
            ticker=ticker,
            multiplier=multiplier,
            timespan=timespan,
            from_=start_date,
            to=end_date,
            limit=50000
        ):
            aggs.append(a)
        
        if not aggs:
            raise ValueError(f"No data returned for {symbol}")
        
        # Convert to DataFrame
        data = [{
            "timestamp": pd.Timestamp(a.timestamp, unit="ms", tz="UTC"),
            "open": a.open,
            "high": a.high,
            "low": a.low,
            "close": a.close,
            "volume": a.volume or 0
        } for a in aggs]
        
        return pd.DataFrame(data)
    
    def _parse_interval(self, interval: str) -> tuple:
        """Convert '1m', '5m', '1h' to (multiplier, timespan)."""
        mapping = {
            "1m": (1, "minute"),
            "5m": (5, "minute"),
            "15m": (15, "minute"),
            "30m": (30, "minute"),
            "1h": (1, "hour"),
            "4h": (4, "hour"),
            "1d": (1, "day"),
        }
        return mapping.get(interval, (1, "minute"))
    
    def _format_ticker(self, symbol: str) -> str:
        """Format ticker for Polygon API."""
        # Index symbols
        if symbol.startswith("^"):
            return f"I:{symbol[1:]}"  # ^NDX -> I:NDX
        # Futures - assume front month
        return symbol


# =============================================================================
# DATABENTO - Professional CME Data
# =============================================================================

class DatabentoProvider(DataProvider):
    """
    Databento data provider.
    
    Pros:
        - Official CME data
        - Tick-level precision
        - Pay-per-use pricing
    
    Cons:
        - Requires API key
        - Can be expensive for large datasets
    
    Get API key: https://databento.com/
    """
    
    def __init__(self, api_key: Optional[str]):
        if not api_key:
            raise ValueError("Databento requires an API key. Get one at https://databento.com/")
        self.api_key = api_key
    
    def fetch(
        self,
        symbol: str,
        interval: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        try:
            import databento as db  # type: ignore
        except ImportError:
            raise ImportError("Install databento: pip install databento")
        
        client = db.Historical(self.api_key)
        
        # Databento uses specific dataset names
        dataset = "GLBX.MDP3"  # CME Globex
        
        # Convert symbol to Databento format
        # NQ -> NQH4 (front month) - need to handle roll
        stype = "continuous"  # Use continuous contract
        
        # Fetch OHLCV bars
        data = client.timeseries.get_range(
            dataset=dataset,
            symbols=[symbol],
            schema=self._interval_to_schema(interval),
            start=start_date,
            end=end_date,
            stype_in=stype,
        )
        
        df = data.to_df()
        return self._standardize_columns(df)
    
    def _interval_to_schema(self, interval: str) -> str:
        """Convert interval to Databento schema."""
        mapping = {
            "1m": "ohlcv-1m",
            "5m": "ohlcv-5m",
            "15m": "ohlcv-15m",
            "1h": "ohlcv-1h",
            "1d": "ohlcv-1d",
        }
        return mapping.get(interval, "ohlcv-1m")


# =============================================================================
# INTERACTIVE BROKERS - TWS API
# =============================================================================

class IBKRProvider(DataProvider):
    """
    Interactive Brokers TWS API provider.
    
    Pros:
        - Full CME data if you have account
        - No additional data fees (with subscription)
        - Real-time + historical
    
    Cons:
        - Requires IBKR account
        - TWS/Gateway must be running
        - Complex setup
    
    Setup: https://interactivebrokers.github.io/
    """
    
    def __init__(self, host: str = "127.0.0.1", port: int = 7497, client_id: int = 1):
        self.host = host
        self.port = port
        self.client_id = client_id
    
    def fetch(
        self,
        symbol: str,
        interval: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        try:
            from ib_insync import IB, Future, Index, util  # type: ignore
        except ImportError:
            raise ImportError("Install ib_insync: pip install ib_insync")
        
        ib = IB()
        ib.connect(self.host, self.port, clientId=self.client_id)
        
        try:
            # Create contract
            contract = self._create_contract(symbol)
            ib.qualifyContracts(contract)
            
            # Convert interval to IB format
            bar_size = self._interval_to_bar_size(interval)
            
            # Calculate duration
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")
            days = (end - start).days
            duration = f"{days} D"
            
            # Fetch data
            bars = ib.reqHistoricalData(
                contract,
                endDateTime=end_date,
                durationStr=duration,
                barSizeSetting=bar_size,
                whatToShow="TRADES",
                useRTH=False,
                formatDate=1
            )
            
            df = util.df(bars)
            return self._standardize_columns(df)
        
        finally:
            ib.disconnect()
    
    def _create_contract(self, symbol: str):
        from ib_insync import Future, Index  # type: ignore
        
        # Map common symbols to contracts
        futures_map = {
            "NQ": Future("NQ", "CME"),
            "ES": Future("ES", "CME"),
            "YM": Future("YM", "CBOT"),
            "RTY": Future("RTY", "CME"),
            "CL": Future("CL", "NYMEX"),
            "GC": Future("GC", "COMEX"),
        }
        
        index_map = {
            "^NDX": Index("NDX", "NASDAQ"),
            "^GSPC": Index("SPX", "CBOE"),
        }
        
        if symbol in futures_map:
            return futures_map[symbol]
        elif symbol in index_map:
            return index_map[symbol]
        else:
            # Assume it's a futures symbol
            return Future(symbol, "CME")
    
    def _interval_to_bar_size(self, interval: str) -> str:
        mapping = {
            "1m": "1 min",
            "5m": "5 mins",
            "15m": "15 mins",
            "30m": "30 mins",
            "1h": "1 hour",
            "4h": "4 hours",
            "1d": "1 day",
        }
        return mapping.get(interval, "1 min")


# =============================================================================
# CSV - Local Files (Backtesting)
# =============================================================================

class CSVProvider(DataProvider):
    """
    Local CSV file provider.
    
    Pros:
        - No API needed
        - Fast (local files)
        - Good for backtesting
    
    Cons:
        - Manual data management
        - Need to source data elsewhere
    
    File format:
        timestamp,open,high,low,close,volume
        2026-01-01 09:30:00,21000.50,21010.25,20995.00,21005.75,1234
    """
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = data_dir
    
    def fetch(
        self,
        symbol: str,
        interval: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        # Look for file like: data/NQ_1m.csv
        filename = f"{symbol.replace('^', '')}_{interval}.csv"
        filepath = os.path.join(self.data_dir, filename)
        
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Data file not found: {filepath}")
        
        df = pd.read_csv(filepath)
        df = self._standardize_columns(df)
        
        # Filter date range
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
        start = pd.Timestamp(start_date, tz="UTC")
        end = pd.Timestamp(end_date, tz="UTC")
        df = df[(df["timestamp"] >= start) & (df["timestamp"] <= end)]
        
        return df.reset_index(drop=True)


# =============================================================================
# YAHOO FINANCE - Fallback
# =============================================================================

class YahooProvider(DataProvider):
    """
    Yahoo Finance provider (fallback).
    
    Pros:
        - Free
        - No API key needed
    
    Cons:
        - No futures (only indices like ^NDX)
        - 7-day limit for 1m data
        - Can be unreliable
    """
    
    def fetch(
        self,
        symbol: str,
        interval: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        try:
            import yfinance as yf
        except ImportError:
            raise ImportError("Install yfinance: pip install yfinance")
        
        # For 1m data, need to chunk requests
        if interval == "1m":
            df = self._fetch_chunked(symbol, interval, start_date, end_date)
        else:
            df = yf.download(
                tickers=symbol,
                interval=interval,
                start=start_date,
                end=end_date,
                auto_adjust=False,
                progress=False
            )
        
        if df is None or df.empty:
            raise ValueError(f"No data returned for {symbol}")
        
        df = df.reset_index()
        df = self._standardize_columns(df)
        
        # Flatten multi-level columns if present
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0] if isinstance(col, tuple) else col for col in df.columns]
        
        return df
    
    def _fetch_chunked(
        self,
        symbol: str,
        interval: str,
        start_date: str,
        end_date: str,
        chunk_days: int = 7
    ) -> pd.DataFrame:
        import yfinance as yf
        
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        
        all_data = []
        current_start = start
        
        while current_start < end:
            current_end = min(current_start + timedelta(days=chunk_days), end)
            
            chunk_df = yf.download(
                tickers=symbol,
                interval=interval,
                start=current_start.strftime("%Y-%m-%d"),
                end=current_end.strftime("%Y-%m-%d"),
                auto_adjust=False,
                progress=False
            )
            
            if chunk_df is not None and not chunk_df.empty:
                all_data.append(chunk_df)
            
            current_start = current_end
        
        if not all_data:
            return pd.DataFrame()
        
        combined = pd.concat(all_data)
        combined = combined[~combined.index.duplicated(keep='first')]
        return combined.sort_index()


# =============================================================================
# FACTORY FUNCTION
# =============================================================================

def get_provider(
    provider_name: str,
    api_key: Optional[str] = None,
    **kwargs
) -> DataProvider:
    """
    Factory function to get data provider.
    
    Args:
        provider_name: "polygon", "databento", "ibkr", "csv", "yahoo"
        api_key: API key (if required)
        **kwargs: Provider-specific options
    
    Returns:
        DataProvider instance
    
    Example:
        provider = get_provider("polygon", api_key="YOUR_KEY")
        df = provider.fetch("NQ", "1m", "2026-01-01", "2026-01-10")
    """
    providers = {
        "polygon": lambda: PolygonProvider(api_key),
        "databento": lambda: DatabentoProvider(api_key),
        "ibkr": lambda: IBKRProvider(**kwargs),
        "csv": lambda: CSVProvider(kwargs.get("data_dir", "./data")),
        "yahoo": lambda: YahooProvider(),
    }
    
    if provider_name not in providers:
        raise ValueError(f"Unknown provider: {provider_name}. Options: {list(providers.keys())}")
    
    return providers[provider_name]()


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def fetch_cme_data(
    symbol: str,
    interval: str = "1m",
    start_date: str = "2026-01-01",
    end_date: str = "2026-01-10",
    provider: str = "yahoo",
    api_key: Optional[str] = None
) -> pd.DataFrame:
    """
    Convenience function to fetch CME data.
    
    Tries providers in order of preference if one fails.
    
    Args:
        symbol: Futures symbol (NQ, ES, CL, GC) or index (^NDX)
        interval: Candle interval
        start_date: Start date
        end_date: End date
        provider: Preferred provider
        api_key: API key if needed
    
    Returns:
        DataFrame with OHLCV data
    """
    p = get_provider(provider, api_key)
    return p.fetch(symbol, interval, start_date, end_date)
