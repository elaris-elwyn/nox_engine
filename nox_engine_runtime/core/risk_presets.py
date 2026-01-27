"""
Risk Presets v2 - Prop-Firm Compliant Risk Management

Based on institutional risk constraints from quantitative risk literature.

Two primary phases:
    1. EVALUATION - Pass the challenge (strict, survival mode)
    2. FUNDED - Professional growth (balanced, runners allowed)

Key Insight:
    Prop firms don't care about winrate.
    They care about:
        - Max drawdown
        - Loss clustering
        - Risk discipline
        
    40% WR with 3.0R avg = SAME expectancy as 70% WR with 1.5R avg
    But FAR better downside protection.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, Optional


class RiskPhase(Enum):
    """Trading phase determines risk parameters."""
    EVALUATION = "evaluation"  # Pass the challenge - STRICT
    FUNDED = "funded"          # Consistent growth - BALANCED
    SCALING = "scaling"        # Maximize returns - AGGRESSIVE


@dataclass
class RiskPresetV2:
    """
    Prop-firm compliant risk configuration v3.1.2.
    
    Designed using institutional risk constraints:
        - Evaluation: Survive + show consistency
        - Funded: Equity curve slope, not hit rate
    
    Attributes:
        name: Preset identifier
        risk_per_trade: % of account per trade
        max_daily_loss: Max daily drawdown allowed
        max_trades_per_day: Daily trade limit
        min_rr_required: Minimum R:R to take trade
        no_trade_after_loss: Stop trading after first loss
        hold_runners: Allow runners to session targets
        scale_in_allowed: Allow adding to winners
        partial_tp: Allow partial take profit
        max_positions: Max concurrent positions
        max_weekly_loss: Weekly drawdown limit
    """
    name: str
    risk_per_trade: float
    max_daily_loss: float
    max_trades_per_day: int
    min_rr_required: float
    no_trade_after_loss: bool
    hold_runners: bool
    scale_in_allowed: bool = False
    partial_tp: bool = False
    max_positions: int = 1
    max_weekly_loss: float = 3.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "risk_per_trade": self.risk_per_trade,
            "max_daily_loss": self.max_daily_loss,
            "max_trades_per_day": self.max_trades_per_day,
            "min_rr_required": self.min_rr_required,
            "no_trade_after_loss": self.no_trade_after_loss,
            "hold_runners": self.hold_runners,
            "scale_in_allowed": self.scale_in_allowed,
            "partial_tp": self.partial_tp,
            "max_positions": self.max_positions,
            "max_weekly_loss": self.max_weekly_loss,
        }


# =============================================================================
# PRESET DEFINITIONS (Prop-Firm Optimized)
# =============================================================================

# 🏦 EVALUATION PHASE - Pass the Challenge
# Goal: Survive + show consistency
EVALUATION_PRESET = RiskPresetV2(
    name="evaluation",
    risk_per_trade=0.25,         # 0.25% per trade (4 losses = 1% DD)
    max_daily_loss=1.0,          # 1% max daily
    max_trades_per_day=2,        # Maximum 2 trades/day
    min_rr_required=2.0,         # Only 2R+ setups
    no_trade_after_loss=True,    # Stop after first loss
    hold_runners=True,           # Let winners run
    scale_in_allowed=False,      # No scaling
    partial_tp=False,            # No partials
    max_positions=1,             # Single position only
    max_weekly_loss=2.5,         # 2.5% weekly max
)

# 🏦 FUNDED PHASE - Professional Growth
# Goal: Equity curve slope, not hit rate
FUNDED_PRESET = RiskPresetV2(
    name="funded",
    risk_per_trade=0.5,          # 0.5% per trade
    max_daily_loss=2.0,          # 2% max daily
    max_trades_per_day=3,        # 3 trades/day
    min_rr_required=1.5,         # 1.5R+ setups allowed
    no_trade_after_loss=False,   # Can continue after loss
    hold_runners=True,           # Let winners run
    scale_in_allowed=True,       # Can scale into winners
    partial_tp=False,            # No partials (let it run)
    max_positions=2,             # Up to 2 positions
    max_weekly_loss=4.0,         # 4% weekly max
)

# 🏦 SCALING PHASE - Maximize Returns
# Goal: Maximize R with controlled risk
SCALING_PRESET = RiskPresetV2(
    name="scaling",
    risk_per_trade=0.75,         # 0.75% per trade
    max_daily_loss=2.5,          # 2.5% max daily
    max_trades_per_day=4,        # 4 trades/day
    min_rr_required=1.5,         # 1.5R+ setups
    no_trade_after_loss=False,   # Continue after loss
    hold_runners=True,           # Let winners run
    scale_in_allowed=True,       # Scale into winners
    partial_tp=False,            # No partials
    max_positions=2,             # 2 positions
    max_weekly_loss=5.0,         # 5% weekly max
)


# Preset registry
PRESETS_V3_1_2: Dict[str, RiskPresetV2] = {
    "evaluation": EVALUATION_PRESET,
    "funded": FUNDED_PRESET,
    "scaling": SCALING_PRESET,
}


def get_preset_v2(phase: str) -> RiskPresetV2:
    """Get risk preset v2 by phase name."""
    if phase not in PRESETS_V3_1_2:
        raise ValueError(f"Unknown preset: {phase}. Options: {list(PRESETS_V3_1_2.keys())}")
    return PRESETS_V3_1_2[phase]


# =============================================================================
# LEGACY COMPATIBILITY
# =============================================================================

@dataclass
class RiskPreset:
    """Legacy RiskPreset for backward compatibility."""
    name: str
    risk_per_trade: float
    max_daily_loss: float
    max_positions: int
    be_at_r: float
    trail_start_r: float
    max_trades_per_day: int
    max_weekly_loss: float = 3.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "risk_per_trade": self.risk_per_trade,
            "max_daily_loss": self.max_daily_loss,
            "max_positions": self.max_positions,
            "be_at_r": self.be_at_r,
            "trail_start_r": self.trail_start_r,
            "max_trades_per_day": self.max_trades_per_day,
            "max_weekly_loss": self.max_weekly_loss,
        }


# Legacy presets
CONSERVATIVE_PRESET = RiskPreset(
    name="conservative",
    risk_per_trade=0.25,
    max_daily_loss=1.0,
    max_positions=1,
    be_at_r=0.8,
    trail_start_r=1.5,
    max_trades_per_day=2,
    max_weekly_loss=2.5,
)

STANDARD_PRESET = RiskPreset(
    name="standard",
    risk_per_trade=0.5,
    max_daily_loss=1.5,
    max_positions=2,
    be_at_r=1.0,
    trail_start_r=1.5,
    max_trades_per_day=3,
    max_weekly_loss=3.5,
)

AGGRESSIVE_PRESET = RiskPreset(
    name="aggressive",
    risk_per_trade=0.75,
    max_daily_loss=2.0,
    max_positions=2,
    be_at_r=1.2,
    trail_start_r=1.8,
    max_trades_per_day=3,
    max_weekly_loss=4.0,
)

PRESETS: Dict[str, RiskPreset] = {
    "conservative": CONSERVATIVE_PRESET,
    "standard": STANDARD_PRESET,
    "aggressive": AGGRESSIVE_PRESET,
}


def get_preset(phase: str) -> RiskPreset:
    """Get legacy risk preset by phase name."""
    if phase not in PRESETS:
        raise ValueError(f"Unknown preset: {phase}. Options: {list(PRESETS.keys())}")
    return PRESETS[phase]


# =============================================================================
# RISK CONTROLLER v2
# =============================================================================

class RiskControllerV2:
    """
    Manages daily/weekly risk limits with prop-firm rules.
    
    Key Features:
        - no_trade_after_loss enforcement
        - Min RR requirement checking
        - Scale-in permission tracking
    
    Usage:
        controller = RiskControllerV2(get_preset_v2("evaluation"))
        
        if controller.can_trade(setup_rr=2.5):
            # Take trade
            controller.record_trade(result_r=-1.0)
        
        # After loss in evaluation mode, no more trades today
        controller.can_trade()  # False
    """
    
    def __init__(self, preset: RiskPresetV2):
        self.preset = preset
        self.daily_pnl: float = 0.0
        self.weekly_pnl: float = 0.0
        self.daily_trades: int = 0
        self.open_positions: int = 0
        self.had_loss_today: bool = False
        self.runner_active: bool = False
    
    def can_trade(self, setup_rr: float = 2.0) -> bool:
        """
        Check if new trade is allowed.
        
        Args:
            setup_rr: Expected R:R of the setup
        
        Returns:
            True if trade allowed, False otherwise
        """
        # Daily/weekly limits
        if self.is_daily_limit_hit():
            return False
        if self.is_weekly_limit_hit():
            return False
        
        # Trade count limit
        if self.daily_trades >= self.preset.max_trades_per_day:
            return False
        
        # Position limit
        if self.open_positions >= self.preset.max_positions:
            return False
        
        # no_trade_after_loss rule
        if self.preset.no_trade_after_loss and self.had_loss_today:
            return False
        
        # Min RR requirement
        if setup_rr < self.preset.min_rr_required:
            return False
        
        return True
    
    def can_scale_in(self) -> bool:
        """Check if scaling into winner is allowed."""
        if not self.preset.scale_in_allowed:
            return False
        if self.open_positions >= self.preset.max_positions:
            return False
        return True
    
    def can_hold_runner(self) -> bool:
        """Check if runner position is allowed."""
        return self.preset.hold_runners
    
    def is_daily_limit_hit(self) -> bool:
        """Check if daily loss limit is hit."""
        return self.daily_pnl <= -self.preset.max_daily_loss
    
    def is_weekly_limit_hit(self) -> bool:
        """Check if weekly loss limit is hit."""
        return self.weekly_pnl <= -self.preset.max_weekly_loss
    
    def record_trade(self, result_r: float):
        """
        Record trade result.
        
        Args:
            result_r: R-multiple result (negative = loss)
        """
        pnl_pct = result_r * self.preset.risk_per_trade
        self.daily_pnl += pnl_pct
        self.weekly_pnl += pnl_pct
        self.daily_trades += 1
        
        if result_r < 0:
            self.had_loss_today = True
    
    def open_position(self):
        """Mark position as opened."""
        self.open_positions += 1
    
    def close_position(self):
        """Mark position as closed."""
        self.open_positions = max(0, self.open_positions - 1)
    
    def set_runner_active(self, active: bool = True):
        """Mark runner as active/inactive."""
        self.runner_active = active
    
    def reset_daily(self):
        """Reset daily counters (call at session start)."""
        self.daily_pnl = 0.0
        self.daily_trades = 0
        self.had_loss_today = False
        self.runner_active = False
    
    def reset_weekly(self):
        """Reset weekly counters (call at week start)."""
        self.weekly_pnl = 0.0
        self.reset_daily()
    
    def get_status(self) -> Dict[str, Any]:
        """Get current risk status."""
        return {
            "preset": self.preset.name,
            "daily_pnl": round(self.daily_pnl, 2),
            "weekly_pnl": round(self.weekly_pnl, 2),
            "daily_trades": self.daily_trades,
            "open_positions": self.open_positions,
            "had_loss_today": self.had_loss_today,
            "runner_active": self.runner_active,
            "can_trade": self.can_trade(),
            "can_scale_in": self.can_scale_in(),
            "daily_limit_hit": self.is_daily_limit_hit(),
            "weekly_limit_hit": self.is_weekly_limit_hit(),
        }
    
    def get_remaining_risk(self) -> Dict[str, float]:
        """Get remaining risk budget."""
        return {
            "daily_remaining": round(self.preset.max_daily_loss + self.daily_pnl, 2),
            "weekly_remaining": round(self.preset.max_weekly_loss + self.weekly_pnl, 2),
            "trades_remaining": max(0, self.preset.max_trades_per_day - self.daily_trades),
        }


# Legacy RiskController for backward compatibility
class RiskController:
    """Legacy RiskController - use RiskControllerV2 for new code."""
    
    def __init__(self, preset: RiskPreset):
        self.preset = preset
        self.daily_pnl = 0.0
        self.weekly_pnl = 0.0
        self.daily_trades = 0
        self.open_positions = 0
    
    def can_trade(self) -> bool:
        if self.is_daily_limit_hit():
            return False
        if self.is_weekly_limit_hit():
            return False
        if self.daily_trades >= self.preset.max_trades_per_day:
            return False
        if self.open_positions >= self.preset.max_positions:
            return False
        return True
    
    def is_daily_limit_hit(self) -> bool:
        return self.daily_pnl <= -self.preset.max_daily_loss
    
    def is_weekly_limit_hit(self) -> bool:
        return self.weekly_pnl <= -self.preset.max_weekly_loss
    
    def record_trade(self, result_r: float):
        pnl_pct = result_r * self.preset.risk_per_trade
        self.daily_pnl += pnl_pct
        self.weekly_pnl += pnl_pct
        self.daily_trades += 1
    
    def open_position(self):
        self.open_positions += 1
    
    def close_position(self):
        self.open_positions = max(0, self.open_positions - 1)
    
    def reset_daily(self):
        self.daily_pnl = 0.0
        self.daily_trades = 0
    
    def reset_weekly(self):
        self.weekly_pnl = 0.0
        self.reset_daily()
    
    def get_status(self) -> Dict[str, Any]:
        return {
            "preset": self.preset.name,
            "daily_pnl": round(self.daily_pnl, 2),
            "weekly_pnl": round(self.weekly_pnl, 2),
            "daily_trades": self.daily_trades,
            "open_positions": self.open_positions,
            "can_trade": self.can_trade(),
            "daily_limit_hit": self.is_daily_limit_hit(),
            "weekly_limit_hit": self.is_weekly_limit_hit(),
        }


# =============================================================================
# POSITION SIZE CALCULATOR
# =============================================================================

def calculate_position_size(
    account_balance: float,
    risk_preset: RiskPreset,
    stop_loss_points: float,
    point_value: float = 20.0,
    model_weight: float = 1.0,
    fsm_multiplier: float = 1.0,
) -> float:
    """
    Calculate position size in contracts (legacy).
    
    Args:
        account_balance: Account equity
        risk_preset: Risk preset to use
        stop_loss_points: Distance to SL in points
        point_value: Dollar value per point (NQ=$20, ES=$50)
        model_weight: Model expectancy weight (0.0-2.0)
        fsm_multiplier: FSM state multiplier (0.25-1.0)
    
    Returns:
        Number of contracts (may be fractional)
    """
    risk_amount = account_balance * (risk_preset.risk_per_trade / 100)
    adjusted_risk = risk_amount * model_weight * fsm_multiplier
    risk_per_contract = stop_loss_points * point_value
    contracts = adjusted_risk / risk_per_contract if risk_per_contract > 0 else 0
    return round(contracts, 2)


def calculate_position_size_v2(
    account_balance: float,
    risk_preset: RiskPresetV2,
    stop_loss_points: float,
    point_value: float = 20.0,
    model_weight: float = 1.0,
    fsm_multiplier: float = 1.0,
) -> float:
    """
    Calculate position size in contracts (v2).
    
    Args:
        account_balance: Account equity
        risk_preset: RiskPresetV2 to use
        stop_loss_points: Distance to SL in points
        point_value: Dollar value per point (NQ=$20, ES=$50)
        model_weight: Model EV weight (0.5-2.0)
        fsm_multiplier: FSM state multiplier (0.25-1.0)
    
    Returns:
        Number of contracts (may be fractional)
    """
    risk_amount = account_balance * (risk_preset.risk_per_trade / 100)
    adjusted_risk = risk_amount * model_weight * fsm_multiplier
    risk_per_contract = stop_loss_points * point_value
    contracts = adjusted_risk / risk_per_contract if risk_per_contract > 0 else 0
    return round(contracts, 2)
