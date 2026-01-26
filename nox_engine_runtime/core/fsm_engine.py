"""
NOX FSM ENGINE - Finite State Machine

The FSM ensures:
- Only one logical phase exists at a time
- Steps cannot be skipped
- Late / weak setups self-invalidate

🔴 HARD FSM RULE:
If a step fails → RESET to IDLE
No forgiveness. No "almost".
"""

from enum import Enum
from datetime import datetime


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
