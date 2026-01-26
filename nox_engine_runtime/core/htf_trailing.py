"""
HTF-Aware Trailing Manager v3.0

IMPORTANT: HTF Trailing is ONLY for 2024_MENTORSHIP
           SILVER_BULLET uses fixed TP (no trailing)

3-Stage trailing exit logic that respects higher timeframe structure:

    STAGE 1 (1R profit):  Move SL to breakeven (risk-free)
    STAGE 2 (2R profit):  Start HTF trailing (15m swing / session levels)
    STAGE 3 (3R profit):  Optional partial, continue HTF trailing

Rules:
    - NO trailing before +2R (just BE at +1R)
    - Trail to HTF swing OR session level (whichever is better)
    - NEVER trail on noise/LTF

Usage:
    trailing = HTFTrailingEngine()
    
    # During trade management (2024_MENTORSHIP only)
    new_sl = trailing.update(trade, market)
    if new_sl:
        trade.sl = new_sl
"""

from typing import Dict, Optional, NamedTuple
from dataclasses import dataclass
from enum import IntEnum


class TrailStage(IntEnum):
    """Trailing stage based on R-multiple"""
    INITIAL = 0    # No trailing yet
    BREAKEVEN = 1  # 1R - moved to BE
    HTF_TRAIL = 2  # 2R+ - trailing HTF levels


@dataclass
class TradeContext:
    """Trade context for trailing decisions"""
    model: str
    entry_price: float
    current_price: float
    stop_loss: float
    initial_sl: float  # For R calculation
    direction: str     # "long" or "short"
    current_r: float = 0.0
    is_long: bool = True


@dataclass 
class MarketContext:
    """Market context with HTF levels"""
    htf_swing: Optional[float] = None       # 15m last swing
    session_high: Optional[float] = None
    session_low: Optional[float] = None
    atr: float = 0.0


class HTFTrailingEngine:
    """
    HTF-aware trailing stop manager.
    
    ⚠️ IMPORTANT: Only applies to 2024_MENTORSHIP
                  Other models should use ExitManager for fixed TP
    
    Rules:
        - BE at +1R (no trailing yet)
        - HTF trailing starts at +2R
        - Uses 15m swing OR session level (whichever locks more profit)
    """
    
    # Only these models get HTF trailing
    HTF_TRAILING_MODELS = ["2024_MENTORSHIP"]
    
    # Trailing config
    BE_TRIGGER_R = 1.0
    TRAIL_START_R = 2.0
    
    def __init__(self):
        pass
    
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
        market: MarketContext
    ) -> Optional[float]:
        """
        Update trailing stop for a trade.
        
        Args:
            trade: Trade context
            market: Market context with HTF levels
        
        Returns:
            New stop loss price if should be updated, else None
        """
        # Only 2024_MENTORSHIP gets HTF trailing
        if trade.model not in self.HTF_TRAILING_MODELS:
            return None
        
        r = self.compute_r(trade)
        trade.current_r = r
        
        # Below 2R: Only BE, no trailing
        if r < self.TRAIL_START_R:
            if r >= self.BE_TRIGGER_R:
                # Just return BE level (if not already there)
                if self._should_move_to_be(trade):
                    return trade.entry_price
            return None
        
        # At or above 2R: HTF trailing
        htf_level = self._get_htf_trail_level(trade, market)
        
        if htf_level and self._is_better_sl(trade, htf_level):
            return htf_level
        
        return None
    
    def _should_move_to_be(self, trade: TradeContext) -> bool:
        """Check if should move to BE."""
        if trade.is_long:
            return trade.stop_loss < trade.entry_price
        else:
            return trade.stop_loss > trade.entry_price
    
    def _get_htf_trail_level(
        self,
        trade: TradeContext,
        market: MarketContext
    ) -> Optional[float]:
        """
        Get HTF trailing level.
        
        Uses the BETTER of:
            - 15m swing level
            - Session high/low
        
        "Better" = locks more profit (closer to current price but still safe)
        """
        levels = []
        
        # Add HTF swing if available
        if market.htf_swing:
            levels.append(market.htf_swing)
        
        # Add session level
        if trade.is_long and market.session_low:
            levels.append(market.session_low)
        elif not trade.is_long and market.session_high:
            levels.append(market.session_high)
        
        if not levels:
            return None
        
        if trade.is_long:
            # For longs, trail BELOW price - use highest valid level
            valid_levels = [l for l in levels if l < trade.current_price]
            return max(valid_levels) if valid_levels else None
        else:
            # For shorts, trail ABOVE price - use lowest valid level
            valid_levels = [l for l in levels if l > trade.current_price]
            return min(valid_levels) if valid_levels else None
    
    def _is_better_sl(self, trade: TradeContext, new_sl: float) -> bool:
        """Check if new SL is better (locks more profit)."""
        if trade.is_long:
            return new_sl > trade.stop_loss
        else:
            return new_sl < trade.stop_loss
    
    def get_stage(self, trade: TradeContext) -> TrailStage:
        """Get current trailing stage."""
        r = self.compute_r(trade)
        
        if r >= self.TRAIL_START_R:
            return TrailStage.HTF_TRAIL
        elif r >= self.BE_TRIGGER_R:
            return TrailStage.BREAKEVEN
        else:
            return TrailStage.INITIAL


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

    # v3.0: Only 2024_MENTORSHIP gets trailing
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
        
        # New v3.0 engine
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

    def get_trail_stage(self, r_multiple: float, config: ModelTrailConfig) -> TrailStage:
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
        
        ⚠️ v3.0: SILVER_BULLET returns current_sl unchanged (no trailing)
        """
        # v3.0: SILVER_BULLET gets NO trailing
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
