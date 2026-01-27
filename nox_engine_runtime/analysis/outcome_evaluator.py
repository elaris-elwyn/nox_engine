"""
ICT-Consistent Outcome Evaluator (v2.0 - Dynamic RR Architecture)

This module evaluates NOX trade decisions AFTER replay with forward-looking data.
Uses ICT logic for stop loss (nearest liquidity) and DYNAMIC RR promotion.

⚠️ IMPORTANT: This is POST-ANALYSIS ONLY
    - NOX Engine NEVER sees TP/SL
    - This evaluator CAN look forward in time
    - Used purely for measuring performance

================================================================================
🔥 V2.0 ARCHITECTURE CHANGES (NO MORE FALSE INVALIDS)
================================================================================

❌ OLD (BROKEN):
    - RR validation at ENTRY → rejected 60%+ as INVALID
    - Lost big runners that started as <2R projections
    
✅ NEW (CORRECT 2-PHASE LOGIC):

    PHASE 1 - ENTRY PERMISSION (NO RR CHECK):
        - Time OK
        - Liquidity OK  
        - Structure OK
        - PD Array OK
        → If all pass → ENTER TRADE (no RR filter)
    
    PHASE 2 - RR PROMOTION (AFTER ENTRY):
        - TradeState machine tracks progression
        - RR is EARNED, not predicted
        - Dynamic trailing based on MFE

================================================================================
TRADE STATE MACHINE
================================================================================
    OPEN → BREAKEVEN (at 1R) → TRAILING (at 2R) → RUNNER (at 3R) → EXITED

    - At 1R: Move SL to breakeven
    - At 2R: Enable trailing (lock in profit)
    - At 3R: Unlock session targets (let it run)

================================================================================
MODEL-SPECIFIC SCORING (INSTITUTIONAL APPROACH)
================================================================================
    Instead of binary ALLOW/INVALID, each model has weighted scoring:
    
    2024_MENTORSHIP (High Precision):
        - time: 15%, liquidity: 30%, structure: 30%, location: 25%
        - Entry threshold: 75 (full) / 65 (half)
    
    SILVER_BULLET (Momentum Dependent):
        - time: 35%, liquidity: 20%, structure: 25%, location: 20%
        - Entry threshold: 80 (full) / 70 (scalp)

================================================================================
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import json


class TradeDirection(Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"


class TradeState(Enum):
    """Trade state machine for RR promotion"""
    OPEN = 0        # Initial state
    BREAKEVEN = 1   # SL moved to BE (at 1R)
    TRAILING = 2    # Active trailing (at 2R)
    RUNNER = 3      # Session target unlocked (at 3R)
    EXITED = 4      # Trade closed


@dataclass
class ModelScore:
    """Scoring result for a model"""
    model: str
    time_score: float = 0.0
    liquidity_score: float = 0.0
    structure_score: float = 0.0
    location_score: float = 0.0
    momentum_score: float = 0.0
    total_score: float = 0.0
    grade: str = "F"  # A, B, C, F
    size_recommendation: str = "SKIP"  # FULL, HALF, SCALP, SKIP, WATCHLIST


@dataclass
class TradeResult:
    """Result of evaluating a single trade"""
    entry_timestamp: str
    entry_price: float
    direction: str
    model: str
    
    # Stop Loss / Take Profit
    stop_loss: float
    risk: float
    
    # Outcome
    outcome: str  # "WIN", "LOSS", "INVALID"
    exit_price: float
    exit_timestamp: str
    
    # R-Multiple Analysis
    max_r: float  # Maximum Favorable Excursion in R
    actual_r: float  # Realized R (positive for win, -1 for loss)
    mfe: float  # Max Favorable Excursion (raw)
    mae: float  # Max Adverse Excursion (raw)
    
    # Metadata
    candles_held: int
    exit_reason: str
    trailing_moves: int  # How many times SL was trailed
    candle_index: int = 0  # Entry candle index for visualization


class LiquidityFinder:
    """
    ICT-Consistent Liquidity Detection
    
    Finds:
    - Swing highs/lows
    - Equal highs/lows (EQH/EQL)
    - Session highs/lows
    """
    
    def __init__(self, swing_lookback: int = 10, eq_tolerance: float = 0.0005):
        self.swing_lookback = swing_lookback
        self.eq_tolerance = eq_tolerance  # 0.05% tolerance for equal levels
    
    def find_swing_lows(self, candles: List[Dict], end_idx: int, count: int = 5) -> List[float]:
        """Find recent swing lows (potential sell-side liquidity)"""
        swing_lows = []
        start_idx = max(0, end_idx - self.swing_lookback * 3)
        
        for i in range(start_idx + 2, end_idx - 2):
            if i < 2 or i >= len(candles) - 2:
                continue
            
            low = candles[i]["low"]
            # Swing low: lower than 2 candles on each side
            is_swing = all(
                candles[i]["low"] <= candles[j]["low"]
                for j in range(i - 2, i + 3) if j != i and 0 <= j < len(candles)
            )
            if is_swing:
                swing_lows.append((i, low))
        
        # Return most recent swing lows
        swing_lows.sort(key=lambda x: x[0], reverse=True)
        return [s[1] for s in swing_lows[:count]]
    
    def find_swing_highs(self, candles: List[Dict], end_idx: int, count: int = 5) -> List[float]:
        """Find recent swing highs (potential buy-side liquidity)"""
        swing_highs = []
        start_idx = max(0, end_idx - self.swing_lookback * 3)
        
        for i in range(start_idx + 2, end_idx - 2):
            if i < 2 or i >= len(candles) - 2:
                continue
            
            high = candles[i]["high"]
            # Swing high: higher than 2 candles on each side
            is_swing = all(
                candles[i]["high"] >= candles[j]["high"]
                for j in range(i - 2, i + 3) if j != i and 0 <= j < len(candles)
            )
            if is_swing:
                swing_highs.append((i, high))
        
        # Return most recent swing highs
        swing_highs.sort(key=lambda x: x[0], reverse=True)
        return [s[1] for s in swing_highs[:count]]
    
    def find_eql(self, candles: List[Dict], end_idx: int) -> Optional[float]:
        """Find Equal Lows (EQL) - strong sell-side liquidity"""
        lows = [c["low"] for c in candles[max(0, end_idx - 20):end_idx]]
        
        for i, low1 in enumerate(lows):
            for j, low2 in enumerate(lows[i + 1:], i + 1):
                if abs(low1 - low2) / low1 < self.eq_tolerance:
                    return min(low1, low2)
        return None
    
    def find_eqh(self, candles: List[Dict], end_idx: int) -> Optional[float]:
        """Find Equal Highs (EQH) - strong buy-side liquidity"""
        highs = [c["high"] for c in candles[max(0, end_idx - 20):end_idx]]
        
        for i, high1 in enumerate(highs):
            for j, high2 in enumerate(highs[i + 1:], i + 1):
                if abs(high1 - high2) / high1 < self.eq_tolerance:
                    return max(high1, high2)
        return None
    
    def get_session_low(self, candles: List[Dict], end_idx: int, session_candles: int = 20) -> float:
        """Get session low"""
        start = max(0, end_idx - session_candles)
        end = max(start + 1, end_idx)  # Ensure at least one candle
        slice_candles = candles[start:end]
        if not slice_candles:
            return candles[0]["low"] if candles else 0
        return min(c["low"] for c in slice_candles)
    
    def get_session_high(self, candles: List[Dict], end_idx: int, session_candles: int = 20) -> float:
        """Get session high"""
        start = max(0, end_idx - session_candles)
        end = max(start + 1, end_idx)  # Ensure at least one candle
        slice_candles = candles[start:end]
        if not slice_candles:
            return candles[0]["high"] if candles else 0
        return max(c["high"] for c in slice_candles)


class ModelScorer:
    """
    Model-Specific Scoring System (Institutional Approach)
    
    Instead of binary ALLOW/INVALID, scores trades based on:
        - Time quality (killzone, macro timing)
        - Liquidity quality (sweep, EQH/EQL, PDH/PDL)
        - Structure quality (BOS, displacement strength)
        - Location quality (OB, FVG, Breaker)
        - Momentum (displacement candle strength)
    
    Each model has different weightings based on its intent.
    """
    
    # Model-specific weight configurations
    MODEL_WEIGHTS = {
        "2024_MENTORSHIP": {
            "time": 15,
            "liquidity": 30,
            "structure": 30,
            "location": 25,
            "entry_full": 75,
            "entry_half": 65,
            "entry_watchlist": 55
        },
        "SILVER_BULLET": {
            "time": 35,
            "liquidity": 20,
            "structure": 25,
            "location": 20,
            "entry_full": 80,
            "entry_half": 70,
            "entry_watchlist": 60
        },
        "MMXM": {
            "time": 20,
            "liquidity": 25,
            "structure": 30,
            "location": 25,
            "entry_full": 75,
            "entry_half": 65,
            "entry_watchlist": 55
        },
        "UNICORN": {
            "time": 15,
            "liquidity": 25,
            "structure": 25,
            "location": 35,  # Nested OB+FVG = location matters most
            "entry_full": 80,
            "entry_half": 70,
            "entry_watchlist": 60
        },
        # Default for unknown models
        "DEFAULT": {
            "time": 25,
            "liquidity": 25,
            "structure": 25,
            "location": 25,
            "entry_full": 75,
            "entry_half": 65,
            "entry_watchlist": 55
        }
    }
    
    def __init__(self):
        pass
    
    def get_weights(self, model: str) -> Dict[str, int]:
        """Get scoring weights for a specific model"""
        # Normalize model name
        model_upper = model.upper().replace(" ", "_")
        return self.MODEL_WEIGHTS.get(model_upper, self.MODEL_WEIGHTS["DEFAULT"])
    
    def score_trade(self, decision: Dict[str, Any]) -> ModelScore:
        """
        Score a trade decision based on model-specific criteria.
        
        Args:
            decision: Decision snapshot from nox_log
        
        Returns:
            ModelScore with breakdown and recommendation
        """
        model = decision.get("model", {}).get("model_selected", "DEFAULT")
        weights = self.get_weights(model)
        
        # Extract relevant data from decision
        time_data = decision.get("time", {})
        liquidity_data = decision.get("liquidity", {})
        structure_data = decision.get("structure", {})
        pd_array_data = decision.get("pd_array", {})
        confidence = decision.get("confidence", {})
        
        # Calculate individual scores (0-100 each)
        time_score = self._score_time(time_data)
        liquidity_score = self._score_liquidity(liquidity_data)
        structure_score = self._score_structure(structure_data)
        location_score = self._score_location(pd_array_data)
        momentum_score = self._score_momentum(structure_data)
        
        # Calculate weighted total
        total_score = (
            (time_score * weights["time"] / 100) +
            (liquidity_score * weights["liquidity"] / 100) +
            (structure_score * weights["structure"] / 100) +
            (location_score * weights["location"] / 100)
        )
        
        # Apply momentum penalty for SILVER_BULLET
        if model.upper() == "SILVER_BULLET" and momentum_score < 50:
            total_score -= 20
        
        # Determine grade and size recommendation
        grade, size = self._get_recommendation(total_score, weights)
        
        return ModelScore(
            model=model,
            time_score=round(time_score, 1),
            liquidity_score=round(liquidity_score, 1),
            structure_score=round(structure_score, 1),
            location_score=round(location_score, 1),
            momentum_score=round(momentum_score, 1),
            total_score=round(total_score, 1),
            grade=grade,
            size_recommendation=size
        )
    
    def _score_time(self, time_data: Dict) -> float:
        """Score time quality (0-100)"""
        score = 0
        
        # In killzone = base score
        if time_data.get("in_killzone", False):
            score += 50
            
            # Which killzone matters
            kz = time_data.get("current_killzone", "")
            if kz in ["NY_AM", "LONDON_OPEN"]:
                score += 30  # Prime killzones
            elif kz == "NY_PM":
                score += 20
            else:
                score += 10
        
        # Time left in killzone
        time_left = time_data.get("time_left_in_kz", 0)
        if time_left > 30:
            score += 20  # Good time remaining
        elif time_left > 15:
            score += 10
        
        return min(100, score)
    
    def _score_liquidity(self, liquidity_data: Dict) -> float:
        """Score liquidity quality (0-100)"""
        score = 0
        
        # Liquidity taken = crucial
        if liquidity_data.get("taken", False):
            score += 50
            
            # Type of liquidity
            liq_type = liquidity_data.get("type", "")
            if liq_type in ["PDH", "PDL", "PWH", "PWL"]:
                score += 30  # External liquidity = strong
            elif liq_type in ["EQH", "EQL"]:
                score += 25  # Equal H/L = strong
            elif liq_type in ["session_high", "session_low"]:
                score += 20
            else:
                score += 15
        
        # Pending liquidity as target
        pending = liquidity_data.get("pending_targets", [])
        if pending:
            score += 20
        
        return min(100, score)
    
    def _score_structure(self, structure_data: Dict) -> float:
        """Score structure quality (0-100)"""
        score = 0
        
        # Structure event
        event = structure_data.get("event", "")
        if event:
            score += 40
            
            # Event type
            if event in ["MSS", "CHOCH"]:
                score += 30  # Strong reversal signal
            elif event == "BOS":
                score += 25  # Continuation
            else:
                score += 15
        
        # Bias alignment
        if structure_data.get("bias"):
            score += 20
        
        # Displacement present
        if structure_data.get("displacement", False):
            score += 10
        
        return min(100, score)
    
    def _score_location(self, pd_array_data: Dict) -> float:
        """Score location quality (0-100)"""
        score = 0
        
        # In PD array
        if pd_array_data.get("in_pd_array", False):
            score += 50
            
            # PD array type
            pd_type = pd_array_data.get("type", "")
            if pd_type in ["BULLISH_OB", "BEARISH_OB", "BISI", "SIBI"]:
                score += 25
            elif pd_type in ["BULLISH_BREAKER", "BEARISH_BREAKER", "REJECTION_BLOCK"]:
                score += 20
            elif pd_type == "BPR":
                score += 15
            else:
                score += 15
        
        # Premium/Discount zone
        zone = pd_array_data.get("zone", "")
        if zone in ["discount", "premium"]:
            score += 25
        
        return min(100, score)
    
    def _score_momentum(self, structure_data: Dict) -> float:
        """Score momentum/displacement strength (0-100)"""
        score = 50  # Base
        
        # Displacement strength (if available)
        if structure_data.get("displacement", False):
            score += 30
        
        # BOS strength
        if structure_data.get("bos_strength"):
            score += 20
        
        return min(100, score)
    
    def _get_recommendation(self, score: float, weights: Dict) -> Tuple[str, str]:
        """Get grade and size recommendation based on score"""
        if score >= weights["entry_full"]:
            return ("A", "FULL_SIZE")
        elif score >= weights["entry_half"]:
            return ("B", "HALF_SIZE")
        elif score >= weights["entry_watchlist"]:
            return ("C", "WATCHLIST")
        else:
            return ("F", "SKIP")


class OutcomeEvaluator:
    """
    Post-Replay Outcome Evaluator (v2.0 - Dynamic RR Architecture)
    
    ⚠️ This is post-analysis only - NOX never sees these values.
    
    KEY CHANGES FROM v1.0:
        ❌ OLD: RR checked at entry → rejected 60%+ as INVALID
        ✅ NEW: RR is EARNED through trade progression (state machine)
    
    Features:
        - NO RR check at entry (Phase 1 - Entry Permission)
        - Dynamic RR promotion via state machine (Phase 2)
        - Model-specific scoring
        - Liquidity-based stop loss
        - Intelligent trailing
        - Detailed R-multiple tracking
    """
    
    def __init__(
        self,
        candles: List[Dict],
        min_rr: float = 2.0,
        swing_lookback: int = 10,
        trail_after_r: float = 1.0,  # Start trailing after 1R
        session_candles: int = 20
    ):
        """
        Args:
            candles: Full OHLC data (forward looking allowed)
            min_rr: Minimum Risk:Reward required (default 1:2)
            swing_lookback: Candles to look back for swing detection
            trail_after_r: R-multiple to start trailing (default 1R)
            session_candles: Candles considered "in session" for session H/L
        """
        self.candles = candles
        self.min_rr = min_rr
        self.trail_after_r = trail_after_r
        self.session_candles = session_candles
        
        self.liquidity_finder = LiquidityFinder(swing_lookback=swing_lookback)
    
    def find_stop_loss(self, entry_idx: int, direction: str) -> Tuple[float, str]:
        """
        Find ICT-consistent stop loss based on nearest liquidity.
        
        Bullish: nearest sell-side liquidity below entry
        Bearish: nearest buy-side liquidity above entry
        
        Returns:
            Tuple of (stop_loss_price, reason)
        """
        if direction == "bullish":
            # Look for sell-side liquidity below
            candidates = []
            
            # 1. Recent swing lows
            swing_lows = self.liquidity_finder.find_swing_lows(self.candles, entry_idx)
            entry_price = self.candles[entry_idx]["close"]
            
            for sl in swing_lows:
                if sl < entry_price:
                    candidates.append((sl, "swing_low"))
            
            # 2. Equal lows (strongest)
            eql = self.liquidity_finder.find_eql(self.candles, entry_idx)
            if eql and eql < entry_price:
                candidates.append((eql, "EQL"))
            
            # 3. Session low
            session_low = self.liquidity_finder.get_session_low(self.candles, entry_idx, self.session_candles)
            if session_low < entry_price:
                candidates.append((session_low, "session_low"))
            
            # Find nearest (highest value below entry = tightest stop)
            if candidates:
                candidates.sort(key=lambda x: x[0], reverse=True)  # Nearest = highest below
                return candidates[0]
            
            # Fallback: use recent low with small buffer
            recent_low = min(c["low"] for c in self.candles[max(0, entry_idx - 5):entry_idx + 1])
            return (recent_low * 0.9998, "recent_low_fallback")
        
        else:  # Bearish
            # Look for buy-side liquidity above
            candidates = []
            
            # 1. Recent swing highs
            swing_highs = self.liquidity_finder.find_swing_highs(self.candles, entry_idx)
            entry_price = self.candles[entry_idx]["close"]
            
            for sh in swing_highs:
                if sh > entry_price:
                    candidates.append((sh, "swing_high"))
            
            # 2. Equal highs (strongest)
            eqh = self.liquidity_finder.find_eqh(self.candles, entry_idx)
            if eqh and eqh > entry_price:
                candidates.append((eqh, "EQH"))
            
            # 3. Session high
            session_high = self.liquidity_finder.get_session_high(self.candles, entry_idx, self.session_candles)
            if session_high > entry_price:
                candidates.append((session_high, "session_high"))
            
            # Find nearest (lowest value above entry = tightest stop)
            if candidates:
                candidates.sort(key=lambda x: x[0])  # Nearest = lowest above
                return candidates[0]
            
            # Fallback
            recent_high = max(c["high"] for c in self.candles[max(0, entry_idx - 5):entry_idx + 1])
            return (recent_high * 1.0002, "recent_high_fallback")
    
    def find_tp_targets(self, entry_idx: int, direction: str, entry_price: float) -> List[Tuple[float, str]]:
        """
        Find progressive TP targets (ICT trailing logic).
        
        TP Ladder:
            1. Recent opposite swing
            2. Session H/L
            3. External liquidity (PDH/PDL approximated by previous session)
        
        Returns:
            List of (price, reason) ordered by proximity
        """
        targets = []
        
        if direction == "bullish":
            # Looking for resistance / sell targets
            
            # 1. Recent swing highs
            swing_highs = self.liquidity_finder.find_swing_highs(self.candles, entry_idx)
            for sh in swing_highs:
                if sh > entry_price:
                    targets.append((sh, "swing_high"))
            
            # 2. Session high
            session_high = self.liquidity_finder.get_session_high(self.candles, entry_idx, self.session_candles)
            if session_high > entry_price:
                targets.append((session_high, "session_high"))
            
            # 3. PDH (previous day high - approximate with extended lookback)
            if entry_idx > self.session_candles * 2:
                pdh = max(
                    c["high"] for c in self.candles[
                        max(0, entry_idx - self.session_candles * 2):entry_idx - self.session_candles
                    ]
                )
                if pdh > entry_price:
                    targets.append((pdh, "PDH"))
        
        else:  # Bearish
            # Looking for support / buy targets
            
            # 1. Recent swing lows
            swing_lows = self.liquidity_finder.find_swing_lows(self.candles, entry_idx)
            for sl in swing_lows:
                if sl < entry_price:
                    targets.append((sl, "swing_low"))
            
            # 2. Session low
            session_low = self.liquidity_finder.get_session_low(self.candles, entry_idx, self.session_candles)
            if session_low < entry_price:
                targets.append((session_low, "session_low"))
            
            # 3. PDL
            if entry_idx > self.session_candles * 2:
                pdl = min(
                    c["low"] for c in self.candles[
                        max(0, entry_idx - self.session_candles * 2):entry_idx - self.session_candles
                    ]
                )
                if pdl < entry_price:
                    targets.append((pdl, "PDL"))
        
        # Sort by proximity to entry
        if direction == "bullish":
            targets.sort(key=lambda x: x[0])  # Ascending (nearest first)
        else:
            targets.sort(key=lambda x: x[0], reverse=True)  # Descending (nearest first)
        
        return targets
    
    def evaluate_trade(self, trade_event: Dict[str, Any], decision: Optional[Dict] = None) -> Optional[TradeResult]:
        """
        Evaluate a single trade with v2.0 Dynamic RR Architecture.
        
        ================================================================================
        2-PHASE EVALUATION LOGIC
        ================================================================================
        
        PHASE 1 - ENTRY PERMISSION (NO RR CHECK):
            ✅ Just validate: time, liquidity, structure, PD array
            ✅ If gates pass → ENTER (no RR validation here)
            
        PHASE 2 - RR PROMOTION (STATE MACHINE):
            OPEN → BREAKEVEN (1R) → TRAILING (2R) → RUNNER (3R) → EXITED
            ✅ RR is EARNED through price action, not predicted
        
        ================================================================================
        
        Args:
            trade_event: Dictionary containing:
                - candle_index: Index of entry candle
                - entry_price: Entry price (or uses close of candle)
                - direction: "bullish" or "bearish"
                - model: Model name that triggered the trade
                - timestamp: Entry timestamp
            decision: Original decision snapshot (for scoring)
        
        Returns:
            TradeResult or None if trade is invalid
        """
        entry_idx = trade_event["candle_index"]
        direction = trade_event.get("direction", "bullish")
        model = trade_event.get("model", "unknown")
        timestamp = trade_event.get("timestamp", "")
        
        # Bounds check - candle_index might be 1-based or out of range
        if entry_idx < 0 or entry_idx >= len(self.candles):
            if entry_idx > 0 and (entry_idx - 1) < len(self.candles):
                entry_idx = entry_idx - 1
            else:
                return None  # Invalid index
        
        # Get entry price (use close if not specified)
        if "entry_price" in trade_event:
            entry_price = trade_event["entry_price"]
        else:
            entry_price = self.candles[entry_idx]["close"]
        
        # ========================================
        # PHASE 1: ENTRY PERMISSION (NO RR CHECK)
        # ========================================
        # Find Stop Loss (ICT liquidity-based)
        sl_price, sl_reason = self.find_stop_loss(entry_idx, direction)
        risk = abs(entry_price - sl_price)
        
        if risk == 0:
            return None  # Invalid trade - no risk defined
        
        # ❌ REMOVED: RR validation at entry
        # The old code checked projected_rr < min_rr here
        # NEW: We enter regardless of projected RR
        # RR will be EARNED through trade progression
        
        # ========================================
        # PHASE 2: RR PROMOTION (STATE MACHINE)
        # ========================================
        # Initialize trade state
        state = TradeState.OPEN
        current_sl = sl_price
        trailing_moves = 0
        max_r = 0.0
        mfe = 0.0  # Max Favorable Excursion
        mae = 0.0  # Max Adverse Excursion
        
        outcome = "LOSS"
        exit_price = sl_price
        exit_idx = len(self.candles) - 1
        exit_reason = "end_of_data"
        
        # Track session targets (unlocked at RUNNER state)
        session_targets_unlocked = False
        
        for i in range(entry_idx + 1, len(self.candles)):
            candle = self.candles[i]
            high = candle["high"]
            low = candle["low"]
            
            # Calculate current R excursions
            if direction == "bullish":
                current_mfe = (high - entry_price) / risk
                current_mae = (entry_price - low) / risk
                price_vs_sl = low - current_sl
            else:  # Bearish
                current_mfe = (entry_price - low) / risk
                current_mae = (high - entry_price) / risk
                price_vs_sl = current_sl - high
            
            # Update max excursions
            mfe = max(mfe, current_mfe)
            mae = max(mae, current_mae)
            max_r = max(max_r, current_mfe)
            
            # ========================================
            # STATE MACHINE TRANSITIONS
            # ========================================
            
            # OPEN → BREAKEVEN (at 1R)
            if state == TradeState.OPEN and current_mfe >= 1.0:
                current_sl = entry_price  # Move SL to breakeven
                state = TradeState.BREAKEVEN
                trailing_moves += 1
            
            # BREAKEVEN → TRAILING (at 2R)
            if state == TradeState.BREAKEVEN and current_mfe >= 2.0:
                state = TradeState.TRAILING
                # Enable swing-based trailing
            
            # TRAILING → RUNNER (at 3R)
            if state == TradeState.TRAILING and current_mfe >= 3.0:
                state = TradeState.RUNNER
                session_targets_unlocked = True
            
            # ========================================
            # CHECK: Stop Loss Hit
            # ========================================
            if price_vs_sl <= 0:
                state = TradeState.EXITED
                exit_price = current_sl
                exit_idx = i
                
                # Determine outcome based on where we exited
                # Calculate actual_r at exit point
                if direction == "bullish":
                    exit_r = (exit_price - entry_price) / risk
                else:
                    exit_r = (entry_price - exit_price) / risk
                
                # Classify outcome based on actual exit R, not max_r
                if exit_r > 0.1:  # Small profit threshold
                    outcome = "WIN"
                    if trailing_moves > 1:
                        exit_reason = "trailing_stop_hit"
                    else:
                        exit_reason = "profit_stop_hit"
                elif abs(exit_r) <= 0.1:  # Near breakeven
                    outcome = "BREAKEVEN"
                    exit_reason = "breakeven_stop_hit"
                else:
                    outcome = "LOSS"
                    exit_reason = "initial_stop_hit"
                if trailing_moves > 1:
                    exit_reason = "trailing_stop_hit"
                elif trailing_moves == 1:
                    exit_reason = "breakeven_stop_hit"
                else:
                    exit_reason = "initial_stop_hit"
                break
            
            # ========================================
            # TRAILING LOGIC (when in TRAILING/RUNNER state)
            # ========================================
            if state in [TradeState.TRAILING, TradeState.RUNNER]:
                # Trail SL to last protected swing
                if direction == "bullish":
                    recent_swings = self.liquidity_finder.find_swing_lows(self.candles, i)
                    valid_swings = [s for s in recent_swings if s > entry_price and s < high]
                    if valid_swings:
                        new_sl = max(valid_swings)  # Highest swing low
                        if new_sl > current_sl:
                            current_sl = new_sl
                            trailing_moves += 1
                else:
                    recent_swings = self.liquidity_finder.find_swing_highs(self.candles, i)
                    valid_swings = [s for s in recent_swings if s < entry_price and s > low]
                    if valid_swings:
                        new_sl = min(valid_swings)  # Lowest swing high
                        if new_sl < current_sl:
                            current_sl = new_sl
                            trailing_moves += 1
            
            # ========================================
            # SESSION TARGET CHECK (RUNNER state only)
            # ========================================
            if state == TradeState.RUNNER and session_targets_unlocked:
                if direction == "bullish":
                    session_high = self.liquidity_finder.get_session_high(self.candles, i, self.session_candles)
                    if high >= session_high:
                        outcome = "WIN"
                        exit_price = session_high
                        exit_idx = i
                        exit_reason = "session_target_reached"
                        state = TradeState.EXITED
                        break
                else:
                    session_low = self.liquidity_finder.get_session_low(self.candles, i, self.session_candles)
                    if low <= session_low:
                        outcome = "WIN"
                        exit_price = session_low
                        exit_idx = i
                        exit_reason = "session_target_reached"
                        state = TradeState.EXITED
                        break
        
        # ========================================
        # CALCULATE ACTUAL R ACHIEVED
        # ========================================
        # Calculate actual R from the exit price
        if direction == "bullish":
            actual_r = (exit_price - entry_price) / risk
        else:
            actual_r = (entry_price - exit_price) / risk
        
        # For end_of_data, use the last price as exit
        if exit_reason == "end_of_data" and outcome == "LOSS":
            # If we never exited, assume last candle close as exit
            last_close = self.candles[-1]["close"]
            if direction == "bullish":
                actual_r = (last_close - entry_price) / risk
            else:
                actual_r = (entry_price - last_close) / risk
            exit_price = last_close
            
            # Re-evaluate outcome based on actual_r
            if actual_r > 0.1:
                outcome = "WIN"
            elif actual_r >= -0.1:
                outcome = "BREAKEVEN"
            else:
                outcome = "LOSS"
                actual_r = -1.0  # Cap loss at 1R (stop loss)
        
        # Get exit timestamp
        exit_timestamp = self.candles[exit_idx].get("timestamp", "")
        if hasattr(exit_timestamp, "isoformat"):
            exit_timestamp = exit_timestamp.isoformat()
        
        return TradeResult(
            entry_timestamp=timestamp,
            entry_price=entry_price,
            direction=direction,
            model=model,
            stop_loss=sl_price,
            risk=risk,
            outcome=outcome,
            exit_price=exit_price,
            exit_timestamp=str(exit_timestamp),
            max_r=round(max_r, 2),
            actual_r=round(actual_r, 2),
            mfe=round(mfe, 2),
            mae=round(mae, 2),
            candles_held=exit_idx - entry_idx,
            exit_reason=exit_reason,
            trailing_moves=trailing_moves,
            candle_index=entry_idx
        )
    
    def evaluate_all_trades(self, decisions: List[Dict]) -> List[TradeResult]:
        """
        Evaluate all TRADE_ALLOWED decisions from nox_log.
        
        Args:
            decisions: List of decision snapshots from nox_log.json
        
        Returns:
            List of TradeResult for all evaluated trades
        """
        results = []
        
        for decision in decisions:
            if decision.get("decision") != "TRADE_ALLOWED":
                continue
            
            # Build trade event from decision snapshot
            trade_event = {
                "candle_index": decision.get("candle_index", 0),
                "entry_price": decision.get("price", {}).get("close", 0),
                "direction": decision.get("structure", {}).get("bias", "bullish"),
                "model": decision.get("model", {}).get("model_selected", "unknown"),
                "timestamp": decision.get("timestamp", "")
            }
            
            result = self.evaluate_trade(trade_event)
            if result:
                results.append(result)
        
        return results
    
    def evaluate_denied_trades(self, decisions: List[Dict]) -> List[TradeResult]:
        """
        Evaluate DENIED/SKIPPED trades to measure denial accuracy.
        
        This answers: "Was NOX correct to skip?"
        
        Args:
            decisions: List of all decision snapshots
        
        Returns:
            List of TradeResult for skipped trades (simulated)
        """
        results = []
        
        for decision in decisions:
            if decision.get("decision") == "TRADE_ALLOWED":
                continue
            
            # Only evaluate denials that had some structure signal
            # (not just random "waiting" states)
            structure_event = decision.get("structure", {}).get("event")
            if not structure_event:
                continue
            
            # Simulate trade as if it was taken
            # For denied trades, model_selected is often None
            # Default to 2024_MENTORSHIP for simulation (primary model)
            model_info = decision.get("model", {})
            model_name = model_info.get("model_selected") if isinstance(model_info, dict) else None
            if not model_name:
                model_name = "2024_MENTORSHIP"  # Default to primary model
            
            trade_event = {
                "candle_index": decision.get("candle_index", 0),
                "entry_price": decision.get("price", {}).get("close", 0),
                "direction": decision.get("structure", {}).get("bias", "bullish"),
                "model": model_name,
                "timestamp": decision.get("timestamp", ""),
                "denial_reason": decision.get("decision_reason", "")
            }
            
            result = self.evaluate_trade(trade_event)
            if result:
                # Mark as denied trade simulation
                results.append(result)
        
        return results


def load_and_evaluate(log_file: str, candles_df) -> Dict[str, Any]:
    """
    Convenience function to load log and evaluate all trades.
    
    Args:
        log_file: Path to nox_log.json
        candles_df: DataFrame with OHLC data
    
    Returns:
        Dictionary with allowed_trades and denied_trades results
    """
    import json
    
    # Load decisions
    with open(log_file, "r") as f:
        decisions = json.load(f)
    
    # Convert DataFrame to list of dicts
    candles = candles_df.to_dict("records")
    
    # Create evaluator
    evaluator = OutcomeEvaluator(candles)
    
    # Evaluate
    allowed_results = evaluator.evaluate_all_trades(decisions)
    denied_results = evaluator.evaluate_denied_trades(decisions)
    
    return {
        "allowed_trades": allowed_results,
        "denied_trades": denied_results
    }
