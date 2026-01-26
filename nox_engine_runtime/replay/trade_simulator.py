"""
Trade Simulator - Post-Entry Trade Object

This is the core trade record for replay simulation.
Tracks all metrics needed for performance analysis.

⚠️ IMPORTANT: This is NOT part of NOX logic
              This is simulation only
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from enum import Enum


class TradeState(Enum):
    """Trade lifecycle states (ICT-style management)"""
    OPEN = 0        # Just entered
    BREAKEVEN = 1   # SL moved to entry (at 1R)
    TRAILING = 2    # Active trailing (at 2R)
    RUNNER = 3      # Session targets unlocked (at 3R)
    EXITED = 4      # Trade closed


@dataclass
class ReplayTrade:
    """
    Post-entry trade simulation object.
    
    Tracks everything needed for performance analysis:
    - Entry/Exit prices
    - Stop loss (initial + trailing)
    - MFE/MAE excursions
    - R-multiples
    - State machine progression
    
    Usage:
        trade = ReplayTrade(decision, entry_price, sl, "bullish")
        trade.update_metrics(high, low)
        # ... walk forward
        trade.close(exit_price, "trailing_stop")
    """
    
    # Entry Info
    timestamp: str
    model: str
    direction: str
    entry: float
    
    # Stop Loss
    sl: float
    initial_sl: float = field(init=False)
    
    # Exit Info
    exit: Optional[float] = None
    exit_reason: Optional[str] = None
    exit_ts: Optional[str] = None
    
    # Excursions
    mfe: float = 0.0  # Max Favorable Excursion (points)
    mae: float = 0.0  # Max Adverse Excursion (points)
    
    # R-Multiples
    max_r: float = 0.0
    actual_r: float = 0.0
    
    # Timing
    candles: int = 0
    
    # State Machine
    state: TradeState = TradeState.OPEN
    trailing_moves: int = 0
    
    def __post_init__(self):
        """Store initial SL for risk calculation"""
        self.initial_sl = self.sl
    
    @property
    def risk(self) -> float:
        """Initial risk in points"""
        return abs(self.entry - self.initial_sl)
    
    @property
    def outcome(self) -> str:
        """WIN / LOSS / OPEN"""
        if self.exit is None:
            return "OPEN"
        
        if self.direction == "bullish":
            return "WIN" if self.exit > self.entry else "LOSS"
        else:
            return "WIN" if self.exit < self.entry else "LOSS"
    
    @property
    def pnl_points(self) -> float:
        """P/L in points"""
        if self.exit is None:
            return 0.0
        
        if self.direction == "bullish":
            return self.exit - self.entry
        else:
            return self.entry - self.exit
    
    def update_metrics(self, high: float, low: float):
        """
        Update MFE/MAE/MaxR based on current candle.
        Call this for every candle after entry.
        """
        if self.direction == "bullish":
            # Favorable = price going up
            favorable = high - self.entry
            adverse = self.entry - low
            self.mfe = max(self.mfe, favorable)
            self.mae = max(self.mae, adverse)  # MAE stored as positive
        else:
            # Favorable = price going down
            favorable = self.entry - low
            adverse = high - self.entry
            self.mfe = max(self.mfe, favorable)
            self.mae = max(self.mae, adverse)
        
        # Update max R
        if self.risk > 0:
            self.max_r = self.mfe / self.risk
    
    def update_state(self):
        """
        Update trade state based on current max_r.
        
        State Machine:
            OPEN → BREAKEVEN (at 1R)
            BREAKEVEN → TRAILING (at 2R)
            TRAILING → RUNNER (at 3R)
        """
        if self.state == TradeState.EXITED:
            return
        
        if self.state == TradeState.OPEN and self.max_r >= 1.0:
            self.state = TradeState.BREAKEVEN
            self.sl = self.entry  # Move SL to breakeven
            self.trailing_moves += 1
        
        elif self.state == TradeState.BREAKEVEN and self.max_r >= 2.0:
            self.state = TradeState.TRAILING
        
        elif self.state == TradeState.TRAILING and self.max_r >= 3.0:
            self.state = TradeState.RUNNER
    
    def close(self, exit_price: float, reason: str, exit_ts: str = ""):
        """Close the trade"""
        self.exit = exit_price
        self.exit_reason = reason
        self.exit_ts = exit_ts
        self.state = TradeState.EXITED
        
        # Calculate actual R
        if self.risk > 0:
            self.actual_r = self.pnl_points / self.risk
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Excel export"""
        return {
            "Timestamp": self.timestamp,
            "Model": self.model,
            "Direction": self.direction,
            "Outcome": self.outcome,
            "Entry": round(self.entry, 4),
            "Initial SL": round(self.initial_sl, 4),
            "Final SL": round(self.sl, 4),
            "Exit": round(self.exit, 4) if self.exit else None,
            "Risk (pts)": round(self.risk, 4),
            "P/L (pts)": round(self.pnl_points, 4),
            "Max R": round(self.max_r, 2),
            "Actual R": round(self.actual_r, 2),
            "MFE (pts)": round(self.mfe, 4),
            "MAE (pts)": round(self.mae, 4),
            "Candles": self.candles,
            "State": self.state.name,
            "Trail Moves": self.trailing_moves,
            "Exit Reason": self.exit_reason
        }
    
    def __repr__(self):
        return (
            f"ReplayTrade({self.model} {self.direction} | "
            f"{self.outcome} | R={self.actual_r:.2f})"
        )


def create_trade_from_decision(decision: Dict[str, Any], entry_price: float, sl: float) -> ReplayTrade:
    """
    Factory function to create ReplayTrade from NOX decision snapshot.
    
    Args:
        decision: Decision dict from nox_log.json
        entry_price: Entry price
        sl: Initial stop loss
    
    Returns:
        ReplayTrade instance
    """
    return ReplayTrade(
        timestamp=decision.get("timestamp", ""),
        model=decision.get("model", {}).get("model_selected", "unknown"),
        direction=decision.get("structure", {}).get("bias", "bullish"),
        entry=entry_price,
        sl=sl
    )
