"""
ICT-Consistent Outcome Evaluator

This module evaluates NOX trade decisions AFTER replay with forward-looking data.
Uses ICT logic for stop loss (nearest liquidity) and take profit (trailing multi-stage).

⚠️ IMPORTANT: This is POST-ANALYSIS ONLY
    - NOX Engine NEVER sees TP/SL
    - This evaluator CAN look forward in time
    - Used purely for measuring performance
    
Stop Loss Logic (ICT-Consistent):
    Bullish: SL = nearest sell-side liquidity below entry
        - Recent swing low
        - EQL (Equal Lows)
        - Session low
    
    Bearish: SL = nearest buy-side liquidity above entry  
        - Recent swing high
        - EQH (Equal Highs)
        - Session high

Take Profit Logic (Trailing Multi-Stage):
    TP Ladder (in order):
        1. Recent opposite swing
        2. Session High / Low
        3. Next external liquidity (PDH / PDL)
    
    Trailing Rules:
        - Once 1R reached → move SL to breakeven
        - At 2R → trail SL to last protected swing
        - Continue until SL hit or session ends
    
    ❌ If projected RR < 1:2 → trade INVALID for evaluation
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import json


class TradeDirection(Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"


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


class OutcomeEvaluator:
    """
    Post-Replay Outcome Evaluator
    
    Evaluates trades using ICT-consistent TP/SL logic.
    ⚠️ This is post-analysis only - NOX never sees these values.
    
    Features:
        - Liquidity-based stop loss
        - Trailing take profit
        - Minimum 1:2 RR enforcement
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
    
    def evaluate_trade(self, trade_event: Dict[str, Any]) -> Optional[TradeResult]:
        """
        Evaluate a single trade with ICT-consistent TP/SL logic.
        
        Uses:
            - Liquidity-based stop loss
            - Trailing take profit
            - Minimum RR enforcement
        
        Args:
            trade_event: Dictionary containing:
                - candle_index: Index of entry candle
                - entry_price: Entry price (or uses close of candle)
                - direction: "bullish" or "bearish"
                - model: Model name that triggered the trade
                - timestamp: Entry timestamp
        
        Returns:
            TradeResult or None if trade is invalid
        """
        entry_idx = trade_event["candle_index"]
        direction = trade_event.get("direction", "bullish")
        model = trade_event.get("model", "unknown")
        timestamp = trade_event.get("timestamp", "")
        
        # Bounds check - candle_index might be 1-based or out of range
        if entry_idx < 0 or entry_idx >= len(self.candles):
            # Try 0-based index (subtract 1 if 1-based)
            if entry_idx > 0 and (entry_idx - 1) < len(self.candles):
                entry_idx = entry_idx - 1
            else:
                return None  # Invalid index
        
        # Get entry price (use close if not specified)
        if "entry_price" in trade_event:
            entry_price = trade_event["entry_price"]
        else:
            entry_price = self.candles[entry_idx]["close"]
        
        # STEP 1: Find Stop Loss (ICT liquidity-based)
        sl_price, sl_reason = self.find_stop_loss(entry_idx, direction)
        risk = abs(entry_price - sl_price)
        
        if risk == 0:
            return None  # Invalid trade - no risk defined
        
        # STEP 2: Check Minimum RR
        # Find first TP target and check if 1:2 is achievable
        tp_targets = self.find_tp_targets(entry_idx, direction, entry_price)
        
        if not tp_targets:
            # Use minimum 2R projection as fallback
            if direction == "bullish":
                projected_tp = entry_price + (self.min_rr * risk)
            else:
                projected_tp = entry_price - (self.min_rr * risk)
        else:
            # Check if any target achieves minimum RR
            projected_tp = tp_targets[0][0]
            for tp, _ in tp_targets:
                tp_distance = abs(tp - entry_price)
                if tp_distance >= self.min_rr * risk:
                    projected_tp = tp
                    break
        
        projected_rr = abs(projected_tp - entry_price) / risk
        if projected_rr < self.min_rr:
            # Trade INVALID - doesn't meet minimum RR
            return TradeResult(
                entry_timestamp=timestamp,
                entry_price=entry_price,
                direction=direction,
                model=model,
                stop_loss=sl_price,
                risk=risk,
                outcome="INVALID",
                exit_price=entry_price,
                exit_timestamp=timestamp,
                max_r=0,
                actual_r=0,
                mfe=0,
                mae=0,
                candles_held=0,
                exit_reason=f"RR < {self.min_rr} (projected: {projected_rr:.2f})",
                trailing_moves=0,
                candle_index=entry_idx
            )
        
        # STEP 3: Simulate Trade with Trailing Logic
        current_sl = sl_price
        trailing_moves = 0
        max_r = 0
        mfe = 0  # Max Favorable Excursion
        mae = 0  # Max Adverse Excursion
        
        outcome = "LOSS"
        exit_price = sl_price
        exit_idx = len(self.candles) - 1
        exit_reason = "end_of_data"
        
        # Track last protected swing for trailing
        last_protected_swing = entry_price
        be_moved = False  # Breakeven moved
        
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
            
            # CHECK: Stop Loss Hit
            if price_vs_sl <= 0:
                outcome = "WIN" if max_r >= self.min_rr else "LOSS"
                exit_price = current_sl
                exit_idx = i
                exit_reason = "stop_hit" if not be_moved else "trailing_stop_hit"
                break
            
            # TRAILING LOGIC
            # At 1R: Move SL to breakeven
            if current_mfe >= self.trail_after_r and not be_moved:
                current_sl = entry_price
                be_moved = True
                trailing_moves += 1
            
            # At 2R+: Trail SL to last protected swing
            if current_mfe >= 2.0:
                outcome = "WIN"  # Minimum target achieved
                
                # Find new trailing stop (last swing in our favor)
                if direction == "bullish":
                    # Trail below recent swing low
                    recent_swings = self.liquidity_finder.find_swing_lows(self.candles, i)
                    valid_swings = [s for s in recent_swings if s > entry_price and s < high]
                    if valid_swings:
                        new_sl = max(valid_swings)  # Highest swing low
                        if new_sl > current_sl:
                            current_sl = new_sl
                            last_protected_swing = new_sl
                            trailing_moves += 1
                else:
                    # Trail above recent swing high
                    recent_swings = self.liquidity_finder.find_swing_highs(self.candles, i)
                    valid_swings = [s for s in recent_swings if s < entry_price and s > low]
                    if valid_swings:
                        new_sl = min(valid_swings)  # Lowest swing high
                        if new_sl < current_sl:
                            current_sl = new_sl
                            last_protected_swing = new_sl
                            trailing_moves += 1
        
        # Calculate actual R achieved
        if outcome == "WIN":
            actual_r = max_r if exit_reason != "stop_hit" else (abs(exit_price - entry_price) / risk)
        else:
            actual_r = -1.0  # Full loss
        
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
            trade_event = {
                "candle_index": decision.get("candle_index", 0),
                "entry_price": decision.get("price", {}).get("close", 0),
                "direction": decision.get("structure", {}).get("bias", "bullish"),
                "model": decision.get("model", {}).get("model_selected", "DENIED"),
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
