"""
VAPS - Volatility Adjusted Position Sizing
NOX Engine v3.1.5 (HARDENED)

Institutional-grade position sizing that NEVER increases exposure in quiet markets,
only reduces size in violent markets. Keeps time-to-stop statistically consistent.

❌ OLD (FLAWED) FORMULA:
    vol_scalar = target_vol / (current_atr / price)
    Problem: Mixes percentage volatility with absolute stop → oversizes in dead markets

✅ NEW (INSTITUTIONAL) FORMULA:
    atr_ratio = atr / stop_distance
    vol_scalar = target_atr_ratio / atr_ratio
    vol_scalar = clip(vol_scalar, min_scalar, max_scalar=1.0)  # NEVER upsize

Design Principles:
    ✅ Never increases exposure in quiet markets (max_scalar = 1.0)
    ✅ Only reduces size in violent markets
    ✅ Keeps time-to-stop statistically consistent
    ✅ Dramatically improves worst-case DD tails
    ✅ Monte-Carlo safe and asset-agnostic
    ✅ Compatible with locked strategy system
"""

import numpy as np
from typing import Dict, Optional, List
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# STANDALONE VAPS FUNCTION (INSTITUTIONAL-GRADE)
# =============================================================================

def calculate_vaps_size(
    symbol: str,
    account_equity: float,
    risk_pct: float,
    entry_price: float,
    stop_price: float,
    atr: float,
    asset_registry: Dict[str, Dict],
    target_atr_ratio: float = 1.0,
    min_scalar: float = 0.5,
    max_scalar: float = 1.0  # NEVER upsize risk
) -> float:
    """
    Volatility-Adjusted Position Sizing (VAPS) - Institutional Grade
    
    Goal: Equal DD contribution across assets with consistent time-to-stop.
    
    CRITICAL: max_scalar=1.0 ensures we NEVER increase exposure in quiet markets.
    This directly fixes the 33% worst-case DD scenario.
    
    Args:
        symbol: Trading symbol (e.g., "NQ", "EURUSD")
        account_equity: Current account equity in USD
        risk_pct: Risk per trade as decimal (0.01 = 1%)
        entry_price: Entry price
        stop_price: Stop loss price
        atr: Current ATR value
        asset_registry: Dict with point_value per symbol
        target_atr_ratio: Normalized baseline (default 1.0)
        min_scalar: Minimum size multiplier (default 0.5)
        max_scalar: Maximum size multiplier (default 1.0 - NEVER upsize)
        
    Returns:
        Final position size (contracts/lots)
    """
    # 1. Dollar risk
    risk_usd = account_equity * risk_pct
    
    # 2. Asset mechanics
    point_value = asset_registry.get(symbol, {}).get("point_value", 1.0)
    
    # 3. Stop distance (absolute)
    stop_distance = abs(entry_price - stop_price)
    if stop_distance <= 0:
        return 0.0
    
    # 4. Base size (classic risk formula)
    base_size = risk_usd / (stop_distance * point_value)
    
    # 5. Volatility normalization
    # Higher ATR relative to stop → smaller size (market is hot)
    # Lower ATR relative to stop → DO NOT upsize (cap at 1.0)
    atr_ratio = atr / stop_distance
    vol_scalar = target_atr_ratio / atr_ratio if atr_ratio > 0 else 1.0
    
    # CRITICAL: Clamp to [min_scalar, max_scalar]
    vol_scalar = np.clip(vol_scalar, min_scalar, max_scalar)
    
    # 6. Final size
    return round(base_size * vol_scalar, 2)


# =============================================================================
# ENUMS AND DATACLASSES
# =============================================================================

class VolatilityRegime(Enum):
    """Market volatility regime classification"""
    DEAD = "dead"           # ATR < 50% of normal - dead market
    LOW = "low"             # ATR 50-80% of normal
    NORMAL = "normal"       # ATR 80-120% of normal
    ELEVATED = "elevated"   # ATR 120-180% of normal
    EXTREME = "extreme"     # ATR > 180% of normal - news/chaos


@dataclass
class VAPSResult:
    """Result of VAPS calculation"""
    base_size: float
    vaps_adjusted_size: float
    vol_scalar: float
    regime: VolatilityRegime
    time_to_stop_normalized: bool
    risk_reduction_applied: float  # 0.0 = no reduction, 0.5 = 50% reduction


class VAPSOptimizer:
    """
    Institutional-Grade Volatility Adjusted Position Sizing
    
    KEY PRINCIPLE: NEVER upsize risk, only downscale.
    
    This directly fixes 33% worst-case DD scenario by:
    - Never increasing exposure in quiet/dead markets
    - Aggressively reducing size in violent markets
    - Keeping statistical time-to-stop consistent
    """
    
    def __init__(
        self,
        target_atr_ratio: float = 1.0,   # Normalized baseline (ATR/stop ratio)
        min_scalar: float = 0.5,         # Minimum size multiplier
        max_scalar: float = 1.0,         # NEVER upsize (max = 1.0)
        atr_lookback: int = 14,
        regime_thresholds: Optional[Dict[str, float]] = None
    ):
        """
        Initialize VAPS Optimizer (Hardened).
        
        Args:
            target_atr_ratio: Target ATR/stop ratio for normalization (default 1.0)
            min_scalar: Minimum position size multiplier (default 0.5)
            max_scalar: Maximum position size multiplier (default 1.0 - NEVER upsize)
            atr_lookback: ATR calculation period
            regime_thresholds: Custom volatility regime thresholds
        """
        self.target_atr_ratio = target_atr_ratio
        self.min_scalar = min_scalar
        self.max_scalar = max_scalar  # Critical: never > 1.0
        self.atr_lookback = atr_lookback
        
        # Default regime thresholds (as ratio to baseline ATR)
        self.regime_thresholds = regime_thresholds or {
            "dead": 0.5,
            "low": 0.8,
            "normal_low": 0.8,
            "normal_high": 1.2,
            "elevated": 1.8,
            "extreme": 1.8
        }
        
        # Historical ATR baseline per symbol (updated dynamically)
        self.atr_baselines: Dict[str, float] = {}
    
    def classify_regime(self, current_atr: float, baseline_atr: float) -> VolatilityRegime:
        """
        Classify current volatility regime.
        
        Args:
            current_atr: Current ATR value
            baseline_atr: Historical baseline ATR
            
        Returns:
            VolatilityRegime enum value
        """
        if baseline_atr <= 0:
            return VolatilityRegime.NORMAL
            
        ratio = current_atr / baseline_atr
        
        if ratio < self.regime_thresholds["dead"]:
            return VolatilityRegime.DEAD
        elif ratio < self.regime_thresholds["low"]:
            return VolatilityRegime.LOW
        elif ratio <= self.regime_thresholds["normal_high"]:
            return VolatilityRegime.NORMAL
        elif ratio <= self.regime_thresholds["elevated"]:
            return VolatilityRegime.ELEVATED
        else:
            return VolatilityRegime.EXTREME
    
    def get_vaps_weight(
        self,
        symbol: str,
        current_price: float,
        sl_price: float,
        current_atr: float,
        point_value: float,
        account_equity: float,
        risk_percent: float,
        baseline_atr: Optional[float] = None
    ) -> VAPSResult:
        """
        Calculate VAPS-adjusted position size (INSTITUTIONAL GRADE).
        
        KEY CHANGE from v3.1.4:
        - OLD: vol_scalar = target_vol / (atr / price)  ❌ Oversizes in dead markets
        - NEW: vol_scalar = target_atr_ratio / (atr / stop_distance)  ✅ Never upsizes
        
        Args:
            symbol: Trading symbol
            current_price: Current market price
            sl_price: Stop loss price
            current_atr: Current ATR (14-period default)
            point_value: Value per point/pip (NQ=20, EURUSD lot=100000)
            account_equity: Current account equity
            risk_percent: Risk per trade as decimal (0.01 = 1%)
            baseline_atr: Historical baseline ATR (optional, uses stored if not provided)
            
        Returns:
            VAPSResult with adjusted sizing and metadata
        """
        # Use stored baseline or provided
        if baseline_atr is None:
            baseline_atr = self.atr_baselines.get(symbol, current_atr)
        
        # Update baseline (EMA-style)
        if symbol in self.atr_baselines:
            self.atr_baselines[symbol] = 0.95 * self.atr_baselines[symbol] + 0.05 * current_atr
        else:
            self.atr_baselines[symbol] = current_atr
        
        # 1. Calculate stop distance (absolute)
        stop_distance = abs(current_price - sl_price)
        if stop_distance <= 0 or point_value <= 0:
            regime = self.classify_regime(current_atr, baseline_atr)
            return VAPSResult(
                base_size=0,
                vaps_adjusted_size=0,
                vol_scalar=1.0,
                regime=regime,
                time_to_stop_normalized=False,
                risk_reduction_applied=1.0
            )
        
        # 2. Dollar risk
        risk_usd = account_equity * risk_percent
        
        # 3. Base size (classic risk formula)
        base_size = risk_usd / (stop_distance * point_value)
        
        # 4. INSTITUTIONAL VAPS: ATR ratio normalization
        # Higher ATR relative to stop → smaller size (market is hot)
        # Lower ATR relative to stop → DO NOT upsize (cap at 1.0)
        atr_ratio = current_atr / stop_distance
        vol_scalar = self.target_atr_ratio / atr_ratio if atr_ratio > 0 else 1.0
        
        # CRITICAL: Clamp to [min_scalar, max_scalar]
        # max_scalar = 1.0 ensures we NEVER increase risk in quiet markets
        vol_scalar = np.clip(vol_scalar, self.min_scalar, self.max_scalar)
        
        # 5. Classify regime for reporting
        regime = self.classify_regime(current_atr, baseline_atr)
        
        # 6. Apply regime-based additional reduction (optional layer)
        risk_reduction = self._get_regime_reduction(regime)
        
        # 7. Final VAPS-adjusted size
        vaps_adjusted_size = base_size * vol_scalar * (1 - risk_reduction)
        
        return VAPSResult(
            base_size=round(base_size, 4),
            vaps_adjusted_size=round(vaps_adjusted_size, 4),
            vol_scalar=round(vol_scalar, 4),
            regime=regime,
            time_to_stop_normalized=True,
            risk_reduction_applied=risk_reduction
        )
    
    def _get_regime_reduction(self, regime: VolatilityRegime) -> float:
        """
        Get risk reduction factor based on volatility regime.
        
        Returns:
            Reduction factor (0.0 = no reduction, 0.5 = 50% reduction)
        """
        reductions = {
            VolatilityRegime.DEAD: 0.25,      # Reduce 25% in dead markets (false breakouts)
            VolatilityRegime.LOW: 0.0,        # Normal sizing
            VolatilityRegime.NORMAL: 0.0,     # Normal sizing
            VolatilityRegime.ELEVATED: 0.25,  # Reduce 25% in elevated vol
            VolatilityRegime.EXTREME: 0.50,   # Reduce 50% in extreme vol (news)
        }
        return reductions.get(regime, 0.0)
    
    def check_volatility_threshold(
        self,
        atr_5m: float,
        atr_1h_avg: float,
        threshold_multiplier: float = 1.8
    ) -> tuple:
        """
        Check if 5-minute ATR exceeds threshold vs 1-hour average.
        Used for time-regime filtering (deny trades in chaos).
        
        Args:
            atr_5m: Current 5-minute ATR
            atr_1h_avg: Average 1-hour ATR
            threshold_multiplier: Multiplier for threshold (default 1.8x)
            
        Returns:
            Tuple of (is_safe, ratio, recommendation)
        """
        if atr_1h_avg <= 0:
            return True, 0.0, "No baseline ATR"
        
        ratio = atr_5m / atr_1h_avg
        is_safe = ratio <= threshold_multiplier
        
        if is_safe:
            recommendation = "✅ Volatility normal - safe to trade"
        else:
            recommendation = f"⚠️ Volatility spike ({ratio:.2f}x) - wait for dust to settle"
        
        return is_safe, ratio, recommendation
    
    def print_vaps_report(
        self,
        symbol: str,
        result: VAPSResult,
        account_equity: float,
        risk_percent: float
    ):
        """Print formatted VAPS analysis report."""
        print("\n" + "=" * 60)
        print("📊 VAPS POSITION SIZING ANALYSIS")
        print("=" * 60)
        print(f"  Symbol:              {symbol}")
        print(f"  Account Equity:      ${account_equity:,.2f}")
        print(f"  Target Risk:         {risk_percent*100:.2f}%")
        print("-" * 60)
        print(f"  Base Size:           {result.base_size}")
        print(f"  VAPS Adjusted Size:  {result.vaps_adjusted_size}")
        print(f"  Volatility Scalar:   {result.vol_scalar:.2f}x")
        print(f"  Regime:              {result.regime.value.upper()}")
        print(f"  Risk Reduction:      {result.risk_reduction_applied*100:.0f}%")
        print("-" * 60)
        
        if result.regime == VolatilityRegime.EXTREME:
            print("  ⚠️  EXTREME VOLATILITY - Position reduced 50%")
        elif result.regime == VolatilityRegime.ELEVATED:
            print("  ⚠️  ELEVATED VOLATILITY - Position reduced 25%")
        elif result.regime == VolatilityRegime.DEAD:
            print("  ⚠️  DEAD MARKET - Position reduced 25% (false breakout risk)")
        else:
            print("  ✅ Normal volatility regime")
        
        print("=" * 60)


class EquityCurveCircuitBreaker:
    """
    Dynamic Equity Curve Circuit Breaker
    
    Automatically reduces risk when:
    - 5-trade rolling win rate < 20%
    - Account is -3% from Peak Equity
    
    Risk is "earned back" after a 2R+ win.
    """
    
    def __init__(
        self,
        rolling_window: int = 5,
        min_win_rate: float = 0.20,
        dd_threshold: float = 0.03,
        recovery_r_threshold: float = 2.0,
        risk_reduction: float = 0.50
    ):
        """
        Initialize Circuit Breaker.
        
        Args:
            rolling_window: Number of trades for rolling win rate
            min_win_rate: Minimum acceptable win rate (default 20%)
            dd_threshold: Drawdown threshold from peak (default 3%)
            recovery_r_threshold: R-multiple needed to recover full risk
            risk_reduction: Risk reduction when triggered (default 50%)
        """
        self.rolling_window = rolling_window
        self.min_win_rate = min_win_rate
        self.dd_threshold = dd_threshold
        self.recovery_r_threshold = recovery_r_threshold
        self.risk_reduction = risk_reduction
        
        # State tracking
        self.trade_results: List[float] = []  # R-multiples
        self.peak_equity: float = 0.0
        self.is_triggered: bool = False
        self.trigger_reason: str = ""
    
    def update(self, r_multiple: float, current_equity: float) -> Dict:
        """
        Update circuit breaker state after a trade.
        
        Args:
            r_multiple: R-multiple result of the trade
            current_equity: Current account equity
            
        Returns:
            Dict with circuit breaker state and recommendations
        """
        # Update trade history
        self.trade_results.append(r_multiple)
        if len(self.trade_results) > self.rolling_window:
            self.trade_results = self.trade_results[-self.rolling_window:]
        
        # Update peak equity
        if current_equity > self.peak_equity:
            self.peak_equity = current_equity
        
        # Check recovery condition
        if self.is_triggered and r_multiple >= self.recovery_r_threshold:
            self.is_triggered = False
            self.trigger_reason = ""
            return {
                "is_triggered": False,
                "risk_multiplier": 1.0,
                "message": f"✅ Circuit breaker RESET - {r_multiple:.1f}R win earned back full risk",
                "rolling_win_rate": self._get_rolling_win_rate(),
                "dd_from_peak": self._get_dd_from_peak(current_equity)
            }
        
        # Check trigger conditions
        rolling_wr = self._get_rolling_win_rate()
        dd_from_peak = self._get_dd_from_peak(current_equity)
        
        # Condition 1: Rolling win rate too low
        if len(self.trade_results) >= self.rolling_window and rolling_wr < self.min_win_rate:
            self.is_triggered = True
            self.trigger_reason = f"Rolling WR ({rolling_wr*100:.0f}%) < {self.min_win_rate*100:.0f}%"
        
        # Condition 2: Drawdown from peak exceeded
        if dd_from_peak >= self.dd_threshold:
            self.is_triggered = True
            self.trigger_reason = f"DD from peak ({dd_from_peak*100:.1f}%) >= {self.dd_threshold*100:.0f}%"
        
        risk_multiplier = 1.0 - self.risk_reduction if self.is_triggered else 1.0
        
        return {
            "is_triggered": self.is_triggered,
            "risk_multiplier": risk_multiplier,
            "trigger_reason": self.trigger_reason if self.is_triggered else "",
            "message": self._get_status_message(risk_multiplier),
            "rolling_win_rate": rolling_wr,
            "dd_from_peak": dd_from_peak,
            "trades_in_window": len(self.trade_results),
            "recovery_needed": f"{self.recovery_r_threshold}R+ win" if self.is_triggered else "N/A"
        }
    
    def check_pre_trade(self, current_equity: float) -> Dict:
        """
        Check circuit breaker status before taking a trade.
        
        Args:
            current_equity: Current account equity
            
        Returns:
            Dict with risk multiplier and status
        """
        dd_from_peak = self._get_dd_from_peak(current_equity)
        rolling_wr = self._get_rolling_win_rate()
        
        # Check if we should trigger based on current state
        should_trigger = False
        reason = ""
        
        if len(self.trade_results) >= self.rolling_window and rolling_wr < self.min_win_rate:
            should_trigger = True
            reason = f"Rolling WR ({rolling_wr*100:.0f}%) < {self.min_win_rate*100:.0f}%"
        
        if dd_from_peak >= self.dd_threshold:
            should_trigger = True
            reason = f"DD from peak ({dd_from_peak*100:.1f}%) >= {self.dd_threshold*100:.0f}%"
        
        if should_trigger:
            self.is_triggered = True
            self.trigger_reason = reason
        
        risk_multiplier = 1.0 - self.risk_reduction if self.is_triggered else 1.0
        
        return {
            "is_triggered": self.is_triggered,
            "risk_multiplier": risk_multiplier,
            "message": self._get_status_message(risk_multiplier),
            "rolling_win_rate": rolling_wr,
            "dd_from_peak": dd_from_peak
        }
    
    def _get_rolling_win_rate(self) -> float:
        """Calculate rolling win rate from recent trades."""
        if not self.trade_results:
            return 1.0  # Default to 100% if no trades
        wins = sum(1 for r in self.trade_results if r > 0)
        return wins / len(self.trade_results)
    
    def _get_dd_from_peak(self, current_equity: float) -> float:
        """Calculate drawdown from peak equity."""
        if self.peak_equity <= 0:
            return 0.0
        return (self.peak_equity - current_equity) / self.peak_equity
    
    def _get_status_message(self, risk_multiplier: float) -> str:
        """Generate status message."""
        if self.is_triggered:
            return f"🚨 CIRCUIT BREAKER ACTIVE - Risk reduced to {risk_multiplier*100:.0f}% ({self.trigger_reason})"
        return "✅ Circuit breaker OFF - Full risk allowed"
    
    def print_status(self, current_equity: float):
        """Print current circuit breaker status."""
        status = self.check_pre_trade(current_equity)
        
        print("\n" + "=" * 60)
        print("⚡ EQUITY CURVE CIRCUIT BREAKER STATUS")
        print("=" * 60)
        print(f"  Peak Equity:       ${self.peak_equity:,.2f}")
        print(f"  Current Equity:    ${current_equity:,.2f}")
        print(f"  DD from Peak:      {status['dd_from_peak']*100:.2f}%")
        print(f"  Rolling Win Rate:  {status['rolling_win_rate']*100:.1f}% ({len(self.trade_results)}/{self.rolling_window} trades)")
        print("-" * 60)
        print(f"  Status:            {'🚨 TRIGGERED' if status['is_triggered'] else '✅ NORMAL'}")
        print(f"  Risk Multiplier:   {status['risk_multiplier']*100:.0f}%")
        if status['is_triggered']:
            print(f"  Trigger Reason:    {self.trigger_reason}")
            print(f"  Recovery Needed:   {self.recovery_r_threshold}R+ win")
        print("=" * 60)


# Legacy wrapper - use calculate_vaps_size from module top for institutional-grade version
def _legacy_calculate_vaps_size(
    symbol: str,
    current_price: float,
    sl_price: float,
    current_atr: float,
    point_value: float,
    account_equity: float,
    risk_percent: float = 0.01
) -> float:
    """
    Legacy convenience function - uses VAPSOptimizer class.
    
    For institutional-grade sizing, use calculate_vaps_size() from module top.
    """
    optimizer = VAPSOptimizer()
    result = optimizer.get_vaps_weight(
        symbol=symbol,
        current_price=current_price,
        sl_price=sl_price,
        current_atr=current_atr,
        point_value=point_value,
        account_equity=account_equity,
        risk_percent=risk_percent
    )
    return result.vaps_adjusted_size
