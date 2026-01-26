"""
Trailing Logic - ICT-Style Trade Management

Handles:
    - Trailing stop loss updates
    - Exit detection (SL hits)
    - State-based management

⚠️ IMPORTANT: This is NOT part of NOX logic
              This is simulation only
"""

from typing import Tuple, Optional
from .trade_simulator import ReplayTrade, TradeState


def update_trailing_sl(trade: ReplayTrade, recent_swing: float) -> bool:
    """
    ICT-style trailing stop logic.
    
    Rules:
        - Only trail after state is TRAILING (2R achieved)
        - Trail to most recent swing in our favor
        - Never move SL backwards (away from profit)
    
    Args:
        trade: ReplayTrade object
        recent_swing: Most recent swing level to trail to
    
    Returns:
        True if SL was updated, False otherwise
    """
    # Only trail when in TRAILING or RUNNER state
    if trade.state not in [TradeState.TRAILING, TradeState.RUNNER]:
        return False
    
    if trade.direction == "bullish":
        # Trail below recent swing low (but only if it's above current SL)
        if recent_swing > trade.sl and recent_swing < trade.entry + trade.mfe:
            trade.sl = recent_swing
            trade.trailing_moves += 1
            return True
    else:
        # Trail above recent swing high (but only if it's below current SL)
        if recent_swing < trade.sl and recent_swing > trade.entry - trade.mfe:
            trade.sl = recent_swing
            trade.trailing_moves += 1
            return True
    
    return False


def check_exit(trade: ReplayTrade, high: float, low: float) -> Tuple[Optional[float], Optional[str]]:
    """
    Check if trade should exit on current candle.
    
    Logic:
        - Bullish: Exit if low <= SL
        - Bearish: Exit if high >= SL
    
    Args:
        trade: ReplayTrade object
        high: Current candle high
        low: Current candle low
    
    Returns:
        (exit_price, exit_reason) or (None, None)
    """
    if trade.state == TradeState.EXITED:
        return None, None
    
    if trade.direction == "bullish":
        if low <= trade.sl:
            # Determine exit reason based on state
            if trade.state == TradeState.OPEN:
                reason = "initial_stop_hit"
            elif trade.state == TradeState.BREAKEVEN:
                reason = "breakeven_stop_hit"
            else:
                reason = "trailing_stop_hit"
            return trade.sl, reason
    else:
        if high >= trade.sl:
            if trade.state == TradeState.OPEN:
                reason = "initial_stop_hit"
            elif trade.state == TradeState.BREAKEVEN:
                reason = "breakeven_stop_hit"
            else:
                reason = "trailing_stop_hit"
            return trade.sl, reason
    
    return None, None


def check_session_target(
    trade: ReplayTrade,
    high: float,
    low: float,
    session_high: float,
    session_low: float
) -> Tuple[Optional[float], Optional[str]]:
    """
    Check if session target reached (RUNNER state only).
    
    Args:
        trade: ReplayTrade object
        high: Current candle high
        low: Current candle low
        session_high: Session high target
        session_low: Session low target
    
    Returns:
        (exit_price, exit_reason) or (None, None)
    """
    if trade.state != TradeState.RUNNER:
        return None, None
    
    if trade.direction == "bullish":
        if high >= session_high:
            return session_high, "session_target_reached"
    else:
        if low <= session_low:
            return session_low, "session_target_reached"
    
    return None, None


def apply_breakeven_logic(trade: ReplayTrade) -> bool:
    """
    Move SL to breakeven when 1R is achieved.
    
    This is automatically called by trade.update_state(),
    but can be called manually if needed.
    
    Args:
        trade: ReplayTrade object
    
    Returns:
        True if BE was applied, False otherwise
    """
    if trade.state != TradeState.OPEN:
        return False
    
    if trade.max_r >= 1.0:
        trade.sl = trade.entry
        trade.state = TradeState.BREAKEVEN
        trade.trailing_moves += 1
        return True
    
    return False
