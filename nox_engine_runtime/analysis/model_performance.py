"""
Model-wise Performance Analyzer

Computes per-model metrics after outcome evaluation:
    - Win rate
    - Average R achieved
    - Maximum R achieved
    - Trade frequency
    - Expectancy
    - R distribution analysis

Reality Check:
    ❗ A system with:
        - 35–45% win rate
        - Avg R = 2.5–3.5
        - High denial accuracy
    
    is FAR superior to a 65% win-rate scalper.
    ICT systems live here.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
import json


@dataclass
class ModelStats:
    """Statistics for a single model"""
    model_name: str
    trades: int = 0
    wins: int = 0
    losses: int = 0
    breakevens: int = 0  # NEW: Track breakevens separately
    invalid: int = 0
    
    # R-Multiple metrics
    total_r: float = 0.0
    avg_r: float = 0.0
    max_r: float = 0.0
    min_r: float = float('inf')
    
    # Excursion metrics
    avg_mfe: float = 0.0  # Average Max Favorable Excursion
    avg_mae: float = 0.0  # Average Max Adverse Excursion
    
    # Timing
    avg_candles_held: float = 0.0
    avg_trailing_moves: float = 0.0
    
    # Derived metrics
    winrate: float = 0.0
    expectancy: float = 0.0  # Expected R per trade
    profit_factor: float = 0.0  # Gross profit / Gross loss
    
    # R distribution
    r_distribution: Dict[str, int] = field(default_factory=dict)
    
    def __post_init__(self):
        self.r_distribution = {
            "0-1R": 0,
            "1-2R": 0,
            "2-3R": 0,
            "3-5R": 0,
            "5R+": 0,
            "losses": 0
        }


class ModelPerformanceAnalyzer:
    """
    Analyzes performance metrics per model.
    
    Provides meaningful ICT-style metrics:
        - Per-model win rate
        - R-multiple analysis
        - Expectancy calculation
        - Trade frequency
        - Fat tail detection (good R distribution)
    """
    
    def __init__(self):
        self.model_stats: Dict[str, ModelStats] = {}
        self.overall_stats: Optional[ModelStats] = None
    
    def analyze(self, trade_results: List[Any]) -> Dict[str, ModelStats]:
        """
        Analyze trade results and compute per-model statistics.
        
        Args:
            trade_results: List of TradeResult objects from OutcomeEvaluator
        
        Returns:
            Dictionary mapping model names to their statistics
        """
        # Reset stats
        self.model_stats = {}
        
        # Aggregate results by model
        model_data = defaultdict(list)
        
        for result in trade_results:
            model = result.model if hasattr(result, "model") else result.get("model", "unknown")
            model_data[model].append(result)
        
        # Compute stats for each model
        for model, trades in model_data.items():
            stats = self._compute_model_stats(model, trades)
            self.model_stats[model] = stats
        
        # Compute overall stats
        self.overall_stats = self._compute_model_stats("OVERALL", trade_results)
        
        return self.model_stats
    
    def _compute_model_stats(self, model_name: str, trades: List[Any]) -> ModelStats:
        """Compute statistics for a single model"""
        stats = ModelStats(model_name=model_name)
        
        if not trades:
            return stats
        
        stats.trades = len(trades)
        
        total_r = 0.0
        total_mfe = 0.0
        total_mae = 0.0
        total_candles = 0
        total_trailing = 0
        gross_profit = 0.0
        gross_loss = 0.0
        
        for trade in trades:
            # Handle both object and dict formats
            if hasattr(trade, "outcome"):
                outcome = trade.outcome
                max_r = trade.max_r
                actual_r = trade.actual_r
                mfe = trade.mfe
                mae = trade.mae
                candles_held = trade.candles_held
                trailing_moves = trade.trailing_moves
            else:
                outcome = trade.get("outcome", "LOSS")
                max_r = trade.get("max_r", 0)
                actual_r = trade.get("actual_r", -1)
                mfe = trade.get("mfe", 0)
                mae = trade.get("mae", 0)
                candles_held = trade.get("candles_held", 0)
                trailing_moves = trade.get("trailing_moves", 0)
            
            # Count outcomes
            if outcome == "WIN":
                stats.wins += 1
                gross_profit += actual_r
            elif outcome == "BREAKEVEN":
                stats.breakevens += 1
                # Breakevens don't add to profit/loss (actual_r ~ 0)
            elif outcome == "LOSS":
                stats.losses += 1
                gross_loss += abs(actual_r)
            elif outcome == "INVALID":
                stats.invalid += 1
                continue  # Don't include invalid trades in R calculations
            
            # Accumulate R
            total_r += actual_r
            stats.max_r = max(stats.max_r, max_r)
            if actual_r < stats.min_r and outcome != "INVALID":
                stats.min_r = actual_r
            
            # Accumulate excursions
            total_mfe += mfe
            total_mae += mae
            
            # Timing
            total_candles += candles_held
            total_trailing += trailing_moves
            
            # R distribution (for wins)
            if outcome == "WIN":
                if max_r < 1:
                    stats.r_distribution["0-1R"] += 1
                elif max_r < 2:
                    stats.r_distribution["1-2R"] += 1
                elif max_r < 3:
                    stats.r_distribution["2-3R"] += 1
                elif max_r < 5:
                    stats.r_distribution["3-5R"] += 1
                else:
                    stats.r_distribution["5R+"] += 1
            else:
                stats.r_distribution["losses"] += 1
        
        # Calculate derived metrics
        # valid_trades = all trades except INVALID
        valid_trades = stats.wins + stats.losses + stats.breakevens
        # decisive_trades = trades with a clear win/loss outcome (for win rate calc)
        decisive_trades = stats.wins + stats.losses
        
        if valid_trades > 0:
            stats.total_r = total_r
            stats.avg_r = round(total_r / valid_trades, 2)
            stats.avg_mfe = round(total_mfe / valid_trades, 2)
            stats.avg_mae = round(total_mae / valid_trades, 2)
            stats.avg_candles_held = round(total_candles / valid_trades, 1)
            stats.avg_trailing_moves = round(total_trailing / valid_trades, 2)
            
            # Win rate excludes breakevens (only decisive trades count)
            if decisive_trades > 0:
                stats.winrate = round(stats.wins / decisive_trades * 100, 2)
            else:
                stats.winrate = 0.0
            
            # Expectancy = (Win% × Avg Win) - (Loss% × Avg Loss)
            if stats.wins > 0 and stats.losses > 0:
                avg_win = gross_profit / stats.wins
                avg_loss = gross_loss / stats.losses
                win_pct = stats.wins / valid_trades
                loss_pct = stats.losses / valid_trades
                stats.expectancy = round((win_pct * avg_win) - (loss_pct * avg_loss), 2)
                
                # Profit factor
                stats.profit_factor = round(gross_profit / gross_loss, 2) if gross_loss > 0 else float('inf')
            elif stats.wins > 0:
                stats.expectancy = round(gross_profit / stats.wins, 2)
                stats.profit_factor = float('inf')
            else:
                stats.expectancy = -1.0
                stats.profit_factor = 0.0
        
        # Handle edge case for min_r
        if stats.min_r == float('inf'):
            stats.min_r = 0.0
        
        return stats
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary dictionary of all model statistics"""
        summary = {}
        
        for model, stats in self.model_stats.items():
            summary[model] = {
                "trades": stats.trades,
                "wins": stats.wins,
                "losses": stats.losses,
                "breakevens": stats.breakevens,
                "invalid": stats.invalid,
                "winrate": stats.winrate,
                "avg_R": stats.avg_r,
                "max_R": stats.max_r,
                "expectancy": stats.expectancy,
                "profit_factor": stats.profit_factor,
                "avg_candles_held": stats.avg_candles_held,
                "r_distribution": stats.r_distribution
            }
        
        if self.overall_stats:
            summary["OVERALL"] = {
                "trades": self.overall_stats.trades,
                "wins": self.overall_stats.wins,
                "losses": self.overall_stats.losses,
                "breakevens": self.overall_stats.breakevens,
                "invalid": self.overall_stats.invalid,
                "winrate": self.overall_stats.winrate,
                "avg_R": self.overall_stats.avg_r,
                "max_R": self.overall_stats.max_r,
                "expectancy": self.overall_stats.expectancy,
                "profit_factor": self.overall_stats.profit_factor,
                "avg_candles_held": self.overall_stats.avg_candles_held,
                "r_distribution": self.overall_stats.r_distribution
            }
        
        return summary
    
    def print_report(self):
        """Print formatted performance report"""
        print("\n" + "=" * 80)
        print("  📊 MODEL PERFORMANCE REPORT (ICT-CONSISTENT EVALUATION)")
        print("=" * 80)
        
        # Overall stats first
        if self.overall_stats:
            self._print_model_section(self.overall_stats, is_overall=True)
        
        # Per-model stats (filter out None keys and sort safely)
        valid_models = {k: v for k, v in self.model_stats.items() if k is not None and k != "OVERALL"}
        for model, stats in sorted(valid_models.items(), key=lambda x: x[0] or ""):
            self._print_model_section(stats)
        
        print("\n" + "=" * 80)
        self._print_reality_check()
        print("=" * 80)
    
    def _print_model_section(self, stats: ModelStats, is_overall: bool = False):
        """Print section for a single model"""
        header = "📈 OVERALL PERFORMANCE" if is_overall else f"🎯 {stats.model_name}"
        
        print(f"\n{'-' * 40}")
        print(f"  {header}")
        print(f"{'-' * 40}")
        
        # Basic metrics - now includes breakevens
        be_str = f" | BE: {stats.breakevens}" if stats.breakevens > 0 else ""
        print(f"  Trades: {stats.trades} (W: {stats.wins} | L: {stats.losses}{be_str} | Invalid: {stats.invalid})")
        print(f"  Win Rate: {stats.winrate}% (excludes breakevens)")
        
        # R metrics
        print(f"\n  📐 R-Multiple Analysis:")
        print(f"     Avg R: {stats.avg_r}")
        print(f"     Max R: {stats.max_r}")
        print(f"     Total R: {round(stats.total_r, 2)}")
        
        # Expectancy
        print(f"\n  💰 Expectancy:")
        print(f"     Expected R/trade: {stats.expectancy}")
        print(f"     Profit Factor: {stats.profit_factor}")
        
        # R Distribution (important for ICT)
        print(f"\n  📊 R Distribution (Fat Tails = Good):")
        valid_wins = sum(v for k, v in stats.r_distribution.items() if k != "losses")
        if valid_wins > 0:
            for r_range, count in stats.r_distribution.items():
                if r_range != "losses":
                    pct = count / valid_wins * 100 if valid_wins > 0 else 0
                    bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
                    print(f"     {r_range:6} {bar} {count:3} ({pct:5.1f}%)")
        
        # Timing
        print(f"\n  ⏱️  Timing:")
        print(f"     Avg Candles Held: {stats.avg_candles_held}")
        print(f"     Avg Trail Moves: {stats.avg_trailing_moves}")
    
    def _print_reality_check(self):
        """Print ICT-style reality check"""
        print("\n  🧠 REALITY CHECK (ICT Systems)")
        print("  " + "-" * 38)
        
        if not self.overall_stats:
            print("  No data to analyze")
            return
        
        # Evaluate system quality
        wr = self.overall_stats.winrate
        avg_r = self.overall_stats.avg_r
        exp = self.overall_stats.expectancy
        pf = self.overall_stats.profit_factor or 0
        
        print(f"\n  Your System:")
        print(f"     Win Rate: {wr}%")
        print(f"     Avg R: {avg_r}")
        print(f"     Expectancy: {exp}")
        print(f"     Profit Factor: {pf:.2f}")
        
        # ICT benchmark - REALISTIC thresholds (not lecture ideals)
        # Real ICT execution: 35-50% WR, 1.0-2.5 Avg R, PF > 2.0 is excellent
        print(f"\n  ICT Execution Reality (not lecture ideals):")
        print(f"     35-50% WR is optimal for asymmetric R")
        print(f"     Expectancy > 0.5R = profitable edge")
        print(f"     Profit Factor > 2.0 = professional grade")
        
        grade = "❓ NEEDS DATA"
        if self.overall_stats.trades >= 20:
            # Grading based on what ACTUALLY matters
            # Profit Factor is the key metric for asymmetric systems
            if pf >= 2.5 and exp >= 0.5:
                grade = "🏆 INSTITUTIONAL GRADE"
            elif pf >= 2.0 and exp >= 0.3:
                grade = "✅ PROFESSIONAL SYSTEM"
            elif pf >= 1.5 and exp >= 0.2:
                grade = "✅ GOOD SYSTEM"
            elif exp >= 0:
                grade = "⚠️  MARGINAL (needs tuning)"
            else:
                grade = "❌ LOSING SYSTEM"
        
        print(f"\n  Overall Grade: {grade}")
        
        # Fat tail analysis
        if self.overall_stats.r_distribution:
            big_wins = (
                self.overall_stats.r_distribution.get("3-5R", 0) +
                self.overall_stats.r_distribution.get("5R+", 0)
            )
            total_wins = self.overall_stats.wins
            if total_wins > 0:
                fat_tail_pct = big_wins / total_wins * 100
                print(f"\n  Fat Tail (3R+ wins): {fat_tail_pct:.1f}%")
                if fat_tail_pct >= 50:
                    print("     → 🔥 Elite! Asymmetric payoff locked in.")
                elif fat_tail_pct >= 30:
                    print("     → Excellent! Your winners are running.")
                elif fat_tail_pct >= 20:
                    print("     → Good. Some big wins.")
                else:
                    print("     → Room for improvement in letting winners run.")
        
        # MFE/MAE Ratio - Elite Edge Detection
        avg_mfe = self.overall_stats.avg_mfe
        avg_mae = self.overall_stats.avg_mae
        if avg_mae > 0:
            mfe_mae_ratio = avg_mfe / avg_mae
            print(f"\n  📈 MFE/MAE Ratio: {mfe_mae_ratio:.2f}")
            print(f"     (Avg MFE: {avg_mfe:.4f} / Avg MAE: {avg_mae:.4f})")
            
            if mfe_mae_ratio >= 6:
                print("     → 🔥 ELITE! Prop-firm level edge (6+)")
            elif mfe_mae_ratio >= 4:
                print("     → Excellent risk/reward profile")
            elif mfe_mae_ratio >= 2:
                print("     → Good edge, above retail average")
            else:
                print("     → Below average (most retail < 2)")
            
            print("\n  📊 Benchmarks:")
            print("     Most retail: < 2 (poor entries)")
            print("     Prop-level:  > 6 (institutional)")
            print(f"     Your edge:   {mfe_mae_ratio:.2f} ✅")


def analyze_performance(trade_results: List[Any]) -> Dict[str, Dict]:
    """
    Convenience function for quick analysis.
    
    Args:
        trade_results: List of TradeResult from OutcomeEvaluator
    
    Returns:
        Dictionary of model statistics
    """
    analyzer = ModelPerformanceAnalyzer()
    analyzer.analyze(trade_results)
    return analyzer.get_summary()


def analyze_and_print(trade_results: List[Any]) -> ModelPerformanceAnalyzer:
    """
    Analyze and print formatted report.
    
    Args:
        trade_results: List of TradeResult from OutcomeEvaluator
    
    Returns:
        ModelPerformanceAnalyzer instance (for further analysis)
    """
    analyzer = ModelPerformanceAnalyzer()
    analyzer.analyze(trade_results)
    analyzer.print_report()
    return analyzer


# =============================================================================
# MODEL EXPECTANCY & DYNAMIC WEIGHTING
# =============================================================================

def calculate_model_expectancy(
    win_rate: float,
    avg_win_r: float,
    avg_loss_r: float = 1.0,
) -> float:
    """
    Calculate expectancy using the standard formula.
    
    Formula:
        E = (Pw × AvgRw) - (Pl × AvgRl)
    
    Where:
        Pw = Win probability (0-1)
        Pl = Loss probability (1 - Pw)
        AvgRw = Average R on wins
        AvgRl = Average R on losses (absolute value)
    
    Args:
        win_rate: Win rate as decimal (0.40 = 40%)
        avg_win_r: Average R-multiple on winning trades
        avg_loss_r: Average R-multiple on losing trades (positive)
    
    Returns:
        Expected R per trade
    
    Example:
        # 40% WR, 2.5R avg win, 1R avg loss
        E = calculate_model_expectancy(0.40, 2.5, 1.0)
        # E = (0.40 * 2.5) - (0.60 * 1.0) = 1.0 - 0.6 = 0.4R per trade
    """
    loss_rate = 1.0 - win_rate
    return (win_rate * avg_win_r) - (loss_rate * avg_loss_r)


def calculate_model_weights(model_stats: Dict[str, ModelStats], min_trades: int = 10) -> Dict[str, float]:
    """
    Calculate dynamic model weights based on expectancy.
    
    Philosophy:
        - Models with higher expectancy get more allocation
        - Models with insufficient data get neutral weight (1.0)
        - Negative expectancy models get minimum weight (0.25)
    
    Formula:
        weight = model_expectancy / sum(all_positive_expectancies)
        
    Normalized so that:
        - Best model gets weight up to 1.5
        - Average model gets weight ~1.0
        - Worst positive model gets weight ~0.5
        - Negative expectancy gets fixed 0.25
    
    Args:
        model_stats: Dict of model name → ModelStats
        min_trades: Minimum trades required for weighting
    
    Returns:
        Dict of model name → weight (0.25-1.5)
    """
    weights = {}
    expectancies = {}
    
    # Extract expectancies for models with sufficient data
    for model, stats in model_stats.items():
        if model == "OVERALL":
            continue
        
        if stats.trades >= min_trades:
            expectancies[model] = stats.expectancy
        else:
            # Insufficient data - neutral weight
            weights[model] = 1.0
    
    # Handle no data case
    if not expectancies:
        return weights
    
    # Separate positive and negative expectancy models
    positive_exp = {m: e for m, e in expectancies.items() if e > 0}
    negative_exp = {m: e for m, e in expectancies.items() if e <= 0}
    
    # Negative expectancy models get minimum weight
    for model in negative_exp:
        weights[model] = 0.25
    
    # Normalize positive expectancy models
    if positive_exp:
        total_exp = sum(positive_exp.values())
        avg_exp = total_exp / len(positive_exp)
        
        for model, exp in positive_exp.items():
            # Scale so average model = 1.0, best = up to 1.5, worst positive = 0.5
            if avg_exp > 0:
                raw_weight = exp / avg_exp
                # Clamp to [0.5, 1.5]
                weights[model] = max(0.5, min(1.5, raw_weight))
            else:
                weights[model] = 1.0
    
    return weights


class ModelWeightManager:
    """
    Manages dynamic model weights for position sizing.
    
    Usage:
        manager = ModelWeightManager()
        manager.update(analyzer.model_stats)
        
        weight = manager.get_weight("silver_bullet")
        adjusted_size = base_size * weight
    """
    
    def __init__(self, min_trades: int = 10, recalc_interval: int = 20):
        self.min_trades = min_trades
        self.recalc_interval = recalc_interval
        self.weights: Dict[str, float] = {}
        self.trade_count = 0
    
    def update(self, model_stats: Dict[str, ModelStats]):
        """
        Update weights from model statistics.
        
        Args:
            model_stats: Dict from ModelPerformanceAnalyzer
        """
        self.weights = calculate_model_weights(model_stats, self.min_trades)
        self.trade_count = 0
    
    def get_weight(self, model: str) -> float:
        """
        Get weight for a specific model.
        
        Args:
            model: Model name
        
        Returns:
            Weight (0.25-1.5, default 1.0)
        """
        return self.weights.get(model, 1.0)
    
    def record_trade(self):
        """Record a trade for recalculation interval tracking."""
        self.trade_count += 1
    
    def should_recalculate(self) -> bool:
        """Check if weights should be recalculated."""
        return self.trade_count >= self.recalc_interval
    
    def get_summary(self) -> Dict[str, Any]:
        """Get weight summary."""
        return {
            "weights": self.weights,
            "trade_count": self.trade_count,
            "recalc_at": self.recalc_interval,
            "total_models": len(self.weights),
        }
    
    def print_weights(self):
        """Print formatted weight table."""
        print("\n📊 MODEL WEIGHTS")
        print("-" * 40)
        
        if not self.weights:
            print("  No weights calculated yet")
            return
        
        # Sort by weight descending
        sorted_weights = sorted(self.weights.items(), key=lambda x: x[1], reverse=True)
        
        for model, weight in sorted_weights:
            bar_len = int(weight * 10)
            bar = "█" * bar_len + "░" * (15 - bar_len)
            status = ""
            if weight >= 1.2:
                status = "🔥"
            elif weight >= 0.8:
                status = "✅"
            elif weight >= 0.5:
                status = "⚠️"
            else:
                status = "🔴"
            
            print(f"  {model:20} {bar} {weight:.2f}x {status}")


def get_model_weight_for_trade(
    model_weights: Dict[str, float],
    model_name: str,
    default_weight: float = 1.0,
) -> float:
    """
    Convenience function to get weight for trade sizing.
    
    Args:
        model_weights: Dict of model → weight
        model_name: Model being traded
        default_weight: Default if model not found
    
    Returns:
        Weight to apply to position size
    """
    return model_weights.get(model_name, default_weight)


# =============================================================================
# MODEL WEIGHT OPTIMIZATION v2 - EV-BASED
# =============================================================================

@dataclass
class ModelEV:
    """
    Expected Value calculation for a model.
    
    Formula:
        EV = (WinRate × AvgR) - (LossRate × 1R)
    
    Example:
        Winrate ≈ 38–42%
        Avg R ≈ 3.1R
        EV = 0.40 × 3.1 - 0.60 × 1 = +0.64R
        
        🔥 This is prop-firm gold, not retail junk.
    """
    model_name: str
    winrate: float          # As decimal (0.40 = 40%)
    avg_r: float            # Average R on wins
    ev: float               # Expected value
    weight_score: float     # winrate × avg_r
    classification: str     # "HIGH", "MEDIUM", "CONDITIONAL"


def calculate_ev(winrate: float, avg_r: float, avg_loss: float = 1.0) -> float:
    """
    Calculate Expected Value using standard formula.
    
    EV = (WinRate × AvgR) - (LossRate × AvgLoss)
    
    Args:
        winrate: Win rate as decimal (0-1)
        avg_r: Average R on winning trades
        avg_loss: Average R on losing trades (usually 1.0)
    
    Returns:
        Expected R per trade
    """
    loss_rate = 1.0 - winrate
    return (winrate * avg_r) - (loss_rate * avg_loss)


def calculate_weight_score(winrate: float, avg_r: float) -> float:
    """
    Calculate weight score = winrate × avg_r
    
    This is the mathematical optimization formula.
    
    Args:
        winrate: Win rate as decimal
        avg_r: Average R on wins
    
    Returns:
        Weight score
    """
    return winrate * avg_r


def calculate_model_ev_weights(
    model_stats: Dict[str, "ModelStats"],
    min_trades: int = 10,
) -> Dict[str, ModelEV]:
    """
    Calculate EV-based weights for all models.
    
    Philosophy:
        - Do NOT remove low-winrate models if AvgR is high
        - Model with 28% WR and 4.8R avg can outperform 50% WR with 1.5R
        - Weight = winrate × avg_r (mathematically optimal)
    
    Classification:
        - HIGH: weight_score >= 1.5 (e.g., 42% × 3.6R = 1.51)
        - MEDIUM: weight_score >= 0.8 (e.g., 35% × 2.2R = 0.77)
        - CONDITIONAL: weight_score >= 0.5 but needs context
        - LOW: weight_score < 0.5 (reduce size)
    
    Args:
        model_stats: Dict of model name → ModelStats
        min_trades: Minimum trades for inclusion
    
    Returns:
        Dict of model name → ModelEV
    """
    results = {}
    
    for model, stats in model_stats.items():
        if model == "OVERALL":
            continue
        
        if stats.trades < min_trades:
            continue
        
        # Get winrate as decimal
        winrate = stats.winrate / 100.0 if stats.winrate > 1 else stats.winrate
        
        # Average R on wins (need to calculate from stats)
        # Use avg_r if positive, otherwise estimate from expectancy
        if stats.wins > 0:
            # Estimate avg winning R
            # total_r = (wins × avg_win) - (losses × 1R)
            # avg_win ≈ (total_r + losses) / wins
            avg_win_r = abs(stats.avg_r) if stats.avg_r > 0 else 2.0
        else:
            avg_win_r = 0
        
        # Calculate EV and weight score
        ev = calculate_ev(winrate, avg_win_r)
        weight_score = calculate_weight_score(winrate, avg_win_r)
        
        # Classification
        if weight_score >= 1.5:
            classification = "HIGH"
        elif weight_score >= 0.8:
            classification = "MEDIUM"
        elif weight_score >= 0.5 and ev > 0:
            classification = "CONDITIONAL"
        else:
            classification = "LOW"
        
        results[model] = ModelEV(
            model_name=model,
            winrate=winrate,
            avg_r=avg_win_r,
            ev=round(ev, 3),
            weight_score=round(weight_score, 3),
            classification=classification,
        )
    
    return results


def get_ev_based_size_multiplier(model_ev: ModelEV) -> float:
    """
    Get position size multiplier based on model EV.
    
    Args:
        model_ev: ModelEV object
    
    Returns:
        Size multiplier (0.25 - 1.5)
    """
    classification_multipliers = {
        "HIGH": 1.5,
        "MEDIUM": 1.0,
        "CONDITIONAL": 0.75,
        "LOW": 0.25,
    }
    return classification_multipliers.get(model_ev.classification, 1.0)


class ModelEVManager:
    """
    Manages EV-based model weights.
    
    Usage:
        manager = ModelEVManager()
        manager.update(analyzer.model_stats)
        
        ev_info = manager.get_model_ev("silver_bullet")
        multiplier = manager.get_size_multiplier("silver_bullet")
    """
    
    def __init__(self, min_trades: int = 10):
        self.min_trades = min_trades
        self.model_evs: Dict[str, ModelEV] = {}
    
    def update(self, model_stats: Dict[str, "ModelStats"]):
        """Update from model statistics."""
        self.model_evs = calculate_model_ev_weights(model_stats, self.min_trades)
    
    def get_model_ev(self, model: str) -> Optional[ModelEV]:
        """Get EV info for a model."""
        return self.model_evs.get(model)
    
    def get_size_multiplier(self, model: str) -> float:
        """Get size multiplier for a model."""
        ev_info = self.model_evs.get(model)
        if ev_info:
            return get_ev_based_size_multiplier(ev_info)
        return 1.0  # Default neutral
    
    def get_weight_score(self, model: str) -> float:
        """Get weight score (winrate × avg_r)."""
        ev_info = self.model_evs.get(model)
        return ev_info.weight_score if ev_info else 0.0
    
    def print_ev_table(self):
        """Print formatted EV table."""
        print("\n📊 MODEL EXPECTED VALUE ANALYSIS")
        print("=" * 70)
        print(f"{'Model':<20} {'WR%':>6} {'AvgR':>6} {'EV':>8} {'Score':>8} {'Class':>12}")
        print("-" * 70)
        
        # Sort by weight score descending
        sorted_evs = sorted(
            self.model_evs.values(),
            key=lambda x: x.weight_score,
            reverse=True
        )
        
        for ev in sorted_evs:
            wr_pct = f"{ev.winrate*100:.1f}%"
            avg_r = f"{ev.avg_r:.1f}R"
            ev_str = f"{ev.ev:+.3f}R"
            score = f"{ev.weight_score:.3f}"
            
            # Classification emoji
            class_emoji = {
                "HIGH": "🔥",
                "MEDIUM": "✅",
                "CONDITIONAL": "⚠️",
                "LOW": "🔴",
            }
            emoji = class_emoji.get(ev.classification, "")
            
            print(f"{ev.model_name:<20} {wr_pct:>6} {avg_r:>6} {ev_str:>8} {score:>8} {emoji} {ev.classification:>10}")
        
        print("-" * 70)
        print("\n📌 Classification Guide:")
        print("   HIGH (≥1.5): Full size + runners allowed")
        print("   MEDIUM (≥0.8): Standard size")
        print("   CONDITIONAL (≥0.5, EV+): Reduced size, needs context")
        print("   LOW (<0.5): Minimum size or skip")
        print("\n💡 Key Insight: Low WR + High AvgR can outperform High WR + Low AvgR")


def analyze_model_evs(trade_results: List[Any], min_trades: int = 10) -> ModelEVManager:
    """
    Convenience function to analyze model EVs.
    
    Args:
        trade_results: List of TradeResult
        min_trades: Minimum trades per model
    
    Returns:
        ModelEVManager instance
    """
    analyzer = ModelPerformanceAnalyzer()
    analyzer.analyze(trade_results)
    
    manager = ModelEVManager(min_trades=min_trades)
    manager.update(analyzer.model_stats)
    manager.print_ev_table()
    
    return manager

