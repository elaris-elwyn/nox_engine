"""
Liquidity Helpers - Structural Analysis

Provides:
    - Nearest liquidity detection
    - Swing high/low identification
    - Recent swing tracking

Used for:
    - SL placement (below/above liquidity)
    - Trailing stop updates
"""

import pandas as pd
from typing import Optional, Tuple, List


def find_swing_highs(df: pd.DataFrame, lookback: int = 3) -> pd.Series:
    """
    Find swing highs in price data.
    
    A swing high is a candle where the high is higher than 
    `lookback` candles on either side.
    
    Args:
        df: DataFrame with 'high' column
        lookback: Candles to compare on each side
    
    Returns:
        Series of boolean flags for swing highs
    """
    highs = df['high']
    swing_highs = pd.Series(False, index=df.index)
    
    for i in range(lookback, len(df) - lookback):
        is_swing = True
        for j in range(1, lookback + 1):
            if highs.iloc[i] <= highs.iloc[i - j] or highs.iloc[i] <= highs.iloc[i + j]:
                is_swing = False
                break
        swing_highs.iloc[i] = is_swing
    
    return swing_highs


def find_swing_lows(df: pd.DataFrame, lookback: int = 3) -> pd.Series:
    """
    Find swing lows in price data.
    
    A swing low is a candle where the low is lower than 
    `lookback` candles on either side.
    
    Args:
        df: DataFrame with 'low' column
        lookback: Candles to compare on each side
    
    Returns:
        Series of boolean flags for swing lows
    """
    lows = df['low']
    swing_lows = pd.Series(False, index=df.index)
    
    for i in range(lookback, len(df) - lookback):
        is_swing = True
        for j in range(1, lookback + 1):
            if lows.iloc[i] >= lows.iloc[i - j] or lows.iloc[i] >= lows.iloc[i + j]:
                is_swing = False
                break
        swing_lows.iloc[i] = is_swing
    
    return swing_lows


def nearest_liquidity(
    df: pd.DataFrame,
    idx: int,
    direction: str,
    lookback: int = 20
) -> Optional[float]:
    """
    Find nearest liquidity pool for SL placement.
    
    For bullish trades: Find nearest swing low below entry
    For bearish trades: Find nearest swing high above entry
    
    Args:
        df: DataFrame with OHLC data
        idx: Current candle index
        direction: 'bullish' or 'bearish'
        lookback: How far back to search
    
    Returns:
        Liquidity level or None
    """
    start_idx = max(0, idx - lookback)
    window = df.iloc[start_idx:idx]
    
    if len(window) < 3:
        return None
    
    if direction == "bullish":
        # Find swing lows for bullish trade SL
        swing_lows = find_swing_lows(window)
        swing_low_candles = window[swing_lows]
        
        if len(swing_low_candles) > 0:
            # Return most recent swing low
            return swing_low_candles['low'].iloc[-1]
        else:
            # Fallback: use window low
            return window['low'].min()
    else:
        # Find swing highs for bearish trade SL
        swing_highs = find_swing_highs(window)
        swing_high_candles = window[swing_highs]
        
        if len(swing_high_candles) > 0:
            return swing_high_candles['high'].iloc[-1]
        else:
            return window['high'].max()


def recent_swing(
    df: pd.DataFrame,
    idx: int,
    direction: str,
    lookback: int = 10
) -> Optional[float]:
    """
    Find most recent swing for trailing stop.
    
    For bullish trades: Most recent swing low
    For bearish trades: Most recent swing high
    
    Args:
        df: DataFrame with OHLC data
        idx: Current candle index
        direction: 'bullish' or 'bearish'
        lookback: How far back to search
    
    Returns:
        Swing level or None
    """
    start_idx = max(0, idx - lookback)
    window = df.iloc[start_idx:idx + 1]
    
    if len(window) < 3:
        return None
    
    if direction == "bullish":
        swing_lows = find_swing_lows(window, lookback=2)
        swing_candles = window[swing_lows]
        
        if len(swing_candles) > 0:
            return swing_candles['low'].iloc[-1]
    else:
        swing_highs = find_swing_highs(window, lookback=2)
        swing_candles = window[swing_highs]
        
        if len(swing_candles) > 0:
            return swing_candles['high'].iloc[-1]
    
    return None


def find_all_liquidity_pools(
    df: pd.DataFrame,
    lookback: int = 3
) -> Tuple[List[Tuple[int, float]], List[Tuple[int, float]]]:
    """
    Find all liquidity pools (swing highs and lows) in the data.
    
    Args:
        df: DataFrame with OHLC data
        lookback: Swing detection sensitivity
    
    Returns:
        (buy_side_liquidity, sell_side_liquidity) as lists of (idx, price)
    """
    swing_highs = find_swing_highs(df, lookback)
    swing_lows = find_swing_lows(df, lookback)
    
    # Buy-side liquidity = above swing highs (shorts' stops)
    buy_side = [(i, df['high'].iloc[i]) for i in range(len(df)) if swing_highs.iloc[i]]
    
    # Sell-side liquidity = below swing lows (longs' stops)
    sell_side = [(i, df['low'].iloc[i]) for i in range(len(df)) if swing_lows.iloc[i]]
    
    return buy_side, sell_side


def session_range(df: pd.DataFrame, idx: int, session_start_hour: int = 9) -> Tuple[float, float]:
    """
    Get session high and low up to current index.
    
    Args:
        df: DataFrame with OHLC data and datetime index
        idx: Current candle index
        session_start_hour: Hour session starts (default 9 for NY)
    
    Returns:
        (session_high, session_low)
    """
    try:
        current_time = df.index[idx]
        session_start = current_time.replace(hour=session_start_hour, minute=30, second=0)
        
        # Get candles from session start to now
        session_df = df[(df.index >= session_start) & (df.index <= current_time)]
        
        if len(session_df) > 0:
            return session_df['high'].max(), session_df['low'].min()
    except Exception:
        pass
    
    # Fallback: use last 20 candles
    window = df.iloc[max(0, idx - 20):idx + 1]
    return window['high'].max(), window['low'].min()
