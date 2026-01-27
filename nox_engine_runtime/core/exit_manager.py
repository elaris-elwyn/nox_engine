"""
Model-Specific Exit Manager v3.1.2

Clean exit logic for each model type:

🎯 2024_MENTORSHIP (Trend Execution)
    Philosophy: Let winners expand. Never micromanage.
    - BE at +1R
    - No trailing < +2R
    - HTF trailing only (15m / session levels)
    - Optional partial at +3R (25%)

🎯 SILVER_BULLET (Intraday Precision)
    Philosophy: Take money, don't hope.
    - Partial (50%) at +1.5R + move to BE
    - Hard TP at 2.5R
    - No HTF trailing
    - No runners

Usage:
    exit_mgr = ExitManager()
    
    # During trade management
    action = exit_mgr.check_exit(trade, market_data)
    if action.type != ExitAction.NONE:
        execute_action(action)
"""

from typing import Optional, Dict, Any, NamedTuple
from dataclasses import dataclass
from enum import Enum


class ExitActionType(Enum):
    """Types of exit actions"""
    NONE = "none"
    MOVE_TO_BE = "move_to_be"
    TAKE_PARTIAL = "take_partial"
    TRAIL_STOP = "trail_stop"
    CLOSE_TRADE = "close_trade"


@dataclass
class ExitAction:
    """Action to take on a trade"""
    type: ExitActionType
    new_sl: Optional[float] = None
    partial_pct: Optional[float] = None  # 0.0 to 1.0
    reason: str = ""


@dataclass
class TradeState:
    """Current state of a trade for exit logic"""
    model: str
    entry_price: float
    current_price: float
    stop_loss: float
    initial_risk: float  # Entry - Initial SL (absolute)
    direction: str  # "long" or "short"
    current_r: float = 0.0
    max_r: float = 0.0
    be_set: bool = False
    partial_taken: bool = False
    candles_held: int = 0


@dataclass
class MarketData:
    """Market context for exit decisions"""
    htf_swing: Optional[float] = None      # 15m swing level
    session_level: Optional[float] = None  # Session high/low
    atr: float = 0.0


class ExitManager:
    """
    Model-specific exit manager.
    
    Handles exit logic for:
        - 2024_MENTORSHIP: Runner exits (HTF trailing)
        - SILVER_BULLET: Fixed TP exits (no trailing)
    """
    
    # ═══════════════════════════════════════════════════════════════════════════
    # MODEL-SPECIFIC EXIT PROFILES (UPDATED v4.0)
    # ═══════════════════════════════════════════════════════════════════════════
    
    EXIT_PROFILES = {
        "2024_MENTORSHIP": {
            "be_at_r": 1.0,           # Move to BE at 1R
            "partial_allowed": True,  # Allow partials at PDH/PDL
            "use_htf_trailing": True, # HTF trailing only
            "hard_tp": None,          # No hard TP - let it run
            "exit_conditions": [      # Final exit triggers
                "htf_structure_break",
                "session_high_low_taken",
                "ndog_nwog_filled"
            ],
            "max_hold": "session",    # Can hold to session end
        },
        "SILVER_BULLET": {
            "be_at_r": 0.8,           # BE at 0.8R
            "partial_at_r": 1.5,      # Partial at 1.5R
            "partial_pct": 0.50,      # Take 50%
            "hard_tp": 2.5,           # Hard TP at 2.5R
            "use_htf_trailing": False,# No trailing
            "exit_conditions": [      # Exit triggers
                "opposing_displacement",
                "killzone_end"
            ],
            "max_hold": "killzone",   # Max hold to killzone end
        },
    }

    
    # Default fallback
    DEFAULT_PROFILE = {
        "be_at_r": 1.0,
        "trail_start_r": 1.5,
        "partial_at_r": None,
        "partial_pct": 0.0,
        "use_htf_trailing": False,
        "hard_tp": 2.5,
    }
    
    def __init__(self):
        pass
    
    def get_profile(self, model: str) -> dict:
        """Get exit profile for a model."""
        return self.EXIT_PROFILES.get(model, self.DEFAULT_PROFILE)
    
    def compute_r(self, trade: TradeState) -> float:
        """Compute current R-multiple."""
        if trade.initial_risk == 0:
            return 0.0
        
        if trade.direction == "long":
            profit = trade.current_price - trade.entry_price
        else:
            profit = trade.entry_price - trade.current_price
        
        return profit / trade.initial_risk
    
    def check_exit(
        self,
        trade: TradeState,
        market: MarketData
    ) -> ExitAction:
        """
        Check if any exit action should be taken.
        
        Args:
            trade: Current trade state
            market: Market data with HTF levels
        
        Returns:
            ExitAction to execute (or NONE)
        """
        profile = self.get_profile(trade.model)
        current_r = self.compute_r(trade)
        trade.current_r = current_r
        trade.max_r = max(trade.max_r, current_r)
        
        # Route to model-specific handler
        if trade.model == "2024_MENTORSHIP":
            return self._check_mentorship_exit(trade, market, profile)
        elif trade.model == "SILVER_BULLET":
            return self._check_silver_bullet_exit(trade, market, profile)
        else:
            return self._check_default_exit(trade, market, profile)
    
    def _check_mentorship_exit(
        self,
        trade: TradeState,
        market: MarketData,
        profile: dict
    ) -> ExitAction:
        """
        2024_MENTORSHIP exit logic:
            - BE at +1R
            - Partial allowed at PDH/PDL
            - HTF trailing
            - Final exit: HTF structure break / session H/L / NDOG/NWOG
        """
        r = trade.current_r
        
        # BE at 1R
        if r >= profile["be_at_r"] and not trade.be_set:
            return ExitAction(
                type=ExitActionType.MOVE_TO_BE,
                new_sl=trade.entry_price,
                reason=f"MENTORSHIP: BE at {r:.2f}R"
            )
        
        # Partial allowed at PDH/PDL (we'll check this via market data)
        # For now, assume partial at significant levels
        if profile["partial_allowed"] and not trade.partial_taken:
            # This would be checked against PDH/PDL levels
            # For now, return NONE - implement in market context
            pass
        
        # HTF trailing handled by HTFTrailingEngine
        # Exit conditions checked by HTFTrailingEngine
        
        return ExitAction(type=ExitActionType.NONE)
    
    def _check_silver_bullet_exit(
        self,
        trade: TradeState,
        market: MarketData,
        profile: dict
    ) -> ExitAction:
        """
        SILVER_BULLET exit logic:
            - BE at +0.8R
            - Partial at 1.5R
            - Hard TP at 2.5R
            - Exit on opposing displacement or killzone end
        """
        r = trade.current_r
        
        # Hard TP at 2.5R - FIRST CHECK
        if profile["hard_tp"] and r >= profile["hard_tp"]:
            return ExitAction(
                type=ExitActionType.CLOSE_TRADE,
                reason=f"SILVER_BULLET: TARGET HIT at {r:.2f}R"
            )
        
        # Partial at 1.5R + BE
        if (profile["partial_at_r"] and 
            r >= profile["partial_at_r"] and 
            not trade.partial_taken):
            return ExitAction(
                type=ExitActionType.TAKE_PARTIAL,
                partial_pct=profile["partial_pct"],
                new_sl=trade.entry_price,  # Move to BE with partial
                reason=f"SILVER_BULLET: Partial ({profile['partial_pct']*100:.0f}%) + BE at {r:.2f}R"
            )
        
        # BE at 0.8R (if not already done with partial)
        if r >= profile["be_at_r"] and not trade.be_set:
            return ExitAction(
                type=ExitActionType.MOVE_TO_BE,
                new_sl=trade.entry_price,
                reason=f"SILVER_BULLET: BE at {r:.2f}R"
            )
        
        # No trailing for SILVER_BULLET
        return ExitAction(type=ExitActionType.NONE)
    
    def _check_default_exit(
        self,
        trade: TradeState,
        market: MarketData,
        profile: dict
    ) -> ExitAction:
        """Default exit logic for unknown models."""
        r = trade.current_r
        
        # BE at threshold
        if r >= profile["be_at_r"] and not trade.be_set:
            return ExitAction(
                type=ExitActionType.MOVE_TO_BE,
                new_sl=trade.entry_price,
                reason=f"DEFAULT: BE at {r:.2f}R"
            )
        
        # Hard TP if defined
        if profile["hard_tp"] and r >= profile["hard_tp"]:
            return ExitAction(
                type=ExitActionType.CLOSE_TRADE,
                reason=f"DEFAULT: TP at {r:.2f}R"
            )
        
        return ExitAction(type=ExitActionType.NONE)
    
    def _compute_htf_trail(
        self,
        trade: TradeState,
        market: MarketData
    ) -> Optional[float]:
        """
        Compute HTF trailing level.
        Uses the BETTER of HTF swing and session level.
        """
        htf_swing = market.htf_swing
        session_level = market.session_level
        
        # Need at least one level
        if not htf_swing and not session_level:
            return None
        
        # Get valid levels
        levels = []
        if htf_swing:
            levels.append(htf_swing)
        if session_level:
            levels.append(session_level)
        
        if trade.direction == "long":
            # For longs, trail below - use the HIGHER of the two
            return max(levels)
        else:
            # For shorts, trail above - use the LOWER of the two
            return min(levels)
    
    def _is_better_sl(self, trade: TradeState, new_sl: float) -> bool:
        """Check if new SL is better (closer to locking profit)."""
        if trade.direction == "long":
            return new_sl > trade.stop_loss
        else:
            return new_sl < trade.stop_loss


# ═══════════════════════════════════════════════════════════════════════════════
# CONVENIENCE FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

_exit_manager = None

def get_exit_manager() -> ExitManager:
    """Get singleton exit manager."""
    global _exit_manager
    if _exit_manager is None:
        _exit_manager = ExitManager()
    return _exit_manager


def check_model_exit(
    model: str,
    entry: float,
    current: float,
    sl: float,
    initial_risk: float,
    direction: str,
    be_set: bool = False,
    partial_taken: bool = False,
    htf_swing: Optional[float] = None,
    session_level: Optional[float] = None,
) -> ExitAction:
    """
    Quick exit check for a model.
    
    Returns:
        ExitAction with type and details
    """
    mgr = get_exit_manager()
    
    trade = TradeState(
        model=model,
        entry_price=entry,
        current_price=current,
        stop_loss=sl,
        initial_risk=initial_risk,
        direction=direction,
        be_set=be_set,
        partial_taken=partial_taken,
    )
    
    market = MarketData(
        htf_swing=htf_swing,
        session_level=session_level,
    )
    
    return mgr.check_exit(trade, market)
