"""
Model Weight Optimizer (Clean Implementation)

Computes risk allocation weights per model based on:
    - Expectancy (Avg R)
    - Profit Factor
    - Drawdown
    - Sample Size

Formula:
    ModelScore = (avg_r × profit_factor × log(trades + 1)) / (1 + max_dd)
    Weight = ModelScore / ΣModelScores

Usage:
    optimizer = ModelWeightOptimizer()
    weights = optimizer.normalize_weights(model_stats)
    risk_for_model = base_risk * weights["2024_MENTORSHIP"]
"""

import math
from typing import Dict


class ModelWeightOptimizer:
    """
    Computes risk allocation weights per model
    based on expectancy, profit factor, drawdown, and sample size
    """

    def __init__(self, min_trades: int = 20):
        """
        Args:
            min_trades: Minimum trades required for valid score
        """
        self.min_trades = min_trades

    def compute_model_score(self, stats: dict) -> float:
        """
        Compute quality score for a single model.
        
        Args:
            stats: Dict with keys:
                - avg_r: Average R multiple (expectancy)
                - profit_factor: Gross profit / Gross loss
                - max_dd: Maximum drawdown (or avg MAE)
                - trades: Number of trades
        
        Returns:
            Model quality score (0 if insufficient data)
        """
        trades = stats.get("trades", 0)
        if trades < self.min_trades:
            return 0.0

        avg_r = stats.get("avg_r", 0.0)
        pf = stats.get("profit_factor", 0.0)
        dd = max(stats.get("max_dd", 0.0), 0.01)  # Avoid division by zero

        # Negative expectancy = no allocation
        if avg_r <= 0 or pf <= 0:
            return 0.0

        # Formula: (E × PF × log(N+1)) / (1 + DD)
        score = (avg_r * pf * math.log(trades + 1)) / (1 + dd)
        return max(score, 0.0)

    def normalize_weights(self, model_stats: dict) -> dict:
        """
        Compute normalized weights for all models.
        
        Args:
            model_stats: Dict of model name → stats dict
                {
                    "2024_MENTORSHIP": {"avg_r": 1.24, "profit_factor": 3.08, ...},
                    "SILVER_BULLET": {...},
                    ...
                }
        
        Returns:
            Dict of model name → weight (0.0 to 1.0, sum = 1.0)
        """
        scores = {
            model: self.compute_model_score(stats)
            for model, stats in model_stats.items()
        }

        total = sum(scores.values())
        if total == 0:
            # Fallback to equal weights if no valid scores
            n = len(scores)
            return {m: 1.0 / n if n > 0 else 0.0 for m in scores}

        return {m: s / total for m, s in scores.items()}

    def get_risk_for_model(
        self,
        model: str,
        weights: dict,
        base_risk: float = 0.01,
    ) -> float:
        """
        Get risk allocation for a specific model.
        
        Args:
            model: Model name
            weights: Normalized weights dict
            base_risk: Base risk per trade (default 1%)
        
        Returns:
            Risk for this model
        """
        weight = weights.get(model, 0.0)
        return base_risk * weight

    def print_weights(self, weights: dict, base_risk: float = 0.01):
        """Print formatted weight allocation."""
        print("\n" + "=" * 50)
        print("  📊 MODEL WEIGHT ALLOCATION")
        print("=" * 50)
        print(f"\n  {'Model':<20} {'Weight':>10} {'Risk/Trade':>12}")
        print("  " + "-" * 42)
        
        for model, weight in sorted(weights.items(), key=lambda x: -x[1]):
            risk = base_risk * weight
            print(f"  {model:<20} {weight*100:>9.1f}% {risk*100:>11.2f}%")
        
        print("=" * 50)


# Convenience function
def compute_weights(model_stats: dict, min_trades: int = 20) -> dict:
    """Quick function to compute model weights."""
    optimizer = ModelWeightOptimizer(min_trades=min_trades)
    return optimizer.normalize_weights(model_stats)
