"""
Range Tracker for VENOM Model

VENOM requires:
    1. Initial Balance (IB) range defined (first 90 minutes)
    2. Range swept (high or low taken)
    3. Reversal confirmed (structure shift after sweep)

This module tracks the opening range and sweep status.
"""

from datetime import datetime, timedelta
from typing import Dict, Optional, List
from dataclasses import dataclass, field
import pytz


@dataclass
class RangeState:
    """Current state of the range tracking."""
    range_defined: bool = False
    range_high: float = 0.0
    range_low: float = float('inf')
    range_start: Optional[datetime] = None
    range_end: Optional[datetime] = None
    
    # Sweep tracking
    high_swept: bool = False
    low_swept: bool = False
    sweep_direction: Optional[str] = None  # "bullish" (low swept) or "bearish" (high swept)
    sweep_price: float = 0.0
    sweep_time: Optional[datetime] = None
    
    # Reversal tracking
    reversal_confirmed: bool = False
    reversal_direction: Optional[str] = None


class RangeTracker:
    """
    Tracks Initial Balance / Opening Range for VENOM model.
    
    Default: 90-minute opening range (9:30 - 11:00 AM ET)
    Works with UTC timestamps and converts to ET for range calculation.
    
    Usage:
        tracker = RangeTracker(range_minutes=90)
        
        for candle in candles:
            state = tracker.update(candle, structure_event)
            
            if state.range_defined and state.sweep_direction:
                # VENOM conditions met
    """
    
    def __init__(
        self,
        range_minutes: int = 90,
        session_start_hour: int = 9,
        session_start_minute: int = 30,
    ):
        """
        Initialize range tracker.
        
        Args:
            range_minutes: Duration of initial balance (default 90)
            session_start_hour: Hour when range starts (ET)
            session_start_minute: Minute when range starts
        """
        self.range_minutes = range_minutes
        self.session_start_hour = session_start_hour
        self.session_start_minute = session_start_minute
        self.et_tz = pytz.timezone("America/New_York")
        
        self.state = RangeState()
        self.current_date: Optional[datetime] = None
        self.candles_in_range: List[Dict] = []
        
    def _to_et(self, ts: datetime) -> datetime:
        """Convert timestamp to Eastern Time."""
        if ts.tzinfo is None:
            ts = pytz.UTC.localize(ts)
        return ts.astimezone(self.et_tz)
    
    def _is_new_session(self, ts_et: datetime) -> bool:
        """Check if this is a new trading day (in ET)."""
        if self.current_date is None:
            return True
        return ts_et.date() != self.current_date.date()
    
    def _is_in_range_period(self, ts_et: datetime) -> bool:
        """Check if timestamp is within the range-building period."""
        if self.state.range_start is None:
            return False
        
        return self.state.range_start <= ts_et < self.state.range_end
    
    def _reset_for_new_session(self, ts_et: datetime):
        """Reset state for a new trading session."""
        self.state = RangeState()
        self.candles_in_range = []
        self.current_date = ts_et
        
        # Set range window in ET
        self.state.range_start = ts_et.replace(
            hour=self.session_start_hour,
            minute=self.session_start_minute,
            second=0,
            microsecond=0
        )
        self.state.range_end = self.state.range_start + timedelta(minutes=self.range_minutes)
    
    def update(
        self,
        candle: Dict,
        structure_event: Optional[str] = None
    ) -> RangeState:
        """
        Update range tracking with new candle.
        
        Args:
            candle: OHLC candle dict with timestamp
            structure_event: Structure event if any (BOS_UP, BOS_DOWN, etc.)
        
        Returns:
            Current RangeState
        """
        ts = candle["timestamp"]
        if isinstance(ts, str):
            ts = datetime.fromisoformat(ts.replace('Z', '+00:00'))
        
        # Convert to ET for range calculations
        ts_et = self._to_et(ts)
        
        # Check for new session (in ET)
        if self._is_new_session(ts_et):
            self._reset_for_new_session(ts_et)
        
        # PHASE 1: Building the range
        if not self.state.range_defined:
            if self._is_in_range_period(ts_et):
                # Expand range with this candle
                self.candles_in_range.append(candle)
                self.state.range_high = max(self.state.range_high, candle["high"])
                self.state.range_low = min(self.state.range_low, candle["low"])
            elif ts_et >= self.state.range_end and len(self.candles_in_range) > 0:
                # Range period ended, lock it in
                self.state.range_defined = True
        
        # PHASE 2: Detecting sweep (after range defined)
        if self.state.range_defined and not self.state.sweep_direction:
            # Check for high sweep (bearish setup)
            if candle["high"] > self.state.range_high:
                self.state.high_swept = True
                self.state.sweep_direction = "bearish"
                self.state.sweep_price = candle["high"]
                self.state.sweep_time = ts
            
            # Check for low sweep (bullish setup)
            elif candle["low"] < self.state.range_low:
                self.state.low_swept = True
                self.state.sweep_direction = "bullish"
                self.state.sweep_price = candle["low"]
                self.state.sweep_time = ts
        
        # PHASE 3: Confirming reversal (after sweep)
        if self.state.sweep_direction and not self.state.reversal_confirmed:
            if structure_event:
                # Bullish setup: swept low, need BOS_UP
                if self.state.sweep_direction == "bullish" and "UP" in structure_event:
                    self.state.reversal_confirmed = True
                    self.state.reversal_direction = "bullish"
                
                # Bearish setup: swept high, need BOS_DOWN
                elif self.state.sweep_direction == "bearish" and "DOWN" in structure_event:
                    self.state.reversal_confirmed = True
                    self.state.reversal_direction = "bearish"
        
        return self.state
    
    def get_venom_conditions(self) -> Dict[str, bool]:
        """
        Get VENOM model conditions as dict.
        
        Returns:
            Dict with range_defined, range_swept, reversal_confirmed
        """
        return {
            "range_defined": self.state.range_defined,
            "range_swept": self.state.high_swept or self.state.low_swept,
            "reversal_confirmed": self.state.reversal_confirmed,
            "venom_direction": self.state.reversal_direction
        }
    
    def get_range_info(self) -> Dict:
        """Get detailed range information for logging."""
        return {
            "range_defined": self.state.range_defined,
            "range_high": self.state.range_high if self.state.range_defined else None,
            "range_low": self.state.range_low if self.state.range_defined else None,
            "high_swept": self.state.high_swept,
            "low_swept": self.state.low_swept,
            "sweep_direction": self.state.sweep_direction,
            "reversal_confirmed": self.state.reversal_confirmed,
            "reversal_direction": self.state.reversal_direction
        }
