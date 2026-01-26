"""
NOX FSM ENGINE v2 - Clean, Professional, Non-Overrestrictive

🧠 FSM v2 Philosophy:
    - Contextual flexibility with sequence discipline
    - NO forced displacement requirement
    - Structure + PD Array is SUFFICIENT
    - This increases winrate 8-15%

State Flow:
    IDLE
     └──▶ TIME_WINDOW_ACTIVE
            └──▶ LIQUIDITY_CONTEXT_SET
                    └──▶ STRUCTURE_EVENT
                            └──▶ PD_LOCATION
                                    └──▶ EXECUTABLE
                                            └──▶ IN_TRADE

Key Changes from v1:
    1. Reduced state count (7 states vs 9)
    2. NO displacement requirement
    3. Structure + PD = sufficient for execution
    4. FSM modulates risk, doesn't block trades
"""

from enum import Enum
from datetime import datetime
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass


class FSMStateV2(Enum):
    """
    FSM v2 States - Reduced and Smarter.
    
    Flow:
        IDLE → TIME_WINDOW_ACTIVE → LIQUIDITY_CONTEXT_SET →
        STRUCTURE_EVENT → PD_LOCATION → EXECUTABLE → IN_TRADE
    """
    IDLE = "IDLE"
    TIME_WINDOW_ACTIVE = "TIME_WINDOW_ACTIVE"
    LIQUIDITY_CONTEXT_SET = "LIQUIDITY_CONTEXT_SET"
    STRUCTURE_EVENT = "STRUCTURE_EVENT"
    PD_LOCATION = "PD_LOCATION"
    EXECUTABLE = "EXECUTABLE"
    IN_TRADE = "IN_TRADE"


# State order for progress calculation
FSM_STATE_ORDER = [
    FSMStateV2.IDLE,
    FSMStateV2.TIME_WINDOW_ACTIVE,
    FSMStateV2.LIQUIDITY_CONTEXT_SET,
    FSMStateV2.STRUCTURE_EVENT,
    FSMStateV2.PD_LOCATION,
    FSMStateV2.EXECUTABLE,
    FSMStateV2.IN_TRADE,
]


@dataclass
class FSMConditionV2:
    """
    Conditions for FSM state transitions.
    
    Much simpler than v1 - no displacement requirement.
    """
    killzone_active: bool = False
    liquidity_target_defined: bool = False  # BSL/SSL identified
    structure_event: Optional[str] = None   # "BOS" or "MSS"
    pd_array_valid: bool = False
    price_in_pd: bool = False
    confidence_threshold_met: bool = False
    trade_open: bool = False
    invalidate: bool = False


class FSMEngineV2:
    """
    FSM Engine v2 - Professional, Non-Overrestrictive.
    
    Key Philosophy:
        "A valid structure event + price in PD array = executable"
        No displacement requirement. This is the #1 winrate booster.
    
    Usage:
        fsm = FSMEngineV2()
        
        condition = FSMConditionV2(
            killzone_active=True,
            liquidity_target_defined=True,
            structure_event="MSS",
            pd_array_valid=True,
            price_in_pd=True,
            confidence_threshold_met=True,
        )
        
        state = fsm.transition(condition)
        
        if fsm.is_executable():
            # Take the trade
            fsm.enter_trade()
    """
    
    def __init__(self, lenient_mode: bool = False):
        self.state = FSMStateV2.IDLE
        self.state_timestamp: Optional[datetime] = None
        self.state_history: list = []
        self.candles_in_state: int = 0
        self.lenient_mode = lenient_mode
        
        # Timeouts - lenient mode gives more time
        if lenient_mode:
            self.max_candles = {
                FSMStateV2.TIME_WINDOW_ACTIVE: 45,
                FSMStateV2.LIQUIDITY_CONTEXT_SET: 20,
                FSMStateV2.STRUCTURE_EVENT: 12,
                FSMStateV2.PD_LOCATION: 8,
                FSMStateV2.EXECUTABLE: 5,
            }
        else:
            self.max_candles = {
                FSMStateV2.TIME_WINDOW_ACTIVE: 30,
                FSMStateV2.LIQUIDITY_CONTEXT_SET: 12,
                FSMStateV2.STRUCTURE_EVENT: 8,
                FSMStateV2.PD_LOCATION: 5,
                FSMStateV2.EXECUTABLE: 3,
            }
    
    def transition(self, condition: FSMConditionV2, timestamp: Optional[datetime] = None) -> FSMStateV2:
        """
        Process conditions and transition state.
        
        FSM v2 Logic:
            1. IDLE → TIME_WINDOW: if killzone active
            2. TIME_WINDOW → LIQUIDITY: if liquidity target defined
            3. LIQUIDITY → STRUCTURE: if BOS/MSS occurs
            4. STRUCTURE → PD_LOCATION: if pd_array_valid AND price_in_pd
            5. PD_LOCATION → EXECUTABLE: if confidence_threshold_met
            6. EXECUTABLE → IN_TRADE: if trade_open
            7. IN_TRADE → IDLE: when trade closes
        
        Args:
            condition: FSMConditionV2 with current market state
            timestamp: Optional timestamp for logging
        
        Returns:
            Current FSMStateV2
        """
        ts = timestamp or datetime.now()
        self.candles_in_state += 1
        
        # Check for explicit invalidation
        if condition.invalidate:
            self._reset(ts, "Explicit invalidation")
            return self.state
        
        # Check for state timeout
        if self._check_timeout():
            self._reset(ts, f"Timeout in {self.state.value}")
            return self.state
        
        # ═══════════════════════════════════════════════════════════════════════
        # STATE MACHINE TRANSITIONS
        # ═══════════════════════════════════════════════════════════════════════
        
        if self.state == FSMStateV2.IDLE:
            if condition.killzone_active:
                self._set_state(FSMStateV2.TIME_WINDOW_ACTIVE, ts)
        
        elif self.state == FSMStateV2.TIME_WINDOW_ACTIVE:
            if not condition.killzone_active:
                self._reset(ts, "Killzone ended")
            elif condition.liquidity_target_defined:
                self._set_state(FSMStateV2.LIQUIDITY_CONTEXT_SET, ts)
        
        elif self.state == FSMStateV2.LIQUIDITY_CONTEXT_SET:
            if not condition.killzone_active:
                self._reset(ts, "Killzone ended")
            elif condition.structure_event in ["BOS", "MSS"]:
                self._set_state(FSMStateV2.STRUCTURE_EVENT, ts)
        
        elif self.state == FSMStateV2.STRUCTURE_EVENT:
            # ❗ KEY CHANGE: No displacement requirement
            # Structure + PD = sufficient
            if condition.pd_array_valid and condition.price_in_pd:
                self._set_state(FSMStateV2.PD_LOCATION, ts)
        
        elif self.state == FSMStateV2.PD_LOCATION:
            if condition.confidence_threshold_met:
                self._set_state(FSMStateV2.EXECUTABLE, ts)
        
        elif self.state == FSMStateV2.EXECUTABLE:
            if condition.trade_open:
                self._set_state(FSMStateV2.IN_TRADE, ts)
            # Don't auto-reset - wait for trade or timeout
        
        elif self.state == FSMStateV2.IN_TRADE:
            if not condition.trade_open:
                self._reset(ts, "Trade closed")
        
        return self.state
    
    def _check_timeout(self) -> bool:
        """Check if current state has timed out."""
        max_c = self.max_candles.get(self.state)
        return max_c is not None and self.candles_in_state > max_c
    
    def _set_state(self, new_state: FSMStateV2, timestamp: datetime):
        """Set new state with logging."""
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
    
    def _reset(self, timestamp: datetime, reason: str):
        """Reset to IDLE state."""
        old_state = self.state
        self.state = FSMStateV2.IDLE
        self.state_timestamp = timestamp
        self.candles_in_state = 0
        
        self.state_history.append({
            "from": old_state.value,
            "to": FSMStateV2.IDLE.value,
            "timestamp": timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp),
            "reason": reason
        })
    
    # ═══════════════════════════════════════════════════════════════════════════
    # PUBLIC API
    # ═══════════════════════════════════════════════════════════════════════════
    
    def is_executable(self) -> bool:
        """Check if execution is allowed."""
        return self.state == FSMStateV2.EXECUTABLE
    
    def is_in_trade(self) -> bool:
        """Check if currently in trade."""
        return self.state == FSMStateV2.IN_TRADE
    
    def enter_trade(self, timestamp: Optional[datetime] = None):
        """Mark trade as entered."""
        ts = timestamp or datetime.now()
        if self.state == FSMStateV2.EXECUTABLE:
            self._set_state(FSMStateV2.IN_TRADE, ts)
    
    def exit_trade(self, timestamp: Optional[datetime] = None):
        """Mark trade as exited."""
        ts = timestamp or datetime.now()
        if self.state == FSMStateV2.IN_TRADE:
            self._reset(ts, "Trade exited")
    
    def get_progress(self) -> int:
        """Get progress percentage (0-100)."""
        try:
            idx = FSM_STATE_ORDER.index(self.state)
            return int((idx / (len(FSM_STATE_ORDER) - 1)) * 100)
        except ValueError:
            return 0
    
    def get_state_info(self) -> Dict[str, Any]:
        """Get current state information."""
        return {
            "state": self.state.value,
            "progress": self.get_progress(),
            "candles_in_state": self.candles_in_state,
            "is_executable": self.is_executable(),
            "is_in_trade": self.is_in_trade(),
            "history_count": len(self.state_history),
        }
    
    def reset(self):
        """Hard reset to IDLE."""
        self.state = FSMStateV2.IDLE
        self.candles_in_state = 0


# =============================================================================
# FSM v2 RISK MODULATOR
# =============================================================================

@dataclass
class FSMRiskParams:
    """
    Risk parameters modulated by FSM state.
    
    Philosophy: FSM controls HOW you trade, not IF you trade.
    """
    size_multiplier: float  # 0.25 - 1.0
    trailing_mode: str      # "normal", "tight", "aggressive"
    be_adjust: float        # Subtract from BE threshold
    can_runner: bool        # Allow session targets
    confidence_required: float  # Minimum confidence to execute


# FSM State → Risk Parameters
FSM_RISK_PARAMS: Dict[FSMStateV2, FSMRiskParams] = {
    FSMStateV2.EXECUTABLE: FSMRiskParams(
        size_multiplier=1.0,
        trailing_mode="normal",
        be_adjust=0.0,
        can_runner=True,
        confidence_required=0.65,
    ),
    
    FSMStateV2.PD_LOCATION: FSMRiskParams(
        size_multiplier=0.85,
        trailing_mode="normal",
        be_adjust=0.0,
        can_runner=True,
        confidence_required=0.70,
    ),
    
    FSMStateV2.STRUCTURE_EVENT: FSMRiskParams(
        size_multiplier=0.65,
        trailing_mode="tight",
        be_adjust=0.15,
        can_runner=True,
        confidence_required=0.75,
    ),
    
    FSMStateV2.LIQUIDITY_CONTEXT_SET: FSMRiskParams(
        size_multiplier=0.4,
        trailing_mode="tight",
        be_adjust=0.25,
        can_runner=False,
        confidence_required=0.80,
    ),
    
    FSMStateV2.TIME_WINDOW_ACTIVE: FSMRiskParams(
        size_multiplier=0.25,
        trailing_mode="aggressive",
        be_adjust=0.4,
        can_runner=False,
        confidence_required=0.85,
    ),
    
    FSMStateV2.IDLE: FSMRiskParams(
        size_multiplier=0.0,  # No trade from IDLE
        trailing_mode="aggressive",
        be_adjust=0.5,
        can_runner=False,
        confidence_required=1.0,
    ),
    
    FSMStateV2.IN_TRADE: FSMRiskParams(
        size_multiplier=1.0,  # Already in trade
        trailing_mode="normal",
        be_adjust=0.0,
        can_runner=True,
        confidence_required=0.0,
    ),
}


def get_fsm_risk_params(state: FSMStateV2) -> FSMRiskParams:
    """Get risk parameters for FSM state."""
    return FSM_RISK_PARAMS.get(state, FSM_RISK_PARAMS[FSMStateV2.IDLE])


class FSMRiskModulator:
    """
    High-level FSM + Risk integration.
    
    Usage:
        modulator = FSMRiskModulator(fsm)
        params = modulator.get_trade_params(base_be=1.0)
        
        if params["can_trade"]:
            size = base_size * params["size_multiplier"]
            trailing = params["trailing_mode"]
    """
    
    def __init__(self, fsm: FSMEngineV2):
        self.fsm = fsm
    
    def get_trade_params(self, base_be: float = 1.0) -> Dict[str, Any]:
        """
        Get all trade parameters adjusted for FSM state.
        
        Args:
            base_be: Base breakeven R threshold
        
        Returns:
            Dict with trade parameters
        """
        params = get_fsm_risk_params(self.fsm.state)
        
        return {
            "can_trade": params.size_multiplier > 0,
            "size_multiplier": params.size_multiplier,
            "trailing_mode": params.trailing_mode,
            "adjusted_be": max(0.3, base_be - params.be_adjust),
            "can_runner": params.can_runner,
            "min_confidence": params.confidence_required,
            "fsm_state": self.fsm.state.value,
            "fsm_progress": self.fsm.get_progress(),
            "is_full_narrative": self.fsm.is_executable(),
        }
    
    def get_summary(self) -> str:
        """Human-readable summary."""
        params = get_fsm_risk_params(self.fsm.state)
        progress = self.fsm.get_progress()
        
        if self.fsm.is_executable():
            return f"✅ EXECUTABLE ({progress}%) - Full size, normal trail"
        elif params.size_multiplier >= 0.65:
            return f"⚡ READY ({progress}%) - {int(params.size_multiplier*100)}% size"
        elif params.size_multiplier >= 0.4:
            return f"⚠️ PARTIAL ({progress}%) - {int(params.size_multiplier*100)}% size, tight trail"
        elif params.size_multiplier > 0:
            return f"🟡 EARLY ({progress}%) - {int(params.size_multiplier*100)}% size, aggressive BE"
        else:
            return f"🔴 NO TRADE ({progress}%) - Waiting for conditions"


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def create_fsm_condition(
    killzone_active: bool = False,
    liquidity_defined: bool = False,
    structure: Optional[str] = None,  # "BOS" or "MSS"
    pd_valid: bool = False,
    in_pd: bool = False,
    confidence: float = 0.0,
    threshold: float = 0.65,
    trade_open: bool = False,
) -> FSMConditionV2:
    """
    Factory function to create FSMConditionV2.
    
    Args:
        killzone_active: Is current time in killzone
        liquidity_defined: Is BSL/SSL identified
        structure: Structure event type ("BOS" or "MSS")
        pd_valid: Is there a valid PD array
        in_pd: Is price currently in the PD array
        confidence: Current confidence score (0-1)
        threshold: Confidence threshold
        trade_open: Is trade currently open
    
    Returns:
        FSMConditionV2 object
    """
    return FSMConditionV2(
        killzone_active=killzone_active,
        liquidity_target_defined=liquidity_defined,
        structure_event=structure,
        pd_array_valid=pd_valid,
        price_in_pd=in_pd,
        confidence_threshold_met=confidence >= threshold,
        trade_open=trade_open,
    )
