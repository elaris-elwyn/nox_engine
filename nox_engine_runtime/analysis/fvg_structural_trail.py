"""
FVG Structural Trail - ICT-Specific Trailing Stop Logic
NOX Engine v3.1.4

Uses Fair Value Gap (FVG) midpoints (consequent encroachment) as dynamic
support/resistance for trailing stops instead of percentage-based trailing.

Design Principles:
    ✅ ICT-aligned (FVG consequent encroachment)
    ✅ Structure-based (not arbitrary percentages)
    ✅ Gives trade "oxygen" to reach next liquidity pool
    ✅ Compatible with existing trailing_logic.py
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import numpy as np


class FVGType(Enum):
    """Fair Value Gap classification"""
    BULLISH = "bullish"   # Gap up (buy side imbalance)
    BEARISH = "bearish"   # Gap down (sell side imbalance)


@dataclass
class FVG:
    """Fair Value Gap data structure"""
    type: FVGType
    high: float           # Top of the gap
    low: float            # Bottom of the gap
    midpoint: float       # Consequent encroachment (50%)
    candle_index: int     # When it was created
    is_inverted: bool = False  # Has price traded through it?
    
    @property
    def size(self) -> float:
        return self.high - self.low


@dataclass
class BreakerBlock:
    """Breaker Block data structure (inverted Order Block)"""
    type: str             # "bullish" or "bearish"
    high: float
    low: float
    midpoint: float
    candle_index: int
    strength: float       # Based on displacement that created it


class FVGStructuralTrail:
    """
    ICT-Specific Structural Trailing Stop Manager
    
    Uses FVG midpoints (consequent encroachment) and Breaker Blocks
    as dynamic support/resistance for trailing stops.
    
    Philosophy: "Lock profit while giving trade oxygen to reach next liquidity pool"
    """
    
    def __init__(
        self,
        min_fvg_size_atr: float = 0.3,  # Minimum FVG size as % of ATR
        max_fvgs_tracked: int = 10,
        use_inversion_logic: bool = True
    ):
        """
        Initialize FVG Structural Trail.
        
        Args:
            min_fvg_size_atr: Minimum FVG size as multiple of ATR
            max_fvgs_tracked: Maximum FVGs to track per direction
            use_inversion_logic: Whether to use inverted FVGs as breakers
        """
        self.min_fvg_size_atr = min_fvg_size_atr
        self.max_fvgs_tracked = max_fvgs_tracked
        self.use_inversion_logic = use_inversion_logic
        
        # FVG tracking
        self.bullish_fvgs: List[FVG] = []
        self.bearish_fvgs: List[FVG] = []
        self.breaker_blocks: List[BreakerBlock] = []
    
    def detect_fvg(
        self,
        candle_minus_2: Dict,
        candle_minus_1: Dict,
        candle_current: Dict,
        candle_index: int,
        atr: float
    ) -> Optional[FVG]:
        """
        Detect Fair Value Gap from 3-candle pattern.
        
        FVG Definition:
        - Bullish: candle[-2].high < candle[0].low (gap up)
        - Bearish: candle[-2].low > candle[0].high (gap down)
        
        Args:
            candle_minus_2: Candle 2 bars ago
            candle_minus_1: Candle 1 bar ago (the displacement candle)
            candle_current: Current candle
            candle_index: Current candle index
            atr: Current ATR for size filtering
            
        Returns:
            FVG object if detected, None otherwise
        """
        # Bullish FVG: Gap up
        if candle_minus_2['high'] < candle_current['low']:
            gap_low = candle_minus_2['high']
            gap_high = candle_current['low']
            gap_size = gap_high - gap_low
            
            if gap_size >= atr * self.min_fvg_size_atr:
                fvg = FVG(
                    type=FVGType.BULLISH,
                    high=gap_high,
                    low=gap_low,
                    midpoint=(gap_high + gap_low) / 2,
                    candle_index=candle_index
                )
                self._add_fvg(fvg)
                return fvg
        
        # Bearish FVG: Gap down
        if candle_minus_2['low'] > candle_current['high']:
            gap_high = candle_minus_2['low']
            gap_low = candle_current['high']
            gap_size = gap_high - gap_low
            
            if gap_size >= atr * self.min_fvg_size_atr:
                fvg = FVG(
                    type=FVGType.BEARISH,
                    high=gap_high,
                    low=gap_low,
                    midpoint=(gap_high + gap_low) / 2,
                    candle_index=candle_index
                )
                self._add_fvg(fvg)
                return fvg
        
        return None
    
    def _add_fvg(self, fvg: FVG):
        """Add FVG to tracking list."""
        if fvg.type == FVGType.BULLISH:
            self.bullish_fvgs.append(fvg)
            if len(self.bullish_fvgs) > self.max_fvgs_tracked:
                self.bullish_fvgs = self.bullish_fvgs[-self.max_fvgs_tracked:]
        else:
            self.bearish_fvgs.append(fvg)
            if len(self.bearish_fvgs) > self.max_fvgs_tracked:
                self.bearish_fvgs = self.bearish_fvgs[-self.max_fvgs_tracked:]
    
    def update_fvg_status(self, current_price: float, current_candle: Dict):
        """
        Update FVG inversion status based on price action.
        
        An FVG becomes "inverted" (and potentially a breaker) when price
        trades fully through it.
        
        Args:
            current_price: Current market price
            current_candle: Current candle OHLC
        """
        # Check bullish FVGs for inversion
        for fvg in self.bullish_fvgs:
            if not fvg.is_inverted and current_candle['low'] < fvg.low:
                fvg.is_inverted = True
                if self.use_inversion_logic:
                    self._create_breaker_from_fvg(fvg, "bearish")
        
        # Check bearish FVGs for inversion
        for fvg in self.bearish_fvgs:
            if not fvg.is_inverted and current_candle['high'] > fvg.high:
                fvg.is_inverted = True
                if self.use_inversion_logic:
                    self._create_breaker_from_fvg(fvg, "bullish")
    
    def _create_breaker_from_fvg(self, fvg: FVG, breaker_type: str):
        """Convert inverted FVG to breaker block."""
        breaker = BreakerBlock(
            type=breaker_type,
            high=fvg.high,
            low=fvg.low,
            midpoint=fvg.midpoint,
            candle_index=fvg.candle_index,
            strength=fvg.size  # Use FVG size as strength proxy
        )
        self.breaker_blocks.append(breaker)
        
        # Keep only recent breakers
        if len(self.breaker_blocks) > self.max_fvgs_tracked:
            self.breaker_blocks = self.breaker_blocks[-self.max_fvgs_tracked:]
    
    def get_structural_sl(
        self,
        trade_direction: str,
        entry_price: float,
        current_price: float,
        current_sl: float,
        current_r: float
    ) -> Tuple[float, str, Optional[FVG]]:
        """
        Calculate structural stop loss using FVG consequent encroachment.
        
        Logic:
        - For LONG: Trail SL to midpoint of most recent bullish FVG below price
        - For SHORT: Trail SL to midpoint of most recent bearish FVG above price
        
        Args:
            trade_direction: "long" or "short"
            entry_price: Trade entry price
            current_price: Current market price
            current_sl: Current stop loss
            current_r: Current R-multiple
            
        Returns:
            Tuple of (new_sl, reason, fvg_used)
        """
        if trade_direction.lower() == "long":
            return self._get_long_structural_sl(
                entry_price, current_price, current_sl, current_r
            )
        else:
            return self._get_short_structural_sl(
                entry_price, current_price, current_sl, current_r
            )
    
    def _get_long_structural_sl(
        self,
        entry_price: float,
        current_price: float,
        current_sl: float,
        current_r: float
    ) -> Tuple[float, str, Optional[FVG]]:
        """
        Get structural SL for long position.
        
        Uses bullish FVG midpoints below current price as support.
        """
        # Filter valid FVGs (not inverted, below current price)
        valid_fvgs = [
            fvg for fvg in self.bullish_fvgs
            if not fvg.is_inverted and fvg.midpoint < current_price
        ]
        
        if not valid_fvgs:
            # Fall back to breaker blocks
            valid_breakers = [
                b for b in self.breaker_blocks
                if b.type == "bullish" and b.midpoint < current_price
            ]
            if valid_breakers:
                # Use highest breaker midpoint
                best_breaker = max(valid_breakers, key=lambda b: b.midpoint)
                new_sl = max(current_sl, best_breaker.midpoint)
                return new_sl, f"Breaker CE at {best_breaker.midpoint:.2f}", None
            return current_sl, "No valid FVG/Breaker", None
        
        # Find the highest FVG midpoint that's still below price
        # This gives the trade "oxygen" while locking profit
        best_fvg = max(valid_fvgs, key=lambda f: f.midpoint)
        
        # Only move SL up, never down
        new_sl = max(current_sl, best_fvg.midpoint)
        
        if new_sl > current_sl:
            reason = f"FVG CE trail to {best_fvg.midpoint:.2f}"
        else:
            reason = "SL unchanged (FVG below current SL)"
        
        return new_sl, reason, best_fvg
    
    def _get_short_structural_sl(
        self,
        entry_price: float,
        current_price: float,
        current_sl: float,
        current_r: float
    ) -> Tuple[float, str, Optional[FVG]]:
        """
        Get structural SL for short position.
        
        Uses bearish FVG midpoints above current price as resistance.
        """
        # Filter valid FVGs (not inverted, above current price)
        valid_fvgs = [
            fvg for fvg in self.bearish_fvgs
            if not fvg.is_inverted and fvg.midpoint > current_price
        ]
        
        if not valid_fvgs:
            # Fall back to breaker blocks
            valid_breakers = [
                b for b in self.breaker_blocks
                if b.type == "bearish" and b.midpoint > current_price
            ]
            if valid_breakers:
                # Use lowest breaker midpoint
                best_breaker = min(valid_breakers, key=lambda b: b.midpoint)
                new_sl = min(current_sl, best_breaker.midpoint) if current_sl > 0 else best_breaker.midpoint
                return new_sl, f"Breaker CE at {best_breaker.midpoint:.2f}", None
            return current_sl, "No valid FVG/Breaker", None
        
        # Find the lowest FVG midpoint that's still above price
        best_fvg = min(valid_fvgs, key=lambda f: f.midpoint)
        
        # Only move SL down (for shorts), never up
        if current_sl <= 0:
            new_sl = best_fvg.midpoint
        else:
            new_sl = min(current_sl, best_fvg.midpoint)
        
        if new_sl < current_sl or current_sl <= 0:
            reason = f"FVG CE trail to {best_fvg.midpoint:.2f}"
        else:
            reason = "SL unchanged (FVG above current SL)"
        
        return new_sl, reason, best_fvg
    
    def get_all_active_fvgs(self, trade_direction: str) -> List[FVG]:
        """
        Get all active (non-inverted) FVGs for a trade direction.
        
        Args:
            trade_direction: "long" or "short"
            
        Returns:
            List of active FVGs sorted by price
        """
        if trade_direction.lower() == "long":
            fvgs = [f for f in self.bullish_fvgs if not f.is_inverted]
            return sorted(fvgs, key=lambda f: f.midpoint, reverse=True)
        else:
            fvgs = [f for f in self.bearish_fvgs if not f.is_inverted]
            return sorted(fvgs, key=lambda f: f.midpoint)
    
    def print_fvg_report(self, trade_direction: str, current_price: float):
        """Print current FVG status report."""
        print("\n" + "=" * 60)
        print("📊 FVG STRUCTURAL TRAIL STATUS")
        print("=" * 60)
        print(f"  Trade Direction:   {trade_direction.upper()}")
        print(f"  Current Price:     {current_price:.2f}")
        print("-" * 60)
        
        active_fvgs = self.get_all_active_fvgs(trade_direction)
        
        if active_fvgs:
            print(f"\n  Active FVGs ({len(active_fvgs)}):")
            for i, fvg in enumerate(active_fvgs[:5], 1):
                status = "🎯" if (
                    (trade_direction.lower() == "long" and fvg.midpoint < current_price) or
                    (trade_direction.lower() == "short" and fvg.midpoint > current_price)
                ) else "⏳"
                print(f"    {i}. {status} CE: {fvg.midpoint:.2f} (Range: {fvg.low:.2f}-{fvg.high:.2f})")
        else:
            print("\n  No active FVGs in direction")
        
        # Show breakers
        relevant_breakers = [
            b for b in self.breaker_blocks
            if (trade_direction.lower() == "long" and b.type == "bullish") or
               (trade_direction.lower() == "short" and b.type == "bearish")
        ]
        
        if relevant_breakers:
            print(f"\n  Breaker Blocks ({len(relevant_breakers)}):")
            for i, breaker in enumerate(relevant_breakers[:3], 1):
                print(f"    {i}. CE: {breaker.midpoint:.2f}")
        
        print("=" * 60)
    
    def clear(self):
        """Clear all tracked FVGs and breakers."""
        self.bullish_fvgs.clear()
        self.bearish_fvgs.clear()
        self.breaker_blocks.clear()


def calculate_fvg_trail(
    fvgs: List[Dict],
    trade_direction: str,
    current_price: float,
    current_sl: float
) -> Tuple[float, str]:
    """
    Convenience function to calculate FVG-based trailing stop.
    
    Args:
        fvgs: List of FVG dicts with 'high', 'low', 'type'
        trade_direction: "long" or "short"
        current_price: Current market price
        current_sl: Current stop loss
        
    Returns:
        Tuple of (new_sl, reason)
    """
    trailer = FVGStructuralTrail()
    
    # Convert dict FVGs to FVG objects
    for i, fvg_dict in enumerate(fvgs):
        fvg = FVG(
            type=FVGType.BULLISH if fvg_dict.get('type') == 'bullish' else FVGType.BEARISH,
            high=fvg_dict['high'],
            low=fvg_dict['low'],
            midpoint=(fvg_dict['high'] + fvg_dict['low']) / 2,
            candle_index=i
        )
        trailer._add_fvg(fvg)
    
    new_sl, reason, _ = trailer.get_structural_sl(
        trade_direction=trade_direction,
        entry_price=current_price,  # Not used in current implementation
        current_price=current_price,
        current_sl=current_sl,
        current_r=0  # Not used in current implementation
    )
    
    return new_sl, reason
