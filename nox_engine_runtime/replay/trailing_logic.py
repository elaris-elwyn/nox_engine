"""
Trailing Logic v3 - ICT Structural Lock Trailing + Prop-Firm Style Trade Management

NEW in v3.1.5: Structural Lock Trailing (ICT-Native)
    - +1R: Break-even at entry
    - +2R: Displacement candle low/high lock
    - +3R: Most recent HL/LH structure lock  
    - +5R: 50% of expansion FVG (Consequent Encroachment)

Legacy Fib-based trailing (still available):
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

from typing import Tuple, Optional, Dict, Any
from enum import Enum
from dataclasses import dataclass
from .trade_simulator import ReplayTrade, TradeState


# =============================================================================
# STRUCTURAL LOCK TRAILING (NEW - ICT-NATIVE)
# =============================================================================

class StructuralLockPhase(Enum):
    """
    ICT Structural Lock Trailing Phases
    
    Trail using structure that CAUSED expansion, not price noise.
    This turns PF 2.15 into capital-preserving PF 2.15.
    """
    INITIAL = 0         # Entry - SL at liquidity sweep extreme
    BREAKEVEN = 1       # +1R - SL at entry
    DISPLACEMENT = 2    # +2R - SL at displacement candle low/high
    STRUCTURE = 3       # +3R - SL at most recent HL/LH
    FVG_LOCK = 4        # +5R - SL at 50% of expansion FVG (CE)


@dataclass
class StructuralLockConfig:
    """
    Configuration for Structural Lock Trailing
    
    Attributes:
        be_at_r: Move to breakeven at this R (default 1.0)
        displacement_at_r: Lock to displacement candle (default 2.0)
        structure_at_r: Lock to HL/LH structure (default 3.0)
        fvg_at_r: Lock to FVG CE (default 5.0)
    """
    be_at_r: float = 1.0
    displacement_at_r: float = 2.0
    structure_at_r: float = 3.0
    fvg_at_r: float = 5.0


DEFAULT_STRUCTURAL_LOCK_CONFIG = StructuralLockConfig()


@dataclass
class MarketState:
    """
    Market state required for structural lock trailing.
    
    Attributes:
        last_displacement: Dict with 'high'/'low' of displacement candle
        last_structure: Dict with 'hl' (higher low) or 'lh' (lower high)
        active_fvg: Dict with 'ce' (consequent encroachment - 50% level)
    """
    last_displacement: Optional[Dict[str, float]] = None
    last_structure: Optional[Dict[str, float]] = None
    active_fvg: Optional[Dict[str, float]] = None


def get_structural_lock_phase(trade: ReplayTrade, config: StructuralLockConfig = DEFAULT_STRUCTURAL_LOCK_CONFIG) -> StructuralLockPhase:
    """
    Determine current structural lock phase based on max_r achieved.
    
    Args:
        trade: ReplayTrade object
        config: StructuralLockConfig with thresholds
    
    Returns:
        Current StructuralLockPhase
    """
    max_r = trade.max_r
    
    if max_r >= config.fvg_at_r:
        return StructuralLockPhase.FVG_LOCK
    elif max_r >= config.structure_at_r:
        return StructuralLockPhase.STRUCTURE
    elif max_r >= config.displacement_at_r:
        return StructuralLockPhase.DISPLACEMENT
    elif max_r >= config.be_at_r:
        return StructuralLockPhase.BREAKEVEN
    else:
        return StructuralLockPhase.INITIAL


def update_structural_lock_trailing(
    trade: ReplayTrade,
    market_state: MarketState,
    config: StructuralLockConfig = DEFAULT_STRUCTURAL_LOCK_CONFIG,
) -> Tuple[bool, StructuralLockPhase]:
    """
    ICT Structural Lock Trailing - Trail using structure that CAUSED expansion.
    
    Phase progression:
        INITIAL   → SL at initial (max loss = 1R)
        BREAKEVEN → SL at entry (max loss = 0)
        DISPLACEMENT → SL at displacement candle extreme
        STRUCTURE → SL at most recent HL/LH
        FVG_LOCK  → SL at FVG Consequent Encroachment (50%)
    
    Why this matters:
        - Stops don't sit where liquidity hunts
        - Winners breathe
        - DD collapses without killing expectancy
        - Fat tails stay intact
    
    Args:
        trade: ReplayTrade object
        market_state: MarketState with displacement, structure, and FVG data
        config: StructuralLockConfig thresholds
    
    Returns:
        (sl_updated: bool, current_phase: StructuralLockPhase)
    """
    phase = get_structural_lock_phase(trade, config)
    sl_updated = False
    direction = trade.direction
    
    # 1️⃣ INITIAL - No action, SL stays at initial
    if phase == StructuralLockPhase.INITIAL:
        pass
    
    # 2️⃣ BREAKEVEN - Move SL to entry
    elif phase == StructuralLockPhase.BREAKEVEN:
        if not hasattr(trade, 'be_applied') or not trade.be_applied:
            trade.sl = trade.entry
            trade.be_applied = True
            trade.trailing_moves += 1
            sl_updated = True
    
    # 3️⃣ DISPLACEMENT LOCK - SL at displacement candle extreme
    elif phase == StructuralLockPhase.DISPLACEMENT:
        disp = market_state.last_displacement
        if disp:
            if direction == "bullish":
                # Trail to displacement candle low
                new_sl = disp.get("low", trade.sl)
                if new_sl > trade.sl:  # Only move SL up (tighter)
                    trade.sl = new_sl
                    trade.trailing_moves += 1
                    sl_updated = True
            else:
                # Trail to displacement candle high
                new_sl = disp.get("high", trade.sl)
                if new_sl < trade.sl:  # Only move SL down (tighter)
                    trade.sl = new_sl
                    trade.trailing_moves += 1
                    sl_updated = True
    
    # 4️⃣ STRUCTURE LOCK - SL at most recent HL/LH
    elif phase == StructuralLockPhase.STRUCTURE:
        structure = market_state.last_structure
        if structure:
            if direction == "bullish":
                # Trail to higher low
                new_sl = structure.get("hl", trade.sl)
                if new_sl > trade.sl:
                    trade.sl = new_sl
                    trade.trailing_moves += 1
                    sl_updated = True
            else:
                # Trail to lower high
                new_sl = structure.get("lh", trade.sl)
                if new_sl < trade.sl:
                    trade.sl = new_sl
                    trade.trailing_moves += 1
                    sl_updated = True
    
    # 5️⃣ FVG LOCK - SL at 50% of expansion FVG (Consequent Encroachment)
    elif phase == StructuralLockPhase.FVG_LOCK:
        fvg = market_state.active_fvg
        if fvg:
            new_sl = fvg.get("ce", trade.sl)  # CE = Consequent Encroachment (50%)
            if direction == "bullish":
                if new_sl > trade.sl:
                    trade.sl = new_sl
                    trade.trailing_moves += 1
                    sl_updated = True
            else:
                if new_sl < trade.sl:
                    trade.sl = new_sl
                    trade.trailing_moves += 1
                    sl_updated = True
    
    return sl_updated, phase


class StructuralLockManager:
    """
    Manages complete ICT Structural Lock trailing lifecycle.
    
    Usage:
        manager = StructuralLockManager(config)
        
        for candle in candles:
            trade.update_metrics(candle.high, candle.low)
            
            # Get market state (from your structure/FVG engines)
            market_state = MarketState(
                last_displacement={"low": 19500, "high": 19550},
                last_structure={"hl": 19520},
                active_fvg={"ce": 19540}
            )
            
            exit_price, exit_reason, phase = manager.process(
                trade, candle.high, candle.low, market_state
            )
            
            if exit_price:
                trade.close(exit_price, exit_reason)
                break
    """
    
    def __init__(self, config: StructuralLockConfig = DEFAULT_STRUCTURAL_LOCK_CONFIG):
        self.config = config
        self.current_phase = StructuralLockPhase.INITIAL
    
    def process(
        self,
        trade: ReplayTrade,
        high: float,
        low: float,
        market_state: MarketState,
    ) -> Tuple[Optional[float], Optional[str], StructuralLockPhase]:
        """
        Process one candle of structural lock trailing.
        
        Args:
            trade: ReplayTrade object
            high: Current candle high
            low: Current candle low
            market_state: MarketState with displacement, structure, FVG data
        
        Returns:
            (exit_price, exit_reason, current_phase)
        """
        # Update trailing SL based on structural lock logic
        sl_updated, self.current_phase = update_structural_lock_trailing(
            trade, market_state, self.config
        )
        
        # Check for exit
        exit_price, exit_reason = self._check_exit(trade, high, low)
        
        return exit_price, exit_reason, self.current_phase
    
    def _check_exit(
        self,
        trade: ReplayTrade,
        high: float,
        low: float
    ) -> Tuple[Optional[float], Optional[str]]:
        """Check if trade should exit on current candle."""
        if trade.state == TradeState.EXITED:
            return None, None
        
        if trade.direction == "bullish":
            if low <= trade.sl:
                reason = self._get_exit_reason()
                return trade.sl, reason
        else:
            if high >= trade.sl:
                reason = self._get_exit_reason()
                return trade.sl, reason
        
        return None, None
    
    def _get_exit_reason(self) -> str:
        """Map StructuralLockPhase to exit reason."""
        reason_map = {
            StructuralLockPhase.INITIAL: "initial_stop_hit",
            StructuralLockPhase.BREAKEVEN: "breakeven_stop_hit",
            StructuralLockPhase.DISPLACEMENT: "displacement_lock_hit",
            StructuralLockPhase.STRUCTURE: "structure_lock_hit",
            StructuralLockPhase.FVG_LOCK: "fvg_ce_lock_hit",
        }
        return reason_map.get(self.current_phase, "stop_hit")
    
    def get_phase(self) -> StructuralLockPhase:
        """Get current structural lock phase."""
        return self.current_phase
    
    def get_phase_info(self, trade: ReplayTrade) -> dict:
        """Get detailed phase information."""
        return {
            "phase": self.current_phase.name,
            "phase_description": {
                "INITIAL": "SL at initial (max -1R)",
                "BREAKEVEN": "SL at entry (max 0)",
                "DISPLACEMENT": "SL at displacement candle",
                "STRUCTURE": "SL at HL/LH structure",
                "FVG_LOCK": "SL at FVG CE (50%)",
            }.get(self.current_phase.name, "Unknown"),
            "max_r": round(trade.max_r, 2),
            "current_sl": round(trade.sl, 4),
            "entry": round(trade.entry, 4),
            "thresholds": {
                "be_at_r": self.config.be_at_r,
                "displacement_at_r": self.config.displacement_at_r,
                "structure_at_r": self.config.structure_at_r,
                "fvg_at_r": self.config.fvg_at_r,
            }
        }


# =============================================================================
# LEGACY TRAILING (PROP-FIRM STYLE)
# =============================================================================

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
