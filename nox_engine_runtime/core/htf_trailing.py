"""
HTF-Aware Trailing Manager v4.0 - 5-State System

MANDATORY 5-STATE TRAILING:
    STATE 0: ENTRY - Liquidity-based SL
    STATE 1: BREAK-EVEN - +1.0R, SL → Entry
    STATE 2: LTF STRUCTURE TRAIL - +2.0R, SL → last LTF swing (5m)
    STATE 3: HTF STRUCTURE TRAIL - +3.0R, SL → last HTF swing (15m/1h)
    STATE 4: LIQUIDITY LOCK - +5.0R, SL → behind external liquidity
    STATE 5: EXIT - HTF structure break / session close / opposing displacement

Core Principles:
    - SL only moves forward (never loosens)
    - Trailing reacts to confirmed structure only
    - BE mandatory before any trail
    - State-based, not candle-based
"""

from typing import Dict, Optional, NamedTuple
from dataclasses import dataclass
from enum import IntEnum


class TrailState(IntEnum):
    """5-State Trailing System"""
    ENTRY = 0                    # Initial liquidity-based SL
    BREAK_EVEN = 1              # +1R, SL to entry
    LTF_STRUCTURE_TRAIL = 2     # +2R, SL to LTF swing (5m)
    HTF_STRUCTURE_TRAIL = 3     # +3R, SL to HTF swing (15m/1h)
    LIQUIDITY_LOCK = 4          # +5R, SL behind external liquidity
    EXIT = 5                    # Exit conditions met


@dataclass
class TradeContext:
    """Trade context for trailing decisions"""
    model: str
    entry_price: float
    current_price: float
    stop_loss: float
    initial_sl: float
    direction: str
    current_r: float = 0.0
    is_long: bool = True


@dataclass
class StructureContext:
    """Structure context with HTF/LTF levels"""
    ltf_last_swing: Optional[float] = None    # 5m swing
    htf_last_swing: Optional[float] = None    # 15m/1h swing
    external_liquidity: Optional[float] = None # PDH/PDL/EQH/EQL
    session_high: Optional[float] = None
    session_low: Optional[float] = None
    opposing_displacement: bool = False
    htf_structure_break: bool = False
    session_closing: bool = False


class HTFTrailingEngine:
    """
    5-State HTF-Aware Trailing System
    
    Only applies to 2024_MENTORSHIP (SILVER_BULLET uses fixed TP)
    """
    
    # Only 2024_MENTORSHIP gets HTF trailing
    HTF_TRAILING_MODELS = ["2024_MENTORSHIP"]
    
    # State trigger R-multiples
    STATE_TRIGGERS = {
        TrailState.BREAK_EVEN: 1.0,
        TrailState.LTF_STRUCTURE_TRAIL: 2.0,
        TrailState.HTF_STRUCTURE_TRAIL: 3.0,
        TrailState.LIQUIDITY_LOCK: 5.0,
    }
    
    def __init__(self):
        self.current_state = TrailState.ENTRY
    
    def should_apply(self, model: str) -> bool:
        """Check if HTF trailing applies to this model."""
        return model in self.HTF_TRAILING_MODELS
    
    def compute_r(self, trade: TradeContext) -> float:
        """Compute current R-multiple."""
        initial_risk = abs(trade.entry_price - trade.initial_sl)
        if initial_risk == 0:
            return 0.0
        
        if trade.is_long:
            profit = trade.current_price - trade.entry_price
        else:
            profit = trade.entry_price - trade.current_price
        
        return profit / initial_risk
    
    def update(
        self,
        trade: TradeContext,
        structure: StructureContext
    ) -> tuple[Optional[float], TrailState, bool]:
        """
        Update trailing stop using 5-state system.
        
        Returns:
            new_sl: New stop loss price (or None)
            new_state: Current trailing state
            should_exit: Whether to exit the trade
        """
        if not self.should_apply(trade.model):
            return None, self.current_state, False
        
        r = self.compute_r(trade)
        trade.current_r = r
        
        # Check exit conditions first
        if self._should_exit(trade, structure):
            return None, TrailState.EXIT, True
        
        # Update state based on R-multiple
        new_state = self._get_target_state(r)
        
        # Only move forward in states
        if new_state > self.current_state:
            self.current_state = new_state
        
        # Get SL for current state
        new_sl = self._get_sl_for_state(trade, structure, self.current_state)
        
        # Ensure SL only moves forward (never loosens)
        if new_sl is not None:
            if trade.is_long:
                new_sl = max(new_sl, trade.stop_loss)
            else:
                new_sl = min(new_sl, trade.stop_loss)
        
        return new_sl, self.current_state, False
    
    def _get_target_state(self, r: float) -> TrailState:
        """Get target state based on R-multiple."""
        if r >= self.STATE_TRIGGERS[TrailState.LIQUIDITY_LOCK]:
            return TrailState.LIQUIDITY_LOCK
        elif r >= self.STATE_TRIGGERS[TrailState.HTF_STRUCTURE_TRAIL]:
            return TrailState.HTF_STRUCTURE_TRAIL
        elif r >= self.STATE_TRIGGERS[TrailState.LTF_STRUCTURE_TRAIL]:
            return TrailState.LTF_STRUCTURE_TRAIL
        elif r >= self.STATE_TRIGGERS[TrailState.BREAK_EVEN]:
            return TrailState.BREAK_EVEN
        else:
            return TrailState.ENTRY
    
    def _get_sl_for_state(
        self,
        trade: TradeContext,
        structure: StructureContext,
        state: TrailState
    ) -> Optional[float]:
        """Get stop loss for given state."""
        if state == TrailState.ENTRY:
            return None  # Keep initial SL
            
        elif state == TrailState.BREAK_EVEN:
            return trade.entry_price
            
        elif state == TrailState.LTF_STRUCTURE_TRAIL:
            return structure.ltf_last_swing
            
        elif state == TrailState.HTF_STRUCTURE_TRAIL:
            return structure.htf_last_swing
            
        elif state == TrailState.LIQUIDITY_LOCK:
            return structure.external_liquidity
            
        return None
    
    def _should_exit(
        self,
        trade: TradeContext,
        structure: StructureContext
    ) -> bool:
        """Check if trade should exit."""
        return (
            structure.htf_structure_break or
            structure.session_closing or
            structure.opposing_displacement
        )
    
    def update(
        self,
        trade: TradeContext,
        structure: StructureContext
    ) -> tuple[Optional[float], TrailState, bool]:
        """
        Update trailing stop using 5-state system.
        
        Returns:
            new_sl: New stop loss price (or None)
            new_state: Current trailing state
            should_exit: Whether to exit the trade
        """
        if not self.should_apply(trade.model):
            return None, self.current_state, False
        
        r = self.compute_r(trade)
        trade.current_r = r
        
        # Check exit conditions first
        if self._should_exit(trade, structure):
            return None, TrailState.EXIT, True
        
        # Update state based on R-multiple
        new_state = self._get_target_state(r)
        
        # Only move forward in states
        if new_state > self.current_state:
            self.current_state = new_state
        
        # Get SL for current state
        new_sl = self._get_sl_for_state(trade, structure, self.current_state)
        
        # Ensure SL only moves forward (never loosens)
        if new_sl is not None:
            if trade.is_long:
                new_sl = max(new_sl, trade.stop_loss)
            else:
                new_sl = min(new_sl, trade.stop_loss)
        
        return new_sl, self.current_state, False
    
    def _get_target_state(self, r: float) -> TrailState:
        """Get target state based on R-multiple."""
        if r >= self.STATE_TRIGGERS[TrailState.LIQUIDITY_LOCK]:
            return TrailState.LIQUIDITY_LOCK
        elif r >= self.STATE_TRIGGERS[TrailState.HTF_STRUCTURE_TRAIL]:
            return TrailState.HTF_STRUCTURE_TRAIL
        elif r >= self.STATE_TRIGGERS[TrailState.LTF_STRUCTURE_TRAIL]:
            return TrailState.LTF_STRUCTURE_TRAIL
        elif r >= self.STATE_TRIGGERS[TrailState.BREAK_EVEN]:
            return TrailState.BREAK_EVEN
        else:
            return TrailState.ENTRY
    
    def _get_sl_for_state(
        self,
        trade: TradeContext,
        structure: StructureContext,
        state: TrailState
    ) -> Optional[float]:
        """Get stop loss for given state."""
        if state == TrailState.ENTRY:
            return None  # Keep initial SL
            
        elif state == TrailState.BREAK_EVEN:
            return trade.entry_price
            
        elif state == TrailState.LTF_STRUCTURE_TRAIL:
            return structure.ltf_last_swing
            
        elif state == TrailState.HTF_STRUCTURE_TRAIL:
            return structure.htf_last_swing
            
        elif state == TrailState.LIQUIDITY_LOCK:
            return structure.external_liquidity
            
        return None
    
    def _should_exit(
        self,
        trade: TradeContext,
        structure: StructureContext
    ) -> bool:
        """Check if trade should exit."""
        return (
            structure.htf_structure_break or
            structure.session_closing or
            structure.opposing_displacement
        )
    
# ═══════════════════════════════════════════════════════════════════════════════
# LEGACY COMPATIBILITY (Keep old interface working)
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class ModelTrailConfig:
    """Trailing configuration for a model (LEGACY)"""
    be_trigger_r: float      # R-multiple to trigger breakeven (usually 1.0)
    midpoint_trigger_r: float  # R-multiple to trigger midpoint trail
    swing_trigger_r: float   # R-multiple to trigger swing trail
    swing_atr_mult: float    # ATR multiplier for swing trail (1.5 = tight, 2.5 = loose)


class HTFTrailingManager:
    """
    LEGACY: HTF-aware trailing stop manager.
    
    ⚠️ DEPRECATED: Use HTFTrailingEngine for new code
    
    Kept for backward compatibility.
    """

    # v3.1.2: Only 2024_MENTORSHIP gets trailing
    DEFAULT_CONFIGS: Dict[str, ModelTrailConfig] = {
        "2024_MENTORSHIP": ModelTrailConfig(
            be_trigger_r=1.0,
            midpoint_trigger_r=2.0,  # No midpoint, just HTF at 2R
            swing_trigger_r=2.0,     # Same as midpoint
            swing_atr_mult=2.0
        ),
        "SILVER_BULLET": ModelTrailConfig(
            be_trigger_r=1.5,        # BE with partial
            midpoint_trigger_r=99.0, # Never trail
            swing_trigger_r=99.0,    # Never trail
            swing_atr_mult=1.5
        ),
    }

    DEFAULT_CONFIG = ModelTrailConfig(
        be_trigger_r=1.0,
        midpoint_trigger_r=2.0,
        swing_trigger_r=3.0,
        swing_atr_mult=2.0
    )

    def __init__(self, custom_configs: Optional[Dict[str, ModelTrailConfig]] = None):
        self.configs = self.DEFAULT_CONFIGS.copy()
        if custom_configs:
            self.configs.update(custom_configs)
        
        # New v4.0 engine
        self._engine = HTFTrailingEngine()

    def get_config(self, model_name: str) -> ModelTrailConfig:
        """Get trailing config for a model."""
        name = model_name.upper().replace("-", "_").replace(" ", "_")
        return self.configs.get(name, self.DEFAULT_CONFIG)

    def compute_r_multiple(
        self,
        entry_price: float,
        current_price: float,
        initial_sl: float,
        is_long: bool = True
    ) -> float:
        """Compute current R-multiple."""
        initial_risk = abs(entry_price - initial_sl)
        if initial_risk == 0:
            return 0.0

        if is_long:
            profit = current_price - entry_price
        else:
            profit = entry_price - current_price

        return profit / initial_risk

    def get_trail_stage(self, r_multiple: float, config: ModelTrailConfig) -> TrailState:
        """Determine current trailing stage."""
        if r_multiple >= config.swing_trigger_r:
            return TrailStage.HTF_TRAIL
        elif r_multiple >= config.be_trigger_r:
            return TrailStage.BREAKEVEN
        else:
            return TrailStage.INITIAL

    def compute_trailing_sl(
        self,
        model_name: str,
        entry_price: float,
        current_price: float,
        current_sl: float,
        atr: float,
        initial_sl: Optional[float] = None,
        htf_midpoint: Optional[float] = None,
        is_long: bool = True
    ) -> float:
        """
        Compute new trailing stop loss.
        
        ⚠️ v4.0: SILVER_BULLET returns current_sl unchanged (no trailing)
        """
        # v4.0: SILVER_BULLET gets NO trailing
        if model_name == "SILVER_BULLET":
            return current_sl
        
        config = self.get_config(model_name)
        initial_sl = initial_sl or current_sl
        
        r_mult = self.compute_r_multiple(entry_price, current_price, initial_sl, is_long)
        stage = self.get_trail_stage(r_mult, config)

        new_sl = current_sl

        if stage == TrailStage.INITIAL:
            new_sl = current_sl

        elif stage == TrailStage.BREAKEVEN:
            if is_long:
                new_sl = max(current_sl, entry_price)
            else:
                new_sl = min(current_sl, entry_price)

        elif stage == TrailStage.HTF_TRAIL:
            # Use HTF level if available
            if htf_midpoint is not None:
                candidate_sl = htf_midpoint
            else:
                # Fallback: ATR-based (but looser for 2024_MENTORSHIP)
                if is_long:
                    candidate_sl = current_price - (atr * config.swing_atr_mult)
                else:
                    candidate_sl = current_price + (atr * config.swing_atr_mult)
            
            if is_long:
                new_sl = max(current_sl, candidate_sl)
            else:
                new_sl = min(current_sl, candidate_sl)

        # Safety: never move SL against position
        if is_long:
            return max(new_sl, current_sl)
        else:
            return min(new_sl, current_sl)

    def get_stage_info(
        self,
        model_name: str,
        entry_price: float,
        current_price: float,
        initial_sl: float,
        is_long: bool = True
    ) -> Dict:
        """Get detailed stage information for display."""
        config = self.get_config(model_name)
        r_mult = self.compute_r_multiple(entry_price, current_price, initial_sl, is_long)
        stage = self.get_trail_stage(r_mult, config)

        stage_names = {
            TrailStage.INITIAL: "Initial (No Trail)",
            TrailStage.BREAKEVEN: "Breakeven (Risk-Free)",
            TrailStage.HTF_TRAIL: "HTF Trailing",
        }

        return {
            "model": model_name,
            "r_multiple": round(r_mult, 2),
            "stage": stage.value,
            "stage_name": stage_names.get(stage, "Unknown"),
            "htf_trailing_enabled": model_name in HTFTrailingEngine.HTF_TRAILING_MODELS,
        }


# Convenience functions
def create_trailing_manager(
    custom_configs: Optional[Dict[str, ModelTrailConfig]] = None
) -> HTFTrailingManager:
    """Create an HTF trailing manager."""
    return HTFTrailingManager(custom_configs)


def quick_trail(
    model_name: str,
    entry: float,
    current: float,
    current_sl: float,
    atr: float,
    htf_midpoint: Optional[float] = None,
    is_long: bool = True
) -> float:
    """Quick trailing SL calculation using default config."""
    manager = HTFTrailingManager()
    return manager.compute_trailing_sl(
        model_name=model_name,
        entry_price=entry,
        current_price=current,
        current_sl=current_sl,
        atr=atr,
        htf_midpoint=htf_midpoint,
        is_long=is_long
    )
