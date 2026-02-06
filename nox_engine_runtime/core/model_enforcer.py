import json
import os
from typing import Dict, List, Optional, Any, Tuple

# Import risk management components
try:
    from .model_weight_optimizer import ModelWeightOptimizer
    from .risk_budget_engine import RiskBudgetEngine
    HAS_RISK_COMPONENTS = True
except ImportError:
    ModelWeightOptimizer = None  # type: ignore
    RiskBudgetEngine = None  # type: ignore
    HAS_RISK_COMPONENTS = False


class ModelEnforcer:
    """
    Model Priority Enforcer v3.1.2 - Locked Model Set + Hard Trade Limits
    
    Ensures only ONE model can speak based on conditions.
    MMXM never executes - it only provides context.
    
    ═══════════════════════════════════════════════════════════════════════════
    v3.1.2 - FINAL LOCKED MODEL SET (January 2026)
    ═══════════════════════════════════════════════════════════════════════════
    
    ACTIVE MODELS (LOCKED):
        - 2024_MENTORSHIP: Primary execution (runner exits)
        - SILVER_BULLET: Secondary execution (fixed TP)
    
    DISABLED MODELS (REMOVED):
        - UNICORN ❌ (statistical noise, inconsistent)
        - VENOM ❌ (too complex, edge dilution)
        - MMXM ❌ (context only, never executes)
    
    ═══════════════════════════════════════════════════════════════════════════
    HARD TRADE LIMITS (NON-NEGOTIABLE)
    ═══════════════════════════════════════════════════════════════════════════
    
    MAX_TRADES_PER_SESSION = 1
    MAX_TRADES_PER_DAY = 2
    
    ═══════════════════════════════════════════════════════════════════════════
    DYNAMIC RR FILTER
    ═══════════════════════════════════════════════════════════════════════════
    
    2024_MENTORSHIP: min RR = 2.0 (expects runners)
    SILVER_BULLET: min RR = 1.8 (precision scalp)
    """
    
    # ═══════════════════════════════════════════════════════════════════════════
    # LOCKED MODEL SET (v3.1.2)
    # ═══════════════════════════════════════════════════════════════════════════
    
    ENABLED_MODELS = ["2024_MENTORSHIP"]
    DISABLED_MODELS = ["UNICORN", "VENOM", "MMXM","SILVER_BULLET"]
    
    # ═══════════════════════════════════════════════════════════════════════════
    # HARD TRADE LIMITS (REMOVED per copilot_context)
    # ═══════════════════════════════════════════════════════════════════════════
    
    MAX_TRADES_PER_SESSION = None  # Allow multiple
    MAX_TRADES_PER_DAY = None      # Allow multiple
    
    # ═══════════════════════════════════════════════════════════════════════════
    # MODEL-SPECIFIC RISK PROFILES (v3.1.2 - Cleaned)
    # ═══════════════════════════════════════════════════════════════════════════
    
    MODEL_RISK_PROFILES = {
        "2024_MENTORSHIP": {
            "risk_multiplier": 1.0,      # Full 1R
            "expectation": "runner",      # HTF targets, let it run
            "exit_style": "htf_trailing", # HTF-aware trailing only
            "be_threshold_r": 1.0,        # BE at 1R
            "trail_start_r": 2.0,         # No trail until 2R
            "partial_at_r": 3.0,          # Optional partial at 3R
            "min_rr": 2.0,                # ⚠️ STRICT: Min RR = 2.0
            "max_hold_candles": 200,      # Can hold for hours
        },
        "SILVER_BULLET": {
            "risk_multiplier": 0.75,     # 0.75R (reduced risk)
            "expectation": "2-3R_fixed",  # Fixed TP, no runners
            "exit_style": "fixed_tp",     # NO trailing, just TP
            "be_threshold_r": 1.5,        # BE + Partial at 1.5R
            "partial_at_r": 1.5,          # Take 50% at 1.5R
            "tp_at_r": 2.5,               # Hard TP at 2.5R
            "min_rr": 2.0,                # ⚠️ STRICT: Min RR = 2.0 (per copilot_context)
            "max_hold_candles": 60,       # 1 hour max
        },
    }
    
    # Legacy definitions for backward compatibility
    TIER_1_MODELS = ENABLED_MODELS
    TIER_2_MODELS = []  # DISABLED
    
    def __init__(self, config_path=None, enable_risk_management: bool = True):
        # v3.1.2: Only enabled models in priority order
        self.priority_order = self.ENABLED_MODELS.copy()
        
        # v3.1.2: Trade counting for hard limits
        self._trades_today = 0
        self._trades_this_session = 0
        self._current_session = None
        
        # Track HTF bias from TIER 1 models
        self._htf_bias_confirmed = False
        self._htf_bias_direction = None  # "bullish" or "bearish"
        self._htf_bias_model = None
        
        # ═══════════════════════════════════════════════════════════════════════
        # v2.1: Risk Management Components
        # ═══════════════════════════════════════════════════════════════════════
        self.enable_risk_management = enable_risk_management and HAS_RISK_COMPONENTS
        self.weight_optimizer: Optional[Any] = None
        self.risk_engine: Optional[Any] = None
        self._model_weights: Dict[str, float] = {}  # Store computed weights
        
        if self.enable_risk_management and ModelWeightOptimizer is not None and RiskBudgetEngine is not None:
            self.weight_optimizer = ModelWeightOptimizer(min_trades=20)
            self.risk_engine = RiskBudgetEngine(daily_risk_pool=0.025)
        
        # v3.1.2: Only constraints for ENABLED models
        self.constraints = {
            "SILVER_BULLET": {
                # ICT Silver Bullet: Time + Liquidity + Displacement + FVG entry
                "requires": ["killzone_active", "liquidity_taken", "structure_shift", "fvg_present", "displacement_confirmed", "pd_array_valid"],
                "time_restricted": True
            },
            "2024_MENTORSHIP": {
                # Per 2024_mentorship.json: Liquidity raid → MSS → PD Array entry
                "requires": ["killzone_active", "liquidity_taken", "structure_shift", "pd_array_valid"],
                "time_restricted": True
            }
            # UNICORN and VENOM REMOVED - no longer in constraints
        }
        
        # Load from config if provided
        if config_path and os.path.exists(config_path):
            with open(config_path, "r") as f:
                config = json.load(f)
                # Only allow enabled models even from config
                loaded_order = config.get("priority_order", self.priority_order)
                self.priority_order = [m for m in loaded_order if m in self.ENABLED_MODELS]
                self.constraints = config.get("constraints", self.constraints)
    
    # ═══════════════════════════════════════════════════════════════════════════
    # v3.1.2: HARD TRADE LIMITS
    # ═══════════════════════════════════════════════════════════════════════════
    
    def can_take_trade(self, session: Optional[str] = None) -> tuple:
        """
        Check if trade is allowed under hard limits.
        
        Returns:
            (allowed: bool, reason: str)
        """
        if self.MAX_TRADES_PER_DAY is not None and self._trades_today >= self.MAX_TRADES_PER_DAY:
            return False, f"MAX_DAILY_REACHED: {self._trades_today}/{self.MAX_TRADES_PER_DAY} trades today"
        
        if session and session == self._current_session:
            if self.MAX_TRADES_PER_SESSION is not None and self._trades_this_session >= self.MAX_TRADES_PER_SESSION:
                return False, f"MAX_SESSION_REACHED: {self._trades_this_session}/{self.MAX_TRADES_PER_SESSION} trades this session"
        
        return True, "Trade allowed"
    
    def register_trade(self, session: Optional[str] = None):
        """Register that a trade was taken."""
        self._trades_today += 1
        
        if session != self._current_session:
            self._current_session = session
            self._trades_this_session = 1
        else:
            self._trades_this_session += 1
    
    def reset_trade_limits(self):
        """Reset daily counters (call at start of new day)."""
        self._trades_today = 0
        self._trades_this_session = 0
        self._current_session = None
        self.reset_htf_bias()
    
    def reset_session(self):
        """Reset session counter (call at start of new session)."""
        self._trades_this_session = 0
        self._current_session = None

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

    # ═══════════════════════════════════════════════════════════════════════════
    # CONTEXT-AWARE MODEL SELECTION (v3.2.0)
    # ═══════════════════════════════════════════════════════════════════════════
    # SILVER_BULLET and 2024_MENTORSHIP are not competitors.
    # They are different tools for different moments.
    #
    # SILVER_BULLET: High precision, time-boxed, displacement + FVG, explosive moves
    # 2024_MENTORSHIP: Structural, session-wide, runner-focused, asymmetric expansion
    # ═══════════════════════════════════════════════════════════════════════════
    
    def is_silver_bullet_window(self, time_ctx: Optional[Dict[str, Any]]) -> bool:
        """
        Check if current time is within SILVER_BULLET eligibility windows.
        
        SILVER_BULLET is ONLY eligible inside its specific time windows:
            - 10:00 – 11:00 NY (NY_AM precision window)
            - 14:00 – 15:00 NY (NY_PM precision window)
        
        Outside these windows → SILVER_BULLET is not evaluated at all.
        
        Args:
            time_ctx: Time context dict with session, killzone, hour, time_str
        
        Returns:
            True if inside SILVER_BULLET window
        """
        if time_ctx is None:
            return False
        
        session = time_ctx.get("session")
        killzone = time_ctx.get("killzone")
        
        # Must be NY session
        if session != "NY":
            return False
        
        # Must be in NY_AM or NY_PM killzone
        if killzone not in ["NY_AM", "NY_PM"]:
            return False
        
        # Extract hour from time_str (format: "HH:MM")
        time_str = time_ctx.get("time_str", "")
        try:
            hour = int(time_str.split(":")[0])
        except (ValueError, IndexError):
            return False
        
        # Check specific SILVER_BULLET windows (NY time / UTC depending on timezone_mode)
        # NY_AM window: 10:00 - 11:00
        # NY_PM window: 14:00 - 15:00
        # Note: For UTC mode, these map to 14:30-16:00 and 18:30-20:00
        # We check killzone which already handles timezone conversion
        
        if killzone == "NY_AM":
            # In NY_AM killzone, SILVER_BULLET window is the second half (10-11 AM ET)
            # UTC: ~15:00-16:00, time_str will reflect timezone_mode
            return 10 <= hour < 11 or 15 <= hour < 16  # Support both ET and UTC
        
        if killzone == "NY_PM":
            # In NY_PM killzone, SILVER_BULLET window is 14:00-15:00 ET
            # UTC: ~19:00-20:00
            return 14 <= hour < 15 or 19 <= hour < 20  # Support both ET and UTC
        
        return False

    def evaluate(self, state, trade_direction: Optional[str] = None, time_ctx: Optional[Dict[str, Any]] = None):
        """
        Evaluate which model (if any) is allowed to act.
        
        v3.2.0 CONTEXT-AWARE MODEL SELECTION:
            1. SILVER_BULLET is ONLY evaluated in its time windows (10-11 AM, 2-3 PM NY)
            2. 2024_MENTORSHIP is the default everywhere else
            3. They are not competitors - different tools for different moments
        
        Args:
            state: Current market state dict
            trade_direction: Direction of potential trade ("bullish" or "bearish")
            time_ctx: Time context from TimeEngine.evaluate() with session, killzone, time_str
        
        Returns:
            Dict with model_selected, reason, tier, risk_profile, etc.
        """
        
        # ═══════════════════════════════════════════════════════════════════════
        # STEP 1: SILVER_BULLET - Only in its specific time windows
        # ═══════════════════════════════════════════════════════════════════════
        if "SILVER_BULLET" in self.ENABLED_MODELS and self.is_silver_bullet_window(time_ctx):
            if self.check_conditions("SILVER_BULLET", state):
                model = "SILVER_BULLET"
                tier = 1
                risk_profile = self.MODEL_RISK_PROFILES.get(model, {})
                
                if trade_direction:
                    self.confirm_htf_bias(trade_direction, model)
                
                return {
                    "model_selected": model,
                    "reason": f"SILVER_BULLET conditions met in precision window",
                    "conditions_checked": self.constraints[model]["requires"],
                    "tier": tier,
                    "risk_profile": risk_profile,
                    "risk_multiplier": risk_profile.get("risk_multiplier", 1.0),
                    "exit_style": risk_profile.get("exit_style", "fixed_tp"),
                    "be_threshold_r": risk_profile.get("be_threshold_r", 1.5),
                    "trail_start_r": risk_profile.get("trail_start_r", 2.0),
                    "htf_bias_active": self._htf_bias_confirmed,
                    "time_window": "SILVER_BULLET_PRECISION",
                }
        
        # ═══════════════════════════════════════════════════════════════════════
        # STEP 2: 2024_MENTORSHIP - Default model (session-wide, runner-focused)
        # ═══════════════════════════════════════════════════════════════════════
        if "2024_MENTORSHIP" in self.ENABLED_MODELS and self.check_conditions("2024_MENTORSHIP", state):
            model = "2024_MENTORSHIP"
            tier = 1
            risk_profile = self.MODEL_RISK_PROFILES.get(model, {})
            
            if trade_direction:
                self.confirm_htf_bias(trade_direction, model)
            
            return {
                "model_selected": model,
                "reason": f"All conditions met for {model}",
                "conditions_checked": self.constraints[model]["requires"],
                "tier": tier,
                "risk_profile": risk_profile,
                "risk_multiplier": risk_profile.get("risk_multiplier", 1.0),
                "exit_style": risk_profile.get("exit_style", "htf_trailing"),
                "be_threshold_r": risk_profile.get("be_threshold_r", 1.0),
                "trail_start_r": risk_profile.get("trail_start_r", 2.0),
                "htf_bias_active": self._htf_bias_confirmed,
            }
        
        # ═══════════════════════════════════════════════════════════════════════
        # NO MODEL SELECTED
        # ═══════════════════════════════════════════════════════════════════════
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
        
        if self.weight_optimizer:
            self._model_weights = self.weight_optimizer.normalize_weights(model_stats)
    
    def get_trade_risk(
        self,
        model: str,
        symbol: str,
        session: Optional[str] = None,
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
        base_risk = self.weight_optimizer.get_risk_for_model(model, self._model_weights) if self.weight_optimizer else 0.005
        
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
        session: Optional[str] = None,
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
        result: Dict[str, Any] = {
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
            if self.weight_optimizer and self._model_weights:
                result["weight_allocation"] = self._model_weights
        
        return result
    
    def print_risk_report(self):
        """Print comprehensive risk management report."""
        print("\n" + "=" * 70)
        print("  🏛️  MODEL ENFORCER v2.1 - RISK MANAGEMENT REPORT")
        print("=" * 70)
        
        # Tier status
        print(f"\n  📊 TIER SYSTEM:")
        bias_str = f"✅ {self._htf_bias_direction}" if self._htf_bias_confirmed and self._htf_bias_direction else "❌ None"
        print(f"     HTF Bias Confirmed: {bias_str}")
        if self._htf_bias_model:
            print(f"     Confirmed By: {self._htf_bias_model}")
        
        # Weight allocation
        if self.enable_risk_management and self.weight_optimizer and self._model_weights:
            self.weight_optimizer.print_weights(self._model_weights)
        
        # Risk budget
        if self.enable_risk_management and self.risk_engine:
            self.risk_engine.print_risk_report()
