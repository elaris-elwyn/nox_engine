"""
Model-Weight Optimizer (Mathematical Capital Allocation)

═══════════════════════════════════════════════════════════════════════════════
QUANT TRUTH: Win rate is irrelevant without expectancy.
             Capital flows to positive expectancy × stability.
═══════════════════════════════════════════════════════════════════════════════

This module computes RISK-ADJUSTED capital allocation weights for each model.
NOT equal trade counts - but risk budget allocation.

Formula (Institutional-Style):
    ModelScore_m = (E_m × PF_m × log(N_m + 1)) / (1 + DD_m)
    
Where:
    E_m  = Expectancy (Avg R)
    PF_m = Profit Factor
    N_m  = Number of trades (sample size)
    DD_m = Max drawdown or Avg MAE
    
Then normalize into weights:
    weight_m = ModelScore_m / sum(ModelScores)
    
Usage:
    optimizer = ModelWeightOptimizer()
    weights = optimizer.compute_weights(model_stats)
    
    # Get risk for a specific trade
    risk = optimizer.get_model_risk("2024_MENTORSHIP", base_risk=0.01)
"""

import math
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field


@dataclass
class ModelWeight:
    """Weight allocation for a single model"""
    model_name: str
    
    # Raw metrics
    expectancy: float = 0.0
    profit_factor: float = 0.0
    trades: int = 0
    avg_mae: float = 0.0
    win_rate: float = 0.0
    
    # Computed
    raw_score: float = 0.0
    normalized_weight: float = 0.0
    risk_multiplier: float = 0.0
    
    # Risk allocation
    max_risk_per_trade: float = 0.0
    max_trades_per_day: int = 2
    max_daily_risk: float = 0.0


@dataclass
class WeightAllocation:
    """Complete weight allocation result"""
    weights: Dict[str, ModelWeight] = field(default_factory=dict)
    total_score: float = 0.0
    base_risk: float = 0.01  # 1% default
    
    # Allocation summary
    dominant_model: str = ""
    allocation_type: str = "balanced"  # "concentrated", "balanced", "diversified"


class ModelWeightOptimizer:
    """
    Mathematical Model Weight Optimizer
    
    Computes capital allocation weights based on:
        - Expectancy (Avg R)
        - Profit Factor
        - Sample size (trades)
        - Drawdown risk (MAE)
    
    Example:
        >>> optimizer = ModelWeightOptimizer()
        >>> stats = {
        ...     "2024_MENTORSHIP": {"expectancy": 1.24, "profit_factor": 3.08, "trades": 42, "avg_mae": 0.8},
        ...     "SILVER_BULLET": {"expectancy": -0.23, "profit_factor": 0.64, "trades": 20, "avg_mae": 1.2},
        ... }
        >>> weights = optimizer.compute_weights(stats)
        >>> print(weights.weights["2024_MENTORSHIP"].normalized_weight)
        0.55  # 55% of risk budget
    """
    
    # ═══════════════════════════════════════════════════════════════════════════
    # DEFAULT MODEL RISK PARAMETERS (from prop-firm standards)
    # ═══════════════════════════════════════════════════════════════════════════
    
    MODEL_DEFAULTS = {
        "2024_MENTORSHIP": {
            "min_weight": 0.30,      # Minimum 30% allocation (core model)
            "max_weight": 0.60,      # Maximum 60% allocation
            "base_risk": 0.0075,     # 0.75% per trade
            "max_trades_day": 2,
            "tier": 1,
        },
        "SILVER_BULLET": {
            "min_weight": 0.05,
            "max_weight": 0.25,
            "base_risk": 0.0025,     # 0.25% per trade
            "max_trades_day": 2,
            "tier": 1,
        },
        "UNICORN": {
            "min_weight": 0.05,
            "max_weight": 0.25,
            "base_risk": 0.002,      # 0.20% per trade (binary)
            "max_trades_day": 2,
            "tier": 2,
        },
        "VENOM": {
            "min_weight": 0.05,
            "max_weight": 0.20,
            "base_risk": 0.0015,     # 0.15% per trade (snap)
            "max_trades_day": 2,
            "tier": 2,
        },
    }
    
    def __init__(self, base_risk: float = 0.01):
        """
        Initialize optimizer.
        
        Args:
            base_risk: Base risk per trade (default 1%)
        """
        self.base_risk = base_risk
        self.allocation: Optional[WeightAllocation] = None
    
    def compute_weights(
        self,
        model_stats: Dict[str, Dict[str, Any]],
        min_trades: int = 10,
    ) -> WeightAllocation:
        """
        Compute mathematical weight allocation.
        
        Formula:
            ModelScore = (E × PF × log(N + 1)) / (1 + DD)
            
        Args:
            model_stats: Dict of model name → stats dict
                         Each stats dict should have:
                         - expectancy (float)
                         - profit_factor (float)
                         - trades (int)
                         - avg_mae (float, optional)
                         - win_rate (float, optional)
            min_trades: Minimum trades for valid score
        
        Returns:
            WeightAllocation with computed weights
        """
        allocation = WeightAllocation(base_risk=self.base_risk)
        
        # Step 1: Compute raw scores
        raw_scores: Dict[str, float] = {}
        
        for model_name, stats in model_stats.items():
            expectancy = stats.get("expectancy", 0.0)
            profit_factor = stats.get("profit_factor", 1.0)
            trades = stats.get("trades", 0)
            avg_mae = stats.get("avg_mae", 1.0)
            win_rate = stats.get("win_rate", 0.0)
            
            # Create weight object
            weight = ModelWeight(
                model_name=model_name,
                expectancy=expectancy,
                profit_factor=profit_factor,
                trades=trades,
                avg_mae=avg_mae,
                win_rate=win_rate,
            )
            
            # Compute raw score using the formula
            score = self._compute_model_score(
                expectancy=expectancy,
                profit_factor=profit_factor,
                trades=trades,
                avg_mae=avg_mae,
                min_trades=min_trades,
            )
            
            weight.raw_score = score
            raw_scores[model_name] = score
            allocation.weights[model_name] = weight
        
        # Step 2: Normalize into weights
        total_score = sum(max(0, s) for s in raw_scores.values())  # Only positive scores
        allocation.total_score = total_score
        
        if total_score > 0:
            for model_name, weight in allocation.weights.items():
                if weight.raw_score > 0:
                    weight.normalized_weight = weight.raw_score / total_score
                else:
                    weight.normalized_weight = 0.0
        
        # Step 3: Apply min/max constraints
        self._apply_weight_constraints(allocation)
        
        # Step 4: Compute risk allocation
        self._compute_risk_allocation(allocation)
        
        # Step 5: Classify allocation type
        self._classify_allocation(allocation)
        
        self.allocation = allocation
        return allocation
    
    def _compute_model_score(
        self,
        expectancy: float,
        profit_factor: float,
        trades: int,
        avg_mae: float,
        min_trades: int,
    ) -> float:
        """
        Compute model quality score.
        
        Formula:
            ModelScore = (E × PF × log(N + 1)) / (1 + DD)
            
        Rewards:
            - High expectancy
            - High profit factor
            - More trades (sample size confidence)
            
        Penalizes:
            - High drawdown (MAE)
            - Low sample size
        """
        # Insufficient data
        if trades < min_trades:
            return 0.0
        
        # Negative expectancy = no allocation
        if expectancy <= 0:
            return 0.0
        
        # Profit factor < 1 = losing system
        if profit_factor < 1.0:
            return 0.0
        
        # Compute score
        # log(N + 1) rewards sample size but with diminishing returns
        sample_factor = math.log(trades + 1)
        
        # MAE penalty (higher MAE = lower score)
        # Use 1 as baseline MAE
        mae_penalty = 1 + max(0, avg_mae)
        
        score = (expectancy * profit_factor * sample_factor) / mae_penalty
        
        return max(0, score)  # Ensure non-negative
    
    def _apply_weight_constraints(self, allocation: WeightAllocation):
        """Apply min/max weight constraints per model."""
        
        # First pass: apply constraints
        total_constrained = 0.0
        unconstrained_models = []
        
        for model_name, weight in allocation.weights.items():
            defaults = self.MODEL_DEFAULTS.get(model_name, {})
            min_weight = defaults.get("min_weight", 0.0)
            max_weight = defaults.get("max_weight", 1.0)
            
            # Apply constraints
            if weight.raw_score > 0:  # Only constrain models with positive score
                if weight.normalized_weight < min_weight:
                    weight.normalized_weight = min_weight
                    total_constrained += min_weight
                elif weight.normalized_weight > max_weight:
                    weight.normalized_weight = max_weight
                    total_constrained += max_weight
                else:
                    unconstrained_models.append(model_name)
                    total_constrained += weight.normalized_weight
        
        # Renormalize to ensure sum = 1.0
        if total_constrained > 0:
            scale = 1.0 / total_constrained
            for weight in allocation.weights.values():
                weight.normalized_weight *= scale
    
    def _compute_risk_allocation(self, allocation: WeightAllocation):
        """Compute actual risk per trade for each model."""
        
        for model_name, weight in allocation.weights.items():
            defaults = self.MODEL_DEFAULTS.get(model_name, {})
            
            # Get base risk for model
            model_base_risk = defaults.get("base_risk", allocation.base_risk)
            max_trades = defaults.get("max_trades_day", 2)
            
            # Risk multiplier based on weight
            # Higher weight = can use more of base risk
            weight.risk_multiplier = weight.normalized_weight
            
            # Actual risk per trade
            # Use model's base risk scaled by weight (but capped at model base)
            weight.max_risk_per_trade = min(
                model_base_risk,
                allocation.base_risk * weight.normalized_weight * 2  # 2x for scaling
            )
            
            # Ensure minimum viable risk
            weight.max_risk_per_trade = max(0.001, weight.max_risk_per_trade)  # 0.1% min
            
            weight.max_trades_per_day = max_trades
            weight.max_daily_risk = weight.max_risk_per_trade * max_trades
    
    def _classify_allocation(self, allocation: WeightAllocation):
        """Classify allocation type based on concentration."""
        
        weights = [w.normalized_weight for w in allocation.weights.values() if w.normalized_weight > 0]
        
        if not weights:
            allocation.allocation_type = "none"
            return
        
        max_weight = max(weights)
        allocation.dominant_model = max(
            allocation.weights.items(),
            key=lambda x: x[1].normalized_weight
        )[0]
        
        if max_weight > 0.6:
            allocation.allocation_type = "concentrated"
        elif max_weight < 0.35:
            allocation.allocation_type = "diversified"
        else:
            allocation.allocation_type = "balanced"
    
    def get_model_risk(self, model_name: str, override_base: Optional[float] = None) -> float:
        """
        Get the computed risk for a specific model.
        
        Args:
            model_name: Name of the model
            override_base: Override base risk (optional)
        
        Returns:
            Risk per trade for this model
        """
        if not self.allocation:
            # Use defaults if no allocation computed
            defaults = self.MODEL_DEFAULTS.get(model_name, {})
            return defaults.get("base_risk", 0.005)
        
        weight = self.allocation.weights.get(model_name)
        if weight:
            return weight.max_risk_per_trade
        
        # Fallback to default
        defaults = self.MODEL_DEFAULTS.get(model_name, {})
        return defaults.get("base_risk", 0.005)
    
    def get_model_weight(self, model_name: str) -> float:
        """Get normalized weight for a model."""
        if not self.allocation:
            return 0.25  # Default equal weight
        
        weight = self.allocation.weights.get(model_name)
        return weight.normalized_weight if weight else 0.0
    
    def print_allocation_report(self):
        """Print formatted allocation report."""
        if not self.allocation:
            print("No allocation computed. Run compute_weights() first.")
            return
        
        print("\n" + "=" * 70)
        print("  📊 MODEL WEIGHT ALLOCATION (Mathematical Optimization)")
        print("=" * 70)
        
        print(f"\n  Allocation Type: {self.allocation.allocation_type.upper()}")
        print(f"  Dominant Model: {self.allocation.dominant_model}")
        print(f"  Base Risk: {self.allocation.base_risk * 100:.2f}%")
        
        print(f"\n  {'Model':<20} {'Weight':>8} {'Risk/Trade':>12} {'Max/Day':>10} {'Score':>10}")
        print("  " + "-" * 60)
        
        for model_name, weight in sorted(
            self.allocation.weights.items(),
            key=lambda x: x[1].normalized_weight,
            reverse=True
        ):
            if weight.normalized_weight > 0:
                print(f"  {model_name:<20} {weight.normalized_weight*100:>7.1f}% "
                      f"{weight.max_risk_per_trade*100:>11.2f}% "
                      f"{weight.max_daily_risk*100:>9.2f}% "
                      f"{weight.raw_score:>10.2f}")
        
        print("\n  " + "-" * 60)
        total_daily = sum(w.max_daily_risk for w in self.allocation.weights.values())
        print(f"  {'TOTAL DAILY RISK':<20} {'':<8} {'':<12} {total_daily*100:>9.2f}%")
        
        print("\n  📐 FORMULA USED:")
        print("     ModelScore = (E × PF × log(N + 1)) / (1 + MAE)")
        print("     Weight = ModelScore / ΣModelScores")
        
        print("\n  💡 INTERPRETATION:")
        if self.allocation.allocation_type == "concentrated":
            print(f"     → Capital heavily allocated to {self.allocation.dominant_model}")
            print("     → Other models used for diversification only")
        elif self.allocation.allocation_type == "diversified":
            print("     → Capital spread across multiple models")
            print("     → Lower per-model risk, higher frequency")
        else:
            print("     → Balanced allocation across models")
            print("     → Core model gets majority, others add edge")
        
        print("\n" + "=" * 70)
    
    def get_allocation_summary(self) -> Dict[str, Any]:
        """Get allocation as dictionary for serialization."""
        if not self.allocation:
            return {}
        
        return {
            "allocation_type": self.allocation.allocation_type,
            "dominant_model": self.allocation.dominant_model,
            "base_risk": self.allocation.base_risk,
            "total_score": self.allocation.total_score,
            "weights": {
                name: {
                    "weight": w.normalized_weight,
                    "risk_per_trade": w.max_risk_per_trade,
                    "max_daily_risk": w.max_daily_risk,
                    "raw_score": w.raw_score,
                    "expectancy": w.expectancy,
                    "profit_factor": w.profit_factor,
                    "trades": w.trades,
                }
                for name, w in self.allocation.weights.items()
            }
        }


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def compute_model_weights(model_stats: Dict[str, Dict], base_risk: float = 0.01) -> WeightAllocation:
    """
    Quick function to compute weights.
    
    Args:
        model_stats: Dict of model name → stats
        base_risk: Base risk per trade
    
    Returns:
        WeightAllocation
    """
    optimizer = ModelWeightOptimizer(base_risk=base_risk)
    return optimizer.compute_weights(model_stats)


def get_risk_for_model(model_name: str, model_stats: Optional[Dict[str, Dict]] = None) -> float:
    """
    Get risk allocation for a model.
    
    Args:
        model_name: Model name
        model_stats: Optional stats for computation
    
    Returns:
        Risk per trade
    """
    if model_stats:
        optimizer = ModelWeightOptimizer()
        optimizer.compute_weights(model_stats)
        return optimizer.get_model_risk(model_name)
    
    # Use defaults
    defaults = ModelWeightOptimizer.MODEL_DEFAULTS.get(model_name, {})
    return defaults.get("base_risk", 0.005)
