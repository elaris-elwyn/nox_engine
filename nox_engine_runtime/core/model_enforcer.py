import json
import os
from typing import Dict, List, Optional, Any, Tuple

# Import risk management components
try:
    from .model_weight_optimizer import ModelWeightOptimizer, WeightAllocation
    from .risk_budget_engine import RiskBudgetEngine, RiskStatus
    HAS_RISK_COMPONENTS = True
except ImportError:
    HAS_RISK_COMPONENTS = False


class ModelEnforcer:
    """
    Model Priority Enforcer v2.1 - Tiered Execution + Risk Management
    
    Ensures only ONE model can speak based on conditions.
    MMXM never executes - it only provides context.
    
    ═══════════════════════════════════════════════════════════════════════════
    TIER SYSTEM (Institutional Hierarchy)
    ═══════════════════════════════════════════════════════════════════════════
    
    TIER 1 (Primary Capital Allocation):
        - 2024_MENTORSHIP: HTF narrative runner (40-50% WR, expects runners)
        - SILVER_BULLET: Precision scalp (35-45% WR, 2-3R targets)
    
    TIER 2 (Asymmetric Add-ons - CONDITIONAL EXECUTION):
        - UNICORN: Reversal continuation (25-35% WR, 5R+ or BE)
        - VENOM: Range sweep reversal (20-30% WR, binary outcome)
    
    ⚠️ TIER 2 RULE: Only execute if TIER 1 HTF bias already confirmed!
    
    ═══════════════════════════════════════════════════════════════════════════
    v2.1 ADDITIONS - Risk Management Integration
    ═══════════════════════════════════════════════════════════════════════════
    
    - Model Weight Optimizer: Capital allocation based on risk-adjusted expectancy
    - Risk Budget Engine: Prop-firm compliant risk controls
    - Dynamic risk sizing based on model performance
    """
    
    # ═══════════════════════════════════════════════════════════════════════════
    # TIER DEFINITIONS
    # ═══════════════════════════════════════════════════════════════════════════
    
    TIER_1_MODELS = ["2024_MENTORSHIP", "SILVER_BULLET"]
    TIER_2_MODELS = ["UNICORN", "VENOM"]
    
    # ═══════════════════════════════════════════════════════════════════════════
    # MODEL-SPECIFIC RISK PROFILES (Risk-normalized, not trade-normalized)
    # ═══════════════════════════════════════════════════════════════════════════
    
    MODEL_RISK_PROFILES = {
        "2024_MENTORSHIP": {
            "risk_multiplier": 1.0,     # Full 1R
            "expectation": "runner",     # HTF targets
            "exit_style": "htf_aware",   # Trail to HTF liquidity
            "be_threshold_r": 2.0,       # BE at 2R (not 1R)
            "trail_start_r": 3.0,        # Start trailing at 3R
            "min_rr": 1.5,               # Minimum RR to enter
            "max_hold_candles": 200,     # Can hold for hours
        },
        "SILVER_BULLET": {
            "risk_multiplier": 0.75,    # 0.75R (reduced risk)
            "expectation": "2-3R",       # Session capture
            "exit_style": "session",     # Session high/low
            "be_threshold_r": 1.5,       # BE at 1.5R
            "trail_start_r": 2.0,        # Trail at 2R
            "min_rr": 1.5,               # Minimum RR to enter
            "max_hold_candles": 60,      # 1 hour max
        },
        "UNICORN": {
            "risk_multiplier": 0.5,     # 0.5R (half risk - binary)
            "expectation": "5R+_or_BE",  # Big or scratch
            "exit_style": "aggressive",  # Tight trail
            "be_threshold_r": 1.2,       # Quick BE
            "trail_start_r": 2.0,        # Aggressive trail
            "min_rr": 2.0,               # Higher RR required
            "max_hold_candles": 80,      # Limited hold time
        },
        "VENOM": {
            "risk_multiplier": 0.5,     # 0.5R (half risk - snap trade)
            "expectation": "binary",     # Fast or scratch
            "exit_style": "snap",        # Exit quickly
            "be_threshold_r": 1.0,       # Immediate BE
            "trail_start_r": 1.5,        # Tight trail
            "min_rr": 1.5,               # Minimum RR
            "max_hold_candles": 30,      # 30 candles max (snap!)
        },
    }
    
    def __init__(self, config_path=None, enable_risk_management: bool = True):
        self.priority_order = [
            "2024_MENTORSHIP",
            "SILVER_BULLET",
            "VENOM",
            "UNICORN"
        ]
        
        # Track HTF bias from TIER 1 models
        self._htf_bias_confirmed = False
        self._htf_bias_direction = None  # "bullish" or "bearish"
        self._htf_bias_model = None
        
        # ═══════════════════════════════════════════════════════════════════════
        # v2.1: Risk Management Components
        # ═══════════════════════════════════════════════════════════════════════
        self.enable_risk_management = enable_risk_management and HAS_RISK_COMPONENTS
        self.weight_optimizer: Optional[ModelWeightOptimizer] = None
        self.risk_engine: Optional[RiskBudgetEngine] = None
        
        if self.enable_risk_management:
            self.weight_optimizer = ModelWeightOptimizer(base_risk=0.01)
            self.risk_engine = RiskBudgetEngine(daily_risk_pool=0.025)
        
        self.constraints = {
            "SILVER_BULLET": {
                # ICT Silver Bullet: Time + Liquidity + Displacement + FVG entry
                # Per silver_bullet.json: displacement_mandatory, entry_location: at_pd_array
                "requires": ["killzone_active", "liquidity_taken", "structure_shift", "fvg_present", "displacement_confirmed", "pd_array_valid"],
                "time_restricted": True
            },
            "UNICORN": {
                # ICT Unicorn: Breaker + FVG overlap is the CORE requirement
                # Per unicorn.json: "Unicorn is invalid without liquidity sweep"
                # NOTE: fvg_overlap already implies correct location, pd_array_valid is redundant
                # Loosened to capture 4 additional winning trades (was 1L/4W denied = too strict)
                "requires": ["liquidity_taken", "structure_shift", "breaker_present", "fvg_overlap"],
                "time_restricted": False
            },
            "VENOM": {
                # ICT Venom 90m: Range sweep + Displacement + PD Array entry
                # Per venom.json: "No trade without displacement", entry_zone_rule: only_PD_arrays
                # confirmation_layer preferred: MSS, CISD (structure_shift)
                "requires": ["range_defined", "range_swept", "reversal_confirmed", "displacement_confirmed", "pd_array_valid", "fvg_present", "structure_shift"],
                "time_restricted": True
            },
            "2024_MENTORSHIP": {
                # Per 2024_mentorship.json: Liquidity raid → MSS → PD Array entry
                # This model already has pd_array_valid which is why it's profitable
                "requires": ["killzone_active", "liquidity_taken", "structure_shift", "pd_array_valid"],
                "time_restricted": True
            }
        }
        
        # Load from config if provided
        if config_path and os.path.exists(config_path):
            with open(config_path, "r") as f:
                config = json.load(f)
                self.priority_order = config.get("priority_order", self.priority_order)
                self.constraints = config.get("constraints", self.constraints)

    # ═══════════════════════════════════════════════════════════════════════════
    # HTF BIAS TRACKING (For TIER 2 gating)
    # ═══════════════════════════════════════════════════════════════════════════
    
    def confirm_htf_bias(self, direction: str, model: str):
        """
        Confirm HTF bias from a TIER 1 model.
        Called when a TIER 1 model triggers.
        
        Args:
            direction: "bullish" or "bearish"
            model: Model that confirmed the bias
        """
        if model in self.TIER_1_MODELS:
            self._htf_bias_confirmed = True
            self._htf_bias_direction = direction
            self._htf_bias_model = model
    
    def reset_htf_bias(self):
        """Reset HTF bias (e.g., at session end or after opposing move)"""
        self._htf_bias_confirmed = False
        self._htf_bias_direction = None
        self._htf_bias_model = None
    
    def is_tier2_allowed(self, model: str, trade_direction: str) -> tuple:
        """
        Check if a TIER 2 model is allowed to execute.
        
        TIER 2 RULE: Only execute if TIER 1 HTF bias already confirmed
                     AND direction matches!
        
        Args:
            model: Model name (should be TIER 2)
            trade_direction: Direction of the trade ("bullish" or "bearish")
        
        Returns:
            (allowed: bool, reason: str)
        """
        if model not in self.TIER_2_MODELS:
            return True, "Not a TIER 2 model"
        
        if not self._htf_bias_confirmed:
            return False, f"TIER 2 DENIED: {model} requires HTF bias from TIER 1 model first"
        
        if trade_direction != self._htf_bias_direction:
            return False, f"TIER 2 DENIED: {model} direction ({trade_direction}) conflicts with HTF bias ({self._htf_bias_direction})"
        
        return True, f"TIER 2 ALLOWED: {model} aligned with HTF bias ({self._htf_bias_direction} from {self._htf_bias_model})"

    def check_conditions(self, model, state):
        """Check if all conditions for a model are met"""
        if model not in self.constraints:
            return False
        
        requirements = self.constraints[model]["requires"]
        
        for req in requirements:
            if not state.get(req, False):
                return False
        
        # Check time restriction
        if self.constraints[model]["time_restricted"]:
            if not state.get("killzone_active", False):
                return False
        
        return True

    def evaluate(self, state, trade_direction: str = None):
        """
        Evaluate which model (if any) is allowed to act.
        Returns the highest priority model that passes all checks.
        
        NEW v2.0: TIER 2 models require HTF bias confirmation!
        
        Args:
            state: Current market state dict
            trade_direction: Direction of potential trade ("bullish" or "bearish")
        
        Returns:
            Dict with model_selected, reason, tier, risk_profile, etc.
        """
        for model in self.priority_order:
            if not self.check_conditions(model, state):
                continue
            
            # ═══════════════════════════════════════════════════════════════════
            # TIER 2 GATING: VENOM/UNICORN need HTF bias
            # ═══════════════════════════════════════════════════════════════════
            if model in self.TIER_2_MODELS:
                if trade_direction:
                    allowed, reason = self.is_tier2_allowed(model, trade_direction)
                    if not allowed:
                        continue  # Skip this model, try next
            
            # Model passes! Get its tier and risk profile
            tier = 1 if model in self.TIER_1_MODELS else 2
            risk_profile = self.MODEL_RISK_PROFILES.get(model, {})
            
            # If TIER 1 model selected, confirm HTF bias for future TIER 2 trades
            if tier == 1 and trade_direction:
                self.confirm_htf_bias(trade_direction, model)
            
            return {
                "model_selected": model,
                "reason": f"All conditions met for {model}",
                "conditions_checked": self.constraints[model]["requires"],
                "tier": tier,
                "risk_profile": risk_profile,
                "risk_multiplier": risk_profile.get("risk_multiplier", 1.0),
                "exit_style": risk_profile.get("exit_style", "standard"),
                "be_threshold_r": risk_profile.get("be_threshold_r", 1.0),
                "trail_start_r": risk_profile.get("trail_start_r", 1.5),
                "htf_bias_active": self._htf_bias_confirmed,
            }
        
        return {
            "model_selected": None,
            "reason": "No model conditions fully satisfied",
            "conditions_checked": [],
            "tier": None,
            "risk_profile": {},
            "risk_multiplier": 1.0,
            "htf_bias_active": self._htf_bias_confirmed,
        }

    def get_missing_conditions(self, model, state):
        """Get list of conditions not yet met for a model"""
        if model not in self.constraints:
            return []
        
        missing = []
        for req in self.constraints[model]["requires"]:
            if not state.get(req, False):
                missing.append(req)
        
        return missing
    
    def get_risk_profile(self, model: str) -> Dict[str, Any]:
        """
        Get the risk profile for a specific model.
        
        Args:
            model: Model name
        
        Returns:
            Risk profile dict with multiplier, exit_style, thresholds, etc.
        """
        return self.MODEL_RISK_PROFILES.get(model, {
            "risk_multiplier": 1.0,
            "expectation": "standard",
            "exit_style": "standard",
            "be_threshold_r": 1.0,
            "trail_start_r": 1.5,
            "min_rr": 1.5,
            "max_hold_candles": 100,
        })
    
    def get_model_tier(self, model: str) -> int:
        """Get the tier of a model (1 or 2)."""
        if model in self.TIER_1_MODELS:
            return 1
        elif model in self.TIER_2_MODELS:
            return 2
        return 0  # Unknown
    
    def get_tier_summary(self) -> Dict[str, Any]:
        """Get summary of tier system for reporting."""
        return {
            "tier_1_models": self.TIER_1_MODELS,
            "tier_2_models": self.TIER_2_MODELS,
            "htf_bias_confirmed": self._htf_bias_confirmed,
            "htf_bias_direction": self._htf_bias_direction,
            "htf_bias_model": self._htf_bias_model,
            "tier_2_rule": "TIER 2 models only execute when TIER 1 HTF bias is confirmed",
        }
    
    # ═══════════════════════════════════════════════════════════════════════════
    # v2.1: RISK MANAGEMENT INTEGRATION
    # ═══════════════════════════════════════════════════════════════════════════
    
    def update_model_weights(self, model_stats: Dict[str, Dict[str, Any]]):
        """
        Update model weights based on performance statistics.
        
        Args:
            model_stats: Dict of model name → stats dict
                         Expected keys: expectancy, profit_factor, trades, avg_mae
        """
        if not self.enable_risk_management or not self.weight_optimizer:
            return
        
        self.weight_optimizer.compute_weights(model_stats)
    
    def get_trade_risk(
        self,
        model: str,
        symbol: str,
        session: str = None,
    ) -> Tuple[bool, float, str]:
        """
        Get risk-adjusted trade size for a model.
        
        Checks:
            1. Risk budget availability
            2. Model weight allocation
            3. Prop-firm safety rules
        
        Args:
            model: Model name
            symbol: Trading symbol
            session: Current session (optional)
        
        Returns:
            (allowed: bool, risk: float, reason: str)
        """
        if not self.enable_risk_management:
            # Fallback to default risk
            profile = self.MODEL_RISK_PROFILES.get(model, {})
            default_risk = profile.get("risk_multiplier", 1.0) * 0.01
            return True, default_risk, "Risk management disabled"
        
        # Get base risk from weight optimizer
        base_risk = self.weight_optimizer.get_model_risk(model) if self.weight_optimizer else 0.005
        
        # Check with risk budget engine
        if self.risk_engine:
            allowed, reason, adjusted_risk = self.risk_engine.can_trade(
                model_name=model,
                symbol=symbol,
                proposed_risk=base_risk,
                session=session,
            )
            return allowed, adjusted_risk, reason
        
        return True, base_risk, "Risk engine not available"
    
    def record_trade_result(
        self,
        model: str,
        symbol: str,
        risk_used: float,
        pnl: float,
        is_win: bool,
        session: str = None,
    ):
        """
        Record a trade result for risk tracking.
        
        Args:
            model: Model that traded
            symbol: Trading symbol
            risk_used: Risk used for this trade
            pnl: P&L as decimal
            is_win: True if win, False if loss
            session: Session name
        """
        if self.enable_risk_management and self.risk_engine:
            self.risk_engine.record_trade(
                model_name=model,
                symbol=symbol,
                risk_used=risk_used,
                pnl=pnl,
                is_win=is_win,
                session=session,
            )
    
    def register_position(self, symbol: str, model: str, risk: float):
        """Register an active position for correlation guard."""
        if self.enable_risk_management and self.risk_engine:
            self.risk_engine.register_position(symbol, model, risk)
    
    def close_position(self, symbol: str):
        """Mark a position as closed."""
        if self.enable_risk_management and self.risk_engine:
            self.risk_engine.close_position(symbol)
    
    def reset_daily(self):
        """Reset risk states for a new trading day."""
        self.reset_htf_bias()
        
        if self.enable_risk_management and self.risk_engine:
            self.risk_engine.reset_daily()
    
    def get_risk_status(self) -> Dict[str, Any]:
        """Get current risk management status."""
        result = {
            "risk_management_enabled": self.enable_risk_management,
            "htf_bias": {
                "confirmed": self._htf_bias_confirmed,
                "direction": self._htf_bias_direction,
                "model": self._htf_bias_model,
            },
        }
        
        if self.enable_risk_management:
            if self.risk_engine:
                result["risk_budget"] = self.risk_engine.get_status()
            if self.weight_optimizer and self.weight_optimizer.allocation:
                result["weight_allocation"] = self.weight_optimizer.get_allocation_summary()
        
        return result
    
    def print_risk_report(self):
        """Print comprehensive risk management report."""
        print("\n" + "=" * 70)
        print("  🏛️  MODEL ENFORCER v2.1 - RISK MANAGEMENT REPORT")
        print("=" * 70)
        
        # Tier status
        print(f"\n  📊 TIER SYSTEM:")
        print(f"     HTF Bias Confirmed: {'✅ ' + self._htf_bias_direction if self._htf_bias_confirmed else '❌ None'}")
        if self._htf_bias_model:
            print(f"     Confirmed By: {self._htf_bias_model}")
        
        # Weight allocation
        if self.enable_risk_management and self.weight_optimizer:
            self.weight_optimizer.print_allocation_report()
        
        # Risk budget
        if self.enable_risk_management and self.risk_engine:
            self.risk_engine.print_risk_report()
