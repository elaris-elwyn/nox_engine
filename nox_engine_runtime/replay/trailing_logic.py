"""
Trailing Logic v2 - Prop-Firm Style Trade Management

Fib-based trailing system with configurable thresholds:
    - BE at preset.be_at_r (default 1.0R)
    - Structure trail at preset.trail_start_r (default 1.5R)
    - Aggressive trail at 2.0R
    - Force exit at 2.5R (capture profits)

TrailState vs TradeState:
    - TradeState: High-level lifecycle (OPEN → EXITED)
    - TrailState: Granular trailing mode (INITIAL → AGGRESSIVE)

⚠️ IMPORTANT: This is NOT part of NOX logic
              This is simulation only
"""

from typing import Tuple, Optional
from enum import Enum
from dataclasses import dataclass
from .trade_simulator import ReplayTrade, TradeState


class TrailState(Enum):
    """
    Granular trailing state machine.
    
    Progression:
        INITIAL → BREAKEVEN → STRUCTURE_TRAIL → AGGRESSIVE
        
    Each state has different SL behavior:
        INITIAL: SL stays at initial (max loss = 1R)
        BREAKEVEN: SL at entry (max loss = 0)
        STRUCTURE_TRAIL: SL at last valid swing
        AGGRESSIVE: SL at micro-structure (lock profits)
    """
    INITIAL = 0         # Entry - SL at initial
    BREAKEVEN = 1       # SL moved to entry
    STRUCTURE_TRAIL = 2 # SL trailing swing structure
    AGGRESSIVE = 3      # SL tight on micro-structure


@dataclass
class TrailConfig:
    """
    Trailing configuration from risk preset.
    
    Attributes:
        be_at_r: Move to breakeven at this R (default 1.0)
        trail_at_r: Start structure trailing at this R (default 1.5)
        aggressive_at_r: Switch to aggressive at this R (default 2.0)
        force_exit_r: Force exit to capture profits (default 2.5)
    """
    be_at_r: float = 1.0
    trail_at_r: float = 1.5
    aggressive_at_r: float = 2.0
    force_exit_r: float = 2.5


# Default config (prop-firm standard)
DEFAULT_TRAIL_CONFIG = TrailConfig()


def update_trail_state(trade: ReplayTrade, config: TrailConfig = DEFAULT_TRAIL_CONFIG) -> TrailState:
    """
    Determine current trail state based on max_r achieved.
    
    This is a pure function - doesn't modify trade, just returns state.
    
    Args:
        trade: ReplayTrade object
        config: TrailConfig with thresholds
    
    Returns:
        Current TrailState
    """
    max_r = trade.max_r
    
    if max_r >= config.aggressive_at_r:
        return TrailState.AGGRESSIVE
    elif max_r >= config.trail_at_r:
        return TrailState.STRUCTURE_TRAIL
    elif max_r >= config.be_at_r:
        return TrailState.BREAKEVEN
    else:
        return TrailState.INITIAL


def update_trailing_sl(trade: ReplayTrade, recent_swing: float) -> bool:
    """
    Legacy trailing function - use update_trailing_v2 instead.
    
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


def update_trailing_v2(
    trade: ReplayTrade,
    recent_swing: float,
    micro_swing: float,
    config: TrailConfig = DEFAULT_TRAIL_CONFIG,
) -> Tuple[bool, TrailState]:
    """
    Prop-firm style trailing with TrailState machine.
    
    Behavior by state:
        INITIAL: No trailing (SL stays at initial)
        BREAKEVEN: Move SL to entry
        STRUCTURE_TRAIL: Trail to recent swing (wider)
        AGGRESSIVE: Trail to micro swing (tighter)
    
    Args:
        trade: ReplayTrade object
        recent_swing: Larger swing level for structure trailing
        micro_swing: Smaller swing for aggressive trailing
        config: TrailConfig thresholds
    
    Returns:
        (sl_updated: bool, current_state: TrailState)
    """
    state = update_trail_state(trade, config)
    sl_updated = False
    
    if state == TrailState.INITIAL:
        # No action - SL stays at initial
        pass
    
    elif state == TrailState.BREAKEVEN:
        # Move SL to entry (only if not already there)
        if trade.sl != trade.entry:
            if trade.direction == "bullish":
                if trade.sl < trade.entry:
                    trade.sl = trade.entry
                    trade.trailing_moves += 1
                    sl_updated = True
            else:
                if trade.sl > trade.entry:
                    trade.sl = trade.entry
                    trade.trailing_moves += 1
                    sl_updated = True
    
    elif state == TrailState.STRUCTURE_TRAIL:
        # Trail to recent swing structure
        if trade.direction == "bullish":
            # Trail below swing low (only if above current SL and below current price)
            if recent_swing > trade.sl and recent_swing < trade.entry + trade.mfe:
                trade.sl = recent_swing
                trade.trailing_moves += 1
                sl_updated = True
        else:
            # Trail above swing high (only if below current SL and above current price)
            if recent_swing < trade.sl and recent_swing > trade.entry - trade.mfe:
                trade.sl = recent_swing
                trade.trailing_moves += 1
                sl_updated = True
    
    elif state == TrailState.AGGRESSIVE:
        # Trail to micro-structure (tighter)
        if trade.direction == "bullish":
            # Use micro swing for tighter trail
            trail_level = max(micro_swing, recent_swing)  # Take the higher (tighter) one
            if trail_level > trade.sl and trail_level < trade.entry + trade.mfe:
                trade.sl = trail_level
                trade.trailing_moves += 1
                sl_updated = True
        else:
            # Use micro swing for tighter trail
            trail_level = min(micro_swing, recent_swing)  # Take the lower (tighter) one
            if trail_level < trade.sl and trail_level > trade.entry - trade.mfe:
                trade.sl = trail_level
                trade.trailing_moves += 1
                sl_updated = True
    
    return sl_updated, state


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


def check_exit_v2(
    trade: ReplayTrade,
    high: float,
    low: float,
    trail_state: TrailState,
    config: TrailConfig = DEFAULT_TRAIL_CONFIG,
) -> Tuple[Optional[float], Optional[str]]:
    """
    Check exit with TrailState awareness and force exit logic.
    
    Additional Logic:
        - Force exit at config.force_exit_r to capture profits
        - Exit reason includes TrailState context
    
    Args:
        trade: ReplayTrade object
        high: Current candle high
        low: Current candle low
        trail_state: Current TrailState
        config: TrailConfig thresholds
    
    Returns:
        (exit_price, exit_reason) or (None, None)
    """
    if trade.state == TradeState.EXITED:
        return None, None
    
    # Check for forced profit capture at force_exit_r
    if trade.max_r >= config.force_exit_r:
        if trade.direction == "bullish":
            exit_price = trade.entry + (config.force_exit_r * trade.risk)
            return exit_price, "force_exit_profit_capture"
        else:
            exit_price = trade.entry - (config.force_exit_r * trade.risk)
            return exit_price, "force_exit_profit_capture"
    
    # Standard SL check with state context
    if trade.direction == "bullish":
        if low <= trade.sl:
            reason = _get_exit_reason(trail_state)
            return trade.sl, reason
    else:
        if high >= trade.sl:
            reason = _get_exit_reason(trail_state)
            return trade.sl, reason
    
    return None, None


def _get_exit_reason(trail_state: TrailState) -> str:
    """Map TrailState to exit reason string."""
    reason_map = {
        TrailState.INITIAL: "initial_stop_hit",
        TrailState.BREAKEVEN: "breakeven_stop_hit",
        TrailState.STRUCTURE_TRAIL: "structure_trail_stop_hit",
        TrailState.AGGRESSIVE: "aggressive_trail_stop_hit",
    }
    return reason_map.get(trail_state, "stop_hit")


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
    Legacy function - use update_trailing_v2 instead.
    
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


# =============================================================================
# COMPREHENSIVE TRAILING MANAGER
# =============================================================================

class TrailingManager:
    """
    Manages complete trailing lifecycle for a trade.
    
    Usage:
        manager = TrailingManager(config)
        
        for candle in candles:
            trade.update_metrics(candle.high, candle.low)
            recent_swing = get_recent_swing(...)
            micro_swing = get_micro_swing(...)
            
            exit_price, exit_reason = manager.process(
                trade, candle.high, candle.low, recent_swing, micro_swing
            )
            
            if exit_price:
                trade.close(exit_price, exit_reason)
                break
    """
    
    def __init__(self, config: TrailConfig = DEFAULT_TRAIL_CONFIG):
        self.config = config
        self.current_state = TrailState.INITIAL
    
    def process(
        self,
        trade: ReplayTrade,
        high: float,
        low: float,
        recent_swing: float,
        micro_swing: float,
    ) -> Tuple[Optional[float], Optional[str], TrailState]:
        """
        Process one candle of trailing logic.
        
        Args:
            trade: ReplayTrade object
            high: Current candle high
            low: Current candle low
            recent_swing: Swing level for structure trailing
            micro_swing: Swing level for aggressive trailing
        
        Returns:
            (exit_price, exit_reason, current_trail_state)
        """
        # Update trailing SL
        sl_updated, self.current_state = update_trailing_v2(
            trade, recent_swing, micro_swing, self.config
        )
        
        # Check for exit
        exit_price, exit_reason = check_exit_v2(
            trade, high, low, self.current_state, self.config
        )
        
        return exit_price, exit_reason, self.current_state
    
    def get_state(self) -> TrailState:
        """Get current trail state."""
        return self.current_state
    
    def get_state_info(self, trade: ReplayTrade) -> dict:
        """Get detailed state information."""
        return {
            "trail_state": self.current_state.name,
            "max_r": round(trade.max_r, 2),
            "current_sl": round(trade.sl, 4),
            "entry": round(trade.entry, 4),
            "thresholds": {
                "be_at_r": self.config.be_at_r,
                "trail_at_r": self.config.trail_at_r,
                "aggressive_at_r": self.config.aggressive_at_r,
                "force_exit_r": self.config.force_exit_r,
            }
        }


def create_trail_config_from_preset(risk_preset) -> TrailConfig:
    """
    Create TrailConfig from a RiskPreset.
    
    Args:
        risk_preset: RiskPreset from core.risk_presets
    
    Returns:
        TrailConfig with matching thresholds
    """
    return TrailConfig(
        be_at_r=risk_preset.be_at_r,
        trail_at_r=risk_preset.trail_start_r,
        aggressive_at_r=risk_preset.trail_start_r + 0.5,  # +0.5R for aggressive
        force_exit_r=risk_preset.trail_start_r + 1.0,     # +1.0R for force exit
    )
