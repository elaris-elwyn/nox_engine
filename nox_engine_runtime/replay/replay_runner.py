"""
Replay Runner - Walk-Forward Trade Simulation

Core engine that:
    1. Takes a trade decision from NOX
    2. Simulates candle-by-candle progression
    3. Applies trailing logic
    4. Returns completed ReplayTrade

⚠️ NOX NEVER SEES TP/SL - Only post-replay simulation
"""

import pandas as pd
from .trade_simulator import ReplayTrade, TradeState, create_trade_from_decision
from .trailing_logic import update_trailing_sl, check_exit, check_session_target
from .liquidity_helpers import nearest_liquidity, recent_swing, session_range


def run_trade_replay(
    df: pd.DataFrame,
    decision: dict,
    entry_idx: int,
    max_candles: int = 100,
    liquidity_lookback: int = 20,
    swing_lookback: int = 10
) -> ReplayTrade:
    """
    Run full trade replay from entry to exit.
    
    Walk-forward candle-by-candle simulation:
        1. Calculate initial SL from liquidity
        2. Process each candle
        3. Update MFE/MAE, state, trailing
        4. Check exit conditions
        5. Return completed trade
    
    Args:
        df: Full DataFrame with OHLC data
        decision: NOX decision dict with entry, direction, model, etc.
        entry_idx: Index in df where trade starts
        max_candles: Max candles to simulate
        liquidity_lookback: Candles for liquidity search
        swing_lookback: Candles for swing search
    
    Returns:
        Completed ReplayTrade object
    """
    # Extract decision fields
    direction = decision.get("direction", "bullish")
    entry = decision.get("entry_price") or df['close'].iloc[entry_idx]
    
    # Calculate initial SL from liquidity
    sl = nearest_liquidity(df, entry_idx, direction, liquidity_lookback)
    
    # Fallback SL if no liquidity found
    if sl is None:
        if direction == "bullish":
            sl = df['low'].iloc[max(0, entry_idx - 10):entry_idx].min()
        else:
            sl = df['high'].iloc[max(0, entry_idx - 10):entry_idx].max()
    
    # Create trade object (risk is computed property from entry/sl)
    trade = create_trade_from_decision(
        decision=decision,
        entry_price=entry,
        sl=sl
    )
    
    # Walk-forward simulation
    end_idx = min(entry_idx + max_candles, len(df))
    
    for i in range(entry_idx + 1, end_idx):
        candle = df.iloc[i]
        high = candle['high']
        low = candle['low']
        
        # Update metrics (MFE/MAE)
        trade.update_metrics(high, low)
        
        # Track candle count
        trade.candles = i - entry_idx
        
        # Update state (OPEN → BREAKEVEN → TRAILING → RUNNER)
        trade.update_state()
        
        # Trail stop if applicable
        if trade.state in [TradeState.TRAILING, TradeState.RUNNER]:
            swing = recent_swing(df, i, direction, swing_lookback)
            if swing:
                update_trailing_sl(trade, swing)
        
        # Check exit conditions
        exit_price, exit_reason = check_exit(trade, high, low)
        
        if exit_price:
            exit_ts = str(df.index[i]) if hasattr(df.index, '__getitem__') else ""
            trade.close(exit_price, exit_reason or "stop_hit", exit_ts)
            return trade
        
        # Check session target for runners
        if trade.state == TradeState.RUNNER:
            session_high, session_low = session_range(df, i)
            exit_price, exit_reason = check_session_target(
                trade, high, low, session_high, session_low
            )
            if exit_price:
                exit_ts = str(df.index[i]) if hasattr(df.index, '__getitem__') else ""
                trade.close(exit_price, exit_reason or "session_target", exit_ts)
                return trade
    
    # Max candles reached - close at last price
    final_candle = df.iloc[end_idx - 1]
    final_price = final_candle['close']
    trade.candles = end_idx - 1 - entry_idx
    
    exit_ts = str(df.index[end_idx - 1]) if hasattr(df.index, '__getitem__') else ""
    trade.close(final_price, "max_candles_reached", exit_ts)
    
    return trade


def batch_replay(
    df: pd.DataFrame,
    decisions: list,
    max_candles: int = 100
) -> list:
    """
    Run replay for multiple decisions.
    
    Args:
        df: Full DataFrame
        decisions: List of decision dicts with 'entry_idx'
        max_candles: Max candles per trade
    
    Returns:
        List of ReplayTrade objects
    """
    trades = []
    
    for decision in decisions:
        entry_idx = decision.get("entry_idx")
        if entry_idx is None or entry_idx >= len(df):
            continue
        
        trade = run_trade_replay(df, decision, entry_idx, max_candles)
        trades.append(trade)
    
    return trades


def replay_from_nox_log(
    df: pd.DataFrame,
    nox_log: dict,
    max_candles: int = 100
) -> list:
    """
    Run replay from NOX log file.
    
    Args:
        df: Full DataFrame with OHLC data
        nox_log: Loaded nox_log.json content
        max_candles: Max candles per trade
    
    Returns:
        List of ReplayTrade objects
    """
    decisions = nox_log.get("decisions", [])
    
    # Filter only EXECUTE decisions
    execute_decisions = [
        d for d in decisions 
        if d.get("final_decision", "").upper() == "EXECUTE"
    ]
    
    return batch_replay(df, execute_decisions, max_candles)
