"""
Trailing Logic v3 - Market Structure + Liquidity Aware

🎯 Trailing Philosophy (Prop-Firm Grade):
    - Initial SL = nearest opposing liquidity (not arbitrary ticks)
    - BE rule = only after REAL displacement, not +1R automatically
    - Trail target hierarchy:
        1. Internal swing → External swing
        2. Session High/Low
        3. PD Arrays (NDOG / NWOG / FVG)

This avoids premature exits and keeps runners.
Minimum 1:2, Frequent 3R–10R, Rare full stop-outs after BE.

⚠️ IMPORTANT: This is NOT part of NOX logic
              This is simulation only

═══════════════════════════════════════════════════════════════════════════════
v3.1 - MODEL-SPECIFIC TRAILING (HTF-Aware)
═══════════════════════════════════════════════════════════════════════════════

Each model has different trailing behavior based on its nature:

🔵 2024_MENTORSHIP (HTF Runner):
    - BE at 2R (give room to breathe)
    - Trail to 15m swings at 3R
    - Trail to PD arrays at 5R
    - Exit only at HTF liquidity/FVG/session end
    
🟢 SILVER_BULLET (Session Capture):
    - BE at 1.5R
    - Trail to 5m swings at 2R
    - Hard exit at session high/low or opposing FVG
    
🟠 UNICORN (Reversal Pop):
    - BE at 1.2R (quick protection)
    - Aggressive trail at 2R (last candle low/high)
    - Exit quickly on stall
    
🔴 VENOM (Snap Trade):
    - BE at 1R (immediate protection)
    - Tight trail at 1.5R
    - If not expanding → exit immediately
    - VENOM is NOT a holder!
"""

from typing import Tuple, Optional, Dict, Any, List
from enum import Enum
from dataclasses import dataclass, field


# ═══════════════════════════════════════════════════════════════════════════════
# MODEL-SPECIFIC TRAILING CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════════

MODEL_TRAILING_CONFIG = {
    "2024_MENTORSHIP": {
        "name": "HTF Runner",
        "be_threshold_r": 2.0,       # BE at 2R (not 1R - give room)
        "trail_start_r": 3.0,        # Start trailing at 3R
        "pd_trail_r": 5.0,           # Trail to PD arrays at 5R
        "trail_style": "htf_aware",  # Trail to 15m swings, then PD arrays
        "exit_triggers": ["htf_liquidity", "htf_fvg", "session_end"],
        "max_hold_candles": 200,     # Can hold for hours
        "stall_tolerance": 20,       # 20 candles without progress = hold
    },
    "SILVER_BULLET": {
        "name": "Session Capture",
        "be_threshold_r": 1.5,       # BE at 1.5R
        "trail_start_r": 2.0,        # Trail at 2R
        "pd_trail_r": 3.0,           # PD trail at 3R
        "trail_style": "session",    # Trail to 5m swings
        "exit_triggers": ["session_high_low", "opposing_fvg"],
        "max_hold_candles": 60,      # 1 hour max
        "stall_tolerance": 10,       # 10 candles stall = monitor
    },
    "UNICORN": {
        "name": "Reversal Pop",
        "be_threshold_r": 1.2,       # Quick BE at 1.2R
        "trail_start_r": 2.0,        # Aggressive trail at 2R
        "pd_trail_r": 3.0,           # PD trail at 3R
        "trail_style": "aggressive", # Trail to last candle low/high
        "exit_triggers": ["stall", "momentum_fade"],
        "max_hold_candles": 80,      # Limited hold
        "stall_tolerance": 5,        # 5 candles stall = concern
    },
    "VENOM": {
        "name": "Snap Trade",
        "be_threshold_r": 1.0,       # Immediate BE at 1R
        "trail_start_r": 1.5,        # Tight trail at 1.5R
        "pd_trail_r": 2.0,           # PD trail at 2R (rare)
        "trail_style": "snap",       # Ultra tight trailing
        "exit_triggers": ["expansion_fail", "range_reclaim"],
        "max_hold_candles": 30,      # 30 candles max - SNAP!
        "stall_tolerance": 3,        # 3 candles stall = EXIT
    },
}

# Default config for unknown models
DEFAULT_TRAILING_CONFIG = {
    "name": "Standard",
    "be_threshold_r": 1.5,
    "trail_start_r": 2.0,
    "pd_trail_r": 3.0,
    "trail_style": "standard",
    "exit_triggers": ["session_end"],
    "max_hold_candles": 100,
    "stall_tolerance": 10,
}


def get_model_trailing_config(model: str) -> Dict[str, Any]:
    """Get trailing configuration for a specific model."""
    return MODEL_TRAILING_CONFIG.get(model, DEFAULT_TRAILING_CONFIG)


class TrailPhase(Enum):
    """
    Trailing phase - NOT based on R, based on market behavior.
    
    INITIAL → BREAKEVEN → STRUCTURE_TRAIL → SESSION_TRAIL → PD_HOLD
    """
    INITIAL = 0          # Entry - SL at opposing liquidity
    BREAKEVEN = 1        # SL moved to entry (after DISPLACEMENT)
    STRUCTURE_TRAIL = 2  # SL at internal swings
    SESSION_TRAIL = 3    # SL at session extremes
    PD_HOLD = 4          # SL at PD array CE for final hold


@dataclass
class SwingLevel:
    """Represents a swing high/low level."""
    price: float
    swing_type: str  # "high" or "low"
    is_internal: bool = True  # internal vs external swing
    timestamp: str = ""


@dataclass 
class PDArrayLevel:
    """Represents a PD Array level for trailing."""
    pd_type: str  # "NDOG", "NWOG", "FVG", "OB"
    high: float
    low: float
    consequent_encroachment: float  # CE = midpoint
    timestamp: str = ""


@dataclass
class LiquidityContext:
    """Liquidity context for trailing decisions."""
    internal_swing: Optional[SwingLevel] = None
    external_swing: Optional[SwingLevel] = None
    session_target: Optional[Dict[str, float]] = None  # {"high": x, "low": y}
    opposing_liquidity: Optional[float] = None


@dataclass
class StructureContext:
    """Structure context for trailing decisions."""
    displacement_confirmed: bool = False
    last_bos_price: Optional[float] = None
    bias: str = "neutral"  # "bullish" or "bearish"


class TrailingManagerV3:
    """
    Market-Structure + Liquidity Aware Trailing Manager.
    
    v3.1: Now supports MODEL-SPECIFIC trailing configuration!
    
    Philosophy:
        - BE only after REAL displacement (not arbitrary R)
        - Trail hierarchy: Internal → External → Session → PD
        - Never move SL backwards
        - Keep runners alive
        - Model-specific thresholds and exit triggers
    
    Usage:
        # Standard usage
        manager = TrailingManagerV3(entry=100.0, sl=95.0, direction="bullish")
        
        # Model-specific usage (recommended)
        manager = TrailingManagerV3(
            entry=100.0, sl=95.0, direction="bullish",
            model="2024_MENTORSHIP"  # Uses HTF Runner config
        )
        
        for candle in candles:
            structure = StructureContext(displacement_confirmed=True)
            liquidity = LiquidityContext(
                internal_swing=SwingLevel(price=98.0, swing_type="low"),
                session_target={"high": 110.0, "low": 97.0}
            )
            pd_arrays = [PDArrayLevel("FVG", 102.0, 101.0, 101.5)]
            
            new_sl = manager.update(candle, structure, liquidity, pd_arrays)
    """
    
    def __init__(self, entry: float, sl: float, direction: str, model: str = None):
        self.entry = entry
        self.initial_sl = sl
        self.current_sl = sl
        self.direction = direction  # "bullish" or "bearish"
        self.phase = TrailPhase.INITIAL
        self.moved_to_be = False
        self.trail_history: List[Dict[str, Any]] = []
        
        # Model-specific configuration
        self.model = model or "UNKNOWN"
        self.config = get_model_trailing_config(model) if model else DEFAULT_TRAILING_CONFIG
        
        # Extract config values
        self.be_threshold_r = self.config["be_threshold_r"]
        self.trail_start_r = self.config["trail_start_r"]
        self.pd_trail_r = self.config["pd_trail_r"]
        self.trail_style = self.config["trail_style"]
        self.max_hold_candles = self.config["max_hold_candles"]
        self.stall_tolerance = self.config["stall_tolerance"]
        
        # Track metrics
        self.highest_trail = sl if direction == "bullish" else sl
        self.trail_moves = 0
        self.candles_held = 0
        self.candles_since_progress = 0
        self.mfe = 0.0  # Track MFE internally
    
    @property
    def risk(self) -> float:
        """Initial risk in points."""
        return abs(self.entry - self.initial_sl)
    
    @property
    def current_r(self) -> float:
        """Current R based on SL position."""
        if self.direction == "bullish":
            return (self.current_sl - self.entry) / self.risk if self.risk > 0 else 0
        else:
            return (self.entry - self.current_sl) / self.risk if self.risk > 0 else 0
    
    def _get_current_mfe_r(self, high: float, low: float) -> float:
        """Calculate current MFE in R based on candle."""
        if self.direction == "bullish":
            current_mfe = high - self.entry
        else:
            current_mfe = self.entry - low
        return current_mfe / self.risk if self.risk > 0 else 0
    
    def update(
        self,
        candle: Dict[str, float],
        structure: StructureContext,
        liquidity: LiquidityContext,
        pd_arrays: List[PDArrayLevel],
    ) -> float:
        """
        Update trailing SL based on market context and MODEL-SPECIFIC config.
        
        v3.1: Now uses model-specific thresholds:
            - BE threshold varies by model (1R for VENOM, 2R for 2024_MENTORSHIP)
            - Trail start varies by model
            - Trail style varies (htf_aware, session, aggressive, snap)
        
        Trail Hierarchy:
            1. Move to BE only after displacement AND R threshold met
            2. Trail using internal swings (if trail_start_r reached)
            3. Trail to session extremes
            4. Final hold zone at PD array CE
        
        Args:
            candle: Dict with "open", "high", "low", "close"
            structure: StructureContext with displacement info
            liquidity: LiquidityContext with swing levels
            pd_arrays: List of PD arrays for final hold
        
        Returns:
            Updated stop loss price
        """
        old_sl = self.current_sl
        self.candles_held += 1
        
        # Track MFE and current R
        current_mfe_r = self._get_current_mfe_r(candle["high"], candle["low"])
        if current_mfe_r > self.mfe / self.risk if self.risk > 0 else 0:
            self.candles_since_progress = 0  # Progress made
        else:
            self.candles_since_progress += 1  # Stalling
        
        self.mfe = max(self.mfe, 
                       candle["high"] - self.entry if self.direction == "bullish" 
                       else self.entry - candle["low"])
        
        # ═══════════════════════════════════════════════════════════════════════
        # 1️⃣ BREAKEVEN - Model-specific threshold + Displacement
        # ═══════════════════════════════════════════════════════════════════════
        # Use MODEL-SPECIFIC be_threshold_r instead of hardcoded 1R
        if not self.moved_to_be:
            mfe_r = self.mfe / self.risk if self.risk > 0 else 0
            if mfe_r >= self.be_threshold_r and structure.displacement_confirmed:
                self._move_sl(self.entry, f"be_at_{self.be_threshold_r}r_{self.model}")
                self.moved_to_be = True
                self.phase = TrailPhase.BREAKEVEN
        
        # ═══════════════════════════════════════════════════════════════════════
        # 2️⃣ INTERNAL SWING TRAIL (only if trail_start_r reached)
        # ═══════════════════════════════════════════════════════════════════════
        mfe_r = self.mfe / self.risk if self.risk > 0 else 0
        
        # Only trail if we've hit trail_start_r
        if mfe_r >= self.trail_start_r and liquidity.internal_swing:
            swing = liquidity.internal_swing
            
            # Model-specific trail aggressiveness
            if self.trail_style == "snap":
                # VENOM: Trail to last candle low/high (ultra tight)
                if self.direction == "bullish":
                    tight_trail = candle["low"]
                    if tight_trail > self.current_sl:
                        self._move_sl(tight_trail, "snap_trail_candle_low")
                        self.phase = TrailPhase.STRUCTURE_TRAIL
                else:
                    tight_trail = candle["high"]
                    if tight_trail < self.current_sl:
                        self._move_sl(tight_trail, "snap_trail_candle_high")
                        self.phase = TrailPhase.STRUCTURE_TRAIL
                        
            elif self.trail_style == "aggressive":
                # UNICORN: Trail to swing, but tighter
                if self.direction == "bullish" and swing.swing_type == "low":
                    if swing.price > self.current_sl:
                        self._move_sl(swing.price, "aggressive_swing_trail")
                        self.phase = TrailPhase.STRUCTURE_TRAIL
                elif self.direction == "bearish" and swing.swing_type == "high":
                    if swing.price < self.current_sl:
                        self._move_sl(swing.price, "aggressive_swing_trail")
                        self.phase = TrailPhase.STRUCTURE_TRAIL
            else:
                # Standard and HTF-aware: Use swing levels normally
                if self.direction == "bullish" and swing.swing_type == "low":
                    if swing.price > self.current_sl:
                        self._move_sl(swing.price, "internal_swing")
                        self.phase = TrailPhase.STRUCTURE_TRAIL
                elif self.direction == "bearish" and swing.swing_type == "high":
                    if swing.price < self.current_sl:
                        self._move_sl(swing.price, "internal_swing")
                        self.phase = TrailPhase.STRUCTURE_TRAIL
        
        # ═══════════════════════════════════════════════════════════════════════
        # 3️⃣ SESSION EXTREME TRAIL (for session and htf_aware styles)
        # ═══════════════════════════════════════════════════════════════════════
        if self.trail_style in ["session", "htf_aware"] and liquidity.session_target:
            session = liquidity.session_target
            if self.direction == "bullish":
                session_low = session.get("low")
                if session_low and session_low > self.current_sl:
                    self._move_sl(session_low, "session_low")
                    self.phase = TrailPhase.SESSION_TRAIL
            else:
                session_high = session.get("high")
                if session_high and session_high < self.current_sl:
                    self._move_sl(session_high, "session_high")
                    self.phase = TrailPhase.SESSION_TRAIL
        
        # ═══════════════════════════════════════════════════════════════════════
        # 4️⃣ PD ARRAY HOLD ZONE (for htf_aware at pd_trail_r)
        # ═══════════════════════════════════════════════════════════════════════
        if mfe_r >= self.pd_trail_r:
            for pd in pd_arrays:
                if pd.pd_type in ["NDOG", "NWOG", "FVG"]:
                    ce = pd.consequent_encroachment
                    if self.direction == "bullish":
                        if ce > self.current_sl:
                            self._move_sl(ce, f"pd_{pd.pd_type.lower()}_ce")
                            self.phase = TrailPhase.PD_HOLD
                    else:
                        if ce < self.current_sl:
                            self._move_sl(ce, f"pd_{pd.pd_type.lower()}_ce")
                            self.phase = TrailPhase.PD_HOLD
        
        return self.current_sl
    
    def should_early_exit(self) -> Tuple[bool, str]:
        """
        Check if model-specific early exit conditions are met.
        
        Returns:
            (should_exit: bool, reason: str)
        """
        # VENOM & UNICORN: Exit on stall
        if self.trail_style in ["snap", "aggressive"]:
            if self.candles_since_progress >= self.stall_tolerance:
                return True, f"{self.model}_stall_exit"
        
        # Max hold time exceeded
        if self.candles_held >= self.max_hold_candles:
            return True, f"{self.model}_max_hold_exit"
        
        return False, ""
    
    def _move_sl(self, new_sl: float, reason: str):
        """
        Move SL to new level (with safety checks).
        
        Rules:
            - Bullish: SL can only move UP
            - Bearish: SL can only move DOWN
            - Never move backwards
        """
        # Safety check - never move SL backwards
        if self.direction == "bullish":
            if new_sl <= self.current_sl:
                return  # Don't move backwards
        else:
            if new_sl >= self.current_sl:
                return  # Don't move backwards
        
        old_sl = self.current_sl
        self.current_sl = new_sl
        self.trail_moves += 1
        
        self.trail_history.append({
            "from": old_sl,
            "to": new_sl,
            "reason": reason,
            "phase": self.phase.name,
        })
    
    def check_exit(self, high: float, low: float) -> Tuple[Optional[float], Optional[str]]:
        """
        Check if SL was hit OR early exit conditions are met.
        
        v3.1: Now includes model-specific early exit (stall, max hold)
        
        Returns:
            (exit_price, exit_reason) or (None, None)
        """
        # Check model-specific early exit first
        should_exit, early_reason = self.should_early_exit()
        if should_exit and self.moved_to_be:
            # Exit at current close if we've moved to BE (lock in profit/scratch)
            return self.entry, early_reason
        
        # Standard SL check
        if self.direction == "bullish":
            if low <= self.current_sl:
                reason = self._get_exit_reason()
                return self.current_sl, reason
        else:
            if high >= self.current_sl:
                reason = self._get_exit_reason()
                return self.current_sl, reason
        
        return None, None
    
    def _get_exit_reason(self) -> str:
        """Get exit reason based on current phase and model."""
        phase_reasons = {
            TrailPhase.INITIAL: "initial_stop",
            TrailPhase.BREAKEVEN: "breakeven_stop",
            TrailPhase.STRUCTURE_TRAIL: "structure_trail_stop",
            TrailPhase.SESSION_TRAIL: "session_trail_stop",
            TrailPhase.PD_HOLD: "pd_hold_stop",
        }
        base_reason = phase_reasons.get(self.phase, "stop_hit")
        return f"{base_reason}_{self.model}" if self.model else base_reason
    
    def get_status(self) -> Dict[str, Any]:
        """Get current trailing status with model info."""
        return {
            "entry": self.entry,
            "initial_sl": self.initial_sl,
            "current_sl": self.current_sl,
            "direction": self.direction,
            "phase": self.phase.name,
            "moved_to_be": self.moved_to_be,
            "trail_moves": self.trail_moves,
            "current_r_protected": round(self.current_r, 2),
            "history_count": len(self.trail_history),
            "model": self.model,
            "trail_style": self.trail_style,
            "candles_held": self.candles_held,
            "candles_since_progress": self.candles_since_progress,
            "stall_tolerance": self.stall_tolerance,
            "mfe_r": round(self.mfe / self.risk if self.risk > 0 else 0, 2),
        }


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def create_liquidity_context(
    internal_swing_price: Optional[float] = None,
    internal_swing_type: str = "low",
    external_swing_price: Optional[float] = None,
    external_swing_type: str = "low",
    session_high: Optional[float] = None,
    session_low: Optional[float] = None,
    opposing_liquidity: Optional[float] = None,
) -> LiquidityContext:
    """
    Factory function to create LiquidityContext.
    
    Args:
        internal_swing_price: Price of internal swing
        internal_swing_type: "high" or "low"
        external_swing_price: Price of external swing
        external_swing_type: "high" or "low"
        session_high: Session high for targets
        session_low: Session low for targets
        opposing_liquidity: Nearest opposing liquidity
    
    Returns:
        LiquidityContext object
    """
    internal = None
    if internal_swing_price:
        internal = SwingLevel(
            price=internal_swing_price,
            swing_type=internal_swing_type,
            is_internal=True
        )
    
    external = None
    if external_swing_price:
        external = SwingLevel(
            price=external_swing_price,
            swing_type=external_swing_type,
            is_internal=False
        )
    
    session = None
    if session_high is not None or session_low is not None:
        session = {}
        if session_high is not None:
            session["high"] = session_high
        if session_low is not None:
            session["low"] = session_low
    
    return LiquidityContext(
        internal_swing=internal,
        external_swing=external,
        session_target=session,
        opposing_liquidity=opposing_liquidity,
    )


def create_pd_array(
    pd_type: str,
    high: float,
    low: float,
    timestamp: str = "",
) -> PDArrayLevel:
    """
    Factory function to create PDArrayLevel with auto-calculated CE.
    
    Args:
        pd_type: "NDOG", "NWOG", "FVG", "OB"
        high: High of the PD array
        low: Low of the PD array
        timestamp: When the PD array formed
    
    Returns:
        PDArrayLevel with CE calculated
    """
    ce = (high + low) / 2  # Consequent Encroachment = midpoint
    return PDArrayLevel(
        pd_type=pd_type,
        high=high,
        low=low,
        consequent_encroachment=ce,
        timestamp=timestamp,
    )


# =============================================================================
# LEGACY COMPATIBILITY LAYER
# =============================================================================

class TrailState(Enum):
    """Legacy TrailState for backward compatibility."""
    INITIAL = 0
    BREAKEVEN = 1
    STRUCTURE_TRAIL = 2
    AGGRESSIVE = 3


@dataclass
class TrailConfig:
    """Legacy TrailConfig for backward compatibility."""
    be_at_r: float = 1.0
    trail_at_r: float = 1.5
    aggressive_at_r: float = 2.0
    force_exit_r: float = 2.5


# Default config
DEFAULT_TRAIL_CONFIG = TrailConfig()


def convert_to_legacy_state(phase: TrailPhase) -> TrailState:
    """Convert new TrailPhase to legacy TrailState."""
    mapping = {
        TrailPhase.INITIAL: TrailState.INITIAL,
        TrailPhase.BREAKEVEN: TrailState.BREAKEVEN,
        TrailPhase.STRUCTURE_TRAIL: TrailState.STRUCTURE_TRAIL,
        TrailPhase.SESSION_TRAIL: TrailState.STRUCTURE_TRAIL,
        TrailPhase.PD_HOLD: TrailState.AGGRESSIVE,
    }
    return mapping.get(phase, TrailState.INITIAL)


# =============================================================================
# INTEGRATION WITH TRADE SIMULATOR
# =============================================================================

def run_trailing_simulation(
    entry: float,
    initial_sl: float,
    direction: str,
    candles: List[Dict[str, float]],
    structure_events: List[Dict[str, Any]],  # List of structure events by candle index
    swing_levels: List[Dict[str, Any]],  # List of swing updates by candle index
    pd_arrays: List[PDArrayLevel],
    session_high: float,
    session_low: float,
    model: str = None,  # NEW: Model name for model-specific trailing
) -> Dict[str, Any]:
    """
    Run complete trailing simulation over candle data.
    
    v3.1: Now supports MODEL-SPECIFIC trailing!
    
    Args:
        entry: Entry price
        initial_sl: Initial stop loss
        direction: "bullish" or "bearish"
        candles: List of OHLC candle dicts
        structure_events: Structure events keyed by candle index
        swing_levels: Swing level updates keyed by candle index
        pd_arrays: PD arrays to trail to
        session_high: Session high target
        session_low: Session low target
        model: Model name for model-specific trailing (NEW)
    
    Returns:
        Dict with simulation results
    """
    # Use model-specific trailing manager
    manager = TrailingManagerV3(entry, initial_sl, direction, model=model)
    
    mfe = 0.0
    mae = 0.0
    exit_price = None
    exit_reason = None
    exit_idx = None
    
    for idx, candle in enumerate(candles):
        # Update MFE/MAE
        if direction == "bullish":
            mfe = max(mfe, candle["high"] - entry)
            mae = max(mae, entry - candle["low"])
        else:
            mfe = max(mfe, entry - candle["low"])
            mae = max(mae, candle["high"] - entry)
        
        # Build structure context
        structure = StructureContext()
        for event in structure_events:
            if event.get("candle_idx", -1) <= idx:
                if event.get("type") == "displacement":
                    structure.displacement_confirmed = True
                structure.bias = event.get("bias", "neutral")
        
        # Build liquidity context
        liquidity = create_liquidity_context(
            session_high=session_high,
            session_low=session_low,
        )
        
        # Add swing levels if available
        for swing in swing_levels:
            if swing.get("candle_idx", -1) <= idx:
                if swing.get("is_internal", True):
                    liquidity.internal_swing = SwingLevel(
                        price=swing["price"],
                        swing_type=swing["type"],
                        is_internal=True
                    )
                else:
                    liquidity.external_swing = SwingLevel(
                        price=swing["price"],
                        swing_type=swing["type"],
                        is_internal=False
                    )
        
        # Update trailing
        manager.update(candle, structure, liquidity, pd_arrays)
        
        # Check exit
        exit_price, exit_reason = manager.check_exit(candle["high"], candle["low"])
        if exit_price:
            exit_idx = idx
            break
    
    # Calculate R
    risk = abs(entry - initial_sl)
    if exit_price:
        if direction == "bullish":
            pnl = exit_price - entry
        else:
            pnl = entry - exit_price
        actual_r = pnl / risk if risk > 0 else 0
    else:
        actual_r = 0
    
    # Get model config for reporting
    model_config = get_model_trailing_config(model) if model else DEFAULT_TRAILING_CONFIG
    
    return {
        "entry": entry,
        "initial_sl": initial_sl,
        "final_sl": manager.current_sl,
        "direction": direction,
        "exit_price": exit_price,
        "exit_reason": exit_reason,
        "exit_candle": exit_idx,
        "mfe": round(mfe, 4),
        "mae": round(mae, 4),
        "max_r": round(mfe / risk, 2) if risk > 0 else 0,
        "actual_r": round(actual_r, 2),
        "trail_moves": manager.trail_moves,
        "final_phase": manager.phase.name,
        "moved_to_be": manager.moved_to_be,
        "trail_history": manager.trail_history,
        # NEW: Model-specific info
        "model": model,
        "trail_style": model_config["trail_style"],
        "be_threshold_r": model_config["be_threshold_r"],
        "candles_held": manager.candles_held,
    }
