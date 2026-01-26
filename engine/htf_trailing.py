"""
HTF-Aware Trailing Manager

3-Stage trailing exit logic that respects higher timeframe structure:

    STAGE 1 (1R profit):  Move SL to breakeven (risk-free)
    STAGE 2 (2R profit):  Trail to HTF midpoint / FVG 50%
    STAGE 3 (3R profit):  Aggressive swing trail to lock profits

Each model can have custom trailing parameters based on its
profile (scalper vs swing).

Usage:
    trailing = HTFTrailingManager()
    
    # During trade management
    new_sl = trailing.compute_trailing_sl(
        model_name="SILVER_BULLET",
        entry_price=1.0500,
        current_price=1.0550,
        current_sl=1.0480,
        atr=0.0010,
        htf_midpoint=1.0530  # Optional
    )
"""

from typing import Dict, Optional, NamedTuple
from dataclasses import dataclass
from enum import IntEnum


class TrailStage(IntEnum):
    """Trailing stage based on R-multiple"""
    INITIAL = 0    # No trailing yet
    BREAKEVEN = 1  # 1R - moved to BE
    MIDPOINT = 2   # 2R - trailing HTF midpoint
    SWING = 3      # 3R - aggressive swing trail


@dataclass
class ModelTrailConfig:
    """Trailing configuration for a model"""
    be_trigger_r: float      # R-multiple to trigger breakeven (usually 1.0)
    midpoint_trigger_r: float  # R-multiple to trigger midpoint trail
    swing_trigger_r: float   # R-multiple to trigger swing trail
    swing_atr_mult: float    # ATR multiplier for swing trail (1.5 = tight, 2.5 = loose)


class HTFTrailingManager:
    """
    HTF-aware trailing stop manager.
    
    Default configs:
        - SILVER_BULLET: Tight trail (scalper model)
        - VENOM/UNICORN: Loose trail (swing models)
        - 2024_MENTORSHIP: Standard trail
    """

    # Default trailing configs per model type
    DEFAULT_CONFIGS: Dict[str, ModelTrailConfig] = {
        "SILVER_BULLET": ModelTrailConfig(
            be_trigger_r=1.0,
            midpoint_trigger_r=1.5,
            swing_trigger_r=2.0,
            swing_atr_mult=1.5  # Tight - scalper
        ),
        "2024_MENTORSHIP": ModelTrailConfig(
            be_trigger_r=1.0,
            midpoint_trigger_r=2.0,
            swing_trigger_r=3.0,
            swing_atr_mult=2.0  # Standard
        ),
        "VENOM": ModelTrailConfig(
            be_trigger_r=1.0,
            midpoint_trigger_r=2.5,
            swing_trigger_r=4.0,
            swing_atr_mult=2.5  # Loose - swing
        ),
        "UNICORN": ModelTrailConfig(
            be_trigger_r=1.0,
            midpoint_trigger_r=2.5,
            swing_trigger_r=4.0,
            swing_atr_mult=2.5  # Loose - swing
        ),
        "MMXM": ModelTrailConfig(
            be_trigger_r=1.0,
            midpoint_trigger_r=2.0,
            swing_trigger_r=3.0,
            swing_atr_mult=2.0  # Standard
        ),
    }

    # Fallback config for unknown models
    DEFAULT_CONFIG = ModelTrailConfig(
        be_trigger_r=1.0,
        midpoint_trigger_r=2.0,
        swing_trigger_r=3.0,
        swing_atr_mult=2.0
    )

    def __init__(self, custom_configs: Optional[Dict[str, ModelTrailConfig]] = None):
        """
        Initialize trailing manager.
        
        Args:
            custom_configs: Optional custom configs to override defaults
        """
        self.configs = self.DEFAULT_CONFIGS.copy()
        if custom_configs:
            self.configs.update(custom_configs)

    def get_config(self, model_name: str) -> ModelTrailConfig:
        """Get trailing config for a model."""
        # Normalize model name
        name = model_name.upper().replace("-", "_").replace(" ", "_")
        return self.configs.get(name, self.DEFAULT_CONFIG)

    def compute_r_multiple(
        self,
        entry_price: float,
        current_price: float,
        initial_sl: float,
        is_long: bool = True
    ) -> float:
        """
        Compute current R-multiple (profit in terms of initial risk).
        
        Args:
            entry_price: Trade entry price
            current_price: Current market price
            initial_sl: Initial stop loss price
            is_long: True for long, False for short
        
        Returns:
            R-multiple (1.0 = 1R profit, 2.0 = 2R, etc.)
        """
        initial_risk = abs(entry_price - initial_sl)
        if initial_risk == 0:
            return 0.0

        if is_long:
            profit = current_price - entry_price
        else:
            profit = entry_price - current_price

        return profit / initial_risk

    def get_trail_stage(self, r_multiple: float, config: ModelTrailConfig) -> TrailStage:
        """
        Determine current trailing stage based on R-multiple.
        
        Args:
            r_multiple: Current R-multiple
            config: Model's trailing config
        
        Returns:
            Current TrailStage
        """
        if r_multiple >= config.swing_trigger_r:
            return TrailStage.SWING
        elif r_multiple >= config.midpoint_trigger_r:
            return TrailStage.MIDPOINT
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
        
        Args:
            model_name: Name of the trading model
            entry_price: Trade entry price
            current_price: Current market price
            current_sl: Current stop loss price
            atr: Current ATR value
            initial_sl: Initial stop loss (defaults to current_sl if not provided)
            htf_midpoint: HTF structure midpoint (FVG 50%, OB 50%, etc.)
            is_long: True for long, False for short
        
        Returns:
            New stop loss price (only if higher than current for longs, lower for shorts)
        """
        config = self.get_config(model_name)
        initial_sl = initial_sl or current_sl
        
        # Calculate R-multiple
        r_mult = self.compute_r_multiple(entry_price, current_price, initial_sl, is_long)
        stage = self.get_trail_stage(r_mult, config)

        # Compute new SL based on stage
        new_sl = current_sl

        if stage == TrailStage.INITIAL:
            # No trailing yet - keep original SL
            new_sl = current_sl

        elif stage == TrailStage.BREAKEVEN:
            # Stage 1: Move to breakeven
            if is_long:
                new_sl = max(current_sl, entry_price)
            else:
                new_sl = min(current_sl, entry_price)

        elif stage == TrailStage.MIDPOINT:
            # Stage 2: Trail to HTF midpoint if available, else ATR-based
            if htf_midpoint is not None:
                candidate_sl = htf_midpoint
            else:
                # Fallback: ATR-based trail
                if is_long:
                    candidate_sl = current_price - (atr * 2.0)
                else:
                    candidate_sl = current_price + (atr * 2.0)
            
            if is_long:
                new_sl = max(current_sl, candidate_sl)
            else:
                new_sl = min(current_sl, candidate_sl)

        elif stage == TrailStage.SWING:
            # Stage 3: Aggressive swing trail
            if is_long:
                candidate_sl = current_price - (atr * config.swing_atr_mult)
                new_sl = max(current_sl, candidate_sl)
            else:
                candidate_sl = current_price + (atr * config.swing_atr_mult)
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
        """
        Get detailed stage information for display.
        
        Args:
            model_name: Name of the trading model
            entry_price: Trade entry price
            current_price: Current market price
            initial_sl: Initial stop loss price
            is_long: True for long, False for short
        
        Returns:
            Dict with stage info
        """
        config = self.get_config(model_name)
        r_mult = self.compute_r_multiple(entry_price, current_price, initial_sl, is_long)
        stage = self.get_trail_stage(r_mult, config)

        stage_names = {
            TrailStage.INITIAL: "Initial (No Trail)",
            TrailStage.BREAKEVEN: "Breakeven (Risk-Free)",
            TrailStage.MIDPOINT: "HTF Midpoint Trail",
            TrailStage.SWING: "Swing Trail (Aggressive)",
        }

        return {
            "model": model_name,
            "r_multiple": round(r_mult, 2),
            "stage": stage.value,
            "stage_name": stage_names[stage],
            "next_stage_at": {
                TrailStage.INITIAL: f"{config.be_trigger_r}R → Breakeven",
                TrailStage.BREAKEVEN: f"{config.midpoint_trigger_r}R → Midpoint",
                TrailStage.MIDPOINT: f"{config.swing_trigger_r}R → Swing",
                TrailStage.SWING: "Max stage reached",
            }[stage],
            "config": {
                "be_trigger": config.be_trigger_r,
                "midpoint_trigger": config.midpoint_trigger_r,
                "swing_trigger": config.swing_trigger_r,
                "swing_atr_mult": config.swing_atr_mult,
            }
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
    """
    Quick trailing SL calculation using default config.
    
    Returns new stop loss price.
    """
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
