"""
CONFIDENCE DECAY ENGINE

ICT logic: "Late entries are punished."

Most systems treat:
- first touch = equal to late touch

That's WRONG.

Confidence should:
- Start high at PD array first touch
- Decay over time
- Collapse if delayed too long

This automatically enforces patience.
"""


class ConfidenceDecay:
    """
    Confidence Decay Engine
    
    Entry Timing     | Confidence
    -----------------|------------
    First reaction   | A+
    Slight delay     | A
    Late reaction    | B
    Chasing          | SKIP
    """
    
    def __init__(self):
        self.base_score = 100
        self.decay_per_candle = 15  # Aggressive decay
        self.max_wait_candles = 3   # Hard limit
        
        # Track when PD array was first touched
        self.pd_array_touch_index = None
        self.pd_array_touch_timestamp = None
        self.pd_array_direction = None

    def mark_pd_array_touch(self, candle_index, timestamp, direction):
        """Mark when price first touches PD array"""
        if self.pd_array_touch_index is None:
            self.pd_array_touch_index = candle_index
            self.pd_array_touch_timestamp = timestamp
            self.pd_array_direction = direction

    def reset(self):
        """Reset tracking after execution or invalidation"""
        self.pd_array_touch_index = None
        self.pd_array_touch_timestamp = None
        self.pd_array_direction = None

    def evaluate(self, current_index, pd_array_touch_index=None):
        """
        Calculate decayed confidence score.
        
        Args:
            current_index: Current candle index
            pd_array_touch_index: Index when PD array was first touched (optional override)
        
        Returns:
            int: Confidence score (0-100)
        """
        touch_index = pd_array_touch_index or self.pd_array_touch_index
        
        if touch_index is None:
            return 0  # No touch recorded
        
        delay = current_index - touch_index

        if delay <= 0:
            return self.base_score

        # Hard invalidation if waited too long
        if delay > self.max_wait_candles:
            return 0

        score = self.base_score - (delay * self.decay_per_candle)
        return max(score, 0)

    def grade(self, score):
        """Convert score to grade"""
        if score >= 85:
            return "A+"
        if score >= 70:
            return "A"
        if score >= 50:
            return "B"
        if score >= 30:
            return "C"
        return "SKIP"

    def evaluate_and_grade(self, current_index, pd_array_touch_index=None):
        """Combined evaluation - returns both score and grade"""
        score = self.evaluate(current_index, pd_array_touch_index)
        grade = self.grade(score)
        
        touch_idx = pd_array_touch_index or self.pd_array_touch_index
        delay = current_index - touch_idx if touch_idx is not None else 0
        
        return {
            "score": score,
            "grade": grade,
            "delay_candles": delay,
            "is_valid": grade in ["A+", "A"],
            "is_chasing": delay > self.max_wait_candles,
            "reason": self._get_reason(delay, grade)
        }

    def _get_reason(self, delay, grade):
        """Get human-readable reason for the grade"""
        if delay == 0:
            return "First touch - optimal entry"
        elif delay == 1:
            return "Slight delay - still valid"
        elif delay == 2:
            return "Moderate delay - caution"
        elif delay == 3:
            return "Late entry - reduced confidence"
        else:
            return "Chasing - INVALIDATED"


class DisplacementTracker:
    """
    Track displacement (impulse + imbalance) for FSM.
    
    Displacement = strong directional move that:
    1. Creates imbalance (FVG)
    2. Shows commitment (large body candle)
    """
    
    def __init__(self):
        self.displacement_threshold = 0.5  # Body must be 50%+ of range
        self.min_range_atr_multiple = 1.0  # Range must be >= 1x ATR
        self.atr_period = 14
        self.candle_history = []

    def update(self, candle):
        """Add candle to history"""
        self.candle_history.append(candle)
        if len(self.candle_history) > 50:
            self.candle_history = self.candle_history[-50:]

    def calculate_atr(self):
        """Calculate ATR from history"""
        if len(self.candle_history) < self.atr_period:
            return None
        
        ranges = []
        for i in range(-self.atr_period, 0):
            c = self.candle_history[i]
            tr = c["high"] - c["low"]
            ranges.append(tr)
        
        return sum(ranges) / len(ranges)

    def is_displacement(self, candle, fvg_present=False):
        """
        Check if candle shows displacement.
        
        Displacement criteria:
        1. Body is significant portion of range
        2. Range is large relative to ATR
        3. (Optional) FVG created
        """
        body = abs(candle["close"] - candle["open"])
        range_ = candle["high"] - candle["low"]
        
        if range_ == 0:
            return {"is_displacement": False, "reason": "No range"}
        
        body_ratio = body / range_
        
        atr = self.calculate_atr()
        
        # Check body significance
        if body_ratio < self.displacement_threshold:
            return {
                "is_displacement": False,
                "reason": f"Weak body ({body_ratio:.1%} < {self.displacement_threshold:.0%})"
            }
        
        # Check range vs ATR
        if atr and range_ < (atr * self.min_range_atr_multiple):
            return {
                "is_displacement": False,
                "reason": f"Small range vs ATR"
            }
        
        direction = "bullish" if candle["close"] > candle["open"] else "bearish"
        
        return {
            "is_displacement": True,
            "direction": direction,
            "body_ratio": body_ratio,
            "has_fvg": fvg_present,
            "reason": "Displacement confirmed"
        }
