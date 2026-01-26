"""
NOX FSM ENGINE v2 - Finite State Machine as Risk Controller

The FSM ensures:
- Only one logical phase exists at a time
- Steps cannot be skipped
- Late / weak setups self-invalidate

v2 Philosophy Change:
    FSM should NOT block trades - it should:
    - Reduce position size
    - Tighten trailing mode
    - Accelerate breakeven

"A trade without full narrative is a trade with reduced size, not no trade."

🔴 HARD FSM RULE:
If a step fails → RESET to IDLE
No forgiveness. No "almost".
"""

from enum import Enum
from datetime import datetime
from typing import Dict, Any, Tuple
from dataclasses import dataclass


class FSMState(Enum):
    IDLE = "IDLE"
    TIME_ACTIVE = "TIME_ACTIVE"
    LIQUIDITY_TARGETED = "LIQUIDITY_TARGETED"
    LIQUIDITY_TAKEN = "LIQUIDITY_TAKEN"
    STRUCTURE_SHIFT = "STRUCTURE_SHIFT"
    DISPLACEMENT_CONFIRMED = "DISPLACEMENT_CONFIRMED"
    PD_ARRAY_REACHED = "PD_ARRAY_REACHED"
    EXECUTION_ALLOWED = "EXECUTION_ALLOWED"
    RESET = "RESET"


# Valid state transitions (from → to)
VALID_TRANSITIONS = {
    FSMState.IDLE: [FSMState.TIME_ACTIVE],
    FSMState.TIME_ACTIVE: [FSMState.LIQUIDITY_TARGETED, FSMState.IDLE],
    FSMState.LIQUIDITY_TARGETED: [FSMState.LIQUIDITY_TAKEN, FSMState.IDLE],
    FSMState.LIQUIDITY_TAKEN: [FSMState.STRUCTURE_SHIFT, FSMState.IDLE],
    FSMState.STRUCTURE_SHIFT: [FSMState.DISPLACEMENT_CONFIRMED, FSMState.IDLE],
    FSMState.DISPLACEMENT_CONFIRMED: [FSMState.PD_ARRAY_REACHED, FSMState.IDLE],
    FSMState.PD_ARRAY_REACHED: [FSMState.EXECUTION_ALLOWED, FSMState.IDLE],
    FSMState.EXECUTION_ALLOWED: [FSMState.IDLE],
    FSMState.RESET: [FSMState.IDLE]
}


class FSMEngine:
    """
    Finite State Machine for ICT execution narrative.
    
    FSM remembers context.
    Conditions don't re-trigger earlier steps.
    Every candle knows where it is in the story.
    
    This is how MMXM narrative becomes enforceable.
    """
    
    def __init__(self, strict_mode=True):
        self.state = FSMState.IDLE
        self.state_timestamp = None
        self.state_history = []
        self.candles_in_state = 0
        self.strict_mode = strict_mode
        
        # Timeouts per state (in candles)
        # Strict mode has tighter windows
        if strict_mode:
            self.max_candles_per_state = {
                FSMState.TIME_ACTIVE: 15,
                FSMState.LIQUIDITY_TARGETED: 8,
                FSMState.LIQUIDITY_TAKEN: 5,
                FSMState.STRUCTURE_SHIFT: 4,
                FSMState.DISPLACEMENT_CONFIRMED: 3,
                FSMState.PD_ARRAY_REACHED: 3,
            }
        else:
            # Lenient mode - gives more time
            self.max_candles_per_state = {
                FSMState.TIME_ACTIVE: 30,
                FSMState.LIQUIDITY_TARGETED: 15,
                FSMState.LIQUIDITY_TAKEN: 10,
                FSMState.STRUCTURE_SHIFT: 8,
                FSMState.DISPLACEMENT_CONFIRMED: 5,
                FSMState.PD_ARRAY_REACHED: 5,
            }

    def transition(self, condition: dict, timestamp):
        """
        Attempt state transition based on conditions.
        
        condition = {
          "time_active": bool,
          "liquidity_targeted": bool,
          "liquidity_taken": bool,
          "structure_shift": bool,
          "displacement": bool,
          "pd_array": bool,
          "confidence_ok": bool,
          "invalidate": bool
        }
        
        Returns: current FSMState
        """
        
        self.candles_in_state += 1
        
        # Check for hard invalidation
        if condition.get("invalidate"):
            self._reset(timestamp, "Explicit invalidation")
            return self.state
        
        # Check for time expiry in current state
        if self._check_state_expiry():
            self._reset(timestamp, f"State timeout in {self.state.value}")
            return self.state

        # State machine transitions
        if self.state == FSMState.IDLE:
            if condition.get("time_active"):
                self._set(FSMState.TIME_ACTIVE, timestamp)

        elif self.state == FSMState.TIME_ACTIVE:
            if not condition.get("time_active"):
                self._reset(timestamp, "Killzone ended")
            elif condition.get("liquidity_targeted"):
                self._set(FSMState.LIQUIDITY_TARGETED, timestamp)

        elif self.state == FSMState.LIQUIDITY_TARGETED:
            if not condition.get("time_active"):
                self._reset(timestamp, "Killzone ended before sweep")
            elif condition.get("liquidity_taken"):
                self._set(FSMState.LIQUIDITY_TAKEN, timestamp)

        elif self.state == FSMState.LIQUIDITY_TAKEN:
            if condition.get("structure_shift"):
                self._set(FSMState.STRUCTURE_SHIFT, timestamp)

        elif self.state == FSMState.STRUCTURE_SHIFT:
            if condition.get("displacement"):
                self._set(FSMState.DISPLACEMENT_CONFIRMED, timestamp)

        elif self.state == FSMState.DISPLACEMENT_CONFIRMED:
            if condition.get("pd_array"):
                self._set(FSMState.PD_ARRAY_REACHED, timestamp)

        elif self.state == FSMState.PD_ARRAY_REACHED:
            if condition.get("confidence_ok"):
                self._set(FSMState.EXECUTION_ALLOWED, timestamp)

        elif self.state == FSMState.EXECUTION_ALLOWED:
            # After execution allowed, reset for next setup
            self._reset(timestamp, "Execution cycle complete")

        return self.state

    def _check_state_expiry(self):
        """Check if we've been in current state too long"""
        max_candles = self.max_candles_per_state.get(self.state)
        if max_candles and self.candles_in_state > max_candles:
            return True
        return False

    def _set(self, new_state: FSMState, timestamp):
        """Set new state with logging"""
        old_state = self.state
        self.state = new_state
        self.state_timestamp = timestamp
        self.candles_in_state = 0
        
        self.state_history.append({
            "from": old_state.value,
            "to": new_state.value,
            "timestamp": timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp),
            "reason": "Condition met"
        })

    def _reset(self, timestamp, reason="Unknown"):
        """Reset to IDLE state"""
        old_state = self.state
        self.state = FSMState.IDLE
        self.state_timestamp = timestamp
        self.candles_in_state = 0
        
        self.state_history.append({
            "from": old_state.value,
            "to": "IDLE",
            "timestamp": timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp),
            "reason": reason
        })

    def get_state_info(self):
        """Get current state information"""
        return {
            "state": self.state.value,
            "candles_in_state": self.candles_in_state,
            "is_execution_ready": self.state == FSMState.EXECUTION_ALLOWED,
            "progress": self._get_progress()
        }

    def _get_progress(self):
        """Get progress through the state machine (0-100%)"""
        state_order = [
            FSMState.IDLE,
            FSMState.TIME_ACTIVE,
            FSMState.LIQUIDITY_TARGETED,
            FSMState.LIQUIDITY_TAKEN,
            FSMState.STRUCTURE_SHIFT,
            FSMState.DISPLACEMENT_CONFIRMED,
            FSMState.PD_ARRAY_REACHED,
            FSMState.EXECUTION_ALLOWED
        ]
        
        try:
            idx = state_order.index(self.state)
            return int((idx / (len(state_order) - 1)) * 100)
        except ValueError:
            return 0

    def is_execution_allowed(self):
        """Check if execution is currently allowed"""
        return self.state == FSMState.EXECUTION_ALLOWED


# =============================================================================
# FSM v2 - RISK CONTROLLER (NOT GATEKEEPER)
# =============================================================================

@dataclass
class FSMRiskAdjustment:
    """
    Risk adjustment based on FSM state.
    
    Philosophy: FSM controls HOW you trade, not IF you trade.
    
    Attributes:
        size_multiplier: Position size multiplier (0.25-1.0)
        trailing_mode: How aggressive to trail (normal/tight/aggressive)
        be_accelerate: Extra R to subtract from BE threshold
        can_take_runner: Whether session targets are allowed
        warning: Human-readable warning about current state
    """
    size_multiplier: float
    trailing_mode: str  # "normal", "tight", "aggressive"
    be_accelerate: float
    can_take_runner: bool
    warning: str


# FSM State → Risk Adjustment mapping
FSM_RISK_MAP: Dict[FSMState, FSMRiskAdjustment] = {
    # Perfect narrative - full size, normal trailing
    FSMState.EXECUTION_ALLOWED: FSMRiskAdjustment(
        size_multiplier=1.0,
        trailing_mode="normal",
        be_accelerate=0.0,
        can_take_runner=True,
        warning=""
    ),
    
    # Almost there - slight reduction
    FSMState.PD_ARRAY_REACHED: FSMRiskAdjustment(
        size_multiplier=0.85,
        trailing_mode="normal",
        be_accelerate=0.0,
        can_take_runner=True,
        warning="Waiting for confidence confirmation"
    ),
    
    # Good progress - moderate reduction
    FSMState.DISPLACEMENT_CONFIRMED: FSMRiskAdjustment(
        size_multiplier=0.75,
        trailing_mode="tight",
        be_accelerate=0.1,
        can_take_runner=True,
        warning="No PD array retracement yet"
    ),
    
    # Structure shift only - significant reduction
    FSMState.STRUCTURE_SHIFT: FSMRiskAdjustment(
        size_multiplier=0.5,
        trailing_mode="tight",
        be_accelerate=0.2,
        can_take_runner=False,
        warning="Missing displacement confirmation"
    ),
    
    # Early stages - high risk reduction
    FSMState.LIQUIDITY_TAKEN: FSMRiskAdjustment(
        size_multiplier=0.35,
        trailing_mode="aggressive",
        be_accelerate=0.3,
        can_take_runner=False,
        warning="No structure shift - aggressive management"
    ),
    
    FSMState.LIQUIDITY_TARGETED: FSMRiskAdjustment(
        size_multiplier=0.25,
        trailing_mode="aggressive",
        be_accelerate=0.4,
        can_take_runner=False,
        warning="Sweep not confirmed - minimum size"
    ),
    
    FSMState.TIME_ACTIVE: FSMRiskAdjustment(
        size_multiplier=0.25,
        trailing_mode="aggressive",
        be_accelerate=0.5,
        can_take_runner=False,
        warning="Very early - narrative not developed"
    ),
    
    # Idle/Reset - minimum everything
    FSMState.IDLE: FSMRiskAdjustment(
        size_multiplier=0.25,
        trailing_mode="aggressive",
        be_accelerate=0.5,
        can_take_runner=False,
        warning="No active narrative - minimum size only"
    ),
    
    FSMState.RESET: FSMRiskAdjustment(
        size_multiplier=0.25,
        trailing_mode="aggressive",
        be_accelerate=0.5,
        can_take_runner=False,
        warning="Narrative invalidated - caution"
    ),
}


def get_fsm_risk_adjustment(state: FSMState) -> FSMRiskAdjustment:
    """
    Get risk adjustment for current FSM state.
    
    Args:
        state: Current FSM state
    
    Returns:
        FSMRiskAdjustment with size/trailing parameters
    """
    return FSM_RISK_MAP.get(state, FSM_RISK_MAP[FSMState.IDLE])


def calculate_adjusted_trade_params(
    fsm: "FSMEngine",
    base_be_r: float = 1.0,
) -> Tuple[float, str, float, bool]:
    """
    Calculate trade parameters adjusted for FSM state.
    
    Instead of blocking trades, FSM modulates:
    - Position size (via multiplier)
    - Trailing aggressiveness
    - Breakeven threshold (accelerated)
    - Runner eligibility
    
    Args:
        fsm: FSMEngine instance
        base_be_r: Base breakeven R from risk preset
    
    Returns:
        (size_multiplier, trailing_mode, adjusted_be_r, can_take_runner)
    
    Example:
        mult, mode, be_r, runner = calculate_adjusted_trade_params(fsm, 1.0)
        final_size = base_size * mult
        # BE at be_r (might be 0.5R if FSM is early)
        # trailing_mode = "aggressive" if FSM is weak
    """
    adjustment = get_fsm_risk_adjustment(fsm.state)
    
    # Accelerate BE (lower threshold = earlier BE)
    adjusted_be = max(0.3, base_be_r - adjustment.be_accelerate)
    
    return (
        adjustment.size_multiplier,
        adjustment.trailing_mode,
        adjusted_be,
        adjustment.can_take_runner,
    )


def get_fsm_trade_context(fsm: "FSMEngine") -> Dict[str, Any]:
    """
    Get full FSM context for trade logging.
    
    Returns dict suitable for including in trade records.
    """
    adjustment = get_fsm_risk_adjustment(fsm.state)
    
    return {
        "fsm_state": fsm.state.value,
        "fsm_progress": fsm._get_progress(),
        "size_multiplier": adjustment.size_multiplier,
        "trailing_mode": adjustment.trailing_mode,
        "be_accelerate": adjustment.be_accelerate,
        "can_take_runner": adjustment.can_take_runner,
        "warning": adjustment.warning,
        "candles_in_state": fsm.candles_in_state,
    }


class FSMRiskController:
    """
    High-level controller combining FSM with risk decisions.
    
    Usage:
        controller = FSMRiskController(fsm_engine)
        
        # When entering trade
        trade_params = controller.get_trade_params(risk_preset)
        
        # trade_params contains:
        # - size_multiplier
        # - trailing_mode
        # - adjusted_be_r
        # - can_take_runner
        # - warnings
    """
    
    def __init__(self, fsm: FSMEngine):
        self.fsm = fsm
    
    def get_trade_params(self, base_be_r: float = 1.0) -> Dict[str, Any]:
        """
        Get all trade parameters adjusted for FSM state.
        
        Args:
            base_be_r: Base breakeven R from risk preset
        
        Returns:
            Dict with all adjusted parameters
        """
        mult, mode, be_r, runner = calculate_adjusted_trade_params(self.fsm, base_be_r)
        adjustment = get_fsm_risk_adjustment(self.fsm.state)
        
        return {
            "size_multiplier": mult,
            "trailing_mode": mode,
            "adjusted_be_r": be_r,
            "can_take_runner": runner,
            "fsm_state": self.fsm.state.value,
            "fsm_progress": self.fsm._get_progress(),
            "warning": adjustment.warning,
            "is_full_narrative": self.fsm.state == FSMState.EXECUTION_ALLOWED,
        }
    
    def should_reduce_size(self) -> bool:
        """Check if FSM state warrants size reduction."""
        return self.fsm.state != FSMState.EXECUTION_ALLOWED
    
    def should_tighten_trailing(self) -> bool:
        """Check if FSM state warrants tighter trailing."""
        adjustment = get_fsm_risk_adjustment(self.fsm.state)
        return adjustment.trailing_mode in ["tight", "aggressive"]
    
    def get_state_summary(self) -> str:
        """Get human-readable state summary."""
        adjustment = get_fsm_risk_adjustment(self.fsm.state)
        
        if self.fsm.state == FSMState.EXECUTION_ALLOWED:
            return "✅ Full narrative confirmed - standard risk"
        elif adjustment.size_multiplier >= 0.75:
            return f"⚡ Near complete ({self.fsm._get_progress()}%) - {int(adjustment.size_multiplier*100)}% size"
        elif adjustment.size_multiplier >= 0.5:
            return f"⚠️ Partial narrative ({self.fsm._get_progress()}%) - {int(adjustment.size_multiplier*100)}% size, tight trailing"
        else:
            return f"🔴 Early/weak ({self.fsm._get_progress()}%) - {int(adjustment.size_multiplier*100)}% size, aggressive BE"
